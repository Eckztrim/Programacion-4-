# API de vacunación contra el sarampión en Panamá

API RESTful **de solo lectura (GET-only)** hecha con **FastAPI** que expone la cobertura de
vacunación contra el sarampión en niños de 12 a 23 meses en Panamá, usando el indicador
[SH.IMM.MEAS del Banco Mundial](https://data.worldbank.org/indicator/SH.IMM.MEAS?locations=PA)
(datos de OMS/UNICEF, licencia CC BY-4.0).

## Endpoints

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/vacunas` | Todos los registros (filtros opcionales `?desde=2000&hasta=2010`) |
| GET | `/vacunas/{año}` | Registro de un año, p. ej. `/vacunas/2001` |
| GET | `/vacunas/provincia` | Lista de provincias y comarcas disponibles |
| GET | `/vacunas/provincia/{nombre}` | Datos de una provincia (opcional `?anio=2010`) |

Documentación interactiva (Swagger): `http://127.0.0.1:8000/docs`

Cualquier `POST`, `PUT`, `PATCH` o `DELETE` responde `405 Method Not Allowed`.

### Ejemplo

```
GET http://127.0.0.1:8000/vacunas/2001
{"anio": 2001, "cobertura_sarampion": 95.0}
```

### Datos regionales simulados

El Banco Mundial solo publica datos nacionales. El endpoint por provincia genera una
variación determinista alrededor del valor nacional de cada año. Cada respuesta incluye
`"simulado": true` y un campo `aviso`. No son estadísticas oficiales.

## Instalación y ejecución (Windows)

Requisitos: [Python 3.10 o superior](https://www.python.org/downloads/) (marca "Add Python to PATH" al instalar).

Abre PowerShell dentro de la carpeta del proyecto y ejecuta:

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

Luego abre `http://127.0.0.1:8000/docs` en el navegador.

## Pruebas

```powershell
pytest -v
```

## Estructura

```
app/
├── main.py                 # instancia FastAPI y registro de routers
├── schemas.py              # modelos de respuesta (Pydantic)
├── routers/vacunas.py      # endpoints GET
├── services/
│   ├── repositorio.py      # lectura de datos nacionales
│   └── regional.py         # simulación de datos por provincia
└── data/sarampion_panama.json
tests/test_vacunas.py
```

## Fuente y licencia de los datos

Banco Mundial, World Development Indicators — OMS y UNICEF. CC BY-4.0.
