"""Datos regionales SIMULADOS.

El Banco Mundial solo publica el indicador a nivel nacional. Para cumplir con el
endpoint por provincia se genera una variación determinista (misma entrada ->
misma salida) alrededor del valor nacional. NO son cifras oficiales.
"""
import hashlib
import unicodedata
from typing import Optional

PROVINCIAS: dict[str, str] = {
    "bocas-del-toro": "Bocas del Toro",
    "chiriqui": "Chiriquí",
    "cocle": "Coclé",
    "colon": "Colón",
    "darien": "Darién",
    "herrera": "Herrera",
    "los-santos": "Los Santos",
    "panama": "Panamá",
    "panama-oeste": "Panamá Oeste",
    "veraguas": "Veraguas",
    "guna-yala": "Comarca Guna Yala",
    "embera-wounaan": "Comarca Emberá-Wounaan",
    "ngabe-bugle": "Comarca Ngäbe-Buglé",
}

AVISO_SIMULACION = (
    "Datos regionales simulados a partir del valor nacional del Banco Mundial; "
    "no corresponden a estadísticas oficiales por provincia."
)


def normalizar(texto: str) -> str:
    """'Chiriquí' / 'chiriqui' / 'Los Santos' -> 'chiriqui' / 'los-santos'."""
    sin_tildes = "".join(
        c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn"
    )
    return "-".join(sin_tildes.lower().replace("_", " ").split())


def resolver_provincia(nombre: str) -> Optional[tuple[str, str]]:
    """Devuelve (slug, nombre_oficial) o None si no existe."""
    slug = normalizar(nombre)
    if slug in PROVINCIAS:
        return slug, PROVINCIAS[slug]
    return None


def simular_cobertura(slug: str, valor_nacional: float, anio: int) -> float:
    """Variación determinista de -8.0 a +4.0 puntos, acotada a [0, 100]."""
    digest = hashlib.sha256(f"{slug}:{anio}".encode()).hexdigest()
    fraccion = (int(digest[:8], 16) % 1000) / 1000
    valor = valor_nacional + (fraccion * 12 - 8)
    return round(min(100.0, max(0.0, valor)), 1)
