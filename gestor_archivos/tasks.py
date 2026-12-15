"""Procesamiento en segundo plano con asyncio (semana 8) + API externa (semana 9).

Tras subir un archivo, la petición HTTP responde enseguida y esto corre aparte:
  - hash SHA-256 y extracción de metadatos corren CONCURRENTEMENTE (asyncio.gather)
  - el escaneo necesita el hash, así que va DESPUÉS (dependencia de datos)
"""
import asyncio
import hashlib
import logging
import os
import threading

import requests

import audit
import cache
from extensions import Session
from models import File

log = logging.getLogger(__name__)


async def _sha256(path):
    def work():
        h = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):  # por bloques: no carga todo en RAM
                h.update(chunk)
        return h.hexdigest()
    # La lectura de disco es bloqueante: to_thread la saca del event loop
    return await asyncio.to_thread(work)


async def _extract_meta(path, mime):
    def work():
        meta = {}
        if mime.startswith("text/") or mime in ("application/json",):
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                meta["lines"] = sum(1 for _ in fh)
        return meta
    return await asyncio.to_thread(work)


async def _scan(sha, api_key):
    """Consulta el hash en VirusTotal. 'requests' es síncrono → to_thread."""
    if not api_key:
        return "skipped", {}

    def call():
        return requests.get(f"https://www.virustotal.com/api/v3/files/{sha}",
                            headers={"x-apikey": api_key}, timeout=10)
    try:
        resp = await asyncio.to_thread(call)
    except requests.RequestException as exc:
        return "error", {"error": str(exc)}
    if resp.status_code == 404:
        return "unknown", {}          # VirusTotal nunca vio este hash
    if resp.status_code != 200:
        return "error", {"http_status": resp.status_code}
    try:
        stats = resp.json()["data"]["attributes"]["last_analysis_stats"]
    except (KeyError, ValueError):
        return "error", {"error": "respuesta inesperada"}
    bad = stats.get("malicious", 0) + stats.get("suspicious", 0)
    return ("flagged" if bad else "clean"), stats


async def process_file(app, file_id):
    with app.app_context():
        session = Session()
        f = session.get(File, file_id)
        if f is None:
            return
        path = os.path.join(app.config["UPLOAD_DIR"], f.stored_name)

        sha, extra = await asyncio.gather(_sha256(path), _extract_meta(path, f.mime))
        status, detail = await _scan(sha, app.config["VT_API_KEY"])

        f.sha256, f.scan_status = sha, status
        session.commit()
        audit.save_meta(f.id, {"mime": f.mime, "size": f.size,
                               "ext": os.path.splitext(f.original_name)[1].lower(),
                               "extra": extra, "scan_detail": detail})
        cache.bump(f.owner_id)   # el listado cacheado mostraba 'pending'
        audit.log("processed", f.owner_id, f.id, scan_status=status)
        Session.remove()


def launch(app, file_id):
    def runner():
        try:
            asyncio.run(process_file(app, file_id))  # event loop propio en este hilo
        except Exception:
            log.exception("Falló el procesamiento del archivo %s", file_id)
    threading.Thread(target=runner, daemon=True, name=f"process-{file_id}").start()
