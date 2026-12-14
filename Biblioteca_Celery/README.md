# Biblioteca Personal web (Flask + KeyDB)

Agregar, editar, eliminar, listar y buscar libros desde el navegador.

## Estructura

- `app.py`: rutas y validación de formularios
- `config.py`: configuración desde `.env`
- `database.py`: operaciones en KeyDB
- `templates/base.html`: estructura, navegación y alertas (las páginas la heredan con `extends` y `block`)
- `templates/_macros.html`: tabla y campo de formulario reutilizables
- `templates/_alertas.html`: mensajes `flash()`
- `templates/`: `lista`, `buscar`, `formulario`, `confirmar_eliminar` y `error`
- `static/`: CSS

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
| `/` | GET | Listar |
| `/buscar?campo=autor&q=texto` | GET | Buscar |
| `/libros/nuevo` | GET, POST | Agregar |
| `/libros/<id>/editar` | GET, POST | Actualizar |
| `/libros/<id>/eliminar` | GET, POST | Confirmar y eliminar |

## Validaciones

Campos obligatorios (máximo 200 caracteres), sin duplicados de título y autor, protección CSRF y aviso si KeyDB no responde.

## Correos con Celery

Al agregar o eliminar un libro, la web encola una tarea en KeyDB y el worker envía el correo.

Completa en `.env` las variables `MAIL_*` y `CELERY_BROKER_URL` (ver `.env.example`). Con Gmail usa `smtp.gmail.com`, puerto 587 y una contraseña de aplicación. Si la contraseña de KeyDB tiene caracteres como `@` o `/`, codifícalos en la URL.

Con KeyDB activo, abre dos terminales:

```bash
celery -A celery_app worker --loglevel=info   # Windows: añade --pool=solo
python app.py
```

Los errores de red o SMTP temporales se reintentan hasta 5 veces. Las credenciales o destinatarios rechazados no se reintentan y quedan en el log del worker. Reinicia el worker si cambias `.env` o el código.

## Producción (Linux): Gunicorn + Nginx

Define un `SECRET_KEY` fijo: todos los procesos de Gunicorn deben compartirlo.

```bash
gunicorn --workers 3 --bind 127.0.0.1:8000 app:app
celery -A celery_app worker --loglevel=info
```

Copia `deploy/nginx.conf` a `/etc/nginx/conf.d/biblioteca.conf`, ajusta el dominio y la ruta, y ejecuta `sudo nginx -t && sudo systemctl reload nginx`. Para que Gunicorn y el worker sigan activos tras reiniciar, regístralos como servicios (por ejemplo, con systemd).

La app no tiene inicio de sesión. Antes de publicarla en internet, protégela (las líneas `auth_basic` del ejemplo) y usa HTTPS.
