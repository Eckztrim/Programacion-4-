"""Modelos de respuesta (se reflejan en la documentación /docs)."""
from pydantic import BaseModel, Field


class Metadata(BaseModel):
    indicador: str
    nombre: str
    pais: str
    codigo_pais: str
    unidad: str
    fuente: str
    url_fuente: str
    licencia: str


class RegistroNacional(BaseModel):
    anio: int = Field(examples=[2001])
    cobertura_sarampion: float = Field(examples=[95.0], description="% de niños de 12 a 23 meses vacunados")


class ListadoNacional(BaseModel):
    metadata: Metadata
    total: int
    registros: list[RegistroNacional]


class RegistroProvincial(RegistroNacional):
    simulado: bool = True


class ListadoProvincial(BaseModel):
    provincia: str
    simulado: bool = True
    aviso: str
    total: int
    registros: list[RegistroProvincial]


class ProvinciaInfo(BaseModel):
    slug: str
    nombre: str
