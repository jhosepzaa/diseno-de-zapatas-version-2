"""Zapata corrida: la cuarta tipología (Fase 13, D13-1 A, D13-3 A, D13-7).

Decisiones del proyectista: `docs/fase13_analisis_cimentacion_corrida.md` §9 y las del 2026-11-08
en `docs/fase13_paso4_corrida.md`.

QUÉ ES
======
Una cimentación continua según E.050 5.17 («Cimentación superficial en la que el largo L es mayor
que diez veces el ancho B.») bajo un muro recto en una dirección, con las columnas alineadas que
caigan dentro de su huella. Con L ≤ 10B es FAIL por alcance: es una zapata, y la resuelven las
otras tipologías. Es el espejo de H6.

MODELO
======
D13-3 A: muro, sobrecimiento y corrida forman un solo cuerpo, y la presión a lo largo es la del
contacto unilateral de la RESULTANTE. La rigidez no se supone: la DECLARA el proyectista (E.060
§15.2.6 pide evaluarla y no da método). Sin declarar, la corrida queda NO VERIFICADA, sin
`open_tbd`, porque es un dato del proyecto (CLAUDE.md §6).

Longitudinal: el mismo diagrama y el mismo armado de dos caras que la combinada
(`combined_solver`), porque el problema es el mismo: varias cargas sobre un cuerpo rígido. Los
nudos del muro entran como `APOYO_SIN_SECCION`: cargas sin sección que no punzonan.

Transversal (decisión del 2026-11-08): POR METRO, con la presión PICO a lo largo de la corrida y
desde la sección del muro (§15.4.2: punto medio entre eje y cara, `element_section`). El mismo
armado corre en toda la longitud. El momento y el cortante por metro salen de la línea del campo
en el extremo más cargado. Como `q⁺` es convexa, su integral con brazo positivo también lo es a lo
largo del eje, y el máximo está en uno de los dos extremos: basta evaluarlos.

Punzonamiento (decisión del 2026-11-08): solo las columnas. Bajo el muro continuo el perímetro son
dos líneas largas, con el doble de capacidad que el cortante como viga, que ya se verifica.

Esta versión es de CONCRETO ARMADO. El concreto simple y el ciclópeo (C1, C2, C3) siguen sin
implementar: no hay petición que los admita.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, Field

from engine.domain.column import Column
from engine.foundation.unilateral_contact import (
    ContactFieldImpossible,
    UnilateralContactField,
    solve_unilateral_contact,
)
from engine.results.calculation_trace import CalculationTraceEntry
from engine.results.status import CheckStatus

RigidBodyDeclaration = Literal["NO_EVALUADA", "CUERPO_RIGIDO"]

STRIP_PER_METER_NOTE = (
    "Decisión del proyectista (2026-11-08): flexión y cortante transversales POR METRO, con la "
    "presión pico a lo largo de la corrida y desde la sección del muro (E.060 §15.4.2 y §15.5.2). "
    "El mismo armado corre en toda la longitud. Descansa en la rigidez longitudinal declarada: sin "
    "ella, las columnas concentrarían la presión bajo sí y este reparto no valdría."
)
STRIP_WALL_PUNCHING_NOTE = (
    "Decisión del proyectista (2026-11-08): bajo el muro continuo no se verifica perímetro. Son dos "
    "líneas largas, con el doble de capacidad que el cortante como viga, que sí se verifica. Las "
    "columnas de la corrida se verifican una por una."
)
STRIP_NODES_NOTE = (
    "Los nudos del muro son cargas sin sección que representan una carga repartida. Si un nudo cae "
    "entre la cara y la sección a d, el cortante longitudinal se toma en la cara (§11.1.3 c), lo "
    "que queda del lado seguro."
)


class StripDeclaration(BaseModel):
    """Lo que la corrida añade a una disposición de cargas sobre un rectángulo."""

    wall_label: str = Field(..., min_length=1)
    wall_thickness_m: float = Field(..., gt=0, description="Espesor del muro [m]")
    rigid_body: RigidBodyDeclaration = Field(
        default="NO_EVALUADA",
        description="E.060 §15.2.6: NO_EVALUADA es no responder; la corrida queda NO VERIFICADA.",
    )
    wall_vertical_bar: str | None = None
    wall_vertical_bar_hooked: bool | None = None
    # L5 A (2026-11-08): E.060 §15.6.2 pide desarrollar «a cada lado» de la cara del muro; hacia el
    # lindero puede no alcanzar. El proyectista puede declarar que un detalle de obra lo resuelve.
    wall_side_anchorage_declared: bool = Field(
        default=False,
        description="El desarrollo del acero transversal hacia el lado del muro lo resuelve un detalle.",
    )
    # P12-21 B aplicado a la corrida (paso 5, 2026-11-08). Junto a un lindero, hacia él solo queda
    # la distancia del muro al borde. Se declara; nunca se supone. Sin declarar, barra recta.
    top_hook_type_transverse: Literal["ninguno", "90", "180"] = Field(
        default="ninguno", description="Gancho de la barra superior TRANSVERSAL de la corrida."
    )
    # M2 (decisión del proyectista, 2026-11-23): sin corrida aceptada por L ≤ 10B, el mismo modelo bajo muro se
    # verifica como ZAPATA COMBINADA. Solo cambia la clasificación de E.050 art. 23.3 (L/B ≤ 10) y el rótulo.
    as_combined: bool = Field(
        default=False,
        description="M2: verificar el mismo modelo bajo muro como zapata combinada (L/B ≤ 10, E.050 art. 23.3).",
    )

    @property
    def is_strip(self) -> bool:
        """True si se verifica como corrida (E.050 5.17); False si es la combinada bajo muro de M2."""
        return not self.as_combined

    def wall_element(self, length_m: float, direction: str) -> Column:
        """El muro como elemento: el espesor va en la dirección transversal."""
        ancho = length_m if abs(length_m - self.wall_thickness_m) > 1e-9 else length_m + 1e-3
        bx, by = (ancho, self.wall_thickness_m) if direction == "X" else (self.wall_thickness_m, ancho)
        return Column(
            shape="rectangular", bx_m=bx, by_m=by, element_type="MURO_ALBANILERIA",
            vertical_bar=self.wall_vertical_bar, vertical_bar_hooked=self.wall_vertical_bar_hooked,
        )


@dataclass(frozen=True)
class PerMeterDemand:
    """Mayor demanda transversal por metro, entre las factorizadas y los dos voladizos."""

    combo: str | None
    side: str
    longitudinal_position_m: float
    cantilever_section_m: float
    Mu_kNm_per_m: float
    Vu_kN_per_m: float
    Vu_combo: str | None


def _linea(field: UnilateralContactField, axis: str, s_m: float) -> tuple[float, float]:
    """`(α, γ)` de la presión a lo largo de la línea transversal en `s`: q(t) = α + γ·t."""
    if axis == "X":
        return field.a_kPa + field.b_kPa * s_m / (field.B_m / 2.0), field.c_kPa / (field.L_m / 2.0)
    return field.a_kPa + field.c_kPa * s_m / (field.L_m / 2.0), field.b_kPa / (field.B_m / 2.0)


def _tramo(alpha: float, gamma: float, t0: float, t1: float, cara: float) -> tuple[float, float]:
    """`(∫ q⁺ dt, ∫ q⁺·|t − cara| dt)` en [t0, t1], con la cara a un lado del tramo. Exactas."""
    if t1 <= t0:
        return 0.0, 0.0
    lo, hi = t0, t1
    if abs(gamma) < 1e-15:
        if alpha <= 0.0:
            return 0.0, 0.0
    else:
        raiz = -alpha / gamma
        if gamma > 0.0:
            lo = max(lo, raiz)
        else:
            hi = min(hi, raiz)
        if hi <= lo:
            return 0.0, 0.0
    fuerza = alpha * (hi - lo) + gamma * (hi**2 - lo**2) / 2.0
    # ∫ (α + γ·t)·t dt, y |t − cara| conserva el signo porque la cara está a un lado.
    momento_t = alpha * (hi**2 - lo**2) / 2.0 + gamma * (hi**3 - lo**3) / 3.0
    return fuerza, abs(momento_t - cara * fuerza)


def per_meter_transverse_demand(
    combos: list[tuple[str, float, float, float]],
    B_m: float,
    L_m: float,
    axis: str,
    wall_offset_m: float,
    section_thickness_m: float,
    d_m: float,
) -> PerMeterDemand:
    """Demanda por metro desde la sección del muro. `combos`: (nombre, Pu, ex, ey) de la resultante.

    Las combinaciones sin campo (resultante fuera de la huella o Pu ≤ 0) se omiten: las rechaza
    el campo de diseño (P12-9)."""
    medio_largo = (B_m if axis == "X" else L_m) / 2.0
    medio_ancho = (L_m if axis == "X" else B_m) / 2.0
    cara_alta = wall_offset_m + section_thickness_m / 2.0
    cara_baja = wall_offset_m - section_thickness_m / 2.0
    lados = (
        ("lado +", cara_alta, cara_alta, medio_ancho, cara_alta + d_m, medio_ancho),
        ("lado −", cara_baja, -medio_ancho, cara_baja, -medio_ancho, cara_baja - d_m),
    )
    mejor_M = (0.0, None, "sin voladizo", 0.0, 0.0)
    mejor_V = (0.0, None)
    for nombre, Pu, ex, ey in combos:
        try:
            campo = solve_unilateral_contact(Pu, B_m, L_m, ex, ey)
        except ContactFieldImpossible:
            continue
        for s in (-medio_largo, medio_largo):
            alpha, gamma = _linea(campo, axis, s)
            for rotulo, cara, t0, t1, tv0, tv1 in lados:
                _, Mu = _tramo(alpha, gamma, t0, t1, cara)
                Vu, _ = _tramo(alpha, gamma, tv0, tv1, cara)
                if Mu > mejor_M[0]:
                    mejor_M = (Mu, nombre, rotulo, s, t1 - t0)
                if Vu > mejor_V[0]:
                    mejor_V = (Vu, nombre)
    return PerMeterDemand(
        combo=mejor_M[1], side=mejor_M[2], longitudinal_position_m=mejor_M[3],
        cantilever_section_m=mejor_M[4], Mu_kNm_per_m=mejor_M[0],
        Vu_kN_per_m=mejor_V[0], Vu_combo=mejor_V[1],
    )


STRIP_AS_COMBINED_NOTE = (
    "M2 (decisión del proyectista, 2026-11-23): ninguna corrida sobrevivió y alguna se descartó por L ≤ 10B. "
    "E.050 art. 23.3 clasifica esa forma como zapata, no como cimentación continua: se verifica como ZAPATA "
    "COMBINADA bajo el muro, con el MISMO modelo de la corrida (transversal por metro con la presión pico bajo el "
    "muro, sección del muro, nudos como cargas sin sección). Las cargas no se mueven; cambia la clasificación y la "
    "proporción exigida (L/B ≤ 10)."
)


def strip_as_combined_trace_entry(declaration: StripDeclaration) -> CalculationTraceEntry:
    return CalculationTraceEntry(
        id="strip_as_combined",
        description=f"Zapata combinada bajo el muro {declaration.wall_label} (la corrida no cabe en E.050 5.17)",
        equation_symbolic="sin corrida aceptada con L > 10B → combinada bajo muro con L/B ≤ 10 (E.050 art. 23.3)",
        equation_substituted="mismo modelo bajo muro; rótulo y proporción de la combinada",
        result_value=1.0, result_unit="—",
        hypotheses=[STRIP_AS_COMBINED_NOTE],
        code_name="E.050", code_reference="art. 23.3 y 5.17",
        status=CheckStatus.INFO,
    )


def winkler_stiffness_trace_entry(declaration: StripDeclaration, k_s_kNm3: float, EI_kNm2: float) -> CalculationTraceEntry:
    """M4-3 (decisión del proyectista, 2026-11-23): el análisis de Winkler con el k_s declarado responde §15.2.6."""
    return CalculationTraceEntry(
        id="strip_rigid_body",
        description="Rigidez longitudinal: evaluada con el análisis de Winkler (k_s declarado)",
        equation_symbolic="viga sobre resortes, E.060 §15.2.6",
        equation_substituted=f"k_s = {k_s_kNm3:.4g} kN/m³, EI = {EI_kNm2:.4g} kN·m² (Ec de §8.5.2, Ig)",
        result_value=1.0, result_unit="evaluada (1)",
        hypotheses=[
            "M4-3: declarar el análisis de Winkler con su k_s responde la evaluación de rigidez que pide E.060 "
            "§15.2.6, como la declaración de cuerpo rígido. El reparto longitudinal es el de Winkler.",
        ],
        code_name="E.060", code_reference="§15.2.6",
        status=CheckStatus.INFO,
    )


def rigid_body_trace_entry(declaration: StripDeclaration) -> CalculationTraceEntry:
    declarado = declaration.rigid_body == "CUERPO_RIGIDO"
    return CalculationTraceEntry(
        id="strip_rigid_body",
        description="Rigidez longitudinal de la corrida: cuerpo rígido declarado",
        equation_symbolic="declaración del proyectista (E.060 §15.2.6)",
        equation_substituted=(
            "Declarado: muro, sobrecimiento y corrida trabajan como un solo cuerpo; presión a lo "
            "largo por el contacto unilateral de la resultante."
            if declarado else
            "Sin declarar: el reparto a lo largo se calcula como cuerpo rígido, pero esa rigidez no "
            "está demostrada."
        ),
        result_value=1.0 if declarado else 0.0,
        result_unit="declarada (1) o no (0)",
        hypotheses=[
            "D13-3 A (decisión del proyectista): cuerpo rígido DECLARADO, sin Winkler, porque no hay "
            "k_s. E.060 §15.2.6 pide evaluar la conexión según su rigidez y no da método: la "
            "respuesta es del proyectista.",
            "Sin declaración, la corrida queda NO VERIFICADA. Es un dato de proyecto, no un TBD.",
        ],
        code_name="E.060",
        code_reference="§15.2.6",
        status=CheckStatus.INFO if declarado else CheckStatus.NOT_VERIFIED,
    )


def wall_side_development_entry(
    declaration: StripDeclaration, ld_required_m: float, wall_offset_m: float, half_width_m: float,
    cover_m: float, side: str,
) -> CalculationTraceEntry:
    """Desarrollo del acero inferior transversal hacia el lado del muro, E.060 §15.6.2 (L5 A).

    La cara que gobierna es la del voladizo mayor, y ese lado lo verifica el armado. Este es el otro:
    a través del muro y de lo que haya más allá. Con el muro al ras del lindero queda su espesor
    menos el recubrimiento. Sin alcanzar no es FAIL: queda NO VERIFICADO, o INFO si el proyectista
    declara el detalle."""
    t = declaration.wall_thickness_m
    voladizos = (
        half_width_m + wall_offset_m - t / 2.0,  # hacia la menor coordenada
        half_width_m - wall_offset_m - t / 2.0,  # hacia la mayor coordenada
    )
    # `side` nombra el voladizo que gobierna: el del otro lado es el que se cruza con el muro.
    otro = voladizos[0] if side == "lado +" else voladizos[1]
    disponible = max(t + otro - cover_m, 0.0)
    alcanza = ld_required_m <= disponible + 1e-9
    declarado = declaration.wall_side_anchorage_declared
    return CalculationTraceEntry(
        id=f"wall_side_development_{declaration.wall_label}",
        description=f"Desarrollo del acero transversal hacia el lado del muro {declaration.wall_label}",
        equation_symbolic="ld ≤ t + voladizo opuesto − recubrimiento",
        equation_substituted=(
            f"ld = {ld_required_m * 100:.1f} cm | t = {t:.3f} m, voladizo opuesto = {otro:.3f} m, "
            f"recubrimiento = {cover_m:.3f} m -> {disponible * 100:.1f} cm disponibles"
        ),
        result_value=disponible,
        result_unit="m",
        hypotheses=[
            "L5 A (decisión del proyectista): se calcula a través del muro, en barra recta. Si no "
            "alcanza queda NO VERIFICADO, y una declaración de detalle de obra lo deja en INFO bajo su "
            "responsabilidad: el motor no comprueba ese detalle.",
        ] + (["El proyectista declara que un detalle de obra resuelve este desarrollo."] if declarado and not alcanza else []),
        code_name="E.060",
        code_reference="§15.6.2 y §15.6.3",
        status=(
            CheckStatus.PASS if alcanza else CheckStatus.INFO if declarado else CheckStatus.NOT_VERIFIED
        ),
    )


def wall_punching_trace_entry(label: str) -> CalculationTraceEntry:
    return CalculationTraceEntry(
        id=f"punching_{label}",
        description=f"Punzonamiento bajo el muro continuo {label}",
        equation_symbolic="muro continuo → gobierna el cortante como viga",
        equation_substituted=(
            "Sin perímetro: se verifica el cortante transversal por metro (shear_transversal) y las "
            "columnas de la corrida, una por una."
        ),
        result_value=0.0,
        result_unit="—",
        hypotheses=[STRIP_WALL_PUNCHING_NOTE],
        code_name="E.060",
        code_reference="§11.12.1.1 y §11.12.1.2",
        status=CheckStatus.INFO,
    )


def strip_search_ranges(
    positions: list[tuple[float, float]], Df_m: float, width_step_m: float
) -> dict:
    """Rangos de la búsqueda automática. `positions`: (distancia desde el primero, ancho a lo largo).

    HEURÍSTICA DE BÚSQUEDA, declarada en la nota: la longitud es la del muro y sus elementos, al ras
    de sus extremos; el ancho va de lo que exige E.050 art. 23.1 (Df/B ≤ 5) a lo que permite E.050
    5.17 (L > 10B). Cada geometría se verifica igual."""
    inicio = min(p - w / 2.0 for p, w in positions)
    fin = max(p + w / 2.0 for p, w in positions)
    largo = fin - inicio
    ancho_max = largo / 10.0
    pasos_min = max(1, int((Df_m / 5.0 - 1e-9) // width_step_m) + 1)
    pasos_max = int((ancho_max - 1e-9) // width_step_m)
    if pasos_max < pasos_min:
        raise ValueError(
            f"Con L = {largo:.3f} m no hay ancho que cumpla a la vez L > 10B y Df/B ≤ 5 "
            f"(Df = {Df_m:.3f} m): esta línea no es una cimentación continua superficial."
        )
    return {
        "length_min_m": largo, "length_max_m": largo, "length_step_m": max(largo, 0.01),
        "width_min_m": pasos_min * width_step_m, "width_max_m": pasos_max * width_step_m,
        "width_step_m": width_step_m,
        "first_edge_m": -inicio,
    }
