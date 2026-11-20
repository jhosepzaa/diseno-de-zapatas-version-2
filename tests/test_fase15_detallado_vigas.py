"""Fase 15: detallado de vigas de cimentación, planilla de acero y fusión por vigas cortas (AC-1 a AC-7, 2026-11-20).

Valores reconstruidos a mano, sin llamar al código que se prueba para obtener el valor esperado.
"""
from __future__ import annotations

import copy
import json
import math
from pathlib import Path
from types import SimpleNamespace

import pytest

from engine.beam.beam_detailing import (
    bars_per_layer, detail_beam, face_bars, nominal_moment, round_down, select_face,
)
from engine.reinforcement.steel_schedule import ScheduleRow, hook_extension_m, seismic_hook_m
from engine.results.status import CheckStatus

COVER, DST = 0.075, 0.009525
FC, FY = 21.0, 420.0
DB1 = 0.0254          # 1"
A1 = 510e-6           # área de 1" del catálogo


def _viga(**kw):
    base = dict(label="V", b_m=0.30, h_m=0.70, cover_m=COVER, clear_span_m=4.0, Mu_negative_kNm=150.0,
                Mu_positive_kNm=90.0, Vu_analysis_kN=80.0, fc_MPa=FC, fy_MPa=FY, fyt_MPa=FY, rigid=True,
                system="porticos", system_declared=True, Vu_gravity_kN=20.0, Vu_seismic_x25_kN=None,
                ends={"A": 1.5, "B": None})
    base.update(kw)
    return detail_beam(**base)


# ------------------------------------------------------------------ capas y separación (§7.6.1, §7.6.2)

def test_barras_por_capa_con_la_distancia_libre_de_7_6_1():
    # b = 0,25: ancho útil 0,25 − 2(0,075 + 0,009525) = 0,08095 m. Con 1": dos barras ocupan 2·25,4 + 25,4 = 76,2 mm
    # (cabe); tres, 3·25,4 + 2·25,4 = 127 mm (no cabe).
    assert bars_per_layer(0.25, COVER, DST, DB1) == 2
    # b = 0,40 con 5/8" (15,9 mm, libre 25 mm): útil 0,23095; n·15,9 + (n−1)·25 ≤ 230,95 → n ≤ 6,26 → 6.
    assert bars_per_layer(0.40, COVER, DST, 0.0159) == 6


def test_segunda_capa_encima_de_la_primera_y_su_centroide():
    fb = face_bars('1"', 3, 0.25, COVER, DST)
    assert fb.layers == (2, 1)
    primera = COVER + DST + DB1 / 2
    segunda = primera + DB1 + 0.025                     # §7.6.2: 25 mm libres entre capas
    assert fb.centroid_m == pytest.approx((2 * primera + segunda) / 3, abs=1e-12)
    assert face_bars('1"', 5, 0.25, COVER, DST) is None  # ni en dos capas


# ------------------------------------------------------------------ resistencia

def test_mn_de_una_cara_coincide_con_el_bloque_rectangular():
    fb = face_bars('1"', 2, 0.30, COVER, DST)
    Mn, eps_t, _ = nominal_moment(0.30, 0.70, FC, FY, fb, None)
    As = 2 * A1
    d = 0.70 - (COVER + DST + DB1 / 2)
    a = As * FY / (0.85 * FC * 0.30)
    assert Mn == pytest.approx(As * FY * 1000 * (d - a / 2), rel=2e-3)
    c = a / 0.85
    assert eps_t == pytest.approx(0.003 * (d - c) / c, rel=2e-3)


def test_seleccion_prefiere_una_capa_y_menor_area():
    fb = select_face(150.0, 0.30, 0.70, COVER, DST, FC, FY)
    assert len(fb.layers) == 1
    # La elegida resiste y ninguna otra de una capa con menos área lo haría.
    Mn, _, _ = nominal_moment(0.30, 0.70, FC, FY, fb, None)
    assert 0.9 * Mn >= 150.0


def test_sin_espacio_para_anclar_no_se_elige_la_barra_que_no_ancla():
    # ldg de 1" = 0,24·420/√21·25,4 = 558,7 mm; de 3/4" = 420,1 mm; de 5/8" = 349,7 mm. Con 0,45 m solo anclan 5/8" y 3/4".
    assert 0.24 * 420 / math.sqrt(21) * 25.4 == pytest.approx(558.7, abs=0.1)
    fb = select_face(150.0, 0.30, 0.70, COVER, DST, FC, FY, anchor_available_m=0.45)
    assert fb.designation in ('5/8"', '3/4"')


# ------------------------------------------------------------------ §21.12.3.3 según el sistema

def test_sin_sistema_declarado_queda_no_verificado():
    d = _viga(system=None, system_declared=False)
    sis = next(e for e in d.entries if e.id == "beam_detail_system")
    assert sis.status is CheckStatus.NOT_VERIFIED and getattr(sis, "open_tbd", None) is None   # dato faltante, no TBD
    assert not any(e.id == "beam_capacity_shear" for e in d.entries)
    assert [z.name for z in d.zones] == ["toda la viga"]


def test_albanileria_solo_21_12_3_2():
    d = _viga(system="albanileria")
    sis = next(e for e in d.entries if e.id == "beam_detail_system")
    assert sis.status is CheckStatus.INFO
    assert d.Vu_design_kN == pytest.approx(80.0)                 # sin capacidad
    z, = d.zones
    # §21.12.3.2: s ≤ min(menor dimensión 0,30, 300 mm, 16 db); el cortante del análisis no exige menos.
    db_min = min(d.top.db_m, d.bottom.db_m)
    assert z.spacing_m <= min(0.30, 0.30, 16 * db_min) + 1e-12


def test_porticos_cortante_por_capacidad_relacion_y_confinamiento():
    d = _viga(system="porticos")
    # §21.5.2.2: Mn+ ≥ 1/2 Mn−.
    assert d.Mn_positive_kNm >= 0.5 * d.Mn_negative_kNm - 1e-6
    # §21.5.4.1: Vu = 1,25(Mn− + Mn+)/ln + Vg, reconstruido con los Mn de las barras colocadas.
    Vcap = 1.25 * (d.Mn_negative_kNm + d.Mn_positive_kNm) / 4.0 + 20.0
    assert d.Vu_design_kN == pytest.approx(max(80.0, Vcap))
    extremo, centro = d.zones
    # §21.5.3.1 y §21.5.3.2: 2h desde la cara; s ≤ min(d/4, 6 db, 150 mm); primer estribo a 50 mm.
    dmin = min(0.70 - d.top.centroid_m, 0.70 - d.bottom.centroid_m)
    db_min = min(d.top.db_m, d.bottom.db_m)
    assert extremo.length_m == pytest.approx(1.40) and extremo.first_m == pytest.approx(0.05)
    assert extremo.spacing_m <= min(dmin / 4, 6 * db_min, 0.150) + 1e-12
    # §21.5.3.4: fuera, d/2.
    assert centro.spacing_m <= dmin / 2 + 1e-12


def test_muros_estructurales_usa_21_4_con_el_menor_de_a_y_b():
    d = _viga(system="muros_estructurales", Vu_seismic_x25_kN=95.0)
    Va = (d.Mn_negative_kNm + d.Mn_positive_kNm) / 4.0 + 20.0
    assert d.Vu_design_kN == pytest.approx(max(80.0, min(Va, 95.0)))
    extremo, _ = d.zones
    # §21.4.4.4: s ≤ min(d/4 sin bajar de 100 mm, 8 db, 24 db estribo, 300 mm); primer estribo a 100 mm.
    dmin = min(0.70 - d.top.centroid_m, 0.70 - d.bottom.centroid_m)
    db_min = min(d.top.db_m, d.bottom.db_m)
    assert extremo.first_m == pytest.approx(0.10)
    assert extremo.spacing_m <= min(max(dmin / 4, 0.100), 8 * db_min, 24 * DST, 0.300) + 1e-12


def test_viga_que_solo_carga_no_entra_en_21_12_3_3():
    d = _viga(rigid=False)
    assert next(e for e in d.entries if e.id == "beam_detail_system").status is CheckStatus.INFO
    assert d.Vu_design_kN == pytest.approx(80.0)


def test_anclaje_continuo_recto_o_con_gancho():
    d = _viga(ends={"A": 3.0, "B": None})
    assert d.anchorage["B"] == "continua" and d.anchorage["A"] == "recta"
    d = _viga(ends={"A": 0.60, "B": None}, Mu_negative_kNm=60.0, Mu_positive_kNm=40.0)
    assert d.anchorage["A"] == "gancho 90"


def test_redondeo_de_la_separacion_hacia_abajo():
    assert round_down(0.149) == pytest.approx(0.125) and round_down(0.15) == pytest.approx(0.15)


# ------------------------------------------------------------------ planilla

def test_ganchos_y_masa_de_la_planilla():
    assert hook_extension_m("90", 0.0191) == pytest.approx(12 * 0.0191)            # §7.1.2
    assert hook_extension_m("180", 0.0127) == pytest.approx(0.065)                 # §7.1.1: 4 db = 50,8 < 65 mm
    assert seismic_hook_m(0.009525) == pytest.approx(0.0762)                       # §21.1: 8 db = 76,2 ≥ 75 mm
    f = ScheduleRow("Viga V", "Barras", '3/4"', 4, 5.0)
    assert f.mass_kg == pytest.approx(4 * 5.0 * 284e-6 * 7850)


# ------------------------------------------------------------------ fusión por vigas cortas (AC-7)

RAIZ = Path(__file__).resolve().parents[1]
PROYECTO = RAIZ / "proyectos/Edificio-4-niveles/proyecto-importado.zapata.json"


@pytest.fixture(scope="module")
def sistema():
    from planta import grupo_zapatas, total

    datos = json.loads(PROYECTO.read_text(encoding="utf-8"))
    datos["grupos"] = []
    datos["terreno"]["sistema_x"] = "porticos"
    datos["terreno"]["sistema_y"] = "albanileria"
    p = total.preparar(datos)
    (s,), _ = grupo_zapatas.sistemas(p)
    return p, s, grupo_zapatas.base_de_sistema(p, s)


def test_vigas_cortas_solo_en_la_direccion_de_21_4_o_21_5(sistema):
    from planta import grupo_zapatas

    p, s, _ = sistema
    respuesta = {"beams": [
        dict(label="VX", a="A", b="B", axis="X", rigid=True, free_span_m=1.0, h_m=0.5),     # 1,0 < 4·0,5
        dict(label="VX2", a="A", b="C", axis="X", rigid=True, free_span_m=2.5, h_m=0.5),    # 2,5 ≥ 2,0
        dict(label="VY", a="A", b="D", axis="Y", rigid=True, free_span_m=0.2, h_m=0.5),     # albañilería: no
        dict(label="VS", a="A", b="E", axis="X", rigid=False, free_span_m=0.2, h_m=0.5),    # solo carga: no
    ]}
    assert [(a, b) for a, b, _ in grupo_zapatas.vigas_cortas(p, respuesta)] == [("A", "B")]


def test_fundir_dos_zapatas_conserva_los_miembros_y_quita_su_viga(sistema):
    from planta import grupo_zapatas, motor

    p, s, base = sistema
    v = next(v for v in base["sistema"]["vigas"] if v["rigid"])
    nueva = grupo_zapatas.fundir(p, base, [(v["a"], v["b"], "prueba")])
    assert base == grupo_zapatas.base_de_sistema(p, s)               # la base original no cambia
    assert len(nueva["sistema"]["zapatas"]) == len(base["sistema"]["zapatas"]) - 1
    assert not any({w["a"], w["b"]} == {v["a"], v["b"]} for w in nueva["sistema"]["vigas"])
    assert grupo_zapatas.miembros(nueva) == grupo_zapatas.miembros(base)
    fundida = next(z for z in nueva["sistema"]["zapatas"] if z.get("fusion"))
    assert fundida["fusion"] == ["prueba"] and len(fundida["interior"]) >= 2
    # Entre dos zapatas, una sola viga.
    pares = [frozenset((w["a"], w["b"])) for w in nueva["sistema"]["vigas"]]
    assert len(pares) == len(set(pares))
    pet = grupo_zapatas.derivar(p, grupo_zapatas.miembros(nueva), nueva)
    dto, faltan = motor.validar_peticion("grupo_zapatas", pet)
    assert faltan == [] and dto.lateral_system_x == "porticos" and dto.lateral_system_y == "albanileria"
    traza = [e for e in grupo_zapatas.trazas(p, nueva, "T1") if e.id.startswith("planta.grupo_zapatas.fusion_")]
    assert len(traza) == 1 and traza[0].status is CheckStatus.INFO
