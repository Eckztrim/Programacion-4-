"""Todo lo que vive en KeyDB (semana 5): caché, contadores, TTL."""
import json
import secrets
import time

from flask import current_app

import extensions as xt


def _warn(msg):
    current_app.logger.warning("KeyDB: %s", msg, exc_info=True)


# ---- caché de listados (tolerante a fallos: si KeyDB cae, se consulta SQL) ----
def get_json(key):
    try:
        raw = xt.kv.get(key)
    except Exception:
        _warn("lectura falló")
        return None
    return json.loads(raw) if raw else None


def set_json(key, value, ttl):
    try:
        xt.kv.set(key, json.dumps(value), ex=ttl)
    except Exception:
        _warn("escritura falló")


def version(user_id):
    """Número de versión por usuario. Va dentro de la clave de caché."""
    try:
        return xt.kv.get(f"ver:{user_id}") or "0"
    except Exception:
        return "0"


def bump(user_id):
    """Invalida TODA la caché del usuario con un INCR: las claves viejas
    (con otra versión) dejan de consultarse y expiran solas por TTL."""
    try:
        xt.kv.incr(f"ver:{user_id}")
    except Exception:
        _warn("bump falló")


# ---- límite de subidas por hora (contador con TTL) ----
def hit_upload_limit(user_id, limit):
    key = f"uploads:{user_id}:{int(time.time() // 3600)}"  # un contador por hora
    try:
        pipe = xt.kv.pipeline()   # MULTI/EXEC: INCR y EXPIRE juntos
        pipe.incr(key)
        pipe.expire(key, 3600)
        count, _ = pipe.execute()
    except Exception:
        _warn("rate limit no disponible")
        return False              # fail-open: preferimos servir a bloquear a todos
    return count > limit


# ---- enlaces compartidos con expiración ----
def create_share(file_id, ttl):
    token = secrets.token_urlsafe(16)
    xt.kv.set(f"share:{token}", file_id, ex=ttl)  # a los ttl segundos KeyDB lo borra solo
    return token


def resolve_share(token):
    value = xt.kv.get(f"share:{token}")
    return int(value) if value else None


# ---- JWT revocados (logout) ----
def revoke_token(jti, ttl):
    xt.kv.set(f"revoked:{jti}", 1, ex=max(int(ttl), 1))  # solo hace falta recordarlo hasta que expire


def is_revoked(jti):
    return bool(xt.kv.exists(f"revoked:{jti}"))
