"""Punto de entrada de la API (solo lectura)."""
from fastapi import FastAPI

from app.routers import vacunas

app = FastAPI(
    title="API de vacunación contra el sarampión en Panamá",
    description=(
        "API pública **de solo lectura** con la cobertura de vacunación contra el sarampión "
        "en niños de 12 a 23 meses (indicador SH.IMM.MEAS del Banco Mundial).\n\n"
        "Solo se exponen métodos `GET`; cualquier otro método responde `405`."
    ),
    version="1.0.0",
)

app.include_router(vacunas.router)


@app.get("/", tags=["General"], summary="Información de la API")
def raiz():
    return {
        "nombre": app.title,
        "version": app.version,
        "documentacion": "/docs",
        "endpoints": ["/vacunas", "/vacunas/{anio}", "/vacunas/provincia", "/vacunas/provincia/{nombre}"],
    }
