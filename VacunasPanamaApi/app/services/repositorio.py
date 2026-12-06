"""Acceso a los datos nacionales (capa de datos de solo lectura)."""
import json
from functools import lru_cache
from pathlib import Path
from typing import Optional

RUTA_DATOS = Path(__file__).resolve().parent.parent / "data" / "sarampion_panama.json"


@lru_cache(maxsize=1)
def _cargar() -> dict:
    """Carga el JSON una sola vez y lo mantiene en memoria."""
    with open(RUTA_DATOS, encoding="utf-8") as f:
        return json.load(f)


def obtener_metadata() -> dict:
    return _cargar()["metadata"]


def listar_registros(desde: Optional[int] = None, hasta: Optional[int] = None) -> list[dict]:
    """Devuelve los registros, opcionalmente filtrados por rango de años (inclusive)."""
    registros = _cargar()["registros"]
    if desde is not None:
        registros = [r for r in registros if r["anio"] >= desde]
    if hasta is not None:
        registros = [r for r in registros if r["anio"] <= hasta]
    return sorted(registros, key=lambda r: r["anio"])


def obtener_por_anio(anio: int) -> Optional[dict]:
    for r in _cargar()["registros"]:
        if r["anio"] == anio:
            return r
    return None
