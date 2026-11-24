"""Llamada al motor por tipología: los endpoints de hoy, importados (no se modifican).

Devuelve las alternativas ACEPTADAS por el motor en SU orden (`engine/optimization/
ordering.py`, menor volumen de concreto): la planta no reordena. Cada una con su estado
crudo y sus pendientes, que es lo que necesita `status_label` del vocabulario único.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from fastapi import HTTPException
from pydantic import BaseModel, ValidationError

from engine.results.status import CheckStatus
from planta.modelo import PETICION_POR_TIPOLOGIA


@dataclass
class Aceptada:
    id: str
    status: CheckStatus
    status_label: str
    open_tbds: list[str]
    volumen_m3: float
    acero_kg: float
    fila: dict


@dataclass
class Resultado:
    tipologia: str
    aceptadas: list[Aceptada] = field(default_factory=list)
    evaluadas: int = 0
    truncado: bool = False
    nota: str = ""
    error: str | None = None
    respuesta: dict | None = None


def validar_peticion(tipologia: str, peticion: dict) -> tuple[BaseModel | None, list[str]]:
    """El DTO de la petición, o la lista de lo que falta (rutas del contrato)."""
    pendientes = []
    if tipologia == 'doble_lindero':
        for linea in peticion.get('far_lines', []):
            for campo in ('hook_type_longitudinal','hook_type_transverse'):
                if linea.get(campo) is None:
                    pendientes.append(f"far_lines.{linea['label']}.{campo}: declarar para la combinada interior")
    if tipologia == 'grupo_zapatas':
        from planta.grupo_zapatas import PLATEA_MOTIVO, peticion_del_motor
        peticion = peticion_del_motor(peticion)
        # Mensaje claro en vez del de validación («footings: List should have at least 2 items…», 2026-11-24).
        if len(peticion.get('footings') or []) < 2 or not (peticion.get('beams') or []):
            return None, [PLATEA_MOTIVO]
    try:
        dto = PETICION_POR_TIPOLOGIA[tipologia].model_validate(peticion)
    except ValidationError as exc:
        return None, pendientes + [
            ".".join(str(p) for p in e["loc"]) + f": {e['msg']}"
            for e in exc.errors(include_context=False, include_input=False, include_url=False)
        ]
    if pendientes:
        return None, pendientes
    if tipologia in ("combinada", "corrida", "doble_lindero"):
        # F11-3: el DTO permite omitirlo por compatibilidad; el dominio exige la declaración.
        # Se reutiliza su validador, sin reproducir opciones ni valores normativos.
        from engine.reinforcement.face_reinforcement import TopCoverDeclaration
        try:
            TopCoverDeclaration(**dto.top_cover.model_dump()).resolve_mm()
        except ValueError as exc:
            return None, [f"top_cover: recubrimiento de la cara superior no declarado o inválido: {exc}"]
    if tipologia=='doble_lindero':
        from api.mapping import build_beam_spec
        for v in dto.beams:
            try:build_beam_spec(v.beam,dto.units)
            except ValueError as exc:return None,[f'beams.{v.label}.beam: {exc}']
    return dto, []


def _grupo_zapatas(dto: BaseModel) -> Resultado:
    """El grupo de zapatas entrega UNA geometría: la primera de su búsqueda que no falla."""
    from api.eje_zapatas import design_footing_group

    try:
        respuesta = design_footing_group(dto)
    except HTTPException as exc:
        return Resultado('grupo_zapatas', error=str(exc.detail))
    r = Resultado('grupo_zapatas', respuesta=respuesta.model_dump(mode="json"), evaluadas=respuesta.search_iterations,
                  nota=respuesta.search_note or "")
    if respuesta.status is None:
        r.error = respuesta.stopped_because or "El motor no encontró una geometría para el sistema."
        return r
    if CheckStatus(respuesta.status) is CheckStatus.FAIL:
        r.error = ("La búsqueda terminó sin una geometría que cumpla. " + (respuesta.stopped_because or "")
                   + " " + "; ".join(respuesta.discard_reasons[:6])).strip()
        return r
    r.aceptadas.append(Aceptada("SISTEMA-1", CheckStatus(respuesta.status), respuesta.status_label,
                                list(respuesta.open_tbds), respuesta.concrete_volume_m3 or 0.0,
                                # Fase 15: todo el acero del sistema (su planilla); sin ella, las parrillas inferiores.
                                (respuesta.steel_schedule_total_kg or respuesta.steel_mass_kg or 0.0), r.respuesta))
    return r


def disenar(tipologia: str, dto: BaseModel) -> Resultado:
    if tipologia=='doble_lindero':
        from planta.doble_lindero import disenar as doble
        try:
            return doble(dto)
        except ValueError as exc:
            return Resultado(tipologia,error=str(exc))
    if tipologia == 'grupo_zapatas':
        return _grupo_zapatas(dto)
    from api import server

    funcion = {"aislada": server.design, "combinada": server.design_combined,
               "corrida": server.design_strip,
               "conectada": server.design_connected}[tipologia]
    try:
        respuesta = funcion(dto)
    except HTTPException as exc:
        return Resultado(tipologia, error=str(exc.detail))
    r = Resultado(tipologia, respuesta=respuesta.model_dump(mode="json"))
    if tipologia == "aislada":
        r.evaluadas = respuesta.summary.n_evaluated
        r.nota = respuesta.summary.search_range_note
        # La tabla de la aislada va en el orden del barrido; el orden del motor es `rank`.
        filas = sorted(respuesta.table, key=lambda f: (f.rank is None, f.rank or 0))
        for f in filas:
            r.aceptadas.append(Aceptada(f.id, CheckStatus(f.status), f.status_label, [],
                                        f.concrete_volume_m3, f.steel_mass_kg, f.model_dump(mode="json")))
    elif tipologia in ("combinada", "corrida"):
        r.evaluadas, r.truncado, r.nota = respuesta.evaluated_count, respuesta.truncated, respuesta.search_note
        for f in respuesta.comparison:
            r.aceptadas.append(Aceptada(f.id, CheckStatus(f.status), f.status_label, [],
                                        f.concrete_volume_m3, f.steel_mass_kg, f.model_dump(mode="json")))
    else:
        r.evaluadas, r.truncado, r.nota = respuesta.evaluated_count, respuesta.truncated, respuesta.search_note
        for f in respuesta.comparison:
            r.aceptadas.append(Aceptada(f.id, CheckStatus(f.overall_status), f.status_label, list(f.open_tbds),
                                        f.concrete_volume_m3, f.steel_mass_kg, f.model_dump(mode="json")))
    return r
