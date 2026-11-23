"""M7 (decisión del proyectista, 2026-11-23): verificar un armado DECLARADO en vez de elegirlo.

Cuando el proyectista declara la barra y la separación de una parrilla (o de una cara), el motor no busca otra: la
toma como el armado de la alternativa y la verifica con las MISMAS reglas que usa al elegirla
(`engine/reinforcement/rebar_selector.py`):

- número de barras: n = máx(⌊ancho/s⌋ + 1, 2), y As provisto = n·A_barra;
- As provisto ≥ As de diseño = máx(As requerido por flexión, As mínimo de §9.7);
- φMn ≥ Mu con el As provisto (E.060 §10.2, bloque rectangular; `flexure.nominal_flexural_strength_kNm`);
- separación entre la mínima de §7.6.1 (libre ≥ máx(db, 25 mm)) y la máxima de §9.7.3 (mín(3h, 400 mm)).

El desarrollo de la barra declarada lo verifica después el mismo código que verifica la elegida. Si algo no cumple,
la verificación es FAIL y la alternativa se rechaza: el armado declarado no se sustituye por otro.
"""
from __future__ import annotations

import math

from pydantic import BaseModel, Field, field_validator

from engine.codes.peru.rebar_catalog_peru import rebar_by_designation
from engine.reinforcement.rebar_selector import RebarSelection, _max_spacing_m, _min_spacing_m
from engine.results.status import CheckStatus

DECLARED_NOTE = "Armado DECLARADO por el proyectista (M7): se verifica; el motor no elige otro."


class DeclaredBar(BaseModel):
    """Una barra del catálogo y su separación, declaradas por el proyectista."""

    designation: str = Field(..., min_length=1, description='Designación del catálogo, p. ej. 5/8"')
    spacing_m: float = Field(..., gt=0, description="Separación entre ejes de barras [m]")

    @field_validator("designation")
    @classmethod
    def _del_catalogo(cls, v: str) -> str:
        rebar_by_designation(v)  # ValueError si no está en el catálogo
        return v

    @property
    def diameter_mm(self) -> float:
        return rebar_by_designation(self.designation).diameter_mm


class DeclaredFaces(BaseModel):
    """M7 en la combinada y la corrida: cada armado se declara por separado; lo no declarado lo elige el motor."""

    bottom_longitudinal: DeclaredBar | None = None
    top_longitudinal: DeclaredBar | None = None
    transverse: DeclaredBar | None = None


DECLARED_DISCARD = "el armado declarado no cumple"


def declared_failure(note: str | None) -> str | None:
    """Qué no cumple de un armado declarado, leído de su nota; None si no es declarado o si cumple."""
    if not note or DECLARED_NOTE not in note or " No cumple: " not in note:
        return None
    return note.split(" No cumple: ", 1)[1].split(".", 1)[0]


def declared_selection(
    declared: DeclaredBar,
    As_design_m2: float,
    width_m: float,
    h_m: float,
    phiMn_kNm: float | None = None,
    Mu_kNm: float | None = None,
) -> RebarSelection:
    """El armado declarado como `RebarSelection`, con su estado: PASS solo si cumple todo lo de la cabecera."""
    bar = rebar_by_designation(declared.designation)
    s = declared.spacing_m
    n = max(math.floor(width_m / s + 1e-9) + 1, 2)
    As = n * bar.area_mm2 / 1e6
    problemas = []
    if math.isnan(As_design_m2):
        problemas.append("la flexión no tiene solución con este peralte")
    elif As < As_design_m2 * (1.0 - 1e-9):
        problemas.append(f"As provisto {As * 1e4:.2f} cm² < As de diseño {As_design_m2 * 1e4:.2f} cm² "
                         f"(el mayor de requerido y mínimo de §9.7)")
    if phiMn_kNm is not None and Mu_kNm is not None and phiMn_kNm < Mu_kNm * (1.0 - 1e-9):
        problemas.append(f"φMn = {phiMn_kNm:.2f} kN·m < Mu = {Mu_kNm:.2f} kN·m")
    s_max, s_min = _max_spacing_m(h_m), _min_spacing_m(bar.diameter_mm)
    if s > s_max + 1e-9:
        problemas.append(f"separación {s * 100:.1f} cm > máxima {s_max * 100:.1f} cm (E.060 §9.7.3)")
    if s < s_min - 1e-9:
        problemas.append(f"separación {s * 100:.1f} cm < mínima {s_min * 100:.1f} cm (libre ≥ máx(db, 25 mm), §7.6.1)")
    nota = DECLARED_NOTE + (" No cumple: " + "; ".join(problemas) + "." if problemas else " Cumple As, φMn y separaciones.")
    if phiMn_kNm is not None and Mu_kNm is not None:
        nota += f" φMn = {phiMn_kNm:.2f} kN·m frente a Mu = {Mu_kNm:.2f} kN·m."
    return RebarSelection(
        bar_designation=bar.designation, diameter_mm=bar.diameter_mm, spacing_m=s, n_bars=n,
        As_provided_m2=As, As_required_m2=As_design_m2,
        status=CheckStatus.FAIL if problemas else CheckStatus.PASS, note=nota,
    )
