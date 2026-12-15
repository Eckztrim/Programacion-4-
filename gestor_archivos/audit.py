"""Todo lo que vive en MongoDB (semana 4): metadatos flexibles y auditoría."""
from datetime import datetime, timezone

from flask import current_app

import extensions as xt


def _now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def log(action, user_id, file_id=None, **extra):
    """Auditoría 'best effort': si Mongo falla, la operación principal no se cae."""
    try:
        xt.mongo_db.audit.insert_one({"action": action, "user_id": user_id,
                                      "file_id": file_id, "at": _now(), **extra})
    except Exception:
        current_app.logger.warning("No se pudo registrar auditoría", exc_info=True)


def history(user_id, limit=50):
    try:
        docs = xt.mongo_db.audit.find({"user_id": user_id}, {"_id": 0}).sort("at", -1).limit(limit)
        return [{**d, "at": d["at"].isoformat()} for d in docs]
    except Exception:
        current_app.logger.warning("No se pudo leer auditoría", exc_info=True)
        return []


def save_meta(file_id, doc):
    # Cada tipo de archivo aporta campos distintos: en Mongo no hace falta un esquema fijo.
    xt.mongo_db.file_meta.update_one({"_id": file_id}, {"$set": doc}, upsert=True)


def get_meta(file_id):
    try:
        return xt.mongo_db.file_meta.find_one({"_id": file_id}, {"_id": 0})
    except Exception:
        return None


def delete_meta(file_id):
    try:
        xt.mongo_db.file_meta.delete_one({"_id": file_id})
    except Exception:
        pass
