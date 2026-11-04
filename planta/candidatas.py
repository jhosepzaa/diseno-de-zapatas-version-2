"""Candidatas de agrupación, reglas R1–R3 (DI-4). SOLO PROPONEN.

Parten del diseño aislado que el motor da para cada columna (evaluado con
`planta.evaluacion`, contención incluida). Cada candidata guarda la regla que la originó y
el motivo; la decide el comparador y la aprueba el proyectista.

R1 · vecindad
    Las PRIMERAS aisladas del motor de dos columnas se superponen, o quedan a menos de la holgura mínima
    → candidata COMBINADA con ese vecino. Sin holgura declarada se usa la del programa, 0,10 m
    (`verificaciones.holgura_minima_m`, decisión del proyectista del 2026-11-03), y se dice.
R2 · lindero
    Ninguna aislada aceptada por el motor cabe en el lote, y la primera sale por UN lado →
    candidatas CONECTADA y
    COMBINADA con el elemento interior más cercano en la dirección perpendicular a ese
    lindero, hasta la distancia de búsqueda declarada.
R3 · esquina
    No cabe por DOS lados o más → la conectada queda fuera de alcance (el motor modela un
    solo lindero) y se propone solo la COMBINADA con el vecino más cercano, si lo hay.

Qué lado «no cabe» (heurística de esta herramienta, declarada): la huella de la PRIMERA
aislada del motor se compara, a lo largo de ±X y ±Y, con el rayo desde el centro de la
columna hasta el lote (los mismos rayos de DI-5). Es exacto con linderos paralelos a los
ejes; con uno inclinado puede no señalar el lado, y entonces la candidata no se propone y se
dice por qué. El vecino «en la dirección perpendicular» es, entre los elementos que quedan
hacia el interior y dentro de la distancia de búsqueda, el de menor desvío transversal y, a
igualdad, el más cercano.
"""

from __future__ import annotations

from engine.units.unit_registry import to_si
from planta import geometria, verificaciones
from planta.evaluacion import Evaluacion

_DIRS = {"X-": (-1.0, 0.0), "X+": (1.0, 0.0), "Y-": (0.0, -1.0), "Y+": (0.0, 1.0)}


def _m(proyecto, v: float) -> float:
    return to_si(v, "length", proyecto.unidades.length)


def huella_primera(proyecto, ev: Evaluacion) -> list[geometria.Punto] | None:
    """Huella de la PRIMERA aislada del motor, quepa o no en el lote."""
    from planta import motor
    from planta.huellas import huellas_alternativa

    if ev.resultado is None or not ev.resultado.aceptadas:
        return None
    dto, _ = motor.validar_peticion("aislada", ev.peticion)
    return huellas_alternativa(proyecto, "aislada", ev.miembros, dto, ev.resultado.aceptadas[0].fila)[0].vertices


def lados_que_no_caben(proyecto, ev: Evaluacion) -> list[str] | None:
    """Lados por los que la primera aislada del motor sale del lote. None: no aplica."""
    from planta.verificaciones import lote_si

    lote = lote_si(proyecto)
    huella = huella_primera(proyecto, ev)
    if lote is None or huella is None:
        return None
    e = proyecto.elemento(ev.miembros[0])
    cx, cy = _m(proyecto, e.x_m), _m(proyecto, e.y_m)
    xs, ys = [p[0] for p in huella], [p[1] for p in huella]
    alcance = {"X-": cx - min(xs), "X+": max(xs) - cx, "Y-": cy - min(ys), "Y+": max(ys) - cy}
    tol = geometria._escala(lote)
    lados = []
    for lado, d in _DIRS.items():
        rayo = geometria.distancia_por_rayo((cx, cy), d, lote)
        if rayo is not None and alcance[lado] > rayo + tol:
            lados.append(lado)
    return lados


def _vecino(proyecto, id_: str, lado: str | None, distancia_m: float, excluir: set[str]) -> str | None:
    e = proyecto.elemento(id_)
    cx, cy = _m(proyecto, e.x_m), _m(proyecto, e.y_m)
    mejor = None
    for o in proyecto.elementos:
        if o.id == id_ or o.id in excluir or o.fuera_de_alcance:
            continue
        dx, dy = _m(proyecto, o.x_m) - cx, _m(proyecto, o.y_m) - cy
        if lado is None:
            clave = (0.0, (dx * dx + dy * dy) ** 0.5)
        else:
            # Hacia el interior = sentido contrario al lado que no cabe.
            ux, uy = _DIRS[lado]
            axial = -(dx * ux + dy * uy)
            if axial <= 0:
                continue
            clave = (abs(dx * uy - dy * ux), axial)
        if clave[1] > distancia_m:
            continue
        if mejor is None or clave < mejor[0]:
            mejor = (clave, o.id)
    return mejor[1] if mejor else None


def listar(proyecto, aisladas: dict[str, Evaluacion]) -> dict:
    """`aisladas`: la evaluación aislada de cada columna (clave = id del elemento)."""
    from planta.derivacion import DerivacionImposible, partes_derivadas

    holgura_m, holgura_declarada = verificaciones.holgura_minima_m(proyecto)
    busqueda = proyecto.criterios.distancia_busqueda_vecino_m
    busqueda_m = None if busqueda is None else _m(proyecto, busqueda)
    faltantes = []
    if busqueda_m is None:
        faltantes.append("criterios.distancia_busqueda_vecino_m (R2 y R3 no buscan vecino)")
    candidatas, notas = [], []
    if not holgura_declarada:
        notas.append("R1: holgura mínima no declarada; se usa 0,10 m, criterio del programa (decisión del "
                     "proyectista, 2026-11-03).")

    def nueva(regla, tipologia, miembros, motivo, fuera=None):
        candidatas.append({"id": f"K{len(candidatas) + 1}", "regla": regla, "tipologia": tipologia,
                           "miembros": miembros, "motivo": motivo, "fuera_de_alcance": fuera})

    # R1
    ids = sorted(aisladas)
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            va, vb = huella_primera(proyecto, aisladas[a]), huella_primera(proyecto, aisladas[b])
            if va is None or vb is None:
                continue
            if geometria.convexos_se_superponen(va, vb):
                nueva("R1", "combinada", [a, b], f"Las aisladas de {a} y {b} se superponen.")
            elif holgura_m is not None:
                d = geometria.distancia_entre_convexos(va, vb)
                if d < holgura_m:
                    nueva("R1", "combinada", [a, b],
                          f"Las aisladas de {a} y {b} quedan a {d:.3f} m, menos que la holgura de {holgura_m:.3f} m.")

    # R2 y R3
    for id_, ev in sorted(aisladas.items()):
        if ev.elegida is not None:
            continue   # alguna aislada aceptada por el motor cabe: no hay lindero que resolver
        lados = lados_que_no_caben(proyecto, ev)
        if not lados:
            if lados == []:
                notas.append(f"{id_}: la aislada no cabe, pero los rayos no señalan un lado: o el lindero "
                             "es inclinado, o lo que impide es la sección de otro elemento (eso lo ve R1).")
            continue
        if busqueda_m is None:
            continue
        if len(lados) == 1:
            vecino = _vecino(proyecto, id_, lados[0], busqueda_m, set())
            if vecino is None:
                notas.append(f"{id_}: no cabe por {lados[0]} y no hay vecino interior dentro de la distancia de búsqueda.")
                continue
            motivo = f"La aislada de {id_} no cabe en el lote por {lados[0]}; vecino interior: {vecino}."
            fuera = None
            try:
                partes_derivadas(proyecto, "conectada", [id_, vecino], {})
            except DerivacionImposible as exc:
                fuera = str(exc)
            nueva("R2", "conectada", [id_, vecino], motivo, fuera)
            nueva("R2", "combinada", [id_, vecino], motivo)
        else:
            vecino = _vecino(proyecto, id_, None, busqueda_m, set())
            fuera = (f"La aislada de {id_} no cabe por {', '.join(lados)}: la conectada modela un solo "
                     "lindero (DI-4, R3).")
            if vecino is None:
                notas.append(f"{id_}: esquina ({', '.join(lados)}) y sin vecino dentro de la distancia de búsqueda.")
                continue
            nueva("R3", "combinada", [id_, vecino], fuera + f" Vecino más cercano: {vecino}.")
    return {"candidatas": candidatas, "umbrales_faltantes": faltantes, "notas": notas}
