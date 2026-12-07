# Biblioteca Personal (Python + MongoDB)

Aplicación de línea de comandos para administrar una biblioteca personal. Cada libro (título, autor, género y estado de lectura) se guarda como un **documento** en una colección de **MongoDB**, usando el cliente oficial `pymongo`.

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
| `database.py` | Acceso a datos: conexión, validación y operaciones CRUD/búsqueda con `pymongo` |
| `main.py` | Interfaz de consola: menú, validación de entradas y presentación de resultados |
| `requirements.txt` | Dependencias de Python |

## Estructura del documento

Base de datos: `biblioteca` — Colección: `libros`

```json
{
  "_id": "ObjectId('665f1c2e8b3a4d0012ab34cd')",
  "titulo": "Cien años de soledad",
  "autor": "Gabriel García Márquez",
  "genero": "Novela",
  "leido": true
}
```

| Campo | Tipo | Reglas |
|---|---|---|
| `_id` | ObjectId | Lo genera MongoDB automáticamente |
| `titulo` | string | Obligatorio, no vacío |
| `autor` | string | Obligatorio, no vacío |
| `genero` | string | Obligatorio, no vacío |
| `leido` | bool | Obligatorio (`true` / `false`) |

> Diferencia clave con SQLite: no hay tablas, filas ni `CREATE TABLE`. La colección se crea sola y el `_id` (24 caracteres hexadecimales) reemplaza al `id` autoincremental.

## Instalación de MongoDB

### Opción A: MongoDB local (Community Edition)

1. Descarga e instala MongoDB Community desde https://www.mongodb.com/try/download/community
2. Inicia el servicio:
   - **Windows:** se instala como servicio y arranca solo (o `net start MongoDB`).
   - **macOS (Homebrew):** `brew tap mongodb/brew && brew install mongodb-community && brew services start mongodb-community`
   - **Linux (systemd):** `sudo systemctl start mongod`
3. Comprueba que responde: `mongosh` (debe abrir una consola en `mongodb://127.0.0.1:27017`).

*Alternativa con Docker:* `docker run -d --name mongo -p 27017:27017 mongo:7`

### Opción B: MongoDB Atlas (nube, gratis)

1. Crea una cuenta en https://www.mongodb.com/atlas y un clúster gratuito (M0).
2. En **Database Access**, crea un usuario y contraseña.
3. En **Network Access**, agrega tu IP actual (o `0.0.0.0/0` solo para pruebas).
4. En **Connect → Drivers**, copia la cadena de conexión, por ejemplo:
   `mongodb+srv://usuario:contraseña@cluster0.xxxxx.mongodb.net/`

## Instalación del proyecto

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Para conectarse a Atlas con `mongodb+srv://` se necesita `dnspython`; `pymongo` lo instala automáticamente en versiones recientes. Si tu entorno da error de DNS, ejecuta `pip install "pymongo[srv]"`.

## Configuración de la cadena de conexión

La app lee la variable de entorno `MONGODB_URI`. Si no existe, usa `mongodb://localhost:27017`. Opcionalmente, `MONGODB_DB` cambia el nombre de la base (por defecto `biblioteca`).

```bash
# Local (no hace falta definir nada)

# Atlas - Linux/macOS
export MONGODB_URI="mongodb+srv://usuario:contraseña@cluster0.xxxxx.mongodb.net/"

# Atlas - Windows (PowerShell)
$env:MONGODB_URI = "mongodb+srv://usuario:contraseña@cluster0.xxxxx.mongodb.net/"
```

No subas tu cadena de conexión con contraseña a repositorios públicos.

## Ejecución

```bash
python main.py
```

## Ejemplos de entradas válidas

**Agregar libro**

```
Título: El principito
Autor: Antoine de Saint-Exupéry
Género: Fábula
¿Ya lo leíste? (s/n): s
  Libro agregado con ID 665f1c2e8b3a4d0012ab34cd.
```

**Actualizar / eliminar:** pega el ID completo que aparece en el listado. En la actualización, Enter conserva el valor actual.

**Buscar:** elige el campo (1, 2 o 3) y escribe parte del texto: `princ`, `exup`, `fábula`. La búsqueda no distingue mayúsculas.

## Validaciones y manejo de errores

| Situación | Comportamiento |
|---|---|
| MongoDB apagado, URI incorrecta o sin red | Mensaje claro y el programa termina (timeout de 5 s) |
| Conexión perdida durante el uso | Se muestra "Error de base de datos" y el menú continúa |
| Campos vacíos o `leido` que no es booleano | `validar_libro` lanza `ValueError`; además la colección tiene un validador `$jsonSchema` en el servidor |
| ID con formato inválido | Se avisa que debe ser de 24 caracteres hexadecimales |
| ID que no existe | "No existe un libro con ese ID" |
| Búsqueda sin resultados | "No se encontraron libros con '…'" |
| Documentos antiguos o incompletos en la colección | El listado usa `.get()` y no se rompe |
| Ctrl+C / Ctrl+D | Salida limpia y cierre de la conexión |
