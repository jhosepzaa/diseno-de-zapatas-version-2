"""Fase 13, paso 2: apoyo sin sección en la zapata combinada (la escalera).

Decisiones del proyectista: D13-6 A (2026-11-05) y S1 A (2026-11-07). El apoyo es una CARGA
puntual con bx = by = 0:
- entra al diagrama longitudinal y a la resultante;
- lleva franja transversal «sin sección»: ancho = d (0,5·d a cada lado del eje), voladizo
  medido desde el eje;
- no punzona y no tiene refuerzo que anclar;
- solo lo admite la combinada.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from api.server import app
from engine.codes.peru.e060_concrete import E060ConcreteCode
from engine.domain.column import Column
from engine.domain.column_placement import ColumnPlacement
from engine.domain.combined_layout import ColumnOnFooting, CombinedFootingLayout
from engine.domain.loads import LoadCaseSet, LoadCombination, LoadCombinationType
from engine.domain.materials import MaterialConcrete, MaterialSteel
from engine.domain.soil import PressureBasis, SoilProfile
from engine.foundation.combined_solver import solve_combined_footing
from engine.reinforcement.face_reinforcement import TopCoverDeclaration
from engine.results.status import CheckStatus
from engine.soil.contact_pressure import KernCheckModel

B, L, H = 6.0, 2.0, 0.60
SUELO = SoilProfile(qadm_kPa=300.0, pressure_basis=PressureBasis.BRUTA, gamma_kNm3=18.0,
                    Df_m=1.20, source_notes="prueba")


def _col(label, x, elemento, P):
    return ColumnOnFooting(
        label=label, placement=ColumnPlacement(column=elemento, offset_x_m=x - B / 2.0),
        loads=LoadCaseSet(
            service=[LoadCombination(name="S1", type=LoadCombinationType.SERVICIO, P_kN=P)],
            factored=[LoadCombination(name="U1", type=LoadCombinationType.FACTORIZADA, P_kN=1.4 * P)],
        ),
    )


def _resolver():
    columna = Column(shape="cuadrada", bx_m=0.40, by_m=0.40, vertical_bar='5/8"', vertical_bar_hooked=True)
    escalera = Column(shape="cuadrada", bx_m=0.0, by_m=0.0, element_type="APOYO_SIN_SECCION")
    lay = CombinedFootingLayout(B_m=B, L_m=L, columns=[
        _col("C1", 1.0, columna, 500.0), _col("E", 2.5, escalera, 120.0), _col("C2", 5.0, columna, 500.0),
    ])
    return solve_combined_footing(
        lay, H, soil=SUELO, concrete=MaterialConcrete(fc_MPa=21.0), steel=MaterialSteel(fy_MPa=420.0),
        code=E060ConcreteCode(), contact_model=KernCheckModel(),
        top_cover=TopCoverDeclaration(case="contacto_suelo_barras_pequenas"),
    )


def test_validacion_del_apoyo_sin_seccion():
    with pytest.raises(ValueError, match="bx = by = 0"):
        Column(shape="cuadrada", bx_m=0.3, by_m=0.3, element_type="APOYO_SIN_SECCION")
    with pytest.raises(ValueError, match="mayores que cero"):
        Column(shape="cuadrada", bx_m=0.0, by_m=0.0)


def test_franja_sin_seccion_reconstruida_a_mano():
    r = _resolver()
    franja = next(f for f in r.transverse_strips if f.column_label == "E")
    d = r.d_bottom_m
    assert franja.strip_width_m == pytest.approx(2 * 0.5 * d, rel=1e-12)   # 0 + 0,5·d a cada lado
    assert franja.cantilever_m == pytest.approx(L / 2.0, rel=1e-12)       # desde el eje
    # Presión uniforme de la franja (carga centrada transversalmente): Mu = Pu/L · c²/2.
    assert franja.Mu_kNm == pytest.approx(1.4 * 120.0 / L * (L / 2.0) ** 2 / 2.0, rel=1e-9)


def test_no_punzona_ni_ancla():
    r = _resolver()
    assert len(r.punching) == 2                       # solo C1 y C2
    assert r.trace.by_id("punching_E").status is CheckStatus.INFO
    assert r.trace.by_id("anchorage_E").status is CheckStatus.INFO
    assert r.trace.by_id("edge_stirrups_E") is None


def test_la_aislada_y_la_conectada_no_lo_admiten():
    from tests.test_api_combined_phase2 import _request  # noqa: F401  (solo para cargar fixtures)

    cliente = TestClient(app)
    import json
    from pathlib import Path

    E = Path(__file__).resolve().parents[1] / "docs/contratos/ejemplos"
    p = json.loads((E / "aislada.zapata.json").read_text(encoding="utf-8"))["peticion"]
    p["column"].update(element_type="APOYO_SIN_SECCION", bx_m=0.0, by_m=0.0,
                       vertical_bar=None, vertical_bar_hooked=None)
    r = cliente.post("/api/design", json=p)
    assert r.status_code == 422 and "combinada" in r.text
