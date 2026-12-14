"""Configuración leída del archivo .env."""
import os
import secrets

from dotenv import load_dotenv

load_dotenv()


class Config:
    # Sin SECRET_KEY en .env se genera una temporal (la sesión se pierde al reiniciar).
    SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)
    KEYDB_HOST = os.getenv("KEYDB_HOST", "localhost")
    KEYDB_PORT = int(os.getenv("KEYDB_PORT", "6379"))
    KEYDB_PASSWORD = os.getenv("KEYDB_PASSWORD") or None
    KEYDB_DB = int(os.getenv("KEYDB_DB", "0"))
    DEBUG = os.getenv("FLASK_DEBUG") == "1"

    CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
    MAIL_SERVER = os.getenv("MAIL_SERVER", "localhost")
    MAIL_PORT = int(os.getenv("MAIL_PORT", "587"))
    MAIL_USERNAME = os.getenv("MAIL_USERNAME") or None
    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD") or None
    MAIL_USE_TLS = os.getenv("MAIL_USE_TLS", "True").strip().lower() in ("true", "1", "yes")
    MAIL_DEFAULT_SENDER = os.getenv("MAIL_DEFAULT_SENDER") or MAIL_USERNAME
    MAIL_DESTINATARIO = os.getenv("MAIL_DESTINATARIO")
