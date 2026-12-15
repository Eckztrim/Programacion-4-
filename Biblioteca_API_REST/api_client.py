"""Único punto de contacto con la API REST."""
import requests

from config import Config


class ApiError(Exception):
    def __init__(self, mensaje, estado=502, campos=None):
        super().__init__(mensaje)
        self.mensaje, self.estado, self.campos = mensaje, estado, campos or {}


def _pedir(metodo, ruta, **kwargs):
    try:
        resp = requests.request(
            metodo, Config.API_BASE_URL + ruta, auth=(Config.API_USER, Config.API_PASSWORD),
            timeout=(3, 10), allow_redirects=False, **kwargs)
    except requests.Timeout:
        raise ApiError("La API tardó demasiado. Revisa el listado antes de repetir la operación.", 504)
    except requests.RequestException:
        raise ApiError("No se pudo conectar con la API.", 503)
    try:
        cuerpo = resp.json()
    except ValueError:
        raise ApiError("La API envió una respuesta no válida.")
    if resp.status_code == 401:
        raise ApiError("La API rechazó las credenciales. Revisa el archivo .env.")
    if resp.status_code not in (200, 201):
        datos = cuerpo if isinstance(cuerpo, dict) else {}
        raise ApiError(datos.get("error", "La API devolvió un error."), resp.status_code, datos.get("campos"))
    return cuerpo


def _libro(dato):
    """Comprueba que la respuesta tenga la forma de un libro."""
    tipos = {"id": int, "titulo": str, "autor": str, "genero": str, "leido": bool}
    if not isinstance(dato, dict) or not all(isinstance(dato.get(c), t) for c, t in tipos.items()):
        raise ApiError("La API envió datos incompletos.")
    return dato


def listar(campo=None, texto=None):
    datos = _pedir("GET", "/books", params={"campo": campo, "q": texto} if texto else None)
    if not isinstance(datos, list):
        raise ApiError("La API envió datos incompletos.")
    return [_libro(d) for d in datos]


def obtener(libro_id):
    return _libro(_pedir("GET", f"/books/{libro_id}"))


def crear(libro):
    return _pedir("POST", "/books", json=libro)


def actualizar(libro_id, libro):
    return _pedir("PUT", f"/books/{libro_id}", json=libro)


def eliminar(libro_id):
    return _pedir("DELETE", f"/books/{libro_id}")
