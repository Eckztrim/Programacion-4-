"""Configuración del cliente web."""
import os
import secrets

from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)
    API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:5001").rstrip("/")
    API_USER = os.getenv("API_USER", "")
    API_PASSWORD = os.getenv("API_PASSWORD", "")
