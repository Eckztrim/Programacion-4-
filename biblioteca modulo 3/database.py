"""
database.py
Capa de acceso a datos: conexión a MariaDB y operaciones CRUD/búsqueda con
SQLAlchemy. El resto del programa (main.py) nunca habla con la base de datos
directamente; solo llama a estas funciones.
"""
import os

from dotenv import load_dotenv
from sqlalchemy import create_engine, func, select, text
from sqlalchemy.engine import URL
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker

from models import Base, Libro

# Lee las variables del archivo .env (si existe) hacia os.environ.
load_dotenv()

# Campos por los que se puede buscar. Lista blanca: el nombre del campo viene
# del menú, nunca se acepta texto libre del usuario como nombre de columna.
CAMPOS_TEXTO = ("titulo", "autor", "genero")


def construir_url():
    """
    Arma la cadena de conexión a partir de las variables de entorno:
    mysql+pymysql://usuario:clave@host:puerto/base_de_datos
    URL.create escapa solo los caracteres especiales de la contraseña (@, :, /).
    """
    return URL.create(
        drivername="mysql+pymysql",
        username=os.getenv("DB_USER", "biblioteca_user"),
        password=os.getenv("DB_PASSWORD", ""),
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        database=os.getenv("DB_NAME", "biblioteca"),
        query={"charset": "utf8mb4"},
    )


# El engine administra el pool de conexiones. No se conecta hasta la primera
# consulta. pool_pre_ping prueba la conexión antes de usarla (evita errores
# si MariaDB cerró una conexión inactiva).
engine = create_engine(construir_url(), pool_pre_ping=True)

# Fábrica de sesiones: una sesión = una "conversación" con la base de datos.
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def verificar_conexion():
    """Lanza OperationalError si no se puede conectar (servidor caído, clave mala...)."""
    with engine.connect() as conexion:
        conexion.execute(text("SELECT 1"))


def crear_tablas():
    """Crea las tablas definidas en models.py si todavía no existen."""
    Base.metadata.create_all(engine)


def _confirmar(session):
    """Hace commit; si falla, deshace la transacción y relanza el error."""
    try:
        session.commit()
    except SQLAlchemyError:
        session.rollback()
        raise


def agregar_libro(session, titulo, autor, genero, leido):
    """Inserta un libro y devuelve el id generado."""
    libro = Libro(titulo=titulo, autor=autor, genero=genero, leido=bool(leido))
    session.add(libro)
    _confirmar(session)
    return libro.id


def obtener_libro(session, libro_id):
    """Devuelve un libro por id, o None si no existe."""
    return session.get(Libro, libro_id)


def listar_libros(session):
    """Devuelve todos los libros ordenados por título."""
    consulta = select(Libro).order_by(func.lower(Libro.titulo))
    return list(session.scalars(consulta))


def actualizar_libro(session, libro_id, titulo, autor, genero, leido):
    """Actualiza todos los campos de un libro. Devuelve True si existía."""
    libro = session.get(Libro, libro_id)
    if libro is None:
        return False
    libro.titulo = titulo
    libro.autor = autor
    libro.genero = genero
    libro.leido = bool(leido)
    _confirmar(session)
    return True


def eliminar_libro(session, libro_id):
    """Elimina un libro por id. Devuelve True si se eliminó algo."""
    libro = session.get(Libro, libro_id)
    if libro is None:
        return False
    session.delete(libro)
    _confirmar(session)
    return True


def buscar_libros(session, campo, texto):
    """
    Busca libros cuyo `campo` contenga `texto` (sin distinguir mayúsculas).
    `campo` debe ser 'titulo', 'autor' o 'genero'.
    """
    if campo not in CAMPOS_TEXTO:
        raise ValueError(f"Campo de búsqueda no válido: {campo}")
    columna = getattr(Libro, campo)
    # icontains = LIKE '%texto%' insensible a mayúsculas; autoescape trata
    # los símbolos % y _ escritos por el usuario como texto literal.
    consulta = (
        select(Libro)
        .where(columna.icontains(texto, autoescape=True))
        .order_by(func.lower(Libro.titulo))
    )
    return list(session.scalars(consulta))
