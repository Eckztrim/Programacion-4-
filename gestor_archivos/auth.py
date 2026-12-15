"""JWT con PyJWT (semana 7)."""
import uuid
from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from flask import current_app, g, jsonify, redirect, request, url_for

import cache


def create_token(user):
    now = datetime.now(timezone.utc)
    exp = now + timedelta(minutes=current_app.config["JWT_EXP_MINUTES"])
    payload = {"sub": str(user.id), "usr": user.username,
               "jti": uuid.uuid4().hex,  # id único del token → permite revocarlo
               "iat": now, "exp": exp}
    token = jwt.encode(payload, current_app.config["SECRET_KEY"], algorithm="HS256")
    return token, exp


def decode_token(token):
    payload = jwt.decode(token, current_app.config["SECRET_KEY"], algorithms=["HS256"],  # fijar algoritmo
                         options={"require": ["exp", "sub", "jti"]})
    if cache.is_revoked(payload["jti"]):
        raise jwt.InvalidTokenError("revocado")
    return payload


def _token_from_request():
    header = request.headers.get("Authorization", "")
    if header.startswith("Bearer "):
        return header[7:]
    return request.cookies.get("token")  # la web guarda el JWT en una cookie HttpOnly


def auth_required(web=False):
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            token = _token_from_request()
            payload = None
            if token:
                try:
                    payload = decode_token(token)
                except jwt.InvalidTokenError:
                    payload = None
            if payload is None:
                if web:
                    return redirect(url_for("web.login"))
                return jsonify(error="No autenticado"), 401
            g.user_id, g.username = int(payload["sub"]), payload["usr"]
            g.jti, g.token_exp = payload["jti"], payload["exp"]
            return view(*args, **kwargs)
        return wrapper
    return decorator
