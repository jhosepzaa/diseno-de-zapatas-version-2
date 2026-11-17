"""Campo de presión de DISEÑO: existencia y despegue (Fase 12, P12-9 B y P12-6 B).

Decisiones del proyectista del 2026-11-04 (`docs/fase12_analisis_cimentacion_placas.md` §7,
`docs/fase12_implementacion_placas.md`). Una sola implementación para las tres tipologías:
la aislada y cada zapata de la conectada pasan por `depth_solver.evaluate_candidate`; la
combinada la llama con la RESULTANTE de sus columnas.

QUÉ VERIFICA
============
El campo de diseño es el contacto unilateral de `unilateral_contact` con las cargas
FACTORIZADAS y sin peso propio, el mismo que usan punzonamiento, flexión y cortante.

1. **P12-9 B · resultante factorizada fuera de la huella → FAIL.** Si en alguna combinación
   factorizada la resultante cae fuera de la huella (|ex| ≥ B/2 o |ey| ≥ L/2), o no hay
   compresión (Pu ≤ 0), ninguna distribución de presiones no negativa la equilibra: no existe
   campo de diseño (`ContactFieldImpossible`). Hasta aquí el punzonamiento quedaba NO
   VERIFICADO y la geometría podía presentarse como primera alternativa sin poder llegar
   nunca a conforme. Ahora es un rechazo, como la resultante de servicio fuera de la huella
   del modelo de área efectiva. Típico de la placa con 0,9 CM ± S (ec. 9-5): el sismo entra
   completo —la reducción al 80 % es solo para el suelo, §15.2.5— y la carga vertical es
   pequeña.

2. **P12-6 B · despegue con sismo → NO VERIFICADO (TBD-C16).** E.060 §21.12.2.4: «Cuando los
   efectos sísmicos crean fuerzas de levantamiento en las columnas o en los elementos de
   borde de los muros estructurales, se debe proporcionar refuerzo de flexión en la parte
   superior de la zapata». El motor no diseña ese acero. Cuando el campo de diseño despega
   en una combinación con sismo, la entrada lo dice y queda NO VERIFICADA; es un hueco del
   motor, de modo que lleva `open_tbd`. El despegue es el indicador que se adoptó (P12-6 B);
   la tracción en un elemento de borde de una placa sin despegue de la huella no la ve el
   motor, que recibe solo la resultante (H12-2). Lo dice la hipótesis.

QUÉ NO HACE
===========
No diseña el acero superior (P12-6 A, decisión pendiente) ni cambia el campo: lo consulta.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from engine.foundation.unilateral_contact import ContactFieldImpossible, solve_unilateral_contact
from engine.results.calculation_trace import CalculationTraceEntry
from engine.results.status import CheckStatus

DESIGN_FIELD_TBD = "TBD-C16"

DESIGN_FIELD_DISCARD_REASON = (
    "Resultante factorizada fuera de la huella: no existe campo de presión de diseño."
)

# Regímenes del campo, en el vocabulario de `unilateral_contact`.
CONTACTO_TOTAL = "CONTACTO_TOTAL"
DESPEGUE = "DESPEGUE"
IMPOSIBLE = "IMPOSIBLE"
# E6 (2026-11-13): la columna tira hacia arriba (Pu ≤ 0) y el peso factorizado de la zapata y del relleno la
# equilibra con el suelo en contacto. Sin factor de CM para ese peso (modo directo), no se puede juzgar.
CONTRAPESO = "CONTRAPESO"
CONTRAPESO_SIN_FACTOR = "CONTRAPESO_SIN_FACTOR"

TIED_COUNTERWEIGHT_NOTE = (
    "E12 (decisión del proyectista, 2026-11-16), zapata atada por vigas: en una combinación la carga corregida sin el "
    "peso tiene la resultante fuera "
    "de la huella, porque las vigas le entregan momento con poca carga vertical. Con el peso factorizado el suelo "
    "sigue en contacto: se juzga como contrapeso (E6) y esa combinación solo carga la cara superior."
)
COUNTERWEIGHT_HYPOTHESES = [
    "E6 (decisión del proyectista, 2026-11-13): una columna en tracción (Pu ≤ 0 en una factorizada) se resuelve "
    "con ZAPATA DE CONTRAPESO: su peso y el del relleno, como carga muerta (E.020 art. 20.2) y con el factor de CM "
    "de la combinación (0,9 en la ec. 9-5 de E.060 §9.2.3), deben equilibrar la tracción con el suelo en contacto: "
    "Pu + f_CM·W > 0 y la resultante de esa carga total dentro de la huella. El suelo no toma tracción.",
    "En esa combinación la losa trabaja al revés: el peso empuja hacia abajo y la columna tira hacia arriba. No hay "
    "demanda en la cara inferior; la superior la diseña el acero superior con la carga total (P12-14), y E.060 "
    "§21.12.2.4 exige ese acero cuando el levantamiento es sísmico.",
    "Con Pu + f_CM·W ≤ 0 la zapata se arranca entera: la geometría se rechaza; hace falta más peso (zapata más "
    "grande o más profunda) o anclarla (E.050 art. 31.3), que el programa no diseña.",
]

DESIGN_FIELD_HYPOTHESES = [
    "Campo de presión de diseño: contacto unilateral con las cargas FACTORIZADAS y sin peso "
    "propio (engine/foundation/unilateral_contact.py), el mismo de punzonamiento, flexión y "
    "cortante. La reducción del sismo al 80 % no se aplica: es solo para el suelo (E.060 "
    "§15.2.5).",
    "P12-9 B (decisión del proyectista, 2026-11-04): una resultante factorizada fuera de la "
    "huella, o sin compresión, no tiene campo de presión en equilibrio y la geometría se "
    "rechaza. Es criterio del programa sobre una imposibilidad física, no un artículo.",
    "La zapata es rígida bajo el elemento soportado (H12-1).",
]

UPLIFT_HYPOTHESES = [
    "P12-6 B (decisión del proyectista, 2026-11-04): el indicador del levantamiento es el "
    "DESPEGUE del campo de diseño en una combinación con sismo, o la tracción neta del "
    "elemento (Pu ≤ 0), que ya rechaza la verificación del campo.",
    "El motor recibe la resultante del elemento (H12-2): no ve la tracción de un elemento de "
    "borde de una placa cuando la huella no despega.",
    "El refuerzo superior no se diseña (P12-6 A pendiente); §21.12.2.4 exige además que no "
    "sea menor que el de 10.5.",
]


@dataclass(frozen=True)
class DesignFieldCombo:
    """Una combinación factorizada leída por el campo de diseño."""

    name: str
    P_kN: float
    ex_m: float
    ey_m: float
    seismic: bool
    regime: str
    footprint_ratio: float  # max(2|ex|/B, 2|ey|/L): >= 1 es fuera de la huella


@dataclass(frozen=True)
class DesignFieldAssessment:
    B_m: float
    L_m: float
    combos: tuple[DesignFieldCombo, ...]

    @property
    def impossible(self) -> list[DesignFieldCombo]:
        return [c for c in self.combos if c.regime == IMPOSIBLE]

    @property
    def counterweight(self) -> list[DesignFieldCombo]:
        return [c for c in self.combos if c.regime in (CONTRAPESO, CONTRAPESO_SIN_FACTOR)]

    @property
    def seismic_uplift(self) -> list[DesignFieldCombo]:
        """Levantamiento por sismo: el campo despega, o la columna tira hacia arriba (contrapeso)."""
        return [c for c in self.combos if c.seismic and c.regime in (DESPEGUE, CONTRAPESO, CONTRAPESO_SIN_FACTOR)]

    @property
    def has_seismic(self) -> bool:
        return any(c.seismic for c in self.combos)

    @property
    def status(self) -> CheckStatus:
        if self.impossible:
            return CheckStatus.FAIL
        if any(c.regime == CONTRAPESO_SIN_FACTOR for c in self.combos):
            return CheckStatus.NOT_VERIFIED
        return CheckStatus.PASS

    @property
    def uplift_status(self) -> CheckStatus:
        return CheckStatus.NOT_VERIFIED if self.seismic_uplift else CheckStatus.INFO


def assess_design_field(
    combos: Iterable[tuple[str, float, float, float, bool]], B_m: float, L_m: float,
    counterweight: dict | None = None,
) -> DesignFieldAssessment:
    """`combos`: (nombre, Pu, ex, ey, incluye sismo) de cada combinación factorizada.

    ex y ey se miden desde el centroide de la huella, con la carga que produce el campo:
    en la aislada la de la columna; en la combinada la resultante de todas.

    `counterweight` (E6): nombre → (f_CM·W o None, Mx, My) de la carga de la columna respecto del centroide. Con él,
    una Pu ≤ 0 se juzga como zapata de contrapeso; sin él, como antes, no tiene campo."""
    leidas = []
    for name, P, ex, ey, seismic in combos:
        if counterweight is not None and name in counterweight:
            Wu, Mx, My = counterweight[name]
            if Wu is None:
                leidas.append(DesignFieldCombo(name, P, 0.0, 0.0, seismic, CONTRAPESO_SIN_FACTOR, float("inf")))
                continue
            Pt = P + Wu
            ext, eyt = (Mx / Pt, My / Pt) if Pt > 0.0 else (0.0, 0.0)
            ratio = max(2.0 * abs(ext) / B_m, 2.0 * abs(eyt) / L_m) if Pt > 0.0 else float("inf")
            try:
                if Pt <= 0.0:
                    raise ContactFieldImpossible("la zapata se arranca")
                solve_unilateral_contact(Pt, B_m, L_m, ext, eyt)
            except ContactFieldImpossible:
                regime = IMPOSIBLE
            else:
                regime = CONTRAPESO
            leidas.append(DesignFieldCombo(name, P, ext, eyt, seismic, regime, ratio))
            continue
        ratio = max(2.0 * abs(ex) / B_m, 2.0 * abs(ey) / L_m) if P > 0.0 else float("inf")
        try:
            campo = solve_unilateral_contact(P, B_m, L_m, ex, ey)
        except ContactFieldImpossible:
            regime = IMPOSIBLE
        else:
            regime = CONTACTO_TOTAL if campo.full_contact else DESPEGUE
        leidas.append(DesignFieldCombo(name, P, ex, ey, seismic, regime, ratio))
    return DesignFieldAssessment(B_m=B_m, L_m=L_m, combos=tuple(leidas))


def _fmt(c: DesignFieldCombo) -> str:
    if c.regime == CONTRAPESO:
        return (f"{c.name}: Pu = {c.P_kN:.2f} kN (tracción); con el peso factorizado de la zapata y del relleno la "
                f"resultante cae dentro de la huella (máx(2|e|/dim) = {c.footprint_ratio:.4f}) → CONTRAPESO")
    if c.regime == CONTRAPESO_SIN_FACTOR:
        return f"{c.name}: Pu = {c.P_kN:.2f} kN (tracción) y sin factor de CM para el peso propio: no se puede juzgar"
    if c.P_kN <= 0.0:
        return f"{c.name}: Pu = {c.P_kN:.2f} kN ≤ 0, sin compresión" + (
            " ni peso que la equilibre: la zapata se arranca" if c.footprint_ratio == float("inf") else
            f"; con el peso, la resultante sale de la huella (máx(2|e|/dim) = {c.footprint_ratio:.4f})")
    return (
        f"{c.name}: Pu = {c.P_kN:.2f} kN, ex = {c.ex_m:+.4f} m, ey = {c.ey_m:+.4f} m, "
        f"máx(2|ex|/B, 2|ey|/L) = {c.footprint_ratio:.4f} → {c.regime}"
    )


def design_field_trace_entry(a: DesignFieldAssessment, scope: str | None = None) -> CalculationTraceEntry:
    peor = max(a.combos, key=lambda c: c.footprint_ratio) if a.combos else None
    if a.impossible:
        detalle = "; ".join(_fmt(c) for c in a.impossible)
    elif peor is not None:
        detalle = "Peor combinación: " + _fmt(peor)
    else:
        detalle = "Sin combinaciones factorizadas."
    return CalculationTraceEntry(
        id="design_field",
        scope=scope,
        description="Campo de presión de diseño factorizado: la resultante cae dentro de la huella",
        equation_symbolic="|ex| < B/2 y |ey| < L/2 y Pu > 0 en toda combinación factorizada",
        equation_substituted=f"B = {a.B_m:.3f} m, L = {a.L_m:.3f} m. {detalle}",
        result_value=(min(peor.footprint_ratio, 1e9) if peor is not None else 0.0),
        result_unit="adimensional (e/(dim/2))",
        hypotheses=list(DESIGN_FIELD_HYPOTHESES) + (list(COUNTERWEIGHT_HYPOTHESES) if a.counterweight or any(
            c.P_kN <= 0.0 for c in a.combos) else []) + (
            [TIED_COUNTERWEIGHT_NOTE] if any(c.P_kN > 0.0 for c in a.counterweight) else []),
        governing_combo=(a.impossible[0].name if a.impossible else (peor.name if peor else None)),
        code_name="E.060",
        code_reference="§15.2.3 (solo compresiones sobre el suelo); criterio P12-9 del programa",
        status=a.status,
    )


TOP_DESIGNED_HYPOTHESES = [
    "P12-6 B: el indicador del levantamiento es el DESPEGUE del campo de diseño en una "
    "combinación con sismo, o la tracción neta del elemento (Pu ≤ 0), que ya rechaza la "
    "verificación del campo.",
    "El motor recibe la resultante del elemento (H12-2): no ve la tracción de un elemento de "
    "borde de una placa cuando la huella no despega.",
    "P12-6 A (decisiones P12-14 a P12-19, 2026-11-05): el refuerzo superior lo diseña el motor "
    "(entradas top_reinforcement_x y top_reinforcement_y); con levantamiento sísmico no es "
    "menor que el mínimo de 10.5. TBD-C16 cerrado.",
]


def uplift_trace_entry(
    a: DesignFieldAssessment, scope: str | None = None, top=None
) -> CalculationTraceEntry | None:
    """§21.12.2.4. Solo cuando hay combinaciones con sismo: fuera de ellas no rige el 21.12.

    `top` es el resultado del acero superior (P12-6 A): cualquier objeto con `status` y
    `summary` (`TopReinforcementResult` en la aislada y la conectada; el resumen de las dos
    direcciones en la combinada). Con él, el levantamiento
    queda verificado por el diseño de ese acero y no hay TBD; sin él —tipologías que aún no lo
    diseñan—, la entrada sigue NO VERIFICADA con TBD-C16."""
    if not a.has_seismic:
        return None
    despegan = a.seismic_uplift
    if top is not None:
        if despegan:
            texto = (
                "Levantamiento sísmico (el campo de diseño despega o la columna tira: contrapeso, E6) en "
                + ", ".join(c.name for c in despegan) + ". Refuerzo superior diseñado — "
                + top.summary
            )
            estado = top.status
        else:
            texto = (
                "Ninguna combinación con sismo despega el campo de diseño: el motor no detecta "
                "levantamiento (ver hipótesis sobre los elementos de borde)."
            )
            estado = CheckStatus.INFO
        return CalculationTraceEntry(
            id="uplift_top_steel",
            scope=scope,
            description="Refuerzo superior por levantamiento sísmico (E.060 §21.12.2.4)",
            equation_symbolic="despegue del campo de diseño en combinación con sismo → refuerzo superior ≥ mínimo de 10.5",
            equation_substituted=texto,
            result_value=float(len(despegan)),
            result_unit="combinaciones con despegue",
            hypotheses=list(TOP_DESIGNED_HYPOTHESES),
            governing_combo=despegan[0].name if despegan else None,
            code_name="E.060",
            code_reference="§21.12.2.4; §10.5",
            status=estado,
        )
    if despegan:
        texto = (
            "El campo de diseño despega en " + ", ".join(c.name for c in despegan)
            + ": hay levantamiento por efecto sísmico y el refuerzo superior de la zapata "
            "no está diseñado por el motor."
        )
    else:
        texto = (
            "Ninguna combinación con sismo despega el campo de diseño: el motor no detecta "
            "levantamiento (ver hipótesis sobre los elementos de borde)."
        )
    return CalculationTraceEntry(
        id="uplift_top_steel",
        scope=scope,
        description="Refuerzo superior por levantamiento sísmico (E.060 §21.12.2.4)",
        equation_symbolic="despegue del campo de diseño en combinación con sismo → refuerzo superior",
        equation_substituted=texto,
        result_value=float(len(despegan)),
        result_unit="combinaciones con despegue",
        hypotheses=list(UPLIFT_HYPOTHESES),
        governing_combo=despegan[0].name if despegan else None,
        code_name="E.060",
        code_reference="§21.12.2.4; §10.5",
        status=a.uplift_status,
        open_tbd=DESIGN_FIELD_TBD if despegan else None,
    )
