# Biblioteca Personal (Python + KeyDB)

Aplicación de consola para administrar libros, almacenados en **KeyDB** (compatible con Redis) mediante `redis-py`.

Funciones: agregar, actualizar, eliminar (con confirmación), listar, buscar por título/autor/género y salir.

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
| `KEYDB_HOST` | Servidor | `localhost` |
| `KEYDB_PORT` | Puerto | `6379` |
| `KEYDB_PASSWORD` | Contraseña (vacía si no hay) | vacía |
| `KEYDB_DB` | Número de base de datos | `0` |

La contraseña debe coincidir con la de `--requirepass`. No subas `.env` al repositorio.

## 4. Ejecutar

```bash
python main.py
```

## Modelo de datos

```
libro:1         -> {"titulo": "Rayuela", "autor": "Julio Cortázar", "genero": "Novela", "leido": true}
contador:libro  -> 1
```

| Operación | Comandos |
|---|---|
| Agregar | `INCR` + `SET NX` |
| Consultar | `GET` |
| Listar y buscar | `SCAN` + `MGET`, filtrando en Python |
| Actualizar | `SET XX` |
| Eliminar | `DEL` |

La búsqueda recorre todos los libros. Es suficiente para una biblioteca personal; con muchos datos convendría usar índices.

## Manejo de errores

| Situación | Comportamiento |
|---|---|
| Servidor apagado o contraseña incorrecta | Mensaje y salida del programa |
| Conexión perdida durante el uso | Mensaje de error y vuelve el menú |
| ID inválido o inexistente | Aviso al usuario |
| JSON dañado | Se omite en el listado con un aviso |
| Ctrl+C / Ctrl+D | Salida limpia |
