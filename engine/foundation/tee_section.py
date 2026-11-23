"""M3 (decisiones del proyectista, 2026-11-23): zapata combinada o corrida con sección T INVERTIDA.

Ala de ancho B (todo el ancho de la zapata) y espesor hf a lo largo de toda la zapata; alma de ancho bw y peralte
total h sobre el eje de los elementos. `docs/analisis_m3_m4_seccion_T_y_winkler.md`.

Qué cambia respecto de la sección rectangular, y por qué:

- **Peso propio**: concreto de la T y relleno sobre el ala a los lados del alma (`self_weight.compute_self_weight_tee`).
- **Flexión longitudinal**: con tracción ABAJO (bajo los elementos) el bloque comprimido está arriba, en el alma:
  rectángulo de ancho bw. Con tracción ARRIBA (entre elementos) comprime el ala: T con ala de ancho B
  (`design_flexure_tee`). E.060 §10.2, bloque rectangular.
- **Cortante longitudinal**: en el alma, Vn = Vc + Vs con estribos y el mínimo de §11.5.6 (M3-4, decisión del
  proyectista: §11.5, no §21.12.3). Sustituye al criterio de concreto solo (C-V) SOLO en la sección T.
- **Transversal**: el ala en voladizo desde la cara del alma, por metro y con la presión pico, como la corrida.
- **E.060 §15.7**: el mínimo de 300 mm se aplica al peralte del ALA (M3-1).
- **Punzonamiento**: con el d total solo si bw ≥ c + d (el perímetro crítico cae entero en el alma); si no, con el d
  del ala (M3-2).

Presión de contacto, estabilidad y campo de diseño no cambian: la huella es la misma.
"""
from __future__ import annotations

import math

from pydantic import BaseModel, Field, field_validator, model_validator

from engine.codes.base import IConcreteCode
from engine.codes.peru.rebar_catalog_peru import rebar_by_designation
from engine.foundation.flexure import FlexureResult, design_flexure
from engine.results.status import CheckStatus

TEE_NOTE = (
    "M3 (decisión del proyectista, 2026-11-23): sección T invertida. Ala de ancho B a todo lo largo y alma de ancho "
    "bw sobre el eje de los elementos. Flexión longitudinal: tracción abajo → bloque comprimido en el alma (ancho "
    "bw); tracción arriba → comprime el ala (T). Cortante longitudinal en el alma con estribos (§11.5). Transversal: "
    "el ala en voladizo desde la cara del alma, por metro."
)
TEE_STIRRUP_NOTE = (
    "Estribo de {barra} de {ramas} ramas: SUPUESTO del programa editable (autorizado por el proyectista como valor, "
    "no como decisión). Cortante del alma por E.060 §11.5 con el mínimo de §11.5.6 (M3-4)."
)


class TeeSection(BaseModel):
    """Geometría de la T de UNA alternativa."""

    web_width_m: float = Field(..., gt=0, description="Ancho del alma bw [m]")
    flange_thickness_m: float = Field(..., gt=0, description="Espesor del ala hf [m]")
    stirrup_designation: str = Field(default='3/8"', description="Estribo del alma (supuesto editable)")
    stirrup_legs: int = Field(default=2, ge=2)

    @field_validator("stirrup_designation")
    @classmethod
    def _del_catalogo(cls, v: str) -> str:
        rebar_by_designation(v)
        return v


class TeeSearch(BaseModel):
    """Rangos de bw y hf que barre la búsqueda (M3-3)."""

    web_width_min_m: float = Field(..., gt=0)
    web_width_max_m: float = Field(..., gt=0)
    web_width_step_m: float = Field(default=0.05, gt=0)
    flange_min_m: float = Field(..., gt=0)
    flange_max_m: float = Field(..., gt=0)
    flange_step_m: float = Field(default=0.05, gt=0)
    stirrup_designation: str = '3/8"'
    stirrup_legs: int = Field(default=2, ge=2)

    @model_validator(mode="after")
    def _rangos(self) -> "TeeSearch":
        if self.web_width_max_m < self.web_width_min_m or self.flange_max_m < self.flange_min_m:
            raise ValueError("Sección T: el máximo de cada rango debe ser mayor o igual que su mínimo.")
        rebar_by_designation(self.stirrup_designation)
        return self

    def options(self, h_m: float, transverse_width_m: float, min_web_m: float) -> list[TeeSection]:
        """Las T posibles para un peralte y un ancho: hf < h, bw < B, y el alma soporta el elemento más ancho."""
        def rango(lo, hi, paso):
            n = int(math.floor((hi - lo) / paso + 1e-9))
            return [round(lo + i * paso, 6) for i in range(n + 1)]

        return [
            TeeSection(web_width_m=bw, flange_thickness_m=hf, stirrup_designation=self.stirrup_designation,
                       stirrup_legs=self.stirrup_legs)
            for bw in rango(self.web_width_min_m, self.web_width_max_m, self.web_width_step_m)
            for hf in rango(self.flange_min_m, self.flange_max_m, self.flange_step_m)
            if hf < h_m - 1e-9 and min_web_m - 1e-9 <= bw < transverse_width_m - 1e-9
        ]


def tee_concrete_volume_m3(longitudinal_m: float, transverse_m: float, h_m: float, tee: TeeSection) -> float:
    return longitudinal_m * (transverse_m * tee.flange_thickness_m + tee.web_width_m * (h_m - tee.flange_thickness_m))


def design_flexure_tee(
    Mu_kNm: float, flange_width_m: float, web_width_m: float, flange_thickness_m: float, h_m: float, d_m: float,
    fc_MPa: float, fy_MPa: float, bar_type: str, code: IConcreteCode, rho_min_fy_MPa: float | None = None,
) -> FlexureResult:
    """Flexión con el ALA comprimida (E.060 §10.2, bloque rectangular 0,85f'c).

    Si el bloque cabe en el ala (a ≤ hf), es un rectángulo de ancho B. Si no, el ala sobresaliente aporta
    Cf = 0,85·f'c·(B − bw)·hf, que equilibra Asf = Cf/fy con Mnf = Cf·(d − hf/2), y el alma resiste el resto como
    rectángulo de ancho bw: As = Asf + As_alma. El As mínimo que devuelve no se usa: lo fija quien llama."""
    rect = design_flexure(Mu_kNm, b_m=flange_width_m, h_m=h_m, d_m=d_m, cantilever_m=0.0, fc_MPa=fc_MPa,
                          fy_MPa=fy_MPa, bar_type=bar_type, code=code, rho_min_fy_MPa=rho_min_fy_MPa)
    if Mu_kNm <= 0 or math.isnan(rect.As_required_m2):
        return rect
    a_mm = rect.As_required_m2 * 1e6 * fy_MPa / (0.85 * fc_MPa * flange_width_m * 1000.0)
    if a_mm <= flange_thickness_m * 1000.0 + 1e-9:
        return rect.model_copy(update={"note": f"Sección T, ala comprimida: a = {a_mm:.1f} mm ≤ hf; rectángulo de "
                                                 f"ancho B. " + rect.note})
    phi = code.phi_factors().flexion
    Cf_N = 0.85 * fc_MPa * (flange_width_m - web_width_m) * 1000.0 * flange_thickness_m * 1000.0
    Asf_m2 = Cf_N / fy_MPa / 1e6
    Mnf_kNm = Cf_N * (d_m * 1000.0 - flange_thickness_m * 1000.0 / 2.0) / 1e6
    alma = design_flexure(max(Mu_kNm - phi * Mnf_kNm, 0.0), b_m=web_width_m, h_m=h_m, d_m=d_m, cantilever_m=0.0,
                          fc_MPa=fc_MPa, fy_MPa=fy_MPa, bar_type=bar_type, code=code, rho_min_fy_MPa=rho_min_fy_MPa)
    if math.isnan(alma.As_required_m2):
        return alma.model_copy(update={"note": "Sección T: el alma no alcanza Mn = Mu/φ − Mnf. " + alma.note})
    As = Asf_m2 + alma.As_required_m2
    return FlexureResult(
        Mu_kNm=Mu_kNm, cantilever_m=0.0, As_required_m2=As, As_min_m2=rect.As_min_m2,
        As_design_m2=max(As, rect.As_min_m2), rho_min=rect.rho_min, rho_min_reference=rect.rho_min_reference,
        status=CheckStatus.PASS,
        note=(f"Sección T, ala comprimida con a > hf: Asf = {Asf_m2 * 1e4:.2f} cm² (Mnf = {Mnf_kNm:.2f} kN·m) + "
              f"alma {alma.As_required_m2 * 1e4:.2f} cm²."),
    )


def tee_phi_Mn_kNm(As_m2: float, flange_width_m: float, web_width_m: float, flange_thickness_m: float, d_m: float,
                   fc_MPa: float, fy_MPa: float, code: IConcreteCode) -> float:
    """φMn con el ala comprimida y As dado: la inversa de `design_flexure_tee` (para el armado declarado)."""
    phi = code.phi_factors().flexion
    T_N = As_m2 * 1e6 * fy_MPa
    b_mm, hf_mm, d_mm = flange_width_m * 1000.0, flange_thickness_m * 1000.0, d_m * 1000.0
    a_mm = T_N / (0.85 * fc_MPa * b_mm)
    if a_mm <= hf_mm:
        return phi * T_N * (d_mm - a_mm / 2.0) / 1e6
    Cf_N = 0.85 * fc_MPa * (b_mm - web_width_m * 1000.0) * hf_mm
    a_w = (T_N - Cf_N) / (0.85 * fc_MPa * web_width_m * 1000.0)
    return phi * (Cf_N * (d_mm - hf_mm / 2.0) + (T_N - Cf_N) * (d_mm - a_w / 2.0)) / 1e6
