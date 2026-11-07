"""Fase 13, paso 1: el muro de albañilería como elemento soportado.

Decisiones del proyectista: D13-2 A (2026-11-05), y M1 A, M2 A y M3 B (2026-11-07),
`docs/fase13_paso1_decisiones_muro_albanileria.md`.

- La flexión se mide en el punto medio entre el eje y la cara (E.060 §15.4.2), y desde ahí el
  cortante (§15.5.2) y el punzonamiento (M1 A).
- El desarrollo y el acero superior siguen en la cara (M3 B).
- «Sin refuerzo vertical propio» se declara (M2 A).

Las reconstrucciones se escriben a mano: carga centrada y presión uniforme q = Pu/(B·L).
"""

from __future__ import annotations

import pytest

from engine.codes.peru.e060_concrete import E060ConcreteCode
from engine.domain.column import VERTICAL_BAR_NONE, Column
from engine.domain.column_placement import ColumnPlacement
from engine.domain.loads import LoadCaseSet, LoadCombination, LoadCombinationType
from engine.domain.materials import MaterialConcrete, MaterialSteel
from engine.domain.search_parameters import DepthSearchParameters
from engine.domain.soil import PressureBasis, SoilProfile
from engine.foundation.depth_solver import evaluate_candidate
from engine.results.status import CheckStatus
from engine.soil.contact_pressure import KernCheckModel

B, L, H = 1.6, 2.8, 0.60
T, LW = 0.15, 2.0          # espesor (X) y longitud (Y) del muro
PU = 600.0
SUELO = SoilProfile(qadm_kPa=300.0, pressure_basis=PressureBasis.BRUTA, gamma_kNm3=18.0,
                    Df_m=1.20, source_notes="prueba")
CARGAS = LoadCaseSet(
    service=[LoadCombination(name="S1", type=LoadCombinationType.SERVICIO, P_kN=430.0)],
    factored=[LoadCombination(name="U1", type=LoadCombinationType.FACTORIZADA, P_kN=PU)],
)


def _elemento(tipo: str, **extra) -> Column:
    return Column(shape="rectangular", bx_m=T, by_m=LW, element_type=tipo, **extra)


def _evaluar(col: Column):
    return evaluate_candidate(
        B_m=B, L_m=L, h_m=H, column=col, soil=SUELO, concrete=MaterialConcrete(fc_MPa=21.0),
        steel=MaterialSteel(fy_MPa=420.0), load_case_set=CARGAS, code=E060ConcreteCode(),
        contact_model=KernCheckModel(),
        depth_params=DepthSearchParameters(h_min_m=0.5, h_max_m=1.0, h_step_m=0.1),
        placement=ColumnPlacement(column=col),
    )


# ------------------------------------------------------------------ validación

def test_un_muro_necesita_espesor_distinto_de_su_longitud():
    with pytest.raises(ValueError, match="espesor"):
        Column(shape="rectangular", bx_m=0.3, by_m=0.3, element_type="MURO_ALBANILERIA")


def test_sin_refuerzo_solo_en_muros_de_albanileria():
    with pytest.raises(ValueError, match="SIN_REFUERZO"):
        Column(shape="cuadrada", bx_m=0.4, by_m=0.4, vertical_bar=VERTICAL_BAR_NONE)
    assert _elemento("MURO_ALBANILERIA", vertical_bar=VERTICAL_BAR_NONE).vertical_bar == "SIN_REFUERZO"


# ------------------------------------------------------------------ aislada

def test_flexion_y_cortante_desde_el_punto_medio_reconstruidos_a_mano():
    muro, placa = _evaluar(_elemento("MURO_ALBANILERIA")), _evaluar(_elemento("PLACA"))
    q = PU / (B * L)
    c_cara = (B - T) / 2.0
    c_medio = c_cara + T / 4.0             # sección a t/4 del eje
    assert muro.flexure_x.Mu_kNm == pytest.approx(q * L * c_medio**2 / 2.0, rel=1e-9)
    assert placa.flexure_x.Mu_kNm == pytest.approx(q * L * c_cara**2 / 2.0, rel=1e-9)
    d = muro.d_m
    assert muro.shear_x.Vu_kN == pytest.approx(q * L * (c_medio - d), rel=1e-9)
    # A lo largo del muro la sección sigue en la cara del extremo.
    assert muro.flexure_y.Mu_kNm == pytest.approx(placa.flexure_y.Mu_kNm, rel=1e-12)
    assert muro.trace.by_id("element_section").status is CheckStatus.INFO
    assert placa.trace.by_id("element_section") is None


def test_punzonamiento_desde_el_nucleo_de_espesor_t_medios():
    muro, placa = _evaluar(_elemento("MURO_ALBANILERIA")), _evaluar(_elemento("PLACA"))
    d = muro.d_m
    assert muro.punching.bo_m == pytest.approx(2 * ((T / 2 + d) + (LW + d)), rel=1e-9)
    assert placa.punching.bo_m == pytest.approx(2 * ((T + d) + (LW + d)), rel=1e-9)


def test_desarrollo_y_acero_superior_siguen_en_la_cara():
    """M3 B: la longitud disponible de la barra y el acero superior no cambian frente a la placa."""
    muro, placa = _evaluar(_elemento("MURO_ALBANILERIA")), _evaluar(_elemento("PLACA"))
    for dx in ("layer_x", "layer_y"):
        assert getattr(muro.rebar_geometry, dx).available_development_length_m == pytest.approx(
            getattr(placa.rebar_geometry, dx).available_development_length_m, rel=1e-12)
    for e in ("top_reinforcement_x", "top_reinforcement_y"):
        assert muro.trace.by_id(e).result_value == pytest.approx(placa.trace.by_id(e).result_value, rel=1e-12)


def test_anclaje_del_muro_segun_lo_declarado():
    """M2 A: sin refuerzo declarado → INFO; sin dato → NO VERIFICADO."""
    sin_dato = _evaluar(_elemento("MURO_ALBANILERIA")).trace.by_id("anchorage")
    declarado = _evaluar(_elemento("MURO_ALBANILERIA", vertical_bar=VERTICAL_BAR_NONE)).trace.by_id("anchorage")
    assert sin_dato.status is CheckStatus.NOT_VERIFIED and sin_dato.open_tbd is None
    assert declarado.status is CheckStatus.INFO
    assert "muro de albañilería" in declarado.description


# ------------------------------------------------------------------ combinada

def test_combinada_franja_transversal_y_diagrama_desde_el_punto_medio():
    from engine.domain.combined_layout import ColumnOnFooting, CombinedFootingLayout
    from engine.foundation import combined_solver
    from engine.reinforcement.face_reinforcement import TopCoverDeclaration

    def col(label, x, tipo):
        c = Column(shape="rectangular", bx_m=0.40, by_m=0.15 if tipo == "MURO_ALBANILERIA" else 0.15,
                   element_type=tipo)
        return ColumnOnFooting(
            label=label, placement=ColumnPlacement(column=c, offset_x_m=x - 3.0),
            loads=LoadCaseSet(
                service=[LoadCombination(name="S1", type=LoadCombinationType.SERVICIO, P_kN=300.0)],
                factored=[LoadCombination(name="U1", type=LoadCombinationType.FACTORIZADA, P_kN=420.0)],
            ),
        )

    def resolver(tipo):
        lay = CombinedFootingLayout(B_m=6.0, L_m=1.4, columns=[col("C1", 1.0, tipo), col("C2", 5.0, tipo)])
        return combined_solver.solve_combined_footing(
            lay, 0.55, soil=SUELO, concrete=MaterialConcrete(fc_MPa=21.0),
            steel=MaterialSteel(fy_MPa=420.0), code=E060ConcreteCode(), contact_model=KernCheckModel(),
            top_cover=TopCoverDeclaration(case="contacto_suelo_barras_pequenas"),
        ), lay

    muro, lay = resolver("MURO_ALBANILERIA")
    placa, _ = resolver("PLACA")
    # Franja transversal (Y): espesor 0,15 → voladizo desde el punto medio = desde la cara + t/4.
    c_cara = (1.4 - 0.15) / 2.0
    assert muro.transverse_strips[0].cantilever_m == pytest.approx(c_cara + 0.15 / 4.0, rel=1e-12)
    assert placa.transverse_strips[0].cantilever_m == pytest.approx(c_cara, rel=1e-12)
    # El espesor es el lado menor (Y): a lo largo (X) el diagrama conserva el ancho de 0,40 m.
    cargas = combined_solver._cargas_del_diagrama(lay, "U1", factored=True)
    assert all(c.width_m == pytest.approx(0.40) for c in cargas)
    assert muro.trace.by_id("element_section_C1") is not None
