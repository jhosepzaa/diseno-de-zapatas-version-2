"""Acero de la cara SUPERIOR de la zapata (Fase 12, P12-6 A, 2026-11-05).

Decisiones del proyectista P12-14 a P12-19 (`docs/fase12_implementacion_placas.md` §7), aprobadas
el 2026-11-05. Cierran TBD-C16. Una sola implementación: la aislada y cada zapata de la conectada
pasan por `depth_solver.evaluate_candidate`, que llama a este módulo.

EL PROBLEMA FÍSICO
==================
Con despegue, la parte de la zapata sin presión del suelo cuelga como voladizo: su peso propio y
el relleno producen momento NEGATIVO (tracción arriba) en la cara del elemento. El campo de
diseño del acero inferior se arma SIN peso propio, porque con contacto total el peso queda
equilibrado por su propia reacción uniforme; con despegue eso deja de ser cierto.

MODELO (P12-14 A)
=================
Para cada combinación factorizada:

    Wu      = f_CM · W                    (concreto + relleno; P12-15)
    q_total = contacto unilateral con (Pu + Wu) y e_t = Pu·e/(Pu + Wu)      (W en el centroide)
    M⁻_cara = wu·b·c²/2 − ∫∫ q_total·|x_cara − x| dA      sobre el voladizo de esa cara
    V⁻      = wu·b·(c − d) − ∫∫ q_total dA                sobre el voladizo más allá de d

con wu = Wu/(B·L), b el ancho completo de la zapata (el plano de §15.4.1 atraviesa toda la
zapata) y c el voladizo desde la cara del elemento (§15.4.2) hasta el borde. M⁻ > 0 es tracción
ARRIBA. Con contacto total del campo sin peso, q_total = q + wu por superposición y
M⁻ = −M⁺ ≤ 0: no hay acero superior que diseñar, sea cual sea f_CM.

P12-15: f_CM es el factor de CM de la combinación (`composition.dead_load_factor`), el que
reciben las cargas muertas que genera el motor; en modo directo, el que declara el proyectista
(`DepthSearchParameters.self_weight_dead_load_factor`). El motor no lo supone: sin él, una
combinación que despega deja el acero superior NO VERIFICADO, sin `open_tbd` (dato faltante).

P12-16: flexión en la cara del elemento, en las dos direcciones y a los dos lados; cortante a
d de la cara con el concreto solo, como el inferior.

P12-17: el mismo mínimo que la cara inferior (`design_flexure`), repartido en el ancho total
(§15.4.3).

P12-18: recubrimiento superior por defecto, el mínimo de E.060 §7.7.1 b): la cara superior
queda en contacto permanente con el relleno. 40 mm para barras de 5/8" o menores; 50 mm para
3/4" o mayores. El proyectista puede declarar otro (`TopCoverDeclaration`).

P12-19 B: se exige en toda combinación factorizada con momento negativo en una cara, con o
sin sismo. Además, si hay levantamiento sísmico (el despegue del campo de diseño en una
combinación con sismo, P12-6), §21.12.2.4 pide refuerzo superior no menor que el de 10.5: se
dispone el mínimo en las dos direcciones aunque el momento negativo sea nulo. Que sea una
malla en las DOS direcciones es interpretación del programa: el artículo no da la dirección.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, Field

from engine.codes.base import IConcreteCode
from engine.foundation.flexure import FlexureResult, design_flexure
from engine.foundation.shear_oneway import ShearOneWayResult, check_shear_oneway
from engine.foundation.unilateral_contact import ContactFieldImpossible, solve_unilateral_contact
from engine.reinforcement.face_reinforcement import (
    TOP_COVER_OPTIONS_MM,
    FaceRebar,
    TopCoverDeclaration,
    select_face_rebar,
)
from engine.reinforcement.rebar_geometry import development_length_available
from engine.results.calculation_trace import CalculationTraceEntry
from engine.results.status import CheckStatus

Direction = Literal["X", "Y"]

TOP_REINFORCEMENT_DISCARD_REASON = {
    "X": "Acero superior X no cumple.",
    "Y": "Acero superior Y no cumple.",
}

# §7.7.1 b): barras de 3/4" y mayores, 50 mm; de 5/8" y menores, 40 mm. 3/4" son 19,1 mm en el
# catálogo y 5/8" 15,9 mm: el umbral separa sin ambigüedad.
_UMBRAL_BARRA_GRANDE_MM = 19.0

TOP_REINFORCEMENT_HYPOTHESES = [
    "P12-14 A (decisión del proyectista, 2026-11-05): el campo del acero superior es el contacto "
    "unilateral con la carga TOTAL factorizada, Pu + f_CM·W, con el peso propio y el relleno en el "
    "centroide; el momento es el neto de ese campo y del peso sobre el voladizo de cada cara. El "
    "acero inferior sigue con su campo sin peso, que con contacto total es equivalente.",
    "Peso propio y relleno repartidos uniformemente sobre la huella, como en la presión de "
    "contacto del motor.",
    "P12-16: sección crítica en la cara del elemento (§15.4.2), a los dos lados; cortante a d de "
    "la cara con el concreto solo.",
    "P12-17: el mínimo es el mismo de la cara inferior, repartido en el ancho total (§15.4.3).",
    "P12-19 B: se exige con momento negativo en cualquier combinación factorizada. Con "
    "levantamiento sísmico (§21.12.2.4) se dispone además el mínimo en las dos direcciones; la "
    "malla en las dos direcciones es interpretación del programa.",
]


def default_top_cover_mm(db_mm: float) -> tuple[float, str]:
    """Recubrimiento superior por defecto (P12-18): E.060 §7.7.1 b), según la barra."""
    if db_mm >= _UMBRAL_BARRA_GRANDE_MM:
        valor = TOP_COVER_OPTIONS_MM["contacto_suelo_barras_grandes"]
        barra = 'barras de 3/4" y mayores'
    else:
        valor = TOP_COVER_OPTIONS_MM["contacto_suelo_barras_pequenas"]
        barra = 'barras de 5/8" y menores'
    return valor, (
        f"Recubrimiento superior por defecto de {valor:.0f} mm: E.060 §7.7.1 b), concreto en "
        f"contacto permanente con el suelo, {barra} (P12-18; la cara superior queda bajo el "
        "relleno). El proyectista puede declarar otro."
    )


@dataclass(frozen=True)
class TopCombo:
    """Una combinación factorizada leída por el acero superior."""

    name: str
    P_kN: float
    ex_m: float  # de la carga del elemento, desde el centroide de la huella
    ey_m: float
    seismic: bool
    dead_load_factor: float | None  # None: modo directo sin factor declarado
    factor_source: str


@dataclass(frozen=True)
class _Demanda:
    combo: str
    face: str  # "+x", "-x", "+y", "-y"
    M_kNm: float  # > 0: tracción arriba
    V_kN: float  # > 0: cortante neto hacia abajo a d de la cara


class TopDirectionResult(BaseModel):
    """Acero superior en una dirección (barras paralelas a esa dirección)."""

    direction: Direction
    width_m: float = Field(..., description="Ancho de la sección: el lado perpendicular completo")
    required: bool
    reason: str
    Mu_kNm: float = Field(..., description="Mayor momento negativo en una cara (≤ 0: no hay)")
    governing_combo: str | None = None
    governing_face: str | None = None
    Vu_kN: float = 0.0
    cover_mm: float | None = None
    cover_note: str | None = None
    d_m: float | None = None
    flexure: FlexureResult | None = None
    rebar: FaceRebar | None = None
    shear: ShearOneWayResult | None = None
    status: CheckStatus
    note: str


class TopReinforcementResult(BaseModel):
    x: TopDirectionResult
    y: TopDirectionResult
    missing_factor_combos: list[str] = []
    seismic_uplift_combos: list[str] = []

    @property
    def status(self) -> CheckStatus:
        return CheckStatus.worst([self.x.status, self.y.status])

    @property
    def designed(self) -> bool:
        return self.x.rebar is not None or self.y.rebar is not None

    @property
    def summary(self) -> str:
        return "X: " + self.x.note + " Y: " + self.y.note


def _campo_lineal_despega(P: float, B: float, L: float, ex: float, ey: float) -> bool:
    try:
        return not solve_unilateral_contact(P, B, L, ex, ey).full_contact
    except ContactFieldImpossible:
        return False  # lo rechaza el campo de diseño (P12-9)


def _demandas(
    B: float, L: float, rect: tuple[float, float, float, float], combo: TopCombo,
    W_total_kN: float, d_m: float,
) -> list[_Demanda]:
    x0, x1, y0, y1 = rect
    f = combo.dead_load_factor
    Wu = f * W_total_kN
    Pt = combo.P_kN + Wu
    campo = solve_unilateral_contact(
        Pt, B, L, combo.P_kN * combo.ex_m / Pt, combo.P_kN * combo.ey_m / Pt
    )
    wu = Wu / (B * L)
    salida: list[_Demanda] = []
    # (cara, lo, hi, coordenada de la cara, eje, ancho, signo hacia el borde)
    caras = (
        ("+x", x1, B / 2, x1, "x", L, +1),
        ("-x", -B / 2, x0, x0, "x", L, -1),
        ("+y", y1, L / 2, y1, "y", B, +1),
        ("-y", -L / 2, y0, y0, "y", B, -1),
    )
    for nombre, lo, hi, cara, eje, ancho, signo in caras:
        c = hi - lo
        if c <= 1e-9:
            continue
        if eje == "x":
            Mq = campo.moment_about_x_face(lo, hi, -L / 2, L / 2, cara)
        else:
            Mq = campo.moment_about_y_face(-B / 2, B / 2, lo, hi, cara)
        M = wu * ancho * c * c / 2.0 - Mq
        V = 0.0
        if c > d_m:
            s = cara + signo * d_m
            a, b = (s, hi) if signo > 0 else (lo, s)
            if eje == "x":
                Fq = campo.force_over_rectangle(a, b, -L / 2, L / 2)
            else:
                Fq = campo.force_over_rectangle(-B / 2, B / 2, a, b)
            V = wu * ancho * (c - d_m) - Fq
        salida.append(_Demanda(combo.name, nombre, M, V))
    return salida


def design_top_reinforcement(
    *,
    B_m: float,
    L_m: float,
    h_m: float,
    element_rect: tuple[float, float, float, float],
    combos: list[TopCombo],
    W_total_kN: float,
    fc_MPa: float,
    fy_MPa: float,
    bar_type: str,
    code: IConcreteCode,
    assumed_db_mm: float,
    rho_min_fy_MPa: float | None = None,
    side_cover_m: float,
    top_cover: TopCoverDeclaration | None,
    seismic_uplift_combos: list[str],
    top_hooks: tuple[str, str] = ("ninguno", "ninguno"),
) -> TopReinforcementResult:
    """`element_rect` = (x0, x1, y0, y1) del elemento soportado, desde el centroide de la huella.

    `top_hooks` = ganchos DECLARADOS de la barra superior en (X, Y) (P12-21 B). Nunca se asumen."""
    x0, x1, y0, y1 = element_rect
    d_estimado = h_m - (top_cover.resolve_mm()[0] if top_cover else default_top_cover_mm(assumed_db_mm)[0]) / 1000.0 - assumed_db_mm / 2000.0

    faltan: list[str] = []
    demandas: list[_Demanda] = []
    for combo in combos:
        if combo.P_kN == 0.0:
            continue  # sin carga de columna ni momento que transmitir
        if combo.P_kN < 0.0:
            # E6, zapata de contrapeso: la columna tira y el peso factorizado equilibra con el suelo en contacto.
            # La carga total Pu + f·W > 0 y su momento Pu·e (e = momento/Pu, ver la aislada) dan el campo.
            if combo.dead_load_factor is None:
                faltan.append(combo.name)
                continue
            if combo.P_kN + combo.dead_load_factor * W_total_kN <= 0.0:
                continue  # la zapata se arranca: lo rechaza el campo de diseño
            try:
                demandas.extend(_demandas(B_m, L_m, element_rect, combo, W_total_kN, d_estimado))
            except ContactFieldImpossible:
                pass
            continue
        if combo.dead_load_factor is None:
            if _campo_lineal_despega(combo.P_kN, B_m, L_m, combo.ex_m, combo.ey_m):
                faltan.append(combo.name)
                continue
            # Con contacto total M⁻ = −M⁺ por superposición, sea cual sea el factor: se evalúa
            # con f = 0 sin suponer ninguno. Así el modo directo y el modo por casos dan el
            # mismo resultado (invariante I2).
            combo = TopCombo(combo.name, combo.P_kN, combo.ex_m, combo.ey_m, combo.seismic,
                             0.0, combo.factor_source)
        try:
            demandas.extend(_demandas(B_m, L_m, element_rect, combo, W_total_kN, d_estimado))
        except ContactFieldImpossible:
            continue

    tol = 1e-9 * max(1.0, max((abs(c.P_kN) for c in combos), default=1.0) * max(B_m, L_m))
    resultados = {}
    for direccion, ancho, caras, cants, dim_elem, gancho in (
        ("X", L_m, ("+x", "-x"), (x0 + B_m / 2, B_m / 2 - x1), x1 - x0, top_hooks[0]),
        ("Y", B_m, ("+y", "-y"), (y0 + L_m / 2, L_m / 2 - y1), y1 - y0, top_hooks[1]),
    ):
        propias = [dm for dm in demandas if dm.face in caras]
        peor_M = max(propias, key=lambda dm: dm.M_kNm, default=None)
        peor_V = max(propias, key=lambda dm: dm.V_kN, default=None)
        Mu = peor_M.M_kNm if peor_M is not None else 0.0
        Vu = max(peor_V.V_kN, 0.0) if peor_V is not None else 0.0
        hay_momento = Mu > tol
        requerido = hay_momento or bool(seismic_uplift_combos)

        if not requerido:
            estado = CheckStatus.NOT_VERIFIED if faltan else CheckStatus.INFO
            motivo = (
                "Sin factor de CM para el peso propio en " + ", ".join(faltan)
                + ", combinaciones que despegan: no se puede calcular su momento negativo."
                if faltan else
                "Ninguna combinación factorizada produce momento negativo en las caras y no hay "
                "levantamiento sísmico: no se requiere acero superior."
            )
            resultados[direccion] = TopDirectionResult(
                direction=direccion, width_m=ancho, required=False, reason=motivo,
                Mu_kNm=Mu, governing_combo=peor_M.combo if peor_M else None,
                governing_face=peor_M.face if peor_M else None, Vu_kN=Vu,
                status=estado, note=motivo,
            )
            continue

        motivo = (
            f"Momento negativo de {Mu:.2f} kN·m en la cara {peor_M.face} ({peor_M.combo})."
            if hay_momento else
            "Levantamiento sísmico en " + ", ".join(seismic_uplift_combos)
            + ": §21.12.2.4 exige refuerzo superior no menor que el mínimo."
        )
        Mu_dis = Mu if hay_momento else 0.0
        cara_gobierna = None
        if hay_momento:
            cara_gobierna = "mayor coordenada" if peor_M.face.startswith("+") else "menor coordenada"
        _, disponible, _ = development_length_available(cants, dim_elem, side_cover_m, cara_gobierna)
        c_dis = max(cants) if cara_gobierna is None else (
            cants[1] if cara_gobierna == "mayor coordenada" else cants[0]
        )

        db_ref = assumed_db_mm
        for _ in range(2):
            if top_cover is not None:
                cover_mm, cover_note = top_cover.resolve_mm()
            else:
                cover_mm, cover_note = default_top_cover_mm(db_ref)
            d = h_m - cover_mm / 1000.0 - db_ref / 2000.0
            flex = design_flexure(
                Mu_dis, b_m=ancho, h_m=h_m, d_m=d, cantilever_m=c_dis,
                fc_MPa=fc_MPa, fy_MPa=fy_MPa, bar_type=bar_type, code=code, rho_min_fy_MPa=rho_min_fy_MPa,
            )
            barra = select_face_rebar(
                "superior", flex.As_design_m2, width_m=ancho, h_m=h_m, cover_m=cover_mm / 1000.0,
                fy_MPa=fy_MPa, fc_MPa=fc_MPa, available_length_m=disponible,
                hook_type=gancho, calculated_tension=hay_momento,
            )
            if top_cover is not None or default_top_cover_mm(barra.diameter_mm)[0] == cover_mm:
                break
            db_ref = barra.diameter_mm  # la barra real cambia el caso de §7.7.1 b)

        cortante = check_shear_oneway(Vu, fc_MPa, bw_m=ancho, d_m=barra.d_real_m, code=code) if Vu > 0 else None
        estados = [flex.status, barra.status] + ([cortante.status] if cortante else [])
        if faltan:
            estados.append(CheckStatus.NOT_VERIFIED)
        estado = CheckStatus.worst(estados)
        nota = (
            f"{motivo} As = {flex.As_required_m2 * 1e4:.2f} cm² por flexión, mínimo "
            f"{flex.As_min_m2 * 1e4:.2f} cm² → {flex.As_design_m2 * 1e4:.2f} cm²; "
            f"{barra.bar_designation} @ {barra.spacing_m * 100:.1f} cm ({barra.n_bars} barras); "
            + (
                f"desarrollo {barra.ld_required_m * 100:.1f} cm exigidos, {barra.ld_available_m * 100:.1f} "
                "cm disponibles" if hay_momento else "sin tracción calculada que desarrollar"
            )
            + (f"; Vu = {Vu:.2f} kN, φVc = {cortante.phi_Vc_kN:.2f} kN" if cortante else "; sin cortante neto hacia abajo")
            + (f". Sin factor de CM en {', '.join(faltan)}: esas combinaciones no se verifican." if faltan else ".")
        )
        resultados[direccion] = TopDirectionResult(
            direction=direccion, width_m=ancho, required=True, reason=motivo, Mu_kNm=Mu,
            governing_combo=peor_M.combo if (peor_M and hay_momento) else None,
            governing_face=peor_M.face if (peor_M and hay_momento) else None,
            Vu_kN=Vu, cover_mm=cover_mm, cover_note=cover_note, d_m=d,
            flexure=flex, rebar=barra, shear=cortante, status=estado, note=nota,
        )

    return TopReinforcementResult(
        x=resultados["X"], y=resultados["Y"],
        missing_factor_combos=faltan, seismic_uplift_combos=list(seismic_uplift_combos),
    )


def top_reinforcement_trace_entries(
    r: TopReinforcementResult, scope: str | None = None
) -> list[CalculationTraceEntry]:
    entradas = []
    for res in (r.x, r.y):
        hip = list(TOP_REINFORCEMENT_HYPOTHESES)
        if res.cover_note:
            hip.append(res.cover_note)
        if res.rebar is not None:
            hip.extend([res.rebar.note, res.rebar.development_note])
        if r.missing_factor_combos:
            hip.append(
                "P12-15: en modo directo el factor de CM del peso propio lo declara el proyectista "
                "(self_weight_dead_load_factor); sin él, las combinaciones que despegan quedan NO "
                "VERIFICADAS. Es dato faltante, no TBD."
            )
        entradas.append(
            CalculationTraceEntry(
                id=f"top_reinforcement_{res.direction.lower()}",
                scope=scope,
                description=f"Acero superior, dirección {res.direction} (momento negativo en la cara del elemento)",
                equation_symbolic=(
                    "M⁻ = wu·b·c²/2 − ∫∫ q_total·brazo dA ; q_total: contacto unilateral con Pu + f_CM·W ; "
                    "As = f(M⁻) ≥ As_min ; Vu⁻ ≤ φVc"
                ),
                equation_substituted=res.note,
                result_value=(res.flexure.As_design_m2 * 1e4 if res.flexure is not None else res.Mu_kNm),
                result_unit="cm²" if res.flexure is not None else "kN·m (momento negativo; ≤ 0: no hay)",
                hypotheses=hip,
                governing_combo=res.governing_combo,
                code_name="E.060",
                code_reference=(
                    "§15.4.1 y §15.4.2 (cara); §21.12.2.4; mínimo de 10.5 (§10.5.4 y §9.7); "
                    "§7.7.1 b) (recubrimiento); §11.12 (cortante, concreto solo)"
                ),
                status=res.status,
            )
        )
    return entradas
