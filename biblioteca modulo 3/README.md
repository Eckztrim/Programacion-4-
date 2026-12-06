# Biblioteca Personal (Python + MariaDB + SQLAlchemy)

Aplicación de línea de comandos para administrar una biblioteca personal. Guarda los libros (título, autor, género y estado de lectura) en una base de datos **MariaDB** y accede a ella mediante el ORM **SQLAlchemy**, sin escribir SQL a mano.

Esta versión reemplaza a la original, que usaba SQLite con el módulo estándar `sqlite3`.

## Funcionalidades

1. Agregar un libro nuevo
2. Actualizar cualquier campo de un libro (incluido el estado de lectura)
3. Eliminar un libro (con confirmación)
4. Ver el listado completo de libros
5. Buscar por título, autor o género (coincidencia parcial, sin distinguir mayúsculas)
6. Salir

## Estructura del proyecto

| Archivo | Responsabilidad |
|---|---|
| `models.py` | Modelo ORM `Libro` (la tabla `libros` descrita como clase Python) |
| `database.py` | Conexión a MariaDB, sesiones y operaciones CRUD/búsqueda con SQLAlchemy |
| `main.py` | Interfaz de consola: menú, validación de entradas y manejo de errores |
| `migrar_sqlite.py` | (Opcional) Copia los libros del `biblioteca.db` antiguo a MariaDB |
| `requirements.txt` | Dependencias de Python |
| `.env.example` | Plantilla de configuración de la conexión |

## 1. Requisitos

- Python 3.9 o superior
- MariaDB 10.5 o superior
- Dependencias (`requirements.txt`): `SQLAlchemy`, `PyMySQL` (driver de conexión) y `python-dotenv` (lee el archivo `.env`)

## 2. Instalar MariaDB

### Windows
1. Descarga el instalador MSI desde <https://mariadb.org/download/>.
2. Durante la instalación define la contraseña del usuario `root` y deja marcado el puerto `3306`.
3. Abre **HeidiSQL** o la consola "MariaDB Client" desde el menú Inicio para ejecutar los comandos de la sección 3.

### Ubuntu / Debian
```bash
sudo apt update
sudo apt install mariadb-server
sudo systemctl enable --now mariadb
sudo mysql_secure_installation
```

### Arch Linux / CachyOS / Manjaro
```bash
sudo pacman -S mariadb
sudo mariadb-install-db --user=mysql --basedir=/usr --datadir=/var/lib/mysql
sudo systemctl enable --now mariadb
sudo mariadb-secure-installation
```

### macOS (Homebrew)
```bash
brew install mariadb
brew services start mariadb
```

Para comprobar que el servidor está activo:

```bash
sudo systemctl status mariadb     # Linux
mariadb --version
```

## 3. Crear la base de datos, el usuario y la tabla

Entra a la consola de MariaDB como administrador:

```bash
sudo mariadb          # Linux (usa autenticación por socket)
mariadb -u root -p    # Windows / macOS
```

Ejecuta estos comandos (cambia la contraseña):

```sql
CREATE DATABASE IF NOT EXISTS biblioteca
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'biblioteca_user'@'localhost'
    IDENTIFIED BY 'cambia_esta_clave';

GRANT ALL PRIVILEGES ON biblioteca.* TO 'biblioteca_user'@'localhost';
FLUSH PRIVILEGES;
```

### Tabla `libros`

**No es necesario crearla a mano:** la aplicación la crea automáticamente al iniciar (`Base.metadata.create_all`). Si prefieres crearla tú, este es el SQL equivalente:

```sql
USE biblioteca;

CREATE TABLE IF NOT EXISTS libros (
    id      INT AUTO_INCREMENT PRIMARY KEY,
    titulo  VARCHAR(200) NOT NULL,
    autor   VARCHAR(150) NOT NULL,
    genero  VARCHAR(100) NOT NULL,
    leido   BOOLEAN      NOT NULL DEFAULT 0
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

| Columna | Tipo | Restricciones |
|---|---|---|
| id | INT | PRIMARY KEY, AUTO_INCREMENT |
| titulo | VARCHAR(200) | NOT NULL |
| autor | VARCHAR(150) | NOT NULL |
| genero | VARCHAR(100) | NOT NULL |
| leido | BOOLEAN (TINYINT(1)) | NOT NULL, DEFAULT 0 (0 = no leído, 1 = leído) |

## 4. Configurar la cadena de conexión

La conexión se define con variables de entorno, así la contraseña no queda escrita en el código. Copia la plantilla y edítala:

```bash
cp .env.example .env      # en Windows: copy .env.example .env
```

```ini
DB_USER=biblioteca_user
DB_PASSWORD=cambia_esta_clave
DB_HOST=localhost
DB_PORT=3306
DB_NAME=biblioteca
```

Con estos valores, `database.py` construye la siguiente cadena de conexión de SQLAlchemy:

```
mysql+pymysql://biblioteca_user:cambia_esta_clave@localhost:3306/biblioteca?charset=utf8mb4
```

Formato general: `dialecto+driver://usuario:contraseña@host:puerto/base_de_datos`.

> El archivo `.env` contiene la contraseña, por eso está en `.gitignore` y **no debe subirse a GitHub**. Solo se sube `.env.example`.

## 5. Instalar dependencias y ejecutar

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python main.py
```

### (Opcional) Migrar los datos de SQLite

Si tienes libros en el `biblioteca.db` de la versión anterior:

```bash
python migrar_sqlite.py ruta/a/biblioteca.db
```

Solo funciona si la tabla `libros` de MariaDB está vacía, para evitar duplicados.

## 6. Manejo de errores

| Situación | Qué hace la aplicación |
|---|---|
| MariaDB apagado, clave incorrecta o base inexistente al iniciar | Muestra el motivo y termina con código 1 (`OperationalError`) |
| Se pierde la conexión durante el uso | Informa el error, hace `rollback` y vuelve al menú |
| Violación de una restricción (`IntegrityError`) | Informa el error y deshace la operación |
| Texto más largo que la columna (`DataError`) | Indica los límites de cada campo |
| Cualquier otro error de SQLAlchemy | Muestra el detalle y no cierra el programa |
| Ctrl+C o fin de entrada | Sale de forma controlada y cierra el pool de conexiones |

## 7. Problemas frecuentes

- **`Access denied for user`**: usuario o contraseña incorrectos en `.env`, o el usuario no tiene permisos sobre la base (repite el `GRANT`).
- **`Can't connect to MySQL server on 'localhost'`**: el servicio no está activo; inícialo con `sudo systemctl start mariadb`.
- **`Unknown database 'biblioteca'`**: falta ejecutar el `CREATE DATABASE` de la sección 3.
- **`ModuleNotFoundError`**: activa el entorno virtual y ejecuta `pip install -r requirements.txt`.
