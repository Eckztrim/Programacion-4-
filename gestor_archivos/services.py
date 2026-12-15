"""Lógica de negocio. La usan tanto la API REST (api.py) como la web Jinja (web.py)."""
import mimetypes
import os
import uuid

from flask import current_app
from sqlalchemy import select
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

import audit
import cache
import tasks
from extensions import Session
from models import File, Folder, Permission, User, utcnow
from schemas import FileOut, FolderOut


class ServiceError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.message, self.status = message, status


# ------------------------------------------------------------------ usuarios
def register_user(username, password):
    s = Session()
    if s.scalar(select(User).where(User.username == username)):
        raise ServiceError("Ese usuario ya existe", 409)
    user = User(username=username, password_hash=generate_password_hash(password))
    s.add(user)
    s.commit()
    audit.log("register", user.id)
    return user


def authenticate(username, password):
    s = Session()
    user = s.scalar(select(User).where(User.username == username))
    if not user or not check_password_hash(user.password_hash, password):
        raise ServiceError("Credenciales inválidas", 401)
    audit.log("login", user.id)
    return user


# --------------------------------------------------------------- acceso / permisos
def _own_folder(s, folder_id, user_id):
    folder = s.get(Folder, folder_id)
    if not folder or folder.owner_id != user_id:
        raise ServiceError("Carpeta no encontrada", 404)
    return folder


def _get_file(s, file_id, user_id, owner_only=False, include_deleted=False):
    """404 tanto si no existe como si no tienes acceso: no se revela qué IDs existen."""
    f = s.get(File, file_id)
    if f is None:
        raise ServiceError("Archivo no encontrado", 404)
    if f.owner_id == user_id:
        if f.deleted_at and not include_deleted:
            raise ServiceError("Archivo no encontrado", 404)
        return f
    if not owner_only and not f.deleted_at:
        perm = s.scalar(select(Permission).where(Permission.file_id == file_id,
                                                 Permission.user_id == user_id))
        if perm:
            return f
    raise ServiceError("Archivo no encontrado", 404)


def _path(f):
    return os.path.join(current_app.config["UPLOAD_DIR"], f.stored_name)


# ------------------------------------------------------------------- carpetas
def create_folder(user_id, name, parent_id=None):
    name = (name or "").strip()
    if not name or len(name) > 100:
        raise ServiceError("Nombre de carpeta inválido")
    s = Session()
    if parent_id is not None:
        _own_folder(s, parent_id, user_id)
    folder = Folder(name=name, owner_id=user_id, parent_id=parent_id)
    s.add(folder)
    s.commit()
    audit.log("folder_create", user_id, folder=name)
    cache.bump(user_id)
    return FolderOut().dump(folder)


def breadcrumb(user_id, folder_id):
    s, crumbs = Session(), []
    while folder_id is not None:
        folder = _own_folder(s, folder_id, user_id)
        crumbs.append({"id": folder.id, "name": folder.name})
        folder_id = folder.parent_id
    return list(reversed(crumbs))


# -------------------------------------------------------------------- listados
def list_folder(user_id, folder_id=None):
    s = Session()
    if folder_id is not None:
        _own_folder(s, folder_id, user_id)  # el permiso se verifica ANTES de mirar la caché

    key = f"list:{user_id}:{folder_id or 'root'}:v{cache.version(user_id)}"
    hit = cache.get_json(key)
    if hit is not None:
        return hit

    folders = select(Folder).where(Folder.owner_id == user_id)
    files = select(File).where(File.owner_id == user_id, File.deleted_at.is_(None))
    if folder_id is None:
        folders, files = folders.where(Folder.parent_id.is_(None)), files.where(File.folder_id.is_(None))
    else:
        folders, files = folders.where(Folder.parent_id == folder_id), files.where(File.folder_id == folder_id)

    result = {"folder_id": folder_id,
              "folders": FolderOut(many=True).dump(s.scalars(folders.order_by(Folder.name)).all()),
              "files": FileOut(many=True).dump(s.scalars(files.order_by(File.original_name)).all())}
    cache.set_json(key, result, ttl=60)
    return result


def list_shared_with(user_id):
    s = Session()
    q = (select(File).join(Permission, Permission.file_id == File.id)
         .where(Permission.user_id == user_id, File.deleted_at.is_(None)))
    return FileOut(many=True).dump(s.scalars(q).all())


def list_trash(user_id):
    s = Session()
    q = select(File).where(File.owner_id == user_id, File.deleted_at.is_not(None))
    return FileOut(many=True).dump(s.scalars(q).all())


# --------------------------------------------------------------------- archivos
def upload_file(user_id, storage, folder_id=None):
    cfg = current_app.config
    if storage is None or not storage.filename:
        raise ServiceError("Falta el archivo")
    name = secure_filename(storage.filename)  # quita ../ y caracteres peligrosos
    ext = os.path.splitext(name)[1].lower()
    if not name or ext not in cfg["ALLOWED_EXTENSIONS"]:
        raise ServiceError("Tipo de archivo no permitido", 415)

    s = Session()
    if folder_id is not None:
        _own_folder(s, folder_id, user_id)
    if cache.hit_upload_limit(user_id, cfg["UPLOADS_PER_HOUR"]):
        raise ServiceError("Límite de subidas por hora alcanzado", 429)

    stored = uuid.uuid4().hex + ext   # nombre en disco: nunca el que manda el cliente
    path = os.path.join(cfg["UPLOAD_DIR"], stored)
    storage.save(path)

    f = File(original_name=name, stored_name=stored, size=os.path.getsize(path),
             mime=mimetypes.guess_type(name)[0] or "application/octet-stream",
             owner_id=user_id, folder_id=folder_id)
    try:
        s.add(f)
        s.commit()
    except Exception:
        s.rollback()
        os.remove(path)  # no dejar archivos huérfanos si falla la BD
        raise
    audit.log("upload", user_id, f.id, name=name, size=f.size)
    cache.bump(user_id)
    tasks.launch(current_app._get_current_object(), f.id)  # hash + escaneo en segundo plano
    return FileOut().dump(f)


def file_detail(user_id, file_id):
    f = _get_file(Session(), file_id, user_id)
    data = FileOut().dump(f)
    data["is_owner"] = f.owner_id == user_id
    data["meta"] = audit.get_meta(f.id)
    return data


def open_for_download(user_id, file_id):
    f = _get_file(Session(), file_id, user_id)
    audit.log("download", user_id, f.id)
    return f, _path(f)


def update_file(user_id, file_id, changes):
    s = Session()
    f = _get_file(s, file_id, user_id, owner_only=True)
    if "folder_id" in changes and changes["folder_id"] is not None:
        _own_folder(s, changes["folder_id"], user_id)
    if "name" in changes:
        f.original_name = changes["name"]      # renombrar = cambiar una fila, el disco no se toca
    if "folder_id" in changes:
        f.folder_id = changes["folder_id"]     # mover = cambiar una FK
    s.commit()
    audit.log("update", user_id, f.id, changes=changes)
    cache.bump(user_id)
    return FileOut().dump(f)


def trash_file(user_id, file_id):
    s = Session()
    f = _get_file(s, file_id, user_id, owner_only=True)
    f.deleted_at = utcnow()
    s.commit()
    audit.log("trash", user_id, f.id)
    cache.bump(user_id)


def restore_file(user_id, file_id):
    s = Session()
    f = _get_file(s, file_id, user_id, owner_only=True, include_deleted=True)
    f.deleted_at = None
    s.commit()
    audit.log("restore", user_id, f.id)
    cache.bump(user_id)


def purge_file(user_id, file_id):
    s = Session()
    f = _get_file(s, file_id, user_id, owner_only=True, include_deleted=True)
    if not f.deleted_at:
        raise ServiceError("Primero envía el archivo a la papelera", 409)
    path = _path(f)
    s.query(Permission).filter(Permission.file_id == f.id).delete()
    s.delete(f)
    s.commit()                       # primero la BD; si falla, el archivo sigue existiendo
    try:
        os.remove(path)
    except FileNotFoundError:
        pass
    audit.delete_meta(file_id)
    audit.log("purge", user_id, file_id)
    cache.bump(user_id)


# ---------------------------------------------------------------- compartir
def share_with_user(user_id, file_id, username):
    s = Session()
    f = _get_file(s, file_id, user_id, owner_only=True)
    target = s.scalar(select(User).where(User.username == username))
    if not target or target.id == user_id:
        raise ServiceError("Usuario no válido", 400)
    if not s.scalar(select(Permission).where(Permission.file_id == f.id, Permission.user_id == target.id)):
        s.add(Permission(file_id=f.id, user_id=target.id))
        s.commit()
    audit.log("share_user", user_id, f.id, with_user=username)


def make_share_link(user_id, file_id, ttl):
    f = _get_file(Session(), file_id, user_id, owner_only=True)
    try:
        token = cache.create_share(f.id, ttl)
    except Exception:
        raise ServiceError("Servicio de enlaces no disponible", 503)
    audit.log("share_link", user_id, f.id, ttl=ttl)
    return token


def open_shared(token):
    try:
        file_id = cache.resolve_share(token)
    except Exception:
        raise ServiceError("Servicio de enlaces no disponible", 503)
    f = Session().get(File, file_id) if file_id else None
    if f is None or f.deleted_at:
        raise ServiceError("Enlace inválido o expirado", 404)
    audit.log("share_download", f.owner_id, f.id, via="link")
    return f, _path(f)
