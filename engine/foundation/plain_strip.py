"""Cimiento corrido de concreto simple o ciclópeo bajo un tramo de muro (Fase 14, decisión E5, 2026-11-13).

Es el «cimiento corrido» del PDF de la sesión 17 bajo los muros portantes, entre las zapatas de las columnas
(`docs/fase14_cimentacion_como_sesion17.md`). Decisiones que lo gobiernan:
- E5 A (2026-11-13): un tramo de muro entre zapatas se resuelve como cimiento corrido de concreto simple o
  ciclópeo aunque L/B ≤ 10. E.060 §22.10.2.1 admite el ciclópeo en «cimientos corridos». La regla L > 10B de
  D13-1 sigue valiendo para la corrida ARMADA.
- C2 y D13-5 a: el concreto simple o ciclópeo solo bajo muros, sin columnas de pórtico (E.060 §22.2.3): el tramo
  solo recibe los nudos del muro; las columnas tienen su zapata.
- C1: con levantamiento sísmico (el campo de diseño despega en una combinación con sismo) es FAIL: E.060
  §21.12.2.4 exige refuerzo superior, y §22.4.3 manda diseñarlo entonces como concreto armado.
- C3: cortante como viga (§22.7.6.2 a), con la sección crítica a h del borde de la carga, desde la cara del muro
  (§22.7.6.1), con h − 50 mm por estar vaciado contra el suelo (§22.4.8).
- D13-3 A: el reparto a lo largo es el de un cuerpo rígido, declarado por el proyectista; sin declaración, NO
  VERIFICADO sin `open_tbd` (dato del proyecto).

RESISTENCIAS (E.060 cap. 22, leídas en `docs/normativa/texto/e.060-concreto-armado-sencico.txt` y confirmadas en
el PDF, pág. 186 para §22.10.2.3)
- Flexión (22-2), controla la tracción: φMn = φ·0,42·λ·√f'c·Sm, con Sm = b·h_ef²/6 por metro.
- Cortante como viga (22-9): φVn = φ·0,11·λ·√f'c·b·h_ef.
- Aplastamiento (22-12): φBn = φ·0,85·f'c·A1, sin el factor √(A2/A1): el muro ocupa todo el largo del tramo y la
  superficie de apoyo no es «más ancha en todos los lados» (§22.5.5).
- h_ef = h − 50 mm (§22.4.8). Espesor mínimo 300 mm (§22.7.4).
- φ = 0,65 en concreto simple (§22.4.2, §9.3.2.8); en ciclópeo φ = 0,5 y f'c de diseño ≤ 10 MPa (§22.10.2.3),
  con la matriz de f'c ≥ 14 MPa (§22.10.1 a). λ = 1 (concreto de peso normal; el liviano no está implementado).
- Sección crítica de flexión: en el punto medio entre el eje y el borde de un muro de albañilería (§22.7.5 b), en
  la cara de uno de concreto (§22.7.5 a).
- El cortante en dos direcciones (§22.7.6.2 b) no aplica: el tramo no recibe cargas concentradas.

CAMPO DE DISEÑO: el de siempre (`unilateral_contact`), con las factorizadas sin peso propio, y la demanda por metro
de la corrida armada (`strip_footing.per_meter_transverse_demand`): presión pico a lo largo, exacta.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from engine.codes.peru.e050_soils import check_shallow_foundation, check_shape_ratio
from engine.domain.loads import LoadCaseSet, LoadCombination, LoadComposition
from engine.domain.soil import SoilProfile
from engine.foundation.depth_solver import effective_qadm, soil_actions
from engine.foundation.self_weight import compute_self_weight, surcharge_applies, surface_surcharge_kN
from engine.foundation.strip_footing import _linea, _tramo, per_meter_transverse_demand
from engine.foundation.unilateral_contact import ContactFieldImpossible, solve_unilateral_contact
from engine.results.calculation_trace import CalculationTrace, CalculationTraceEntry
from engine.results.status import CheckStatus
from engine.soil.foundation_depth import check_foundation_depth
from engine.soil.stability import check_stability

H_EF_REDUCTION_M = 0.050          # §22.4.8
MIN_THICKNESS_M = 0.300           # §22.7.4
PHI_SIMPLE = 0.65                 # §22.4.2 y §9.3.2.8
PHI_CICLOPEO = 0.50               # §22.10.2.3
MAX_FC_CICLOPEO_MPA = 10.0        # §22.10.2.3
MIN_FC_SIMPLE_MPA = 14.0          # §22.2.5 y §22.10.1 a (matriz del ciclópeo)
# Los límites admiten el redondeo declarado de las unidades (6 cifras, error relativo ≤ 5·10⁻⁶, CLAUDE.md §9 bis):
# 14 MPa escritos en kgf/cm² vuelven como 13,99998 MPa y siguen siendo 14.
_TOL_REL = 1e-5

E5_NOTE = (
    "E5 A (decisión del proyectista, 2026-11-13): el tramo de muro entre zapatas se resuelve como cimiento corrido "
    "de concreto simple o ciclópeo aunque L/B ≤ 10. E.060 §22.10.2.1 admite el ciclópeo en «cimientos corridos»; "
    "la clasificación de E.050 art. 23.3 (L > 10B, continua) sigue rigiendo la corrida ARMADA (D13-1)."
)
RIGID_NOTE = (
    "D13-3 A: el reparto a lo largo del tramo es el de un cuerpo rígido, que el proyectista declara. Sin ella el "
    "reparto queda NO VERIFICADO: es un dato del proyecto, no un pendiente del motor."
)
PER_METER_NOTE = (
    "Diseño por metro con la presión pico a lo largo del tramo, del campo de diseño de siempre (contacto unilateral, "
    "factorizadas sin peso propio), como la corrida armada."
)
LAMBDA_NOTE = "λ = 1: concreto de peso normal. El concreto liviano (λ < 1, §8.6) no está implementado."


class WallNode(BaseModel):
    """Un nudo del muro en el tramo (una reacción de ETABS), en su posición a lo largo del tramo."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    label: str = Field(..., min_length=1)
    along_m: float
    loads: LoadCaseSet


class PlainConcrete(BaseModel):
    kind: Literal["SIMPLE", "CICLOPEO"]
    fc_design_MPa: float = Field(..., gt=0, description="El de DISEÑO; en ciclópeo, ≤ 10 MPa (§22.10.2.3)")
    fc_matrix_MPa: float | None = Field(default=None, gt=0, description="Solo ciclópeo: la matriz, ≥ 14 MPa (§22.10.1 a)")
    unit_weight_kNm3: float = Field(default=23.0, gt=0, description="Peso unitario del concreto del cimiento")

    @model_validator(mode="after")
    def _limites(self) -> "PlainConcrete":
        if self.kind == "CICLOPEO":
            if self.fc_design_MPa > MAX_FC_CICLOPEO_MPA * (1 + _TOL_REL):
                raise ValueError(f"Concreto ciclópeo: el f'c de diseño no puede pasar de {MAX_FC_CICLOPEO_MPA:g} MPa "
                                 "(E.060 §22.10.2.3).")
            if self.fc_matrix_MPa is None or self.fc_matrix_MPa < MIN_FC_SIMPLE_MPA * (1 - _TOL_REL):
                raise ValueError(f"Concreto ciclópeo: declare el f'c de la matriz, no menor de {MIN_FC_SIMPLE_MPA:g} MPa "
                                 "(E.060 §22.10.1 a).")
        elif self.fc_design_MPa < MIN_FC_SIMPLE_MPA * (1 - _TOL_REL):
            raise ValueError(f"Concreto simple: f'c no menor de {MIN_FC_SIMPLE_MPA:g} MPa (E.060 §22.2.5).")
        return self

    @property
    def phi(self) -> float:
        return PHI_CICLOPEO if self.kind == "CICLOPEO" else PHI_SIMPLE


class PlainStripLayout(BaseModel):
    """El tramo: de `start_m` a `end_m` a lo largo de `axis`, con el muro centrado en `across_m`."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    label: str = Field(..., min_length=1)
    axis: Literal["X", "Y"]
    start_m: float
    end_m: float
    across_m: float = 0.0
    wall_thickness_m: float = Field(..., gt=0)
    wall_type: Literal["MURO_ALBANILERIA", "MURO_CONCRETO"] = "MURO_ALBANILERIA"
    nodes: list[WallNode] = Field(..., min_length=1)
    rigid_body_declared: bool = False

    @model_validator(mode="after")
    def _coherente(self) -> "PlainStripLayout":
        if self.end_m <= self.start_m:
            raise ValueError(f"Tramo {self.label}: el fin debe estar después del inicio.")
        fuera = [n.label for n in self.nodes if not (self.start_m - 1e-9 <= n.along_m <= self.end_m + 1e-9)]
        if fuera:
            raise ValueError(f"Tramo {self.label}: nudos fuera del tramo: {fuera}.")
        nombres = [sorted(c.name for c in n.loads.service) + ["|"] + sorted(c.name for c in n.loads.factored)
                   for n in self.nodes]
        if any(x != nombres[0] for x in nombres[1:]):
            raise ValueError(f"Tramo {self.label}: todos los nudos deben traer las mismas combinaciones.")
        return self

    @property
    def length_m(self) -> float:
        return self.end_m - self.start_m

    @property
    def center_m(self) -> float:
        return 0.5 * (self.start_m + self.end_m)


@dataclass(frozen=True)
class PlainStripResult:
    layout: PlainStripLayout
    B_m: float
    h_m: float
    trace: CalculationTrace
    overall_status: CheckStatus
    discard_reasons: list[str]
    concrete_volume_m3: float
    Mu_kNm_per_m: float
    phiMn_kNm_per_m: float
    Vu_kN_per_m: float
    phiVn_kN_per_m: float


def _M_largo(c, axis: str) -> float:
    return c.Mx_kNm if axis == "X" else c.My_kNm


def _M_tr(c, axis: str) -> float:
    return c.My_kNm if axis == "X" else c.Mx_kNm


def resultant_combos(layout: PlainStripLayout) -> LoadCaseSet:
    """La resultante de los nudos en el centro del tramo, por combinación, con su composición (si la hay).

    M a lo largo = Σ (M_i + P_i·(s_i − s_c)); lo demás se suma. En la composición cada componente lleva su término
    P·(s_i − s_c): así la reducción sísmica del 80 % (`soil_actions`) actúa sobre la resultante entera."""
    eje = layout.axis
    salida = {"service": [], "factored": []}
    for grupo in ("service", "factored"):
        for base in getattr(layout.nodes[0].loads, grupo):
            combos = [(n, next(c for c in getattr(n.loads, grupo) if c.name == base.name)) for n in layout.nodes]
            P = sum(c.P_kN for _, c in combos)
            ML = sum(_M_largo(c, eje) + c.P_kN * (n.along_m - layout.center_m) for n, c in combos)
            MT = sum(_M_tr(c, eje) for _, c in combos)
            comp = None
            if all(c.composition is not None for _, c in combos):
                comps = []
                for n, c in combos:
                    d = n.along_m - layout.center_m
                    for g in c.composition.components:
                        ml = _M_largo(g, eje) + g.P_kN * d
                        comps.append(g.model_copy(update={"Mx_kNm": ml if eje == "X" else g.Mx_kNm,
                                                          "My_kNm": g.My_kNm if eje == "X" else ml}))
                comp = LoadComposition(components=comps, dead_load_factor=combos[0][1].composition.dead_load_factor,
                                       redistributed=True)
            salida[grupo].append(base.model_copy(update={
                "P_kN": P, "Mx_kNm": ML if eje == "X" else MT, "My_kNm": MT if eje == "X" else ML,
                "Hx_kN": sum(c.Hx_kN for _, c in combos), "Hy_kN": sum(c.Hy_kN for _, c in combos),
                "composition": comp,
                "description": f"Resultante de los {len(combos)} nudos del tramo {layout.label} en su centro",
            }))
    return LoadCaseSet(service=salida["service"], factored=salida["factored"])


def _entrada(**kw) -> CalculationTraceEntry:
    kw.setdefault("code_name", "E.060")
    return CalculationTraceEntry(**kw)


def solve_plain_strip(layout: PlainStripLayout, B_m: float, h_m: float, *, soil: SoilProfile,
                      concrete: PlainConcrete, contact_model) -> PlainStripResult:
    """Verifica el tramo con ancho `B_m` y espesor `h_m` (ver el encabezado)."""
    eje = layout.axis
    L = layout.length_m
    t = layout.wall_thickness_m
    if B_m < t - 1e-9:
        raise ValueError(f"Tramo {layout.label}: el ancho {B_m:.2f} m es menor que el espesor del muro {t:.2f} m.")
    Bx, Ly = (L, B_m) if eje == "X" else (B_m, L)
    h_ef = h_m - H_EF_REDUCTION_M
    fc = concrete.fc_design_MPa
    phi = concrete.phi
    raiz = math.sqrt(fc) * 1000.0      # √f'c en MPa → kPa
    traza = CalculationTrace()
    motivos: list[str] = []
    res = resultant_combos(layout)
    W = compute_self_weight(B_m=Bx, L_m=Ly, h_m=h_m, Df_m=soil.Df_m,
                            concrete_unit_weight_kNm3=concrete.unit_weight_kNm3,
                            soil_unit_weight_kNm3=soil.gamma_kNm3).W_total_kN
    material = ("concreto ciclópeo (φ = 0,5 y f'c de diseño ≤ 10 MPa, §22.10.2.3; matriz "
                f"f'c = {concrete.fc_matrix_MPa:g} MPa ≥ 14, §22.10.1 a)" if concrete.kind == "CICLOPEO"
                else "concreto simple (φ = 0,65, §22.4.2)")

    # --- Alcance y declaraciones ----------------------------------------------------------------------
    forma = check_shape_ratio(Bx, Ly)
    traza.add(_entrada(
        id="shape_ratio", description=f"Proporción en planta del tramo {layout.label}",
        equation_symbolic="L/B (E.050 art. 23.3 clasifica; E5 admite el corrido simple entre zapatas)",
        equation_substituted=forma.equation_substituted,
        result_value=forma.ratio, result_unit="—",
        hypotheses=[E5_NOTE, ("L/B ≤ 10: por E.050 la forma es de zapata; E5 la admite como cimiento corrido simple."
                              if forma.ok else "L/B > 10: E.050 la clasifica como cimentación continua.")],
        code_name="E.050", code_reference="E.050 art. 23.3; E.060 §22.10.2.1", status=CheckStatus.INFO,
    ))
    traza.add(_entrada(
        id="strip_rigid_body", description=f"Reparto a lo largo del tramo {layout.label}",
        equation_symbolic="Cuerpo rígido declarado por el proyectista (D13-3 A)",
        equation_substituted="Declarado." if layout.rigid_body_declared else "Sin declarar.",
        result_value=0.0, result_unit="—", hypotheses=[RIGID_NOTE],
        code_name="N/A (hipótesis de modelación)", code_reference="D13-3 A del proyectista",
        status=CheckStatus.INFO if layout.rigid_body_declared else CheckStatus.NOT_VERIFIED,
    ))
    fd = check_foundation_depth(soil.Df_m, soil.founded_on_rock)
    traza.add(_entrada(
        id="foundation_depth", description="Profundidad mínima de cimentación",
        equation_symbolic="Df >= 0,80 m (salvo cimentación sobre roca)", equation_substituted=fd.equation_substituted,
        result_value=fd.Df_m, result_unit="m", hypotheses=fd.hypotheses, code_name="E.050",
        code_reference=fd.code_reference, status=fd.status,
    ))
    if fd.status is CheckStatus.FAIL:
        motivos.append(fd.message)
    sup = check_shallow_foundation(soil.Df_m, Bx, Ly)
    traza.add(_entrada(
        id="shallow_foundation", description="Cimentación superficial", equation_symbolic="Df/B <= 5, B el lado menor",
        equation_substituted=sup.equation_substituted, result_value=sup.ratio, result_unit="—",
        hypotheses=["B es el lado menor en planta: el ancho del cimiento."], code_name="E.050",
        code_reference=sup.code_reference, status=CheckStatus.PASS if sup.ok else CheckStatus.FAIL,
    ))
    if not sup.ok:
        motivos.append(f"Df/B = {sup.ratio:.2f} > {sup.limit:.0f}: E.050 art. 23.1 la define como cimentación PROFUNDA.")
    est_h = CheckStatus.PASS if h_m >= MIN_THICKNESS_M - 1e-9 else CheckStatus.FAIL
    traza.add(_entrada(
        id="min_depth", description="Espesor mínimo de la zapata de concreto simple",
        equation_symbolic="h >= 300 mm", equation_substituted=f"h = {h_m * 1000:.0f} mm",
        result_value=h_m, result_unit="m",
        hypotheses=["E.060 §22.7.4 remite a §22.4.8: el mínimo es sobre el espesor real; las resistencias usan h − 50 mm."],
        code_reference="E.060 §22.7.4", status=est_h,
    ))
    if est_h is CheckStatus.FAIL:
        motivos.append("Espesor menor que 300 mm (E.060 §22.7.4).")

    # --- Presión de contacto (servicio) -----------------------------------------------------------------
    peor = None
    for c in res.service:
        hip: list[str] = []
        P, Mx, My = soil_actions(c, soil, hip)
        sc = surface_surcharge_kN(Bx, Ly, soil.surcharge_kPa) if surcharge_applies(
            c.includes_seismic_loads, c.includes_wind_loads) else 0.0
        Q = P + W + sc
        if Q <= 0.0:
            peor = (float("inf"), c.name, None, hip, "Carga total de servicio nula o negativa.")
            break
        r = contact_model.compute(Bx, Ly, Q, Mx / Q, My / Q)
        qadm = effective_qadm(soil, c, hip)
        razon = r.qmax_kPa / qadm if r.usable else float("inf")
        if peor is None or razon > peor[0]:
            peor = (razon, c.name, r, hip, None)
    razon, nombre, r, hip, error = peor
    if error or r is None or not r.usable:
        est_p = CheckStatus.FAIL
        texto = error or "La resultante de servicio sale del núcleo central (E.060 §15.2.3)."
    elif razon > 1.0 + 1e-9:
        est_p, texto = CheckStatus.FAIL, f"q_max = {r.qmax_kPa:.1f} kPa supera la admisible."
    elif r.uses_effective_area and r.effective_area_governs and not r.qadm_declared_for_effective_area:
        est_p, texto = CheckStatus.NOT_VERIFIED, "Cumple con el área efectiva, pero qadm no se declaró para B'×L'."
    else:
        est_p, texto = CheckStatus.PASS, "Cumple."
    traza.add(_entrada(
        id="contact_pressure", description=f"Presión de contacto del tramo {layout.label}",
        equation_symbolic="q = Q/A·(1 ± 6e_L/L ± 6e_B/B), Q = P + W (+ s/c sin sismo ni viento)",
        equation_substituted=(r.equation_substituted if r is not None else texto), result_value=razon if math.isfinite(razon) else 0.0,
        result_unit="q_max/q_adm", hypotheses=[texto, RIGID_NOTE, *hip], governing_combo=nombre,
        code_name="E.050", code_reference="E.050 art. 28; E.060 §15.2 y §22.7.2", status=est_p,
    ))
    if est_p is CheckStatus.FAIL:
        motivos.append(f"Presión de contacto no cumple ({texto})")

    # --- Campo de diseño (factorizadas, sin peso propio) y levantamiento sísmico (C1) --------------------
    combos_diseno, sin_campo, levantamiento = [], [], []
    for c in res.factored:
        if c.P_kN <= 0.0:
            sin_campo.append(f"«{c.name}»: Pu = {c.P_kN:.1f} kN")
            continue
        ex, ey = c.Mx_kNm / c.P_kN, c.My_kNm / c.P_kN
        try:
            campo = solve_unilateral_contact(c.P_kN, Bx, Ly, ex, ey)
        except ContactFieldImpossible:
            sin_campo.append(f"«{c.name}»: resultante fuera de la huella")
            continue
        if not campo.full_contact and c.includes_seismic_loads:
            levantamiento.append(c.name)
        combos_diseno.append((c.name, c.P_kN, ex, ey, campo))
    est_c = CheckStatus.FAIL if sin_campo else CheckStatus.PASS
    traza.add(_entrada(
        id="design_field", description="Campo de presión de diseño dentro de la huella",
        equation_symbolic="Pu > 0 y resultante factorizada dentro de la huella",
        equation_substituted="; ".join(sin_campo) or "Todas las factorizadas tienen campo.",
        result_value=float(len(sin_campo)), result_unit="combinaciones sin campo", hypotheses=[PER_METER_NOTE],
        code_reference="E.060 §15.2.3 (P12-9)", status=est_c,
    ))
    if sin_campo:
        motivos.append("Sin campo de diseño en " + "; ".join(sin_campo) + ".")
    est_l = CheckStatus.FAIL if levantamiento else CheckStatus.PASS
    traza.add(_entrada(
        id="uplift_top_steel", description="Levantamiento sísmico en el concreto simple",
        equation_symbolic="Con despegue en una combinación con sismo hace falta refuerzo superior",
        equation_substituted=("Despega en " + ", ".join(f"«{n}»" for n in levantamiento)) if levantamiento
        else "Ninguna combinación con sismo despega.",
        result_value=float(len(levantamiento)), result_unit="combinaciones",
        hypotheses=["C1 (decisión del proyectista, 2026-11-07): el concreto simple no puede llevar el refuerzo superior "
                    "de §21.12.2.4; §22.4.3 manda entonces diseñar el elemento como concreto armado."],
        code_reference="E.060 §21.12.2.4 y §22.4.3", status=est_l,
    ))
    if levantamiento:
        motivos.append("Levantamiento sísmico: el corrido de concreto simple no puede llevar refuerzo superior "
                       "(E.060 §21.12.2.4, §22.4.3).")

    # --- Flexión, cortante y aplastamiento por metro ---------------------------------------------------
    tuplas = [(n, P, ex, ey) for n, P, ex, ey, _ in combos_diseno]
    seccion_M = t / 2.0 if layout.wall_type == "MURO_ALBANILERIA" else t
    dem_M = per_meter_transverse_demand(tuplas, Bx, Ly, eje, 0.0, seccion_M, h_ef)
    dem_V = per_meter_transverse_demand(tuplas, Bx, Ly, eje, 0.0, t, h_ef)
    Sm = 1.0 * h_ef**2 / 6.0
    phiMn = phi * 0.42 * raiz * Sm
    phiVn = phi * 0.11 * raiz * 1.0 * h_ef
    voladizo = (B_m - t) / 2.0
    critica = ("en el punto medio entre el eje y el borde del muro de albañilería (§22.7.5 b)"
               if layout.wall_type == "MURO_ALBANILERIA" else "en la cara del muro (§22.7.5 a)")
    nota_voladizo = (f"Voladizo (B − t)/2 = {voladizo:.3f} m frente a h/2 = {h_m / 2:.3f} m: §22.10.2.2 "
                     + ("pide verificar flexión y corte." if voladizo > h_m / 2 else "no lo exige; se verifica igual."))
    est_m = CheckStatus.PASS if dem_M.Mu_kNm_per_m <= phiMn + 1e-9 else CheckStatus.FAIL
    traza.add(_entrada(
        id="plain_flexure", description=f"Flexión del concreto simple, por metro, sección crítica {critica}",
        equation_symbolic="Mu ≤ φ·0,42·λ·√f'c·Sm, Sm = b·(h − 50 mm)²/6",
        equation_substituted=(f"Mu = {dem_M.Mu_kNm_per_m:.2f} kN·m/m ≤ φMn = {phi}·0,42·1·√{fc:g}·"
                              f"1,0·{h_ef:.3f}²/6 = {phiMn:.2f} kN·m/m"),
        result_value=dem_M.Mu_kNm_per_m / phiMn if phiMn > 0 else float("inf"), result_unit="Mu/φMn",
        hypotheses=[material, PER_METER_NOTE, LAMBDA_NOTE, nota_voladizo], governing_combo=dem_M.combo,
        code_reference="E.060 §22.5.1 ec. (22-2), §22.4.8, §22.7.5", status=est_m,
    ))
    if est_m is CheckStatus.FAIL:
        motivos.append("Flexión del concreto simple no cumple.")
    est_v = CheckStatus.PASS if dem_V.Vu_kN_per_m <= phiVn + 1e-9 else CheckStatus.FAIL
    traza.add(_entrada(
        id="plain_shear", description="Cortante como viga del concreto simple, por metro",
        equation_symbolic="Vu ≤ φ·0,11·λ·√f'c·b·(h − 50 mm), sección a (h − 50 mm) de la cara del muro",
        equation_substituted=(f"Vu = {dem_V.Vu_kN_per_m:.2f} kN/m ≤ φVn = {phi}·0,11·1·√{fc:g}·1,0·{h_ef:.3f} = "
                              f"{phiVn:.2f} kN/m"),
        result_value=dem_V.Vu_kN_per_m / phiVn if phiVn > 0 else float("inf"), result_unit="Vu/φVn",
        hypotheses=[material, PER_METER_NOTE, LAMBDA_NOTE,
                    "C3 (2026-11-07): la sección crítica se ubica a h − 50 mm de la cara del muro. Lectura adoptada: el "
                    "h de §22.7.6.2 a es el de §22.4.8, el mismo con que se calcula la resistencia.",
                    "El cortante en dos direcciones (§22.7.6.2 b) no aplica: el tramo no recibe cargas concentradas."],
        governing_combo=dem_V.Vu_combo, code_reference="E.060 §22.5.4 ec. (22-9), §22.7.6, §22.4.8", status=est_v,
    ))
    if est_v is CheckStatus.FAIL:
        motivos.append("Cortante del concreto simple no cumple.")
    Bu = 0.0
    medio = (Ly if eje == "X" else Bx) / 2.0
    largo = (Bx if eje == "X" else Ly) / 2.0
    for n, P, ex, ey, campo in combos_diseno:
        for s in (-largo, largo):
            a, g = _linea(campo, eje, s)
            Bu = max(Bu, _tramo(a, g, -medio, medio, -medio)[0])
    phiBn = phi * 0.85 * fc * 1000.0 * t * 1.0
    est_b = CheckStatus.PASS if Bu <= phiBn + 1e-9 else CheckStatus.FAIL
    traza.add(_entrada(
        id="plain_bearing", description="Aplastamiento del muro sobre el cimiento, por metro",
        equation_symbolic="Bu ≤ φ·0,85·f'c·A1, A1 = t·1 m (sin el factor √(A2/A1))",
        equation_substituted=f"Bu = {Bu:.2f} kN/m ≤ φBn = {phi}·0,85·{fc:g}·1000·{t:.3f} = {phiBn:.2f} kN/m",
        result_value=Bu / phiBn if phiBn > 0 else float("inf"), result_unit="Bu/φBn",
        hypotheses=[material, "Bu = la reacción del suelo por metro en la línea más cargada: por equilibrio, la carga "
                              "del muro por metro allí.",
                    "Sin √(A2/A1): el muro ocupa todo el largo del tramo; la superficie no es más ancha en todos los lados."],
        code_reference="E.060 §22.5.5 ec. (22-12), §22.7.8", status=est_b,
    ))
    if est_b is CheckStatus.FAIL:
        motivos.append("Aplastamiento no cumple.")

    # --- Estabilidad, la misma de las demás tipologías ---------------------------------------------------
    est = check_stability(res, soil, W, Bx, Ly, h_m)
    for cid, r_e, rotulo in (("sliding", est.sliding, "Deslizamiento"), ("overturning_x", est.overturning_x, "Volcamiento eje X"),
                             ("overturning_y", est.overturning_y, "Volcamiento eje Y")):
        traza.add(_entrada(
            id=cid, description=f"Estabilidad — {rotulo}",
            equation_symbolic="FS = (μ·N + c·A) / H" if cid == "sliding" else "FS = M_estabilizador / M_volcador",
            equation_substituted=r_e.equation_substituted,
            result_value=r_e.FS_obtained if r_e.FS_obtained is not None else 0.0, result_unit="FS",
            hypotheses=[r_e.message] + ([f"Parámetros faltantes: {', '.join(r_e.missing_parameters)}"]
                                        if r_e.missing_parameters else []),
            governing_combo=r_e.governing_combo, code_name="E.030" if "E.030" in r_e.code_reference else "E.050",
            code_reference=r_e.code_reference, status=r_e.status,
        ))
        if r_e.status is CheckStatus.FAIL:
            motivos.append(f"{rotulo} no cumple.")

    estado = CheckStatus.worst([e.status for e in traza.entries])
    return PlainStripResult(
        layout=layout, B_m=B_m, h_m=h_m, trace=traza, overall_status=estado, discard_reasons=motivos,
        concrete_volume_m3=Bx * Ly * h_m, Mu_kNm_per_m=dem_M.Mu_kNm_per_m, phiMn_kNm_per_m=phiMn,
        Vu_kN_per_m=dem_V.Vu_kN_per_m, phiVn_kN_per_m=phiVn,
    )


class PlainStripSearch(BaseModel):
    B_min_m: float = Field(default=0.40, gt=0)
    B_max_m: float = Field(default=1.50, gt=0)
    B_step_m: float = Field(default=0.05, gt=0)
    h_min_m: float = Field(default=0.30, gt=0)
    h_max_m: float = Field(default=1.00, gt=0)
    h_step_m: float = Field(default=0.10, gt=0)


SEARCH_NOTE = ("Barrido completo de ancho y espesor dentro de los rangos; se elige el de menor volumen que no falla "
               "(el orden común de las tipologías). El ancho no baja del espesor del muro.")


def size_plain_strip(layout: PlainStripLayout, search: PlainStripSearch, **kwargs):
    """(resultado elegido o None, evaluadas, último rechazo). Ver SEARCH_NOTE."""
    def rango(a, b, paso):
        n = int(math.floor((b - a) / paso + 1e-9))
        return [round(a + i * paso, 9) for i in range(n + 1)]

    mejor, evaluadas, ultimo = None, 0, None
    for h in rango(search.h_min_m, search.h_max_m, search.h_step_m):
        for B in rango(max(search.B_min_m, layout.wall_thickness_m), search.B_max_m, search.B_step_m):
            evaluadas += 1
            try:
                r = solve_plain_strip(layout, B, h, **kwargs)
            except ValueError as exc:
                ultimo = str(exc)
                continue
            if r.overall_status is CheckStatus.FAIL:
                ultimo = "; ".join(r.discard_reasons[:3])
                continue
            if mejor is None or r.concrete_volume_m3 < mejor.concrete_volume_m3 - 1e-12:
                mejor = r
            break                       # con este h, un ancho mayor solo añade volumen
    return mejor, evaluadas, ultimo
