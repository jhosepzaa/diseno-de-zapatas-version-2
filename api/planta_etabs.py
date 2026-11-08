"""Rutas aditivas de ETABS 22 (C1). Leer, proponer la correspondencia, vista previa y aplicar.

Leer y proponer no cambian nada. Aplicar cambia las cargas del proyecto: es la acción de la
tarjeta «Aceptar» del proyectista (DI-12), y recalcula la vista previa aquí mismo en vez de
fiarse de la que le manden.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from etabs import asignacion, correspondencia
from etabs.lectura import a_json, desde_json
from planta import modelo

router = APIRouter(prefix="/api/planta/etabs", tags=["Planta · ETABS"])


from etabs.intercambio import CorrespondenciaArchivos
from planta.importacion import ConfiguracionImportacion
from typing import Literal


class LeerArchivosEntrada(BaseModel):
    model_config = ConfigDict(extra='forbid')
    ruta_f2k: str = Field(min_length=1)
    ruta_excel: str = Field(min_length=1)
    correspondencia: CorrespondenciaArchivos


@router.get('/archivos/caso')
def configuracion_archivos_del_caso() -> dict:
    import json
    from pathlib import Path
    return json.loads((Path(__file__).resolve().parents[1]/'proyectos/Edificio-4-niveles/importacion.json').read_text(encoding='utf-8'))


@router.post('/archivos/leer')
def leer_archivos(req: LeerArchivosEntrada) -> dict:
    """Lectura y agrupación documental. No escribe en el proyecto ni llama al motor."""
    from etabs.intercambio import leer as leer_intercambio
    try:
        return leer_intercambio(req.ruta_f2k, req.ruta_excel, req.correspondencia)
    except (ValueError, OSError, OverflowError) as exc:
        raise _422(exc) from exc


@router.get('/archivos/geometria-caso')
def geometria_archivos_del_caso() -> dict:
    import json
    from pathlib import Path
    return json.loads((Path(__file__).resolve().parents[1]/'proyectos/Edificio-4-niveles/geometria-importacion.json').read_text(encoding='utf8'))


class ImportarArchivosEntrada(LeerArchivosEntrada):
    proyecto: dict
    configuracion: ConfiguracionImportacion


class AplicarArchivosEntrada(ImportarArchivosEntrada):
    aceptar: Literal[True]
    revision_proyecto: str
    revision_entrada: str


@router.post('/archivos/vista-previa')
def vista_previa_archivos(req: ImportarArchivosEntrada) -> dict:
    from planta.importacion import vista_previa
    try:
        lectura=leer_archivos(req)
        return vista_previa(req.proyecto,lectura,req.configuracion)
    except (ValueError,OSError,OverflowError) as exc:
        raise _422(exc) from exc


@router.post('/archivos/aplicar')
def aplicar_archivos(req: AplicarArchivosEntrada) -> dict:
    from planta.importacion import aplicar
    try:
        # Releer y validar las fuentes, en vez de confiar en números enviados por el cliente.
        lectura=leer_archivos(req)
        return {'proyecto':aplicar(req.proyecto,lectura,req.configuracion,req.revision_proyecto,req.revision_entrada)}
    except (ValueError,OSError,OverflowError) as exc:
        raise _422(exc) from exc


def _422(exc: Exception) -> HTTPException:
    if isinstance(exc, ValidationError):
        return HTTPException(422, detail=exc.errors(include_context=False, include_input=False, include_url=False))
    return HTTPException(422, detail=str(exc))


class LeerEntrada(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ruta_edb: str = Field(min_length=1, description="Modelo de ETABS 22 en esta máquina. Se lee una copia.")
    casos: list[str] | None = Field(default=None, description="Casos o combinaciones a leer; sin indicar, todos menos los modales.")


@router.post("/leer")
def leer(req: LeerEntrada) -> dict:
    """Abre una COPIA del modelo en ETABS 22, analiza si falta y lee. Tarda de 1 a 4 minutos."""
    from etabs.lector_api22 import leer as leer_api

    try:
        lectura = leer_api(req.ruta_edb, req.casos)
    except PermissionError as exc:
        raise HTTPException(409, detail=str(exc)) from exc
    except (ValueError, FileNotFoundError) as exc:
        raise _422(exc) from exc
    return {"lectura": a_json(lectura), "resumen": lectura.resumen(),
            "propuesta": correspondencia.proponer(lectura)}


class LecturaEntrada(BaseModel):
    model_config = ConfigDict(extra="forbid")
    lectura: dict


@router.post("/correspondencia/propuesta")
def propuesta(req: LecturaEntrada) -> dict:
    return correspondencia.proponer(desde_json(req.lectura))


class VistaEntrada(BaseModel):
    model_config = ConfigDict(extra="forbid")
    proyecto: dict
    lectura: dict
    correspondencia: correspondencia.Correspondencia


def _vista(req: VistaEntrada) -> dict:
    try:
        p = modelo.abrir(req.proyecto)
        lectura = desde_json(req.lectura)
        errores = correspondencia.validar(lectura, req.correspondencia)
        if errores:
            raise ValueError(" ".join(errores))
        return asignacion.vista_previa(p, lectura, req.correspondencia)
    except PermissionError as exc:
        raise HTTPException(409, detail=str(exc)) from exc
    except (ValidationError, ValueError) as exc:
        raise _422(exc) from exc


@router.post("/vista-previa")
def vista_previa(req: VistaEntrada) -> dict:
    """Qué cargas recibiría cada elemento: «nuevo», «actualiza» o «sin apoyo». No cambia nada."""
    return _vista(req)


class AplicarEntrada(VistaEntrada):
    elementos: list[str] | None = Field(default=None, description="Los aceptados; sin indicar, todos los que tienen cargas.")


@router.post("/aplicar")
def aplicar(req: AplicarEntrada) -> dict:
    """Escribe las cargas aceptadas en el proyecto y regenera las peticiones de sus grupos."""
    vista = _vista(req)
    try:
        import json
        from planta.manual import registrar

        salida = asignacion.aplicar(req.proyecto, vista, req.elementos)
        return registrar(salida, "aplicar_cargas_etabs", "El proyectista aplicó las cargas de ETABS seleccionadas.",
                         json.dumps({"correspondencia_confirmada": req.correspondencia.model_dump(),
                                     "elementos": req.elementos}, ensure_ascii=False))
    except (ValidationError, ValueError) as exc:
        raise _422(exc) from exc


@router.post("/elementos/propuesta")
def elementos_propuesta(req: LecturaEntrada) -> dict:
    """Columnas y placas del proyecto propuestas desde la geometría de ETABS (en m), con las que
    se superponen y las que no se importan, cada una con su motivo. No cambia nada."""
    from etabs.elementos import proponer_elementos

    lectura = desde_json(req.lectura)
    if lectura.geometria is None:
        raise HTTPException(422, detail="La lectura no trae geometría: vuelva a leer el modelo.")
    return proponer_elementos(lectura.geometria, lectura.version_etabs.split(".")[0])


class AplicarElementosEntrada(BaseModel):
    model_config = ConfigDict(extra="forbid")
    proyecto: dict
    lectura: dict
    elementos: list[str] = Field(min_length=1, description="Los que el proyectista eligió importar.")


@router.post("/elementos/aplicar")
def elementos_aplicar(req: AplicarElementosEntrada) -> dict:
    """Añade los elementos elegidos, en las unidades del proyecto. 422 si se superponen o ya existen."""
    from etabs.elementos import aplicar_elementos, proponer_elementos

    lectura = desde_json(req.lectura)
    if lectura.geometria is None:
        raise HTTPException(422, detail="La lectura no trae geometría: vuelva a leer el modelo.")
    propuesta = proponer_elementos(lectura.geometria, lectura.version_etabs.split(".")[0])
    try:
        from planta.manual import registrar

        salida = aplicar_elementos(req.proyecto, propuesta, req.elementos)
        return registrar(salida, "importar_elementos_etabs", f"Elementos importados: {req.elementos}.",
                         f"Modelo de origen: {lectura.archivo}")
    except (ValidationError, ValueError) as exc:
        raise _422(exc) from exc
