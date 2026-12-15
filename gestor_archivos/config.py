import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    # Firma los JWT y la cookie de sesión de Flask (flash). Cambiar en producción.
    SECRET_KEY = os.getenv("SECRET_KEY", "cambia-esto-en-produccion-por-una-clave-larga-123456")
    JWT_EXP_MINUTES = int(os.getenv("JWT_EXP_MINUTES", "60"))

    DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'filemanager.db')}")
    MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017")
    MONGO_DB = os.getenv("MONGO_DB", "filemanager")
    KEYDB_URL = os.getenv("KEYDB_URL", "redis://localhost:6379/0")

    UPLOAD_DIR = os.getenv("UPLOAD_DIR", os.path.join(BASE_DIR, "storage"))
    MAX_CONTENT_LENGTH = 25 * 1024 * 1024  # Flask responde 413 si se excede
    ALLOWED_EXTENSIONS = {".txt", ".md", ".csv", ".json", ".py", ".pdf", ".png",
                          ".jpg", ".jpeg", ".gif", ".zip", ".docx", ".xlsx"}
    UPLOADS_PER_HOUR = int(os.getenv("UPLOADS_PER_HOUR", "30"))
    VT_API_KEY = os.getenv("VT_API_KEY")  # opcional: escaneo con VirusTotal (semana 9)
