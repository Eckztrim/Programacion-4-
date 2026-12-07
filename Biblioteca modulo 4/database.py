"""
database.py
Capa de acceso a datos: todo lo que toca MongoDB vive aquí.
El resto del programa (main.py) nunca usa pymongo directamente.

Cada libro es un documento JSON/BSON en la colección "libros":
{
    "_id":    ObjectId("..."),   # lo genera MongoDB automáticamente
    "titulo": "Cien años de soledad",
    "autor":  "Gabriel García Márquez",
    "genero": "Novela",
    "leido":  true
}
"""
import os
import re

from bson import ObjectId
from bson.errors import InvalidId
from pymongo import MongoClient
from pymongo.errors import PyMongoError

# La cadena de conexión se toma de la variable de entorno MONGODB_URI.
# Si no existe, se usa un MongoDB local en el puerto por defecto.
MONGODB_URI = os.environ.get("MONGODB_URI", "mongodb://localhost:27017")
DB_NAME = os.environ.get("MONGODB_DB", "biblioteca")
COLECCION = "libros"

# Campos de texto por los que se puede buscar o actualizar.
CAMPOS_TEXTO = ("titulo", "autor", "genero")

# Esquema que MongoDB aplica en el servidor (segunda línea de defensa
# después de validar_libro). Rechaza documentos mal estructurados.
ESQUEMA = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["titulo", "autor", "genero", "leido"],
        "properties": {
            "titulo": {"bsonType": "string", "minLength": 1},
            "autor": {"bsonType": "string", "minLength": 1},
            "genero": {"bsonType": "string", "minLength": 1},
            "leido": {"bsonType": "bool"},
        },
    }
}


class ErrorConexion(Exception):
    """No se pudo establecer la conexión con MongoDB."""


# ---------- Conexión ----------

def conectar(uri=MONGODB_URI, db_name=DB_NAME):
    """
    Abre la conexión, verifica que el servidor responde y devuelve
    (cliente, colección). Lanza ErrorConexion si falla.
    """
    # serverSelectionTimeoutMS: sin esto, pymongo espera 30 s antes de fallar.
    cliente = MongoClient(uri, serverSelectionTimeoutMS=5000)
    try:
        cliente.admin.command("ping")  # fuerza la conexión real
    except PyMongoError as e:
        cliente.close()
        raise ErrorConexion(str(e)) from e
    return cliente, cliente[db_name][COLECCION]


def preparar_coleccion(coleccion):
    """
    Crea la colección con su validador de esquema si todavía no existe.
    (En MongoDB las colecciones también se crean solas al insertar,
    pero así queda el esquema aplicado desde el principio.)
    """
    db = coleccion.database
    if COLECCION not in db.list_collection_names():
        db.create_collection(COLECCION, validator=ESQUEMA)


# ---------- Validación ----------

def validar_libro(titulo, autor, genero, leido):
    """
    Construye el documento de un libro y verifica que esté bien formado.
    Lanza ValueError si algún campo es inválido.
    """
    documento = {
        "titulo": titulo.strip() if isinstance(titulo, str) else titulo,
        "autor": autor.strip() if isinstance(autor, str) else autor,
        "genero": genero.strip() if isinstance(genero, str) else genero,
        "leido": leido,
    }
    for campo in CAMPOS_TEXTO:
        valor = documento[campo]
        if not isinstance(valor, str) or not valor:
            raise ValueError(f"El campo '{campo}' debe ser un texto no vacío.")
    if not isinstance(documento["leido"], bool):
        raise ValueError("El campo 'leido' debe ser verdadero o falso (bool).")
    return documento


def convertir_id(texto):
    """Convierte un texto en ObjectId. Devuelve None si no es un id válido."""
    try:
        return ObjectId(texto)
    except (InvalidId, TypeError):
        return None


# ---------- Operaciones CRUD / búsqueda ----------

def agregar_libro(coleccion, titulo, autor, genero, leido):
    """Inserta un libro y devuelve el _id generado."""
    documento = validar_libro(titulo, autor, genero, leido)
    return coleccion.insert_one(documento).inserted_id


def obtener_libro(coleccion, libro_id):
    """Devuelve un libro por _id, o None si no existe."""
    return coleccion.find_one({"_id": libro_id})


def listar_libros(coleccion):
    """Devuelve todos los libros ordenados por título (sin distinguir mayúsculas)."""
    return list(
        coleccion.find().collation({"locale": "es", "strength": 2}).sort("titulo", 1)
    )


def actualizar_libro(coleccion, libro_id, titulo, autor, genero, leido):
    """Actualiza los campos de un libro. Devuelve True si existía."""
    documento = validar_libro(titulo, autor, genero, leido)
    resultado = coleccion.update_one({"_id": libro_id}, {"$set": documento})
    # matched_count (y no modified_count): si el usuario no cambió nada,
    # el libro existe aunque no se haya modificado.
    return resultado.matched_count > 0


def eliminar_libro(coleccion, libro_id):
    """Elimina un libro por _id. Devuelve True si se eliminó algo."""
    return coleccion.delete_one({"_id": libro_id}).deleted_count > 0


def buscar_libros(coleccion, campo, texto):
    """
    Busca libros cuyo `campo` contenga `texto` (sin distinguir mayúsculas).
    `campo` debe ser 'titulo', 'autor' o 'genero'.
    """
    if campo not in CAMPOS_TEXTO:
        raise ValueError(f"Campo de búsqueda no válido: {campo}")
    # re.escape evita que caracteres como . o * del usuario se interpreten
    # como expresión regular (equivalente a un "contiene" literal).
    filtro = {campo: {"$regex": re.escape(texto), "$options": "i"}}
    return list(
        coleccion.find(filtro).collation({"locale": "es", "strength": 2}).sort("titulo", 1)
    )
