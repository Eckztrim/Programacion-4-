"""Conexiones a las tres bases de datos (semanas 2-5)."""
import redis
from pymongo import MongoClient
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, scoped_session, sessionmaker


class Base(DeclarativeBase):
    pass


# scoped_session = una Session por hilo/petición (semana 3)
Session = scoped_session(sessionmaker(expire_on_commit=False))
engine = None
mongo_db = None   # semana 4: metadatos + auditoría
kv = None         # semana 5: caché, enlaces con TTL, contadores, tokens revocados


def init_extensions(app):
    global engine, mongo_db, kv
    import models  # noqa: F401  (registra las tablas en Base.metadata)

    Session.remove()
    engine = create_engine(app.config["DATABASE_URL"])
    Session.configure(bind=engine)
    Base.metadata.create_all(engine)

    mongo_db = MongoClient(app.config["MONGO_URL"], serverSelectionTimeoutMS=2000)[app.config["MONGO_DB"]]
    kv = redis.Redis.from_url(app.config["KEYDB_URL"], decode_responses=True,
                              socket_connect_timeout=2, socket_timeout=2)

    @app.teardown_appcontext
    def _close_session(exc):
        Session.remove()  # devuelve la conexión al pool al terminar la petición
