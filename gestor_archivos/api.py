"""API REST versionada (semanas 6 y 10)."""
import time

from flask import Blueprint, g, jsonify, request, send_file
from marshmallow import ValidationError

import audit
import cache
import services
from auth import auth_required, create_token
from schemas import (FileUpdateSchema, FolderSchema, LoginSchema, RegisterSchema,
                     ShareLinkSchema, ShareUserSchema, load)

bp = Blueprint("api", __name__, url_prefix="/api/v1")


@bp.errorhandler(services.ServiceError)
def _service_error(e):
    return jsonify(error=e.message), e.status


@bp.errorhandler(ValidationError)
def _validation_error(e):
    return jsonify(error="Datos inválidos", details=e.messages), 400


# ------------------------------------------------------------------ auth
@bp.post("/auth/register")
def register():
    data = load(RegisterSchema(), request.get_json(silent=True))
    user = services.register_user(data["username"], data["password"])
    return jsonify(id=user.id, username=user.username), 201


@bp.post("/auth/login")
def login():
    data = load(LoginSchema(), request.get_json(silent=True))
    user = services.authenticate(data["username"], data["password"])
    token, exp = create_token(user)
    return jsonify(access_token=token, token_type="Bearer", expires_at=exp.isoformat())


@bp.post("/auth/logout")
@auth_required()
def logout():
    cache.revoke_token(g.jti, g.token_exp - time.time())
    return "", 204


# --------------------------------------------------------------- carpetas
@bp.post("/folders")
@auth_required()
def create_folder():
    data = load(FolderSchema(), request.get_json(silent=True))
    return jsonify(services.create_folder(g.user_id, data["name"], data["parent_id"])), 201


# ---------------------------------------------------------------- archivos
@bp.get("/files")
@auth_required()
def list_files():
    return jsonify(services.list_folder(g.user_id, request.args.get("folder_id", type=int)))


@bp.post("/files")
@auth_required()
def upload():
    folder_id = request.form.get("folder_id", type=int)
    return jsonify(services.upload_file(g.user_id, request.files.get("file"), folder_id)), 201


@bp.get("/files/<int:file_id>")
@auth_required()
def detail(file_id):
    return jsonify(services.file_detail(g.user_id, file_id))


@bp.get("/files/<int:file_id>/download")
@auth_required()
def download(file_id):
    f, path = services.open_for_download(g.user_id, file_id)
    # as_attachment: el navegador descarga, nunca ejecuta/renderiza contenido subido por usuarios
    return send_file(path, as_attachment=True, download_name=f.original_name, mimetype=f.mime)


@bp.put("/files/<int:file_id>")
@auth_required()
def update(file_id):
    changes = load(FileUpdateSchema(), request.get_json(silent=True))
    return jsonify(services.update_file(g.user_id, file_id, changes))


@bp.delete("/files/<int:file_id>")
@auth_required()
def trash(file_id):
    services.trash_file(g.user_id, file_id)
    return "", 204


@bp.post("/files/<int:file_id>/restore")
@auth_required()
def restore(file_id):
    services.restore_file(g.user_id, file_id)
    return "", 204


@bp.delete("/files/<int:file_id>/purge")
@auth_required()
def purge(file_id):
    services.purge_file(g.user_id, file_id)
    return "", 204


@bp.post("/files/<int:file_id>/share-link")
@auth_required()
def share_link(file_id):
    data = load(ShareLinkSchema(), request.get_json(silent=True) or {})
    token = services.make_share_link(g.user_id, file_id, data["ttl_seconds"])
    return jsonify(url=f"{request.host_url}s/{token}", expires_in=data["ttl_seconds"]), 201


@bp.post("/files/<int:file_id>/share")
@auth_required()
def share_user(file_id):
    data = load(ShareUserSchema(), request.get_json(silent=True))
    services.share_with_user(g.user_id, file_id, data["username"])
    return "", 204


@bp.get("/shared")
@auth_required()
def shared():
    return jsonify(services.list_shared_with(g.user_id))


@bp.get("/trash")
@auth_required()
def trash_list():
    return jsonify(services.list_trash(g.user_id))


@bp.get("/audit")
@auth_required()
def audit_log():
    return jsonify(audit.history(g.user_id))
