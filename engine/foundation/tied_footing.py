"""Zapata atada por vigas de cimentación: lo que pasa a la viga y lo que deja de verificarse (Fase 14, E8 y E9).

Decisiones del proyectista del 2026-11-14, para el eje de zapatas (`footing_axis`) y el grupo (`footing_group`), que
con una sola fila son el mismo sistema y deben dar lo mismo:

- **E8 · La viga toma la flexión.** Cuando llega una viga de cimentación a la zapata en una dirección, la viga absorbe
  la flexión de la zapata en esa dirección (la práctica de las conectadas) y la zapata se diseña solo en la otra. En
  esa dirección la zapata conserva su acero como armado de reparto —el calculado, que no es menor que el mínimo— y su
  desarrollo no se exige, como el mínimo sin tracción calculada de L4 A. La viga recibe los momentos de la cara de la
  columna en esa dirección (inferior y superior) y el cortante a d de la cara.
- **E9 · Sin verificación de deslizamiento ni de volteo por zapata.** La cimentación está enterrada y el suelo
  restringe su movimiento lateral; la carga que se verifica es la vertical. Es una DECLARACIÓN del proyectista que
  sustituye a las verificaciones de E.020 art. 21 y 22 y de E.030 art. 64.2 en estos sistemas: la entrada queda en
  INFO con la razón, y el número calculado se conserva en la traza.

La zapata se calcula entera con el motor de la aislada y luego se reclasifican sus entradas: así lo que la viga toma
sigue a la vista, con su valor, y nada se borra.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from engine.foundation.top_reinforcement import TOP_REINFORCEMENT_DISCARD_REASON
from engine.results.calculation_trace import CalculationTrace
from engine.results.footing_candidate import FootingCandidate
from engine.results.status import CheckStatus

BEAM_TAKES_FLEXURE_NOTE = (
    "E8 (decisión del proyectista, 2026-11-14): en la dirección en que llega una viga de cimentación, la viga toma la "
    "flexión de la zapata (práctica de las conectadas) y se diseña con el momento de la cara de la columna y el "
    "cortante a d de ella. La zapata conserva en esa dirección su acero como armado de reparto, no menor que el "
    "mínimo, y su desarrollo no se exige, como el mínimo sin tracción calculada de L4 A. Hipótesis de modelación, no "
    "norma: el valor calculado queda a la vista."
)
LATERAL_RESTRAINT_NOTE = (
    "E9 (decisión del proyectista, 2026-11-14): en las zapatas atadas por vigas no se verifican el deslizamiento ni el "
    "volteo: la cimentación está enterrada y el suelo restringe su movimiento lateral, de modo que la carga que se "
    "verifica es la vertical. Sustituye, por declaración del proyectista, a las verificaciones de E.020 art. 21 y 22 y "
    "de E.030 art. 64.2 en este sistema. El FS calculado se conserva como dato."
)

_POR_DIRECCION = {
    d: frozenset({f"flexure_{d}", f"shear_{d}", f"development_{d}", f"rebar_options_development_{d}",
                  f"top_reinforcement_{d}"})
    for d in ("x", "y")
}
STABILITY_IDS = frozenset({"sliding", "overturning_x", "overturning_y"})


def _motivos_de(d: str) -> list[re.Pattern]:
    D = d.upper()
    return [
        re.compile(rf"^Flexión {D} no cumple\.$"),
        re.compile(rf"^Cortante unidireccional {D} no cumple\.$"),
        re.compile("^" + re.escape(TOP_REINFORCEMENT_DISCARD_REASON[D]) + "$"),
        re.compile(rf"^No se encontró combinación de acero práctica que cumpla As requerido en dirección {D}\.$"),
        re.compile(rf"^Ninguna opción de armado en dirección {D} puede desarrollarse"),
        re.compile(rf"^Longitud de desarrollo insuficiente en dirección {D}:"),
    ]


_MOTIVOS_ESTABILIDAD = [re.compile(r"^Deslizamiento no cumple\.$"), re.compile(r"^Volcamiento eje [XY] no cumple\.$")]


@dataclass(frozen=True)
class BeamDemand:
    """Lo que la zapata entrega a la viga en una dirección: momentos en la cara de la columna (positivo = tracción
    abajo) y cortante a d de la cara, todos en valor de diseño (≥ 0)."""

    M_positive_kNm: float
    M_negative_kNm: float
    V_kN: float


def demand_for_beam(c: FootingCandidate, direction: str) -> BeamDemand:
    flex = c.flexure_x if direction == "x" else c.flexure_y
    corte = c.shear_x if direction == "x" else c.shear_y
    sup = next((e for e in c.trace.entries if e.id == f"top_reinforcement_{direction}"), None)
    negativo = max(sup.result_value, 0.0) if sup is not None else 0.0
    return BeamDemand(max(flex.Mu_kNm, 0.0), negativo, abs(corte.Vu_kN))


def tie_footing(c: FootingCandidate, beam_directions: set[str]) -> FootingCandidate:
    """La zapata con E8 en `beam_directions` ('x', 'y') y E9 siempre (está atada por al menos una viga)."""
    ids_viga = frozenset().union(*(_POR_DIRECCION[d] for d in beam_directions)) if beam_directions else frozenset()
    entradas = []
    for e in c.trace.entries:
        if e.id in ids_viga and e.status is not CheckStatus.INFO:
            e = e.model_copy(update={"status": CheckStatus.INFO, "hypotheses": [*e.hypotheses, BEAM_TAKES_FLEXURE_NOTE]})
        elif e.id in STABILITY_IDS:
            e = e.model_copy(update={"status": CheckStatus.INFO, "hypotheses": [*e.hypotheses, LATERAL_RESTRAINT_NOTE]})
        entradas.append(e)
    # §21.12.2.4: el levantamiento toma el estado del acero superior que la zapata conserva; el de la dirección de
    # la viga lo diseña la viga (su acero negativo).
    superiores = [e.status for e in entradas if e.id in ("top_reinforcement_x", "top_reinforcement_y")]
    for i, e in enumerate(entradas):
        if e.id == "uplift_top_steel" and e.result_value > 0 and e.open_tbd is None:
            estado = CheckStatus.worst([CheckStatus.PASS, *superiores])
            if estado is not e.status:
                entradas[i] = e.model_copy(update={"status": estado,
                                                   "hypotheses": [*e.hypotheses, BEAM_TAKES_FLEXURE_NOTE]})
    traza = CalculationTrace()
    for e in entradas:
        traza.add(e)
    patrones = [p for d in beam_directions for p in _motivos_de(d)] + _MOTIVOS_ESTABILIDAD
    motivos = [m for m in c.discard_reasons if not any(p.search(m) for p in patrones)]
    return c.model_copy(update={"trace": traza, "discard_reasons": motivos,
                                "overall_status": CheckStatus.worst([e.status for e in entradas])})


def beam_design_demand(beam_label: str, span: BeamDemand, faces: dict[str, BeamDemand]):
    """(M−, M+, V) de diseño de una viga: lo mayor entre su vano libre y lo que le entregan las caras de sus zapatas
    (E8), con la entrada de traza que lo muestra."""
    from engine.results.calculation_trace import CalculationTraceEntry

    M_neg = max([span.M_negative_kNm] + [f.M_negative_kNm for f in faces.values()])
    M_pos = max([span.M_positive_kNm] + [f.M_positive_kNm for f in faces.values()])
    V = max([span.V_kN] + [f.V_kN for f in faces.values()])
    texto = (f"Vano libre: M+ = {span.M_positive_kNm:.2f}, M− = {span.M_negative_kNm:.2f} kN·m, V = {span.V_kN:.2f} kN"
             + "".join(f" | cara de {k}: M+ = {f.M_positive_kNm:.2f}, M− = {f.M_negative_kNm:.2f} kN·m, "
                       f"V = {f.V_kN:.2f} kN" for k, f in faces.items())
             + f" → diseño: M+ = {M_pos:.2f}, M− = {M_neg:.2f} kN·m, V = {V:.2f} kN")
    entrada = CalculationTraceEntry(
        id="beam_design_demand", scope=f"viga {beam_label}",
        description=f"Demanda de diseño de la viga {beam_label}: su vano libre y las caras de sus zapatas (E8)",
        equation_symbolic="Mu = máx(M del vano libre, M de la cara de la columna de cada zapata en la dirección de la viga)",
        equation_substituted=texto, result_value=max(M_pos, M_neg), result_unit="kN·m",
        hypotheses=[BEAM_TAKES_FLEXURE_NOTE,
                    "Si la zapata tiene viga a los dos lados en esa dirección, cada viga recibe el momento de la cara "
                    "que gobierna la zapata, no solo el de su lado: es la lectura del lado seguro."],
        code_name="N/A (hipótesis de modelación)", code_reference="E8 del proyectista", status=CheckStatus.INFO,
    )
    return M_neg, M_pos, V, entrada


def tied_parameters(column_loads, beam_directions: set[str] = frozenset(), takes_flexure: bool = True) -> dict:
    """Parámetros de `evaluate_candidate` propios de la zapata atada (E11 y E12, decisiones del 2026-11-16).

    - Punzonamiento con transferencia de momento (§11.12.7), coherente con E8: en la dirección en que llega una viga,
      el momento de la zapata lo toma la viga, que entra en la columna, y la losa no lo transfiere alrededor de ella
      (momento de transferencia nulo en esa dirección). En la dirección sin viga se transfiere el de la columna, que es
      también el de la carga corregida (la parrilla no lo toca). En la zapata bajo muro (sin E8) no se cambia nada: se
      transfiere el momento corregido entero.
    - Si las vigas le entregan momento con poca carga vertical, la resultante sin el peso puede salir de la huella
      aunque el suelo siga en contacto: se juzga con el peso, como el contrapeso de E6."""
    if not takes_flexure:
        return {"weight_keeps_contact": True}
    return {"weight_keeps_contact": True,
            "punching_transfer_moments": {c.name: (0.0 if "x" in beam_directions else c.Mx_kNm,
                                                   0.0 if "y" in beam_directions else c.My_kNm)
                                          for c in column_loads.factored}}
