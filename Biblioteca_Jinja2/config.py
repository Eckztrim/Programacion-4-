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
