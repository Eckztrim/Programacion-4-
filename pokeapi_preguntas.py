"""Responde preguntas sobre Pokémon usando PokeAPI (https://pokeapi.co/).

Uso:
    pip install requests
    python pokeapi_preguntas.py              # inicial por defecto: charmander
    python pokeapi_preguntas.py bulbasaur    # otro inicial

La primera ejecución hace unas 3000 consultas y tarda unos minutos.
Las respuestas se guardan en ./cache_pokeapi para no repetirlas.
"""
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from functools import lru_cache
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

API = "https://pokeapi.co/api/v2"
CACHE = Path("cache_pokeapi")

session = requests.Session()
# Reintenta ante errores de red, límite de peticiones (429) y errores 5xx
reintentos = Retry(total=5, backoff_factor=1, status_forcelist=(429, 500, 502, 503, 504))
session.mount("https://", HTTPAdapter(max_retries=reintentos, pool_maxsize=10))


@lru_cache(maxsize=None)
def get_json(url):
    """GET con caché en disco. Si falla, lanza un error: un dato ausente falsearía los conteos."""
    archivo = CACHE / (hashlib.md5(url.encode()).hexdigest() + ".json")
    if archivo.exists():
        try:
            return json.loads(archivo.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            archivo.unlink()  # caché dañada: se vuelve a descargar
    try:
        r = session.get(url, timeout=20)
        r.raise_for_status()
        datos = r.json()
    except (requests.RequestException, ValueError) as e:
        raise RuntimeError(f"No se pudo consultar {url}: {e}") from e
    CACHE.mkdir(exist_ok=True)
    archivo.write_text(json.dumps(datos), encoding="utf-8")
    return datos


def get_muchos(urls):
    with ThreadPoolExecutor(max_workers=8) as pool:
        return list(pool.map(get_json, urls))


def listar(recurso):
    """Recorre todas las páginas de un listado."""
    url, resultados = f"{API}/{recurso}?limit=200", []
    while url:
        pagina = get_json(url)
        resultados += pagina["results"]
        url = pagina.get("next")
    return resultados


def id_de(url):
    return int(url.rstrip("/").split("/")[-1])


def stat(pokemon, nombre):
    return next((s["base_stat"] for s in pokemon.get("stats", [])
                 if s["stat"]["name"] == nombre), 0)


def maximos(items, clave):
    """Devuelve (valor máximo, nombres), incluyendo empates."""
    tope = max(map(clave, items))
    return tope, [p["name"] for p in items if clave(p) == tope]


def especies_de_tipo(tipo, especies):
    """Especies cuya forma por defecto tiene ese tipo (primario o secundario)."""
    ids = {id_de(p["pokemon"]["url"]) for p in get_json(f"{API}/type/{tipo}/")["pokemon"]}
    # En la forma por defecto, el id del Pokémon coincide con el de la especie
    return [especies[i] for i in sorted(ids) if i in especies]


def ramas(nodo):
    """Convierte el árbol evolutivo en una lista de caminos, con su condición."""
    nombre = nodo["species"]["name"]
    if not nodo["evolves_to"]:
        return [nombre]
    caminos = []
    for hijo in nodo["evolves_to"]:
        d = (hijo.get("evolution_details") or [{}])[0]
        condicion = [(d.get("trigger") or {}).get("name", "?")]
        if d.get("min_level"):
            condicion.append(f"nivel {d['min_level']}")
        if d.get("item"):
            condicion.append(d["item"]["name"])
        caminos += [f"{nombre} --[{', '.join(condicion)}]--> {c}" for c in ramas(hijo)]
    return caminos


def main(inicial="charmander"):
    print("Descargando datos...", file=sys.stderr)
    especies = {e["id"]: e for e in get_muchos(x["url"] for x in listar("pokemon-species"))}
    # /pokemon incluye además megas, formas regionales, etc.
    todos = get_muchos(x["url"] for x in listar("pokemon"))
    base = {p["id"]: p for p in todos if p["id"] in especies}

    def de_generacion(n):
        return [base[id_de(s["url"])]
                for s in get_json(f"{API}/generation/{n}/")["pokemon_species"]]

    # --- Tipos ---
    kanto = {p["id"] for p in de_generacion(1)}
    fuego = [e["name"] for e in especies_de_tipo("fire", especies) if e["id"] in kanto]
    print(f"\n1a) Tipo fuego en Kanto: {len(fuego)}\n    {', '.join(fuego)}")

    agua = [base[e["id"]] for e in especies_de_tipo("water", especies)]
    # La altura viene en decímetros: > 10 significa más de 1 metro
    altos = [p["name"] for p in agua if (p.get("height") or 0) > 10]
    print(f"\n1b) Tipo agua con altura > 10: {len(altos)}\n    {', '.join(altos)}")

    # --- Evoluciones ---
    try:
        especie = next(e for e in especies.values() if e["name"] == inicial.lower())
    except StopIteration:
        sys.exit(f"No existe la especie '{inicial}'")
    cadena = get_json(especie["evolution_chain"]["url"])["chain"]
    print(f"\n2a) Cadena evolutiva de {especie['name']}:")
    for camino in ramas(cadena):
        print(f"    {camino}")

    solos = []
    for e in especies_de_tipo("electric", especies):
        url = (e.get("evolution_chain") or {}).get("url")
        # Sin evoluciones: ni evoluciona ni proviene de otro Pokémon
        if url and not get_json(url)["chain"]["evolves_to"]:
            solos.append(e["name"])
    print(f"\n2b) Eléctricos sin evoluciones: {len(solos)}\n    {', '.join(solos)}")

    # --- Estadísticas ---
    valor, nombres = maximos(de_generacion(2), lambda p: stat(p, "attack"))
    print(f"\n3a) Mayor ataque base en Johto: {', '.join(nombres)} ({valor})")

    def especie_de(p):
        return especies[id_de(p["species"]["url"])]

    no_leg = [p for p in todos if not especie_de(p)["is_legendary"]]
    valor, nombres = maximos(no_leg, lambda p: stat(p, "speed"))
    print(f"\n3b) Más veloz no legendario (incluye formas): {', '.join(nombres)} ({valor})")
    estrictos = [p for p in base.values()
                 if not especie_de(p)["is_legendary"] and not especie_de(p)["is_mythical"]]
    valor, nombres = maximos(estrictos, lambda p: stat(p, "speed"))
    print(f"    Sin míticos ni formas alternativas: {', '.join(nombres)} ({valor})")

    # --- Extras ---
    habitats = Counter(e["habitat"]["name"]
                       for e in especies_de_tipo("grass", especies) if e.get("habitat"))
    if habitats:
        tope = max(habitats.values())
        comunes = [h for h, n in habitats.items() if n == tope]
        print(f"\n4a) Hábitat más común (planta): {', '.join(comunes)} "
              f"({tope} de {sum(habitats.values())} especies con hábitat registrado)")
    else:
        print("\n4a) No hay datos de hábitat")

    # Un peso 0 o nulo significa "sin dato", no un Pokémon sin peso
    con_peso = [p for p in todos if (p.get("weight") or 0) > 0]
    menor = min(p["weight"] for p in con_peso)
    ligeros = [p["name"] for p in con_peso if p["weight"] == menor]
    print(f"\n4b) Menor peso: {menor / 10} kg -> {', '.join(ligeros)}")


if __name__ == "__main__":
    try:
        main(*sys.argv[1:2])
    except RuntimeError as error:
        sys.exit(f"Error: {error}")
