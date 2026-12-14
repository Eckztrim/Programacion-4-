# Biblioteca Personal web (Flask + KeyDB)

Agregar, editar, eliminar, listar y buscar libros desde el navegador.

## Estructura

- `app.py`: rutas y validación de formularios
- `config.py`: configuración desde `.env`
- `database.py`: operaciones en KeyDB
- `templates/`: vistas Jinja2
- `static/`: CSS y JavaScript

## 1. Instalar KeyDB

**Docker (recomendado; en Windows y macOS con Docker Desktop):**

```bash
docker run -d --name keydb -p 127.0.0.1:6379:6379 -v keydb-data:/data \
  eqalpha/keydb keydb-server --requirepass cambia_esta_clave --appendonly yes
```

(En PowerShell, escribe el comando en una sola línea, sin `\`.)

- `--requirepass` define la contraseña.
- `--appendonly yes` y el volumen conservan los datos al reiniciar (KeyDB trabaja en memoria).

Comprobar: `docker exec -it keydb keydb-cli -a cambia_esta_clave ping` debe responder `PONG`.
Detener y arrancar: `docker stop keydb` / `docker start keydb`.

**Linux sin Docker:** compila desde el código fuente siguiendo https://github.com/Snapchat/KeyDB

## 2. Instalar el proyecto

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # Windows: copy .env.example .env
```

Requiere Python 3.9 o superior.

## 3. Configurar `.env`

| Variable | Descripción | Por defecto |
|---|---|---|
| `SECRET_KEY` | Firma la sesión y las alertas | temporal |
| `KEYDB_HOST` | Servidor | `localhost` |
| `KEYDB_PORT` | Puerto | `6379` |
| `KEYDB_PASSWORD` | Contraseña (vacía si no hay) | vacía |
| `KEYDB_DB` | Número de base de datos | `0` |

La contraseña debe coincidir con la de `--requirepass`. No subas `.env` al repositorio.

## 4. Ejecutar

```bash
python app.py
```

Abre http://127.0.0.1:5000. Bootstrap y la tipografía se cargan de internet.

## Rutas

| Ruta | Método | Función |
|---|---|---|
| `/?campo=autor&q=texto` | GET | Listar y buscar |
| `/libros/nuevo` | GET, POST | Agregar |
| `/libros/<id>/editar` | GET, POST | Actualizar |
| `/libros/<id>/eliminar` | POST | Eliminar |

## Validaciones

Campos obligatorios (máximo 200 caracteres), sin duplicados de título y autor, protección CSRF y aviso si KeyDB no responde.

El servidor de `python app.py` es solo para desarrollo.
