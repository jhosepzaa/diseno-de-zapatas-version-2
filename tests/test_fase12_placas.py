"""Fase 12 · cimentación de placas (decisiones P12-1 a P12-9, aprobadas el 2026-11-04).

Cada bloque prueba una decisión de `docs/fase12_analisis_cimentacion_placas.md` §7 y
`docs/fase12_implementacion_placas.md`. Las reconstrucciones se escriben a mano, sin llamar
al código que se prueba (CLAUDE.md §12).
"""

import pytest

from engine.domain.load_cases import (
    ActionLevel,
    CombinationDefinition,
    LoadCase,
    LoadCaseKind,
    derive_load_case_set,
)
from engine.domain.loads import LoadCombinationType
from engine.domain.soil import PressureBasis, SoilProfile
from engine.results.status import CheckStatus
from engine.soil.stability import (
    FS_SOURCE_DECLARED_SEISMIC,
    check_stability,
)

SERV = LoadCombinationType.SERVICIO
FACT = LoadCombinationType.FACTORIZADA


# =========================================================================
# P12-4 B · FS al volteo con sismo, declarable aparte
# =========================================================================


def _suelo(**kw) -> SoilProfile:
    return SoilProfile(
        qadm_kPa=250.0, pressure_basis=PressureBasis.BRUTA, gamma_kNm3=18.0, Df_m=1.20, **kw
    )


def _casos_sismo(con_gravedad_volcadora: bool = False):
    """CM 600 kN centrada y un sismo con Mx = 450 kN·m en el plano de la placa.

    Reconstrucción a mano con B = 2,00 m y sin peso propio (W = 0):
        M_estab = 600 · 1,00 = 600 kN·m;  M_volc = 450 kN·m;  FS = 1,333.
    Con `con_gravedad_volcadora`, una CV sin carga vertical y el mismo momento da el mismo
    FS en una combinación SIN sismo, que debe seguir juzgándose con 1,50."""
    casos = [
        LoadCase(name="CM", kind=LoadCaseKind.CM, P_kN=600.0),
        LoadCase(name="SX", kind=LoadCaseKind.CS, level=ActionLevel.SERVICIO, P_kN=0.0, Mx_kNm=450.0),
    ]
    defs = [
        CombinationDefinition(name="S_sismo", type=SERV, factors={"CM": 1.0, "SX": 1.0}),
        CombinationDefinition(name="U1", type=FACT, factors={"CM": 1.4}),
    ]
    if con_gravedad_volcadora:
        casos.append(LoadCase(name="CV", kind=LoadCaseKind.CV, P_kN=0.0, Mx_kNm=450.0))
        defs.append(CombinationDefinition(name="S_grav", type=SERV, factors={"CM": 1.0, "CV": 1.0}))
    return derive_load_case_set(casos, defs)


def _volteo_x(suelo, casos):
    return check_stability(casos, suelo, 0.0, 2.0, 1.5, 0.6).overturning_x


def test_p12_4_sin_declarar_rige_el_adoptado_1_50_como_antes():
    r = _volteo_x(_suelo(), _casos_sismo())
    assert r.FS_obtained == pytest.approx(600.0 / 450.0)
    assert r.FS_required == 1.50
    assert r.status is CheckStatus.FAIL


def test_p12_4_el_fs_sismico_declarado_rige_solo_con_sismo():
    r = _volteo_x(_suelo(FS_overturning_seismic_required=1.20), _casos_sismo())
    assert r.FS_required == 1.20
    assert r.status is CheckStatus.PASS
    assert FS_SOURCE_DECLARED_SEISMIC in r.message
    assert "E.030 art. 64.2" in r.code_reference


def test_p12_4_la_combinacion_de_gravedad_conserva_su_fs():
    """Con el FS sísmico en 1,20, la combinación sin sismo sigue con 1,50 y gobierna."""
    r = _volteo_x(_suelo(FS_overturning_seismic_required=1.20), _casos_sismo(True))
    assert r.governing_combo == "S_grav"
    assert r.FS_required == 1.50
    assert r.status is CheckStatus.FAIL


def test_p12_4_el_fs_general_declarado_sigue_valiendo_para_todas():
    """Comportamiento anterior intacto: sin FS sísmico, el general rige también con sismo."""
    r = _volteo_x(_suelo(FS_overturning_required=1.30), _casos_sismo())
    assert r.FS_required == 1.30
    assert r.status is CheckStatus.PASS


def test_p12_4_el_sismico_manda_sobre_el_general_en_combinaciones_con_sismo():
    r = _volteo_x(_suelo(FS_overturning_required=1.40, FS_overturning_seismic_required=1.20), _casos_sismo())
    assert r.FS_required == 1.20


def test_p12_4_combinada_usa_el_mismo_criterio():
    from engine.domain.column import Column
    from engine.domain.column_placement import ColumnPlacement
    from engine.domain.combined_layout import ColumnOnFooting, CombinedFootingLayout
    from engine.foundation.combined_stability import check_combined_stability

    casos = derive_load_case_set(
        [
            LoadCase(name="CM", kind=LoadCaseKind.CM, P_kN=300.0),
            LoadCase(name="SX", kind=LoadCaseKind.CS, level=ActionLevel.SERVICIO, Hx_kN=450.0),
        ],
        [
            CombinationDefinition(name="S_sismo", type=SERV, factors={"CM": 1.0, "SX": 1.0}),
            CombinationDefinition(name="U1", type=FACT, factors={"CM": 1.4}),
        ],
    )
    col = Column(shape="cuadrada", bx_m=0.4, by_m=0.4)
    lay = CombinedFootingLayout(B_m=3.0, L_m=1.0, columns=[
        ColumnOnFooting(label="C1", placement=ColumnPlacement(column=col, offset_x_m=-1.0), loads=casos),
        ColumnOnFooting(label="C2", placement=ColumnPlacement(column=col, offset_x_m=1.0), loads=casos),
    ])
    # A mano: N = 600 kN, M_estab = 600·1,50 = 900; M_volc = 900·0,75 = 675; FS = 1,333.
    sin = check_combined_stability(lay, _suelo(), 0.0, 3.0, 1.0, 0.75).overturning_x
    con = check_combined_stability(
        lay, _suelo(FS_overturning_seismic_required=1.20), 0.0, 3.0, 1.0, 0.75
    ).overturning_x
    assert sin.FS_obtained == pytest.approx(900.0 / 675.0)
    assert sin.status is CheckStatus.FAIL and sin.FS_required == 1.50
    assert con.status is CheckStatus.PASS and con.FS_required == 1.20
    assert "E.030 art. 64.2" in con.code_reference


# =========================================================================
# Ayudantes para la aislada
# =========================================================================

import math  # noqa: E402

from engine.codes.peru.e060_concrete import E060ConcreteCode  # noqa: E402
from engine.domain.column import Column  # noqa: E402
from engine.domain.loads import LoadCaseSet, LoadCombination  # noqa: E402
from engine.domain.materials import MaterialConcrete, MaterialSteel  # noqa: E402
from engine.domain.search_parameters import DepthSearchParameters  # noqa: E402
from engine.foundation.depth_solver import evaluate_candidate  # noqa: E402
from engine.soil.contact_pressure import KernCheckModel  # noqa: E402

FC, FY = 21.0, 420.0
BARRA_3_4 = '3/4"'
BARRA_5_8 = '5/8"'


def _placa(**kw) -> Column:
    base = dict(shape="rectangular", bx_m=3.0, by_m=0.25)
    base.update(kw)
    return Column(**base)


def _directas(P_s, M_s, P_u, M_u, sismo_u=True, P_u2=None) -> LoadCaseSet:
    fact = [LoadCombination(name="U1", type=FACT, P_kN=P_u, Mx_kNm=M_u, includes_seismic_loads=sismo_u)]
    if P_u2 is not None:
        fact.append(LoadCombination(name="U2", type=FACT, P_kN=P_u2))
    return LoadCaseSet(
        service=[LoadCombination(name="S1", type=SERV, P_kN=P_s, Mx_kNm=M_s)],
        factored=fact,
    )


def _evaluar(column, cargas, B=5.0, L=1.6, h=0.6, **kw):
    return evaluate_candidate(
        B_m=B, L_m=L, h_m=h, column=column,
        soil=SoilProfile(qadm_kPa=400.0, pressure_basis=PressureBasis.BRUTA, gamma_kNm3=18.0, Df_m=1.5),
        concrete=MaterialConcrete(fc_MPa=FC), steel=MaterialSteel(fy_MPa=FY),
        load_case_set=cargas, code=E060ConcreteCode(), contact_model=KernCheckModel(),
        depth_params=DepthSearchParameters(h_min_m=0.5, h_max_m=1.0, h_step_m=0.1), **kw,
    )


# =========================================================================
# I12-1 · la placa es otra etiqueta, no otra ingeniería
# =========================================================================


def test_i12_1_placa_y_columna_de_la_misma_seccion_dan_el_mismo_resultado():
    from tests.freeze.snapshot import snapshot_candidate

    cargas = _directas(800.0, 300.0, 1150.0, 420.0)
    col = _evaluar(_placa(), cargas)
    pla = _evaluar(_placa(element_type="PLACA"), cargas)
    assert snapshot_candidate(col) == snapshot_candidate(pla)
    assert "placa" in pla.trace.by_id("punching").description
    assert "columna" in col.trace.by_id("punching").description


def test_i12_1_la_placa_no_avisa_por_su_largo():
    assert _placa(element_type="PLACA").plausibility_warnings() == []
    assert _placa().plausibility_warnings() != []


# =========================================================================
# P12-9 B · resultante factorizada fuera de la huella → FAIL
# =========================================================================


def test_p12_9_resultante_factorizada_fuera_de_la_huella_rechaza():
    """A mano: U1 con Pu = 500 kN y Mux = 1400 kN·m → ex = 2,80 m ≥ B/2 = 2,50 m.

    En servicio la resultante sí cabe (800 kN, 300 kN·m): la imposibilidad es solo del
    campo de DISEÑO, que es el caso de la placa con 0,9 CM ± S."""
    from engine.foundation.design_field import DESIGN_FIELD_DISCARD_REASON

    r = _evaluar(_placa(), _directas(800.0, 300.0, 500.0, 1400.0))
    e = r.trace.by_id("design_field")
    assert e.status is CheckStatus.FAIL
    assert e.result_value == pytest.approx(2.0 * 2.80 / 5.0)
    assert r.overall_status is CheckStatus.FAIL
    assert DESIGN_FIELD_DISCARD_REASON in r.discard_reasons


def test_p12_9_sin_compresion_tampoco_hay_campo():
    """La función común declara imposible Pu <= 0. En la aislada una factorizada con Pu < 0
    sigue siendo, como antes, un error de entrada; en la conectada la carga neta ascendente
    ya se rechaza antes (CARGA_NETA_ASCENDENTE)."""
    from engine.foundation.design_field import IMPOSIBLE, assess_design_field

    a = assess_design_field([("U1", -50.0, 0.0, 0.0, True)], 5.0, 1.6)
    assert a.combos[0].regime == IMPOSIBLE
    assert a.status is CheckStatus.FAIL


def test_p12_9_resultante_dentro_de_la_huella_pasa():
    r = _evaluar(_placa(), _directas(800.0, 300.0, 1150.0, 420.0))
    assert r.trace.by_id("design_field").status is CheckStatus.PASS


# =========================================================================
# P12-6 B · despegue del campo con sismo → NO VERIFICADO (TBD-C16)
# =========================================================================


def test_p12_6_despegue_con_sismo_modo_directo_sin_factor_no_verificado_sin_tbd():
    """A mano: e = 1300/1000 = 1,30 m > B/6 = 0,833 m → el campo despega; U1 tiene sismo.

    Desde P12-6 A (2026-11-05) el acero superior lo diseña el motor y TBD-C16 se cierra. En modo
    directo sin factor de CM del peso propio (P12-15) queda NO VERIFICADO por dato faltante, sin
    TBD; con el factor declarado, el levantamiento queda verificado por el acero diseñado."""
    r = _evaluar(_placa(), _directas(800.0, 300.0, 1000.0, 1300.0))
    e = r.trace.by_id("uplift_top_steel")
    assert e.status is CheckStatus.NOT_VERIFIED
    assert e.open_tbd is None
    assert "§21.12.2.4" in e.code_reference
    # La variante con el factor declarado está en tests/test_fase12_acero_superior.py.


def test_p12_6_sin_despegue_es_info_y_sin_sismo_no_hay_entrada():
    r = _evaluar(_placa(), _directas(800.0, 300.0, 1150.0, 420.0))  # e = 0,365 < 0,833
    assert r.trace.by_id("uplift_top_steel").status is CheckStatus.INFO
    r2 = _evaluar(_placa(), _directas(800.0, 300.0, 1000.0, 1300.0, sismo_u=False))
    assert all(x.id != "uplift_top_steel" for x in r2.trace.entries)


# =========================================================================
# P12-5 A · anclaje del refuerzo del elemento (§15.7, §21.12.2.1)
# =========================================================================


def test_p12_5_sin_datos_no_verificado_sin_tbd():
    r = _evaluar(_placa(), _directas(800.0, 300.0, 1150.0, 420.0))
    e = r.trace.by_id("anchorage")
    assert e.status is CheckStatus.NOT_VERIFIED
    assert e.open_tbd is None
    assert "column.vertical_bar" in e.equation_substituted


def _ldg_a_mano(db_m):  # §12.5.2 con ψe = λ = ψc = ψr = 1; §12.5.1: mínimo 8db y 150 mm
    return max(0.24 * FY / math.sqrt(FC) * db_m, 8 * db_m, 0.150)


def _ldc_a_mano(db_m):  # §12.3.2; mínimo 200 mm (§12.3.1)
    return max(0.24 * FY / math.sqrt(FC) * db_m, 0.043 * FY * db_m, 0.200)


def test_p12_5_gancho_en_traccion_falla_con_peralte_corto_y_pasa_con_uno_mayor():
    from engine.foundation.supported_element import ANCHORAGE_DISCARD_REASON

    col = _placa(vertical_bar=BARRA_3_4, vertical_bar_hooked=True)
    db = 0.0191
    ldg = _ldg_a_mano(db)  # 0,24·420/4,5826·19,1 = 420,1 mm
    assert ldg == pytest.approx(0.4201, abs=5e-4)

    corta = _evaluar(col, _directas(800.0, 300.0, 1150.0, 420.0), h=0.50)
    db_mat = max(corta.rebar_x.diameter_mm, corta.rebar_y.diameter_mm) / 1000.0
    disponible = 0.50 - 0.075 - 2 * db_mat  # recubrimiento de zapata de E.060: 75 mm
    assert ldg > disponible
    assert corta.trace.by_id("anchorage").status is CheckStatus.FAIL
    assert ANCHORAGE_DISCARD_REASON in corta.discard_reasons

    alta = _evaluar(col, _directas(800.0, 300.0, 1150.0, 420.0), h=0.80)
    ea = alta.trace.by_id("anchorage")
    db_mat = max(alta.rebar_x.diameter_mm, alta.rebar_y.diameter_mm) / 1000.0
    disponible = 0.80 - 0.075 - 2 * db_mat
    recta = disponible - 3 * db - db  # el gancho no cuenta en compresión: D = 6db (Tabla 7.1)
    assert ea.status is CheckStatus.PASS
    assert ea.result_value == pytest.approx(max(ldg / disponible, _ldc_a_mano(db) / recta))


def test_p12_5_barra_recta_en_traccion_no_verificada_por_falta_de_cb():
    col = _placa(vertical_bar=BARRA_5_8, vertical_bar_hooked=False)
    e = _evaluar(col, _directas(800.0, 300.0, 1150.0, 420.0), h=0.9).trace.by_id("anchorage")
    assert e.status is CheckStatus.NOT_VERIFIED
    assert "cb" in e.equation_substituted


def test_p12_5_solo_compresion_sin_sismo_ni_momento():
    col = _placa(vertical_bar=BARRA_5_8, vertical_bar_hooked=False)
    e = _evaluar(col, _directas(800.0, 0.0, 1150.0, 0.0, sismo_u=False), h=0.6).trace.by_id("anchorage")
    assert "Tracción" not in e.equation_substituted
    assert e.status is CheckStatus.PASS


def test_p12_5_una_designacion_fuera_del_catalogo_se_rechaza():
    with pytest.raises(ValueError):
        _placa(vertical_bar='7/8"')


# =========================================================================
# P12-7 A · estribos prolongados en la zapata (§21.12.2.3)
# =========================================================================


def test_p12_7_placa_de_lindero_con_sismo_avisa_info():
    from engine.domain.column_placement import ColumnPlacement

    col = _placa()
    # Placa a 0,10 m del borde x = 0: margen 0,10 m <= h/2 = 0,30 m.
    pl = ColumnPlacement(column=col, offset_x_m=-(5.0 / 2 - 1.5 - 0.10), offset_y_m=0.0)
    r = _evaluar(col, _directas(800.0, 0.0, 1150.0, 0.0), placement=pl)
    e = r.trace.by_id("edge_stirrups")
    assert e.status is CheckStatus.INFO
    assert e.result_value == pytest.approx(0.10)


def test_p12_7_lejos_del_borde_no_hay_entrada():
    r = _evaluar(_placa(), _directas(800.0, 0.0, 1150.0, 0.0))  # margen 1,0 m > 0,30 m
    assert all(x.id != "edge_stirrups" for x in r.trace.entries)


# =========================================================================
# Combinada y API
# =========================================================================


def test_combinada_emite_campo_y_anclaje_por_columna():
    from tests.freeze.cases import COMBINED_CASES
    from tests.test_auditoria_paridad_tipologias import _solve_combined

    r = _solve_combined(COMBINED_CASES[0])
    ids = {e.id for e in r.trace.entries}
    assert "design_field" in ids
    etiquetas = [c.label for c in COMBINED_CASES[0].layout.columns]
    assert {f"anchorage_{c}" for c in etiquetas} <= ids
    for c in etiquetas:
        assert r.trace.by_id(f"anchorage_{c}").status is CheckStatus.NOT_VERIFIED


def _peticion_placa(**columna) -> dict:
    col = {"shape": "rectangular", "bx_m": 3.0, "by_m": 0.25, "element_type": "PLACA"}
    col.update(columna)
    return {
        "project_name": "placa sintetica",
        "column": col,
        "materials": {"fc_MPa": 21.0, "fy_MPa": 420.0},
        "soil": {"qadm_kPa": 300.0, "gamma_kNm3": 18.0, "Df_m": 1.5,
                 "allow_temporary_increase_30pct": True, "FS_overturning_seismic_required": 1.2},
        "search": {"B_min_m": 4.0, "B_max_m": 4.4, "B_step_m": 0.2, "L_min_m": 1.4, "L_max_m": 1.6,
                   "L_step_m": 0.2, "max_LB_ratio": 10.0, "h_min_m": 0.5, "h_max_m": 0.9, "h_step_m": 0.1},
        "combination_set": "E060_E030",
        "load_cases": [
            {"name": "CM", "kind": "CM", "P_kN": 700.0},
            {"name": "CV", "kind": "CV", "P_kN": 150.0},
            {"name": "SX", "kind": "CS", "level": "RESISTENCIA", "P_kN": 60.0, "Mx_kNm": 600.0},
            {"name": "SY", "kind": "CS", "level": "RESISTENCIA", "P_kN": 10.0, "My_kNm": 20.0},
        ],
    }


@pytest.fixture(scope="module")
def cliente():
    from fastapi.testclient import TestClient
    from api.server import app

    return TestClient(app)


def test_api_la_placa_con_barra_declarada_verifica_el_anclaje(cliente):
    r = cliente.post("/api/design", json=_peticion_placa(vertical_bar=BARRA_3_4, vertical_bar_hooked=True))
    assert r.status_code == 200, r.text
    top = r.json()["top"][0]
    anclaje = next(e for e in top["trace"] if e["id"] == "anchorage")
    assert anclaje["status"] in ("PASS", "FAIL")
    assert "placa" in anclaje["description"]


def test_api_sin_barra_el_anclaje_queda_no_verificado(cliente):
    r = cliente.post("/api/design", json=_peticion_placa())
    assert r.status_code == 200, r.text
    top = r.json()["top"][0]
    anclaje = next(e for e in top["trace"] if e["id"] == "anchorage")
    assert anclaje["status"] == "NO VERIFICADO"
    assert top["status_label"] == "NO VERIFICADA"


def test_api_designacion_inexistente_es_422(cliente):
    r = cliente.post("/api/design", json=_peticion_placa(vertical_bar='7/8"'))
    assert r.status_code == 422
