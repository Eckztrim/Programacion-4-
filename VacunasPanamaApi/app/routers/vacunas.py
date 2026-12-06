"""Endpoints GET de /vacunas."""
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from app import schemas
from app.services import regional, repositorio

router = APIRouter(prefix="/vacunas", tags=["Vacunas"])


@router.get("", response_model=schemas.ListadoNacional, summary="Todos los registros")
def listar_vacunas(
    desde: Optional[int] = Query(None, ge=1900, le=2100, description="Año inicial (inclusive)"),
    hasta: Optional[int] = Query(None, ge=1900, le=2100, description="Año final (inclusive)"),
):
    """Devuelve todos los registros nacionales; admite filtrar por rango de años."""
    if desde is not None and hasta is not None and desde > hasta:
        raise HTTPException(status_code=422, detail="'desde' no puede ser mayor que 'hasta'.")
    registros = repositorio.listar_registros(desde, hasta)
    return {"metadata": repositorio.obtener_metadata(), "total": len(registros), "registros": registros}


@router.get(
    "/provincia",
    response_model=list[schemas.ProvinciaInfo],
    summary="Provincias y comarcas disponibles",
)
def listar_provincias():
    return [{"slug": s, "nombre": n} for s, n in regional.PROVINCIAS.items()]


@router.get(
    "/provincia/{nombre}",
    response_model=schemas.ListadoProvincial,
    summary="Datos por provincia (simulados)",
)
def vacunas_por_provincia(
    nombre: str,
    anio: Optional[int] = Query(None, description="Si se indica, devuelve solo ese año"),
):
    """Acepta el nombre con o sin tildes (`Chiriquí`, `chiriqui`, `los-santos`, `Los Santos`)."""
    resuelta = regional.resolver_provincia(nombre)
    if resuelta is None:
        raise HTTPException(status_code=404, detail=f"Provincia '{nombre}' no encontrada.")
    slug, nombre_oficial = resuelta

    if anio is not None:
        base = repositorio.obtener_por_anio(anio)
        if base is None:
            raise HTTPException(status_code=404, detail=f"No hay datos para el año {anio}.")
        nacionales = [base]
    else:
        nacionales = repositorio.listar_registros()

    registros = [
        {
            "anio": r["anio"],
            "cobertura_sarampion": regional.simular_cobertura(slug, r["cobertura_sarampion"], r["anio"]),
            "simulado": True,
        }
        for r in nacionales
    ]
    return {
        "provincia": nombre_oficial,
        "simulado": True,
        "aviso": regional.AVISO_SIMULACION,
        "total": len(registros),
        "registros": registros,
    }


@router.get("/{anio}", response_model=schemas.RegistroNacional, summary="Registro de un año")
def vacunas_por_anio(anio: int):
    registro = repositorio.obtener_por_anio(anio)
    if registro is None:
        raise HTTPException(status_code=404, detail=f"No hay datos para el año {anio}.")
    return registro
