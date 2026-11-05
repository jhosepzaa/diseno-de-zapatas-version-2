"""Comparador de alternativas de agrupación y diseño por lotes de la planta (C2).

COMPARADOR (DI-4: «decide el comparador del motor, aprueba el proyectista»)
    Una OPCIÓN es una forma de cimentar un conjunto de elementos: por ejemplo «C1 aislada y
    C2 aislada» frente a «C1 y C2 en combinada». Cada grupo de la opción se evalúa con el
    motor y la contención (`planta.evaluacion`); entre los grupos de la misma opción se
    verifica la interferencia (DI-11). Nada se guarda en el proyecto.

    Totales de la opción: suma de los volúmenes y del acero que entrega el motor. Orden de
    las opciones: el MISMO criterio del motor (`engine.optimization.ordering.order_key`), y
    ordenar no aprueba. Estado de la opción: el peor de sus grupos y de sus interferencias.
    Una opción con un grupo sin diseñar no tiene totales ni estado: se dice qué falta.

LOTES
    Diseña los grupos APROBADOS, verifica las interferencias entre todos ellos y da el estado
    del proyecto. El programa no reacomoda zapatas para evitar una interferencia: la informa
    y la resuelve el proyectista, o una agrupación nueva (DI-11).

ESTADO DEL PROYECTO (vocabulario único)
    El peor de los grupos aprobados y de sus interferencias. Si queda algún elemento sin
    cimentación aprobada —una columna sin grupo, o una placa, que está fuera de alcance
    (DI-3)—, el programa no puede demostrar que la planta esté resuelta: NO VERIFICADA como
    mínimo (CLAUDE.md §18), con la lista de lo que falta. El aviso de E.030 art. 65.1 solo
    informa (DI-6): no cambia ningún estado.
"""

from __future__ import annotations

from types import SimpleNamespace

from engine.beam.connecting_beam import SeismicContext
from engine.optimization.ordering import ORDER_CRITERION_NOTE, order_key
from engine.results.status import CheckStatus
from engine.results.vocabulary import status_label
from engine.units.unit_registry import to_si
from planta import verificaciones
from planta.evaluacion import Evaluacion, evaluar, fila


def _interferencias(evs: list[Evaluacion], holgura: tuple[float, bool]):
    holgura_m, declarada = holgura
    entradas = []
    con_huella = [e for e in evs if e.huellas]
    for i, a in enumerate(con_huella):
        for b in con_huella[i + 1:]:
            entradas.append(verificaciones.interferencia(a.clave, a.huellas, b.clave, b.huellas, holgura_m, declarada))
    return entradas


def _holgura_m(proyecto) -> tuple[float, bool]:
    return verificaciones.holgura_minima_m(proyecto)


def _estado_conjunto(evs: list[Evaluacion], interferencias) -> tuple[CheckStatus | None, list[str]]:
    if any(e.estado is None for e in evs):
        return None, []
    estado = CheckStatus.worst([e.estado for e in evs] + [t.status for t in interferencias])
    tbds = sorted({t for e in evs if e.elegida for t in e.elegida.open_tbds})
    return estado, tbds


def comparar(proyecto, opciones: list[list[dict]], registro: dict | None = None) -> dict:
    """`opciones`: cada una, una lista de {tipologia, miembros}. Devuelve la tabla.
    `registro`, si se da, recibe cada evaluación por su clave (para explicarla después)."""
    holgura = _holgura_m(proyecto)
    salida = []
    for n, opcion in enumerate(opciones, 1):
        evs = [evaluar(proyecto, f"O{n}.{i}", g["tipologia"], list(g["miembros"]))
               for i, g in enumerate(opcion, 1)]
        if registro is not None:
            registro.update({e.clave: e for e in evs})
        inter = _interferencias(evs, holgura)
        estado, tbds = _estado_conjunto(evs, inter)
        completa = all(e.elegida is not None for e in evs)
        salida.append({
            "opcion": n,
            "grupos": [fila(e) for e in evs],
            "interferencias": [t.model_dump(mode="json") for t in inter],
            "estado": estado.value if estado else None,
            "status_label": status_label(estado, tbds) if estado else None,
            "volumen_concreto_m3": sum(e.elegida.volumen_m3 for e in evs) if completa else None,
            "masa_acero_kg": sum(e.elegida.acero_kg for e in evs) if completa else None,
        })
    ordenables = [o for o in salida if o["volumen_concreto_m3"] is not None]
    orden = sorted(ordenables, key=lambda o: order_key(
        SimpleNamespace(concrete_volume_m3=o["volumen_concreto_m3"], steel_mass_kg=o["masa_acero_kg"]),
        f"{o['opcion']:06d}"))
    return {
        "opciones": salida,
        "orden_del_motor": [o["opcion"] for o in orden],
        "criterio_de_orden": ORDER_CRITERION_NOTE,
        "sin_orden": [o["opcion"] for o in salida if o["volumen_concreto_m3"] is None],
    }


def aviso_e030_65_1(proyecto) -> dict:
    """DI-6: solo informa. Una sola implementación: `SeismicContext.triggers_e030_65_1`."""
    t = proyecto.terreno
    contexto = SeismicContext(
        soil_profile=t.perfil_suelo, seismic_zone=t.zona_sismica,
        qadm_kPa=to_si(t.suelo.qadm_kPa, "pressure", proyecto.unidades.pressure),
    )
    aplica, motivo = contexto.triggers_e030_65_1()
    return {
        "aplica": aplica,
        "motivo": motivo,
        "referencia": "E.030 (2026) art. 65.1",
        "efecto": "Solo informa: no cambia el estado del proyecto ni de ninguna cimentación (DI-6).",
    }


def disenar_planta(proyecto, grupos: list[str] | None = None, registro: dict | None = None) -> dict:
    """Diseña los grupos aprobados (o los indicados, que deben estarlo) y da el estado."""
    aprobados = [g for g in proyecto.grupos if g.aprobacion.estado == "aprobado"]
    no_disenados: dict[str, str] = {}
    if grupos is not None:
        por_id = {g.id: g for g in proyecto.grupos}
        for gid in grupos:
            if gid not in por_id:
                no_disenados[gid] = "No existe."
            elif por_id[gid].aprobacion.estado != "aprobado":
                no_disenados[gid] = "No está aprobado por el proyectista."
        aprobados = [g for g in aprobados if g.id in grupos]
    evs = [evaluar(proyecto, g.id, g.tipologia, g.miembros, base=g.peticion,
                   alternativa_elegida=g.alternativa_elegida) for g in aprobados]
    if registro is not None:
        registro.update({e.clave: e for e in evs})
    inter = _interferencias(evs, _holgura_m(proyecto))

    cubiertos = {m for g in proyecto.grupos if g.aprobacion.estado == "aprobado" for m in g.miembros}
    sin_cimentacion = [e.id for e in proyecto.elementos if e.id not in cubiertos and not e.fuera_de_alcance]
    placas = [e.id for e in proyecto.elementos if e.fuera_de_alcance]
    estados = [e.estado for e in evs]
    pendientes = []
    if sin_cimentacion:
        pendientes.append(f"Elementos sin cimentación aprobada: {sin_cimentacion}.")
    if placas:
        pendientes.append(f"Placas en L fuera de alcance, sin cimentación diseñada (P12-10 a P12-13): {placas}.")
    sin_disenar = [e.clave for e in evs if e.estado is None]
    if sin_disenar:
        pendientes.append(f"Grupos que no se pudieron diseñar: {sin_disenar}.")
    if not evs and not proyecto.elementos:
        estado = None
    else:
        base = [s for s in estados if s is not None] + [t.status for t in inter]
        if pendientes:
            base.append(CheckStatus.NOT_VERIFIED)
        estado = CheckStatus.worst(base) if base else None
    tbds = sorted({t for e in evs if e.elegida for t in e.elegida.open_tbds})
    return {
        "grupos": {e.clave: fila(e) for e in evs},
        "no_disenados": no_disenados,
        "interferencias": [t.model_dump(mode="json") for t in inter],
        "estado_proyecto": estado.value if estado else None,
        "status_label": status_label(estado, tbds) if estado else None,
        "pendientes": pendientes,
        "aviso_e030_65_1": aviso_e030_65_1(proyecto),
    }
