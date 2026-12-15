# Gestor de archivos (Programación 3)

Proyecto final que integra las herramientas del curso: **Python/OOP · SQL · SQLAlchemy · MongoDB · KeyDB · Flask · Jinja · JWT · asyncio · requests · marshmallow**.

## Dónde se usa cada semana

| Semana | Herramienta | Dónde |
|---|---|---|
| 1 | Python, clases, entorno | Estructura modular, `requirements.txt` |
| 2 | SQL + cursores | La capa SQLAlchemy genera el SQL; las tablas están en `models.py` |
| 3 | SQLAlchemy | `models.py` (User, Folder, File, Permission), sesiones en `extensions.py`, consultas en `services.py` |
| 4 | MongoDB / PyMongo | `audit.py`: metadatos por archivo + historial de auditoría |
| 5 | KeyDB | `cache.py`: caché de listados, enlaces con TTL, límite de subidas, JWT revocados |
| 6 | Flask (rutas, JSON, formularios) | `api.py` (JSON) y `web.py` (formularios) |
| 7 | Jinja2 + JWT | `templates/`, `auth.py` |
| 8 | asyncio | `tasks.py`: hash + metadatos en paralelo (`gather`), sin bloquear la subida |
| 9 | requests | `tasks.py`: consulta del hash a VirusTotal (opcional) |
| 10 | API REST, marshmallow, versionado | `schemas.py`, prefijo `/api/v1` |

## Ejecutar

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
docker compose up -d          # MongoDB + KeyDB
python app.py                 # http://127.0.0.1:5000
```
Variables opcionales: `SECRET_KEY`, `VT_API_KEY` (activa el escaneo real), `MONGO_URL`, `KEYDB_URL`, `DATABASE_URL`.

## Tests (sin necesitar Mongo ni KeyDB: usan mongomock y fakeredis)

```bash
pip install -r requirements-dev.txt
pytest -q
```

## API rápida

```bash
curl -X POST localhost:5000/api/v1/auth/register -H 'Content-Type: application/json' -d '{"username":"eckz","password":"password123"}'
TOKEN=$(curl -s -X POST localhost:5000/api/v1/auth/login -H 'Content-Type: application/json' -d '{"username":"eckz","password":"password123"}' | python -c 'import sys,json;print(json.load(sys.stdin)["access_token"])')
curl -H "Authorization: Bearer $TOKEN" -F file=@notas.txt localhost:5000/api/v1/files
curl -H "Authorization: Bearer $TOKEN" localhost:5000/api/v1/files
```

| Método | Ruta | Acción |
|---|---|---|
| POST | `/auth/register`, `/auth/login`, `/auth/logout` | Cuenta y sesión |
| GET/POST | `/files` | Listar carpeta (`?folder_id=`) / subir (multipart) |
| GET/PUT/DELETE | `/files/<id>` | Detalle / renombrar o mover / papelera |
| GET | `/files/<id>/download` | Descargar |
| POST | `/files/<id>/restore` · DELETE `/files/<id>/purge` | Restaurar / borrar definitivo |
| POST | `/files/<id>/share-link` · `/files/<id>/share` | Enlace con TTL / compartir con usuario |
| POST | `/folders` | Crear carpeta |
| GET | `/shared`, `/trash`, `/audit` | Compartidos, papelera, actividad |

## Decisiones de diseño
- Los **bytes** van a disco con nombre UUID; las BD solo guardan **información sobre** el archivo.
- Renombrar/mover es cambiar una fila (el archivo en disco no se toca).
- La caché de listados usa una **versión por usuario** en la clave: un `INCR` invalida todo sin buscar claves.
- Un archivo ajeno responde **404** (no 403) para no revelar qué IDs existen.
- Auditoría y caché son *best effort*: si Mongo o KeyDB caen, la operación principal sigue.
- Límites conocidos: no hay borrado de carpetas, versionado de archivos ni cuotas de almacenamiento (buenas extensiones para la semana 12).
