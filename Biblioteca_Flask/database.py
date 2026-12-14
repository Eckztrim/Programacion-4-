"""
database.py
Capa de acceso a datos: todo lo que toca KeyDB vive aquí.

Cada libro es un JSON guardado en la clave libro:<id>.
El <id> sale del contador atómico contador:libro (comando INCR).
"""
import json
import unicodedata

import redis

PREFIJO = "libro:"
CONTADOR = "contador:libro"  # fuera del patrón libro:* a propósito
CAMPOS_TEXTO = ("titulo", "autor", "genero")


def conectar(host, port, password, db):
    """Crea el cliente. La conexión real se abre al ejecutar el primer comando."""
    return redis.Redis(
        host=host, port=port, password=password, db=db, decode_responses=True,
        socket_connect_timeout=5, socket_timeout=5,
    )


def validar_libro(titulo, autor, genero, leido):
    """Construye el diccionario de un libro. Lanza ValueError si es inválido."""
    libro = dict(zip(CAMPOS_TEXTO, (titulo, autor, genero)))
    for campo, valor in libro.items():
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError(f"El campo '{campo}' debe ser un texto no vacío.")
        libro[campo] = valor.strip()
    if not isinstance(leido, bool):
        raise ValueError("El campo 'leido' debe ser verdadero o falso (bool).")
    libro["leido"] = leido
    return libro


def convertir_id(texto):
    """Convierte un texto en un id entero positivo, o None si no es válido."""
    try:
        numero = int(texto)
    except (ValueError, TypeError):
        return None
    return numero if numero > 0 else None


def _clave(libro_id):
    return f"{PREFIJO}{libro_id}"


def _decodificar(clave, texto):
    """Pasa de JSON a diccionario. Lanza ValueError si está mal formado."""
    datos = json.loads(texto)
    if not isinstance(datos, dict):
        raise ValueError(f"La clave {clave} no contiene un libro.")
    datos["id"] = int(clave.removeprefix(PREFIJO))
    return datos


def _orden(libro):
    """Clave de orden que ignora mayúsculas y tildes."""
    texto = unicodedata.normalize("NFD", str(libro.get("titulo", "")).casefold())
    return "".join(c for c in texto if not unicodedata.combining(c))


def agregar_libro(r, titulo, autor, genero, leido):
    libro = validar_libro(titulo, autor, genero, leido)
    libro_id = r.incr(CONTADOR)
    # nx=True: nunca sobrescribe un libro existente
    if not r.set(_clave(libro_id), json.dumps(libro, ensure_ascii=False), nx=True):
        raise ValueError(f"La clave {_clave(libro_id)} ya existe.")
    return libro_id


def obtener_libro(r, libro_id):
    texto = r.get(_clave(libro_id))
    return None if texto is None else _decodificar(_clave(libro_id), texto)


def listar_libros(r):
    """Recorre las claves con SCAN (no bloquea, a diferencia de KEYS)."""
    claves = list(set(r.scan_iter(match=f"{PREFIJO}*", count=100)))
    if not claves:
        return []
    libros = []
    for clave, texto in zip(claves, r.mget(claves)):
        if texto is None:  # borrado entre SCAN y MGET
            continue
        try:
            libros.append(_decodificar(clave, texto))
        except ValueError:
            print(f"  Aviso: se omite la clave con datos no válidos: {clave}")
    return sorted(libros, key=_orden)


def actualizar_libro(r, libro_id, titulo, autor, genero, leido):
    """Devuelve True si existía. xx=True evita recrear un libro borrado."""
    libro = validar_libro(titulo, autor, genero, leido)
    return bool(r.set(_clave(libro_id), json.dumps(libro, ensure_ascii=False), xx=True))


def eliminar_libro(r, libro_id):
    return r.delete(_clave(libro_id)) > 0


def buscar_libros(r, campo, texto):
    """Coincidencia parcial sin distinguir mayúsculas."""
    if campo not in CAMPOS_TEXTO:
        raise ValueError(f"Campo de búsqueda no válido: {campo}")
    buscado = texto.casefold()
    return [l for l in listar_libros(r) if buscado in str(l.get(campo, "")).casefold()]


def existe_duplicado(r, titulo, autor, excluir_id=None):
    """True si otro libro tiene el mismo título y autor (sin importar mayúsculas)."""
    buscado = (titulo.strip().casefold(), autor.strip().casefold())
    return any(
        l["id"] != excluir_id
        and (str(l.get("titulo", "")).casefold(), str(l.get("autor", "")).casefold()) == buscado
        for l in listar_libros(r)
    )
