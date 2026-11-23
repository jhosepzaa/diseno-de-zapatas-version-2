"""Evaluar un conjunto de elementos con una tipología: motor + contención (C2).

Es el paso común del comparador y del diseño por lotes:
1. La petición EFECTIVA: la parte del grupo (su petición guardada, o la plantilla que el
   proyectista declaró para la tipología) con lo derivado de los elementos, del proyecto y
   del lote escrito encima (`planta.derivacion`). Lo que falte no se completa: se informa.
2. El motor la diseña con su endpoint de hoy y devuelve sus aceptadas en SU orden.
3. Se elige la PRIMERA aceptada, en ese orden, cuya huella cabe en el lote y no pisa la
   sección de un elemento ajeno. Si es otra que la primera del motor, se dice cuál y por
   qué (encargo §4, C3: la tarjeta explica cuándo la recomendación se aparta del orden).
   Con `alternativa_elegida`, esa, si existe; si no existe, se dice, no se sustituye.
4. Estado final = el peor entre el del motor y los de planta. El rótulo lo da
   `engine.results.vocabulary.status_label`, con los pendientes del motor.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field

from engine.results.calculation_trace import CalculationTraceEntry
from engine.results.status import CheckStatus
from engine.results.vocabulary import status_label
from planta import derivacion, motor, verificaciones
from planta.huellas import Huella, huellas_alternativa


@dataclass
class Evaluacion:
    clave: str
    tipologia: str
    miembros: list[str]
    peticion: dict | None = None
    datos_faltantes: list[str] = field(default_factory=list)
    fuera_de_alcance: str | None = None
    error_motor: str | None = None
    resultado: motor.Resultado | None = None
    elegida: motor.Aceptada | None = None
    posicion_en_orden_del_motor: int | None = None
    descartadas_por_planta: int = 0
    huellas: list[Huella] = field(default_factory=list)
    traza: list[CalculationTraceEntry] = field(default_factory=list)
    # Traza de planta de las aceptadas por el motor que la planta descartó (no caben, pisan…).
    traza_descartadas: dict[str, list[CalculationTraceEntry]] = field(default_factory=dict)
    motivos: list[str] = field(default_factory=list)

    @property
    def estado(self) -> CheckStatus | None:
        if self.elegida is None:
            if self.resultado is not None and self.error_motor is None:
                return CheckStatus.FAIL   # el motor no aceptó nada, o nada cabe
            return None                    # no se pudo diseñar: no hay estado que dar
        return CheckStatus.worst([self.elegida.status] + [t.status for t in self.traza])

    @property
    def rotulo(self) -> str | None:
        e = self.estado
        if e is None:
            return None
        return status_label(e, self.elegida.open_tbds if self.elegida else ())


def base_de(proyecto, tipologia: str, miembros: list[str]) -> dict:
    """La parte del grupo: la petición de un grupo existente igual, o la plantilla."""
    for g in proyecto.grupos:
        if g.tipologia == tipologia and g.miembros == miembros:
            return copy.deepcopy(g.peticion)
    base = copy.deepcopy(proyecto.plantillas.get(tipologia, {}))
    if tipologia in ("combinada", "corrida"):
        # Para una alternativa que aún no es grupo: el eje longitudinal es el de mayor
        # separación entre columnas, la misma regla del motor (CombinedFootingLayout).
        xs = [proyecto.elemento(m).x_m for m in miembros]
        ys = [proyecto.elemento(m).y_m for m in miembros]
        eje = "X" if (max(xs) - min(xs)) >= (max(ys) - min(ys)) else "Y"
        base.setdefault("search", {})["longitudinal_direction"] = eje
    return base


def ordenar_miembros(proyecto, tipologia: str, miembros: list[str], base: dict) -> list[str]:
    if tipologia not in ("combinada", "corrida"):
        return list(miembros)
    eje = (base.get("search") or {}).get("longitudinal_direction", "X")
    return sorted(miembros, key=lambda m: getattr(proyecto.elemento(m), "x_m" if eje == "X" else "y_m"))


def evaluar(proyecto, clave: str, tipologia: str, miembros: list[str], base: dict | None = None,
            alternativa_elegida: str | None = None) -> Evaluacion:
    base = base_de(proyecto, tipologia, miembros) if base is None else base
    miembros = ordenar_miembros(proyecto, tipologia, miembros, base)
    ev = Evaluacion(clave, tipologia, miembros)
    try:
        ev.peticion = derivacion.peticion_efectiva(proyecto, tipologia, miembros, base)
    except derivacion.DerivacionImposible as exc:
        ev.fuera_de_alcance = str(exc)
        return ev
    if tipologia=='doble_lindero':
        from planta.doble_lindero import precontencion
        from planta.preliminares import trazas
        ev.traza=precontencion(proyecto,ev.peticion) + trazas(ev.peticion, clave)
        if any(t.status is CheckStatus.FAIL for t in ev.traza):
            ev.resultado=motor.Resultado(tipologia,nota='Poda geométrica previa: no se llamó al motor.')
            ev.motivos.append('La zapata concéntrica mínima del rango sale del lote; aumentar su tamaño en ese mismo centro no resuelve la invasión. Revise el modelo y el lindero frontal.')
            return ev
    if tipologia == 'grupo_zapatas':
        from planta.grupo_zapatas import trazas as trazas_grupo
        ev.traza = trazas_grupo(proyecto, ev.peticion, clave)
    dto, faltan = motor.validar_peticion(tipologia, ev.peticion)
    if dto is None:
        ev.datos_faltantes = faltan
        return ev
    if tipologia == 'corrida':
        from planta.corrida import traza_nudos
        ev.traza.append(traza_nudos(proyecto, miembros, clave))
    ev.resultado = motor.disenar(tipologia, dto)
    if ev.resultado.error is not None:
        ev.error_motor = ev.resultado.error
        return ev
    if not ev.resultado.aceptadas:
        ev.motivos.append(f"El motor no aceptó ninguna de las {ev.resultado.evaluadas} geometrías evaluadas.")
        return ev

    lote = verificaciones.lote_si(proyecto)
    ajenas = {e.id: verificaciones.secciones_si(proyecto, e) for e in proyecto.elementos if e.id not in miembros}
    candidatas = ev.resultado.aceptadas
    if alternativa_elegida is not None:
        candidatas = [a for a in candidatas if a.id == alternativa_elegida]
        if not candidatas:
            ev.motivos.append(
                f"La alternativa elegida «{alternativa_elegida}» ya no está entre las aceptadas por el "
                "motor: no se sustituye por otra (CLAUDE.md §14)."
            )
            return ev
    for i, a in enumerate(candidatas):
        huellas = huellas_alternativa(proyecto, tipologia, miembros, dto, a.fila)
        from planta.barras import trazas as trazas_barras
        from planta.ganchos import trazas as trazas_ganchos
        traza = list(ev.traza) + trazas_barras(proyecto, miembros, clave) + trazas_ganchos(ev.peticion, clave)
        if lote is not None:
            traza += verificaciones.contencion(f"{clave}.{a.id}", huellas, lote)
        # L8 trata el cruce de una VIGA con elementos interiores: ya queda en la traza
        # del motor como NO VERIFICADO. Las zapatas/corridas conservan el rechazo C2.
        secciones = [h for h in huellas if not h.pieza.startswith('viga_')] if tipologia in ('doble_lindero', 'grupo_zapatas') else huellas
        traza.append(verificaciones.sobre_columnas_ajenas(f"{clave}.{a.id}", secciones, ajenas))
        if any(t.status is CheckStatus.FAIL for t in traza) and alternativa_elegida is None:
            ev.descartadas_por_planta += 1
            ev.traza_descartadas[a.id] = traza
            continue
        ev.elegida, ev.huellas, ev.traza = a, huellas, traza
        ev.posicion_en_orden_del_motor = ev.resultado.aceptadas.index(a)
        break
    if ev.elegida is None:
        ev.motivos.append(
            f"Ninguna de las {len(candidatas)} alternativas aceptadas por el motor cabe en el lote sin "
            "pisar la sección de otro elemento."
        )
    elif ev.posicion_en_orden_del_motor:
        ev.motivos.append(
            f"Se aparta del orden del motor: las {ev.posicion_en_orden_del_motor} primeras no caben en el "
            "lote o pisan la sección de otro elemento."
        )
    return ev


def fila(ev: Evaluacion) -> dict:
    """Fila de comparación: estado, rótulo, volumen, acero y motivos. SI."""
    e = ev.elegida
    return {
        "tipologia": ev.tipologia,
        "miembros": ev.miembros,
        "alternativa": e.id if e else None,
        "estado_motor": {"status": e.status.value, "status_label": e.status_label} if e else None,
        "estado": ev.estado.value if ev.estado else None,
        "status_label": ev.rotulo,
        "open_tbds": e.open_tbds if e else [],
        "volumen_concreto_m3": e.volumen_m3 if e else None,
        "masa_acero_kg": e.acero_kg if e else None,
        "posicion_en_orden_del_motor": ev.posicion_en_orden_del_motor,
        "aceptadas_por_el_motor": len(ev.resultado.aceptadas) if ev.resultado else 0,
        "descartadas_por_planta": ev.descartadas_por_planta,
        "motivos": ev.motivos,
        "datos_faltantes": ev.datos_faltantes,
        "fuera_de_alcance": ev.fuera_de_alcance,
        "error_motor": ev.error_motor,
        "truncado": ev.resultado.truncado if ev.resultado else False,
        "nota_busqueda": ev.resultado.nota if ev.resultado else "",
        "huellas": [{"pieza": h.pieza, "vertices_m": h.vertices} for h in ev.huellas],
        "traza": [t.model_dump(mode="json") for t in ev.traza],
    }
