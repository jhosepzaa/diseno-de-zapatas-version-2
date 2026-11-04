"""Archivo de revisión de lindero: fuente y geometría documental en metros.

No lee DWG ni certifica propiedad. La aplicación al dibujo es una acción explícita
del proyectista. Las referencias gráficas no se importan como elementos.
"""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from engine.results.calculation_trace import CalculationTraceEntry

from planta import geometria


class Estricto(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)


class PuntoLindero(Estricto):
    x_m: float
    y_m: float


class VerticeFuente(PuntoLindero):
    id: str = Field(min_length=1)
    handle: str = Field(min_length=1)


class FuenteLindero(Estricto):
    archivo: str = Field(min_length=1)
    sha256: str = Field(pattern=r'^[0-9a-fA-F]{64}$')


class PoligonoReferencia(Estricto):
    vertices: list[PuntoLindero] = Field(min_length=3)

    @model_validator(mode='after')
    def _poligono(self):
        errores = geometria.defectos_de_poligono([(v.x_m, v.y_m) for v in self.vertices])
        if errores:
            raise ValueError('Referencia gráfica inválida: ' + ' '.join(errores))
        return self


class ReferenciaGrafica(Estricto):
    id: str = Field(min_length=1)
    poligonos: list[PoligonoReferencia] = Field(min_length=1)


class DocumentoLindero(Estricto):
    formato: Literal['zapata-lindero']
    version: Literal[1]
    unidad: Literal['m']
    fuente_cad: FuenteLindero
    fuente_etabs: FuenteLindero | None = None
    preparado_en: datetime
    vertices_cad: list[VerticeFuente] = Field(min_length=3)
    # Primera entrega: la traslación ya aprobada; no se infieren giros ni escalas.
    traslacion_etabs_a_cad_m: PuntoLindero
    confirmaciones: list[str] = Field(min_length=1)
    pendientes: list[str] = Field(default_factory=list)
    referencias_etabs: list[ReferenciaGrafica] = Field(default_factory=list)

    @model_validator(mode='after')
    def _contorno(self):
        if len({v.id for v in self.vertices_cad}) != len(self.vertices_cad):
            raise ValueError('Identificadores de vértice repetidos.')
        errores = geometria.defectos_de_poligono([(v.x_m, v.y_m) for v in self.vertices_cad])
        if errores:
            raise ValueError('Contorno inválido: ' + ' '.join(errores))
        if any(not c.strip() for c in self.confirmaciones):
            raise ValueError('Las confirmaciones no pueden estar vacías.')
        return self


class RevisionLindero(Estricto):
    documento: DocumentoLindero
    aplicado_en: datetime
    aplicado_por: Literal['proyectista'] = 'proyectista'
    # En la unidad de longitud del proyecto; se convierten junto al lote.
    vertices_aplicados: list[PuntoLindero] = Field(min_length=3)
    traza: list[CalculationTraceEntry] = Field(min_length=1)


def vigente(revision: RevisionLindero | None, vertices) -> bool | None:
    """Identidad documental, no un estado de ingeniería; también funciona tras convertir unidades."""
    if revision is None:
        return None
    return ([(v.x_m, v.y_m) for v in revision.vertices_aplicados]
            == [(v.x_m, v.y_m) for v in vertices])
