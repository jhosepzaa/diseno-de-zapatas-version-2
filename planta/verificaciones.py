"""Verificaciones de nivel proyecto: contención en el lote (DI-5) e interferencias (DI-11).

Son GEOMETRÍA, no ingeniería del suelo ni del concreto, y dejan su traza como cualquier
verificación del motor (CLAUDE.md §7): scope «proyecto», ecuación simbólica y sustituida,
resultado con unidad, estado e hipótesis. Todo en SI.

Estados (decididos en DI-5 y DI-11):
- Huella fuera del lote → FAIL (RECHAZADA): no se puede construir.
- Huellas de grupos distintos que se superponen → FAIL: imposibilidad geométrica.
- Distancia menor que la holgura mínima → WARNING (ACEPTADA CON OBSERVACIONES).
- Holgura no declarada → se usa `HOLGURA_MINIMA_PROGRAMA_M` (0,10 m), criterio del programa
  por decisión del proyectista (2026-11-03), y la traza lo dice. Hasta esa fecha quedaba NO
  VERIFICADO; un valor declarado la sustituye siempre.
- Una huella sobre la columna de otro elemento → FAIL: la zapata de ese elemento,
  cualquiera que sea, contiene su sección y se superpondría a esta.
"""

from __future__ import annotations

from engine.results.calculation_trace import CalculationTraceEntry
from engine.results.status import CheckStatus
from engine.units.unit_registry import to_si
from planta import geometria
from planta.huellas import Huella

SCOPE = "proyecto"
CODIGO = "N/A (geometría del proyecto)"

HIPOTESIS_HUELLA = (
    "La huella se reconstruye con la geometría y la posición que entrega el motor "
    "(planta/huellas.py); los ejes del grupo son los del proyecto."
)
HIPOTESIS_TOL = (
    "Tocar el lindero o a otra huella no es salir ni superponerse; la tolerancia es solo de "
    "redondeo numérico (planta/geometria.py, TOL_GEOMETRICA), no una holgura de proyecto."
)
HOLGURA_MINIMA_PROGRAMA_M = 0.10
"""Holgura mínima entre cimentaciones de grupos distintos cuando el proyecto no declara otra.

Decisión del proyectista (2026-11-03): 10 cm, para dar libertad al diseño mientras se prueba
el programa; se ajustará con el uso. Es CRITERIO DEL PROGRAMA (DI-11), no exigencia normativa,
y no demuestra la independencia geotécnica de zapatas vecinas (`LIMITACION_NIVEL`). Una sola
fuente: `holgura_minima_m`, que usan la regla R1 y la verificación de interferencias.
"""

HIPOTESIS_HOLGURA_PROGRAMA = (
    "Holgura mínima no declarada en el proyecto: se usa 0,10 m, criterio del programa por "
    "decisión del proyectista (2026-11-03), no exigencia normativa. Declarar otra la sustituye."
)


def holgura_minima_m(proyecto) -> tuple[float, bool]:
    """(holgura mínima en SI, si la declaró el proyecto)."""
    h = proyecto.criterios.holgura_minima_m
    if h is None:
        return HOLGURA_MINIMA_PROGRAMA_M, False
    return to_si(h, "length", proyecto.unidades.length), True


LIMITACION_NIVEL = (
    "No se modela la interacción de bulbos de presión entre zapatas vecinas ni las zapatas a "
    "distinto nivel (DI-11): limitación declarada, no verificada."
)


def _fmt(p: geometria.Punto) -> str:
    return f"({p[0]:.3f}; {p[1]:.3f})"


def lote_si(proyecto) -> list[geometria.Punto] | None:
    if proyecto.terreno.lote is None:
        return None
    u = proyecto.unidades.length
    return [(to_si(x, "length", u), to_si(y, "length", u)) for x, y in proyecto.terreno.lote.puntos()]


def contencion(clave: str, huellas: list[Huella], lote: list[geometria.Punto]) -> list[CalculationTraceEntry]:
    """Una entrada por pieza. `clave` identifica grupo y alternativa (p. ej. «G1.alt-3»)."""
    entradas = []
    for h in huellas:
        fuera = geometria.vertices_fuera(h.vertices, lote)
        dentro = geometria.convexo_dentro_de_poligono(h.vertices, lote)
        if dentro:
            detalle = "los 4 vértices dentro del lote y ningún lado del lote cruza la huella"
        elif fuera:
            detalle = "sale(n) " + ", ".join(f"vértice {i + 1} {_fmt(h.vertices[i])}" for i in fuera)
        else:
            detalle = "vértices dentro, pero el borde del lote atraviesa la huella (entrante del lote)"
        entradas.append(CalculationTraceEntry(
            id=f"contencion_lote.{clave}.{h.pieza}",
            scope=SCOPE,
            description=f"La huella de {h.pieza.replace('_', ' ')} cabe dentro del lote",
            equation_symbolic="huella ⊂ lote ⇔ vértices ∈ lote ∧ ningún lado del lote cruza el interior ∧ centroide ∈ lote",
            equation_substituted=f"huella {[_fmt(p) for p in h.vertices]}: {detalle}",
            result_value=float(len(fuera)),
            result_unit="vértices fuera",
            hypotheses=[
                HIPOTESIS_HUELLA, HIPOTESIS_TOL,
                "Los linderos que recibió el motor salen de rayos desde el centro de cada columna "
                "(DI-5): solo acotan la búsqueda; esta comprobación es la exacta.",
            ],
            code_name=CODIGO,
            code_reference="DI-5 (docs/fase1_decisiones_interfaz_cima.md)",
            status=CheckStatus.PASS if dentro else CheckStatus.FAIL,
        ))
    return entradas


def interferencia(clave_a: str, huellas_a: list[Huella], clave_b: str, huellas_b: list[Huella],
                  holgura_m: float | None, holgura_declarada: bool = True) -> CalculationTraceEntry:
    """Entre dos grupos. Una sola entrada con la peor pareja de piezas."""
    pares = [(ha, hb) for ha in huellas_a for hb in huellas_b]
    superpuestas = [(ha, hb) for ha, hb in pares if geometria.convexos_se_superponen(ha.vertices, hb.vertices)]
    distancia = 0.0 if superpuestas else min(
        geometria.distancia_entre_convexos(ha.vertices, hb.vertices) for ha, hb in pares)
    hipotesis = [HIPOTESIS_HUELLA, HIPOTESIS_TOL, LIMITACION_NIVEL]
    if superpuestas:
        estado = CheckStatus.FAIL
        sustituida = "se superponen " + ", ".join(f"{a.pieza} con {b.pieza}" for a, b in superpuestas)
    elif holgura_m is None:
        estado = CheckStatus.NOT_VERIFIED
        sustituida = f"d = {distancia:.3f} m; holgura mínima no declarada"
        hipotesis.append("La holgura mínima es un dato del proyectista sin valor por defecto (DI-11): "
                         "sin ella solo se verifica que no haya superposición.")
    else:
        estado = CheckStatus.PASS if distancia >= holgura_m else CheckStatus.WARNING
        sustituida = f"d = {distancia:.3f} m {'≥' if estado is CheckStatus.PASS else '<'} holgura = {holgura_m:.3f} m"
        if not holgura_declarada:
            hipotesis.append(HIPOTESIS_HOLGURA_PROGRAMA)
        if estado is CheckStatus.WARNING:
            hipotesis.append("Por debajo de la holgura declarada se propone una candidata de agrupación (DI-4, R1).")
    return CalculationTraceEntry(
        id=f"interferencia.{clave_a}.{clave_b}",
        scope=SCOPE,
        description=f"Separación en planta entre {clave_a} y {clave_b}",
        equation_symbolic="huella_A ∩ huella_B = ∅ ∧ d(A, B) ≥ holgura",
        equation_substituted=sustituida,
        result_value=distancia,
        result_unit="m",
        hypotheses=hipotesis,
        code_name=CODIGO,
        code_reference="DI-11 (docs/fase1_decisiones_interfaz_cima.md)",
        status=estado,
    )


def sobre_columnas_ajenas(clave: str, huellas: list[Huella], ajenas: dict[str, list[list[geometria.Punto]]]) -> CalculationTraceEntry:
    """¿La huella de un grupo pisa la sección de un elemento que no es suyo?"""
    pisadas = sorted(
        e for e, secciones in ajenas.items()
        if any(geometria.convexos_se_superponen(h.vertices, s) for h in huellas for s in secciones)
    )
    return CalculationTraceEntry(
        id=f"columnas_ajenas.{clave}",
        scope=SCOPE,
        description="La huella no pisa la sección de un elemento de otro grupo",
        equation_symbolic="huella ∩ sección_j = ∅  ∀ j ∉ grupo",
        equation_substituted=("pisa " + ", ".join(pisadas)) if pisadas else "no pisa ninguna sección ajena",
        result_value=float(len(pisadas)),
        result_unit="elementos",
        hypotheses=[
            HIPOTESIS_HUELLA, HIPOTESIS_TOL,
            "La zapata de cualquier elemento contiene su sección: pisar la sección es superponerse a "
            "esa zapata, sea cual sea (DI-11).",
            LIMITACION_NIVEL,
        ],
        code_name=CODIGO,
        code_reference="DI-11 (docs/fase1_decisiones_interfaz_cima.md)",
        status=CheckStatus.FAIL if pisadas else CheckStatus.PASS,
    )


def secciones_si(proyecto, elemento) -> list[list[geometria.Punto]]:
    u = proyecto.unidades.length
    return [[(to_si(x, "length", u), to_si(y, "length", u)) for x, y in h] for h in elemento.huellas()]
