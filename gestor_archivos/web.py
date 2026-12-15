"""Interfaz web con plantillas Jinja2 (semana 7). Reutiliza services.py."""
from flask import (Blueprint, flash, g, make_response, redirect, render_template,
                   request, send_file, url_for)

import audit
import cache
import services
from auth import auth_required, create_token, decode_token
from services import ServiceError

bp = Blueprint("web", __name__)


def _go(view=None, folder=None):
    """Redirección tras una acción: vuelve a la misma pestaña/carpeta."""
    view = view or request.form.get("view") or "files"
    folder = folder if folder is not None else request.form.get("folder", type=int)
    return redirect(url_for("web.explorer", view=view, folder=folder))


# ----------------------------------------------------------- registro / login
@bp.get("/")
def index():
    return redirect(url_for("web.explorer"))


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username, password = request.form.get("username", ""), request.form.get("password", "")
        from schemas import RegisterSchema
        errors = RegisterSchema().validate({"username": username, "password": password})
        if errors:
            for field_errors in errors.values():
                flash(" ".join(field_errors), "error")
        else:
            try:
                services.register_user(username, password)
                flash("Cuenta creada. Inicia sesión.", "ok")
                return redirect(url_for("web.login"))
            except ServiceError as e:
                flash(e.message, "error")
    return render_template("auth.html", mode="register")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        try:
            user = services.authenticate(request.form.get("username", ""), request.form.get("password", ""))
        except ServiceError as e:
            flash(e.message, "error")
        else:
            token, exp = create_token(user)
            resp = make_response(redirect(url_for("web.explorer")))
            # HttpOnly: JS no puede leerla (mitiga robo por XSS). SameSite=Lax: no se envía en POST cross-site (mitiga CSRF).
            resp.set_cookie("token", token, httponly=True, samesite="Lax", expires=exp)
            return resp
    return render_template("auth.html", mode="login")


@bp.get("/logout")
def logout():
    token = request.cookies.get("token")
    if token:
        try:
            payload = decode_token(token)
            import time
            cache.revoke_token(payload["jti"], payload["exp"] - time.time())
        except Exception:
            pass
    resp = make_response(redirect(url_for("web.login")))
    resp.delete_cookie("token")
    return resp


# ------------------------------------------------------------------ explorador
@bp.get("/app")
@auth_required(web=True)
def explorer():
    view = request.args.get("view", "files")
    folder_id = request.args.get("folder", type=int)
    ctx = {"view": view, "folder_id": folder_id, "username": g.username}
    try:
        if view == "shared":
            ctx["files"] = services.list_shared_with(g.user_id)
        elif view == "trash":
            ctx["files"] = services.list_trash(g.user_id)
        elif view == "activity":
            ctx["events"] = audit.history(g.user_id)
        else:
            ctx["view"] = "files"
            ctx["listing"] = services.list_folder(g.user_id, folder_id)
            ctx["crumbs"] = services.breadcrumb(g.user_id, folder_id)
    except ServiceError as e:
        flash(e.message, "error")
        return redirect(url_for("web.explorer"))
    return render_template("explorer.html", **ctx)


def _action(fn, *args, ok=None):
    try:
        result = fn(*args)
        if ok:
            flash(ok, "ok")
        return result
    except ServiceError as e:
        flash(e.message, "error")


@bp.post("/app/upload")
@auth_required(web=True)
def upload():
    _action(services.upload_file, g.user_id, request.files.get("file"),
            request.form.get("folder_id", type=int), ok="Archivo subido. Se está procesando en segundo plano.")
    return _go(folder=request.form.get("folder_id", type=int))


@bp.post("/app/folder")
@auth_required(web=True)
def new_folder():
    parent = request.form.get("parent_id", type=int)
    _action(services.create_folder, g.user_id, request.form.get("name"), parent, ok="Carpeta creada")
    return _go(folder=parent)


@bp.post("/app/file/<int:file_id>/rename")
@auth_required(web=True)
def rename(file_id):
    name = (request.form.get("name") or "").strip()
    if not name or "/" in name or "\\" in name:
        flash("Nombre inválido", "error")
    else:
        _action(services.update_file, g.user_id, file_id, {"name": name}, ok="Archivo renombrado")
    return _go()


@bp.post("/app/file/<int:file_id>/trash")
@auth_required(web=True)
def trash(file_id):
    _action(services.trash_file, g.user_id, file_id, ok="Enviado a la papelera")
    return _go()


@bp.post("/app/file/<int:file_id>/restore")
@auth_required(web=True)
def restore(file_id):
    _action(services.restore_file, g.user_id, file_id, ok="Archivo restaurado")
    return _go(view="trash")


@bp.post("/app/file/<int:file_id>/purge")
@auth_required(web=True)
def purge(file_id):
    _action(services.purge_file, g.user_id, file_id, ok="Eliminado definitivamente")
    return _go(view="trash")


@bp.post("/app/file/<int:file_id>/share-link")
@auth_required(web=True)
def share_link(file_id):
    ttl = request.form.get("ttl", 3600, type=int)
    if not 60 <= ttl <= 86400:
        flash("Duración inválida", "error")
    else:
        token = _action(services.make_share_link, g.user_id, file_id, ttl)
        if token:
            flash(f"Enlace (válido {ttl // 60} min): " + url_for("web.shared_download", token=token, _external=True), "ok")
    return _go()


@bp.post("/app/file/<int:file_id>/share-user")
@auth_required(web=True)
def share_user(file_id):
    _action(services.share_with_user, g.user_id, file_id, request.form.get("username", "").strip(),
            ok="Archivo compartido")
    return _go()


@bp.get("/app/file/<int:file_id>/download")
@auth_required(web=True)
def download(file_id):
    try:
        f, path = services.open_for_download(g.user_id, file_id)
    except ServiceError as e:
        flash(e.message, "error")
        return _go()
    return send_file(path, as_attachment=True, download_name=f.original_name, mimetype=f.mime)


@bp.get("/s/<token>")
def shared_download(token):
    """Descarga pública: la autorización ES el token (con TTL en KeyDB)."""
    try:
        f, path = services.open_shared(token)
    except ServiceError as e:
        return e.message, e.status
    return send_file(path, as_attachment=True, download_name=f.original_name, mimetype=f.mime)
