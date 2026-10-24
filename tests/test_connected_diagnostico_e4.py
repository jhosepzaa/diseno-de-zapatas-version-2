"""E4 (2026-10-23): diagnóstico de la conectada sin ternas por falta de gancho en el lindero.

Lo que se protege:
- sin gancho en la dirección de la viga y con el desarrollo de la zapata de lindero como
  causa de los rechazos, el TITULAR lo dice, con el déficit que reportó el propio motor;
- con gancho, o cuando hay ternas aceptadas, el titular no cambia ni una letra;
- la nota no toca estados, recuentos ni textos de descarte;
- el ejemplo de la pantalla declara el gancho de la zapata de lindero.
"""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.server import app
from engine.domain.connected_layout import ConnectedFootingLayout
from engine.foundation.connected_solver import ConnectedFootingGeometry
from engine.optimization.connected_diagnosis import edge_development_diagnosis
from engine.optimization.connected_generator import (
    ConnectedAlternativeSet,
    RejectedSystem,
    RejectionReason,
)

RAIZ = Path(__file__).resolve().parents[1]


def _peticion(gancho_x: str, gancho_y: str) -> dict:
    d = json.loads((RAIZ / "docs/contratos/ejemplos/conectada.zapata.json").read_text(encoding="utf-8"))
    d = copy.deepcopy(d["peticion"])
    d["exterior"]["hook_type_x"], d["exterior"]["hook_type_y"] = gancho_x, gancho_y
    return d


def _disena(gancho_x: str, gancho_y: str) -> dict:
    r = TestClient(app).post("/api/design-connected", json=_peticion(gancho_x, gancho_y))
    assert r.status_code == 200, r.text[:300]
    return r.json()


def test_sin_gancho_el_titular_dice_la_causa_y_el_deficit_del_motor():
    d = _disena("ninguno", "ninguno")
    assert d["accepted_count"] == 0
    titular = d["headline"]
    assert "Diagnóstico:" in titular
    assert "zapata de lindero Z1" in titular and "dirección X" in titular
    assert "E.060 §15.6.2" in titular and "no lo supone" in titular
    # El déficit es el menor de los que el motor escribió en sus descartes: se reconstruye
    # aquí desde el texto de los rechazos, sin llamar a la función que se prueba.
    deficits = [int(m) for r in d["rejected"]
                for m in re.findall(r"\[Z1\] Longitud de desarrollo insuficiente en dirección X: faltan (\d+) mm",
                                    r["detail"])]
    assert deficits and f"faltan {min(deficits)} mm" in titular


def test_con_gancho_en_la_direccion_de_la_viga_no_hay_diagnostico():
    for gx, gy in (("90", "90"), ("180", "ninguno")):
        assert "Diagnóstico" not in _disena(gx, gy)["headline"], (gx, gy)


def test_solo_cuenta_el_gancho_en_la_direccion_de_la_viga():
    # La viga corre sobre X: un gancho en Y no resuelve el desarrollo hacia el lindero.
    assert "Diagnóstico:" in _disena("ninguno", "90")["headline"]


def test_la_nota_no_cambia_estados_ni_recuentos():
    con = _disena("ninguno", "ninguno")
    from engine.reports.connected_report import ConnectedStatusSummary
    sin_nota = ConnectedStatusSummary(
        overall_status=con["overall_status"], rejected_count=con["rejected_count"],
        accepted_count=con["accepted_count"], rejections_by_reason=con["rejections_by_reason"],
    )
    assert con["headline"].startswith(sin_nota.headline)
    assert con["overall_status"] == "FAIL"
    assert set(con["rejections_by_reason"]) == {"NO_CUMPLE"}


def test_la_memoria_lleva_el_mismo_titular():
    peticion = _peticion("ninguno", "ninguno") | {"alternative_id": None}
    html = TestClient(app).post("/api/report-connected", json=peticion).text
    assert "Diagnóstico: en " in html and "no lo supone" in html


# --- La función, con conjuntos sintéticos ------------------------------------

GEO = ConnectedFootingGeometry(exterior_B_m=1, exterior_L_m=1, exterior_h_m=0.5,
                               interior_B_m=1, interior_L_m=1, interior_h_m=0.5)
DESARROLLO = "[Z1] Longitud de desarrollo insuficiente en dirección X: faltan 40 mm."
OTRO = "[Z1] qmax > qadm en la combinación de servicio gobernante \"S1\"."


@pytest.fixture(scope="module")
def layout() -> ConnectedFootingLayout:
    from api import schemas, server
    return server._build_connected_layout(
        schemas.ConnectedDesignRequest.model_validate(_peticion("ninguno", "ninguno")))


def _conjunto(detalles: list[str]) -> ConnectedAlternativeSet:
    return ConnectedAlternativeSet(rejected=[
        RejectedSystem(geometry=GEO, reason=RejectionReason.NO_CUMPLE, detail=d) for d in detalles
    ])


def test_umbral_de_la_mitad_de_los_sistemas_resueltos(layout):
    assert "faltan 40 mm" in edge_development_diagnosis(_conjunto([DESARROLLO, OTRO]), layout)
    assert edge_development_diagnosis(_conjunto([DESARROLLO, OTRO, OTRO]), layout) == ""


def test_los_rechazos_que_no_se_resolvieron_no_cuentan(layout):
    cj = _conjunto([DESARROLLO])
    cj.rejected.append(RejectedSystem(geometry=GEO, reason=RejectionReason.GEOMETRIA_IMPOSIBLE, detail="x"))
    assert "en 1 de 1 sistemas resueltos" in edge_development_diagnosis(cj, layout)
    solo_geometria = ConnectedAlternativeSet(rejected=cj.rejected[1:])
    assert edge_development_diagnosis(solo_geometria, layout) == ""


def test_con_gancho_declarado_la_funcion_calla(layout):
    con_gancho = layout.model_copy(update={"exterior": layout.exterior.model_copy(update={"hook_type_x": "90"})})
    assert edge_development_diagnosis(_conjunto([DESARROLLO]), con_gancho) == ""


def test_el_ejemplo_de_la_pantalla_declara_el_gancho_de_la_zapata_de_lindero():
    fuente = (RAIZ / "ui/src/App.tsx").read_text(encoding="utf-8")
    bloque = fuente[fuente.index("const DEFAULT_CONNECTED"):]
    exterior = bloque[bloque.index("exterior: {"):bloque.index("interior: {")]
    assert 'hook_type_x: "90"' in exterior and 'hook_type_y: "90"' in exterior
