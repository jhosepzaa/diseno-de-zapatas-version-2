"""Una escena 3D por alternativa del Top-N de la combinada (2026-10-22).

Decisión del proyectista: la vista 3D sale de Resultados y el visor principal permite ver
cualquiera de las propuestas. Para eso cada `top[i]` lleva SU escena, como la aislada. Lo
que estos tests protegen:

- cada escena es la de su alternativa —id, huella, peralte y estado— y no la de otra;
- `scene` sigue siendo la de la recomendada (contrato anterior intacto);
- el cambio es aditivo: nada del cálculo cambia por dibujar más escenas.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from api.server import app
from tests.test_api_combined_phase2 import _request


@pytest.fixture(scope="module")
def respuesta():
    res = TestClient(app).post("/api/design-combined", json=_request())
    assert res.status_code == 200, res.text
    datos = res.json()
    assert len(datos["top"]) >= 2, "la petición de referencia debe dar varias alternativas"
    return datos


def test_cada_alternativa_del_top_trae_su_propia_escena(respuesta):
    for alt in respuesta["top"]:
        sc = alt["scene"]
        assert sc is not None, alt["id"]
        assert sc["alternative_id"] == alt["id"]
        assert sc["status"] == alt["status"]
        assert sc["status_label"] == alt["status_label"]
        assert sc["h_m"] == alt["h_m"]
        # La escena nombra B y L por EJE; la alternativa, por significado.
        largo, ancho = (sc["B_m"], sc["L_m"]) if sc["longitudinal_direction"] == "X" else (sc["L_m"], sc["B_m"])
        assert (largo, ancho) == (alt["length_m"], alt["width_m"])
        assert sc["longitudinal_direction"] == alt["longitudinal_direction"]
        assert {c["label"] for c in sc["columns"]} == {c["label"] for c in _request()["columns"]}


def test_la_escena_de_la_respuesta_sigue_siendo_la_de_la_recomendada(respuesta):
    assert respuesta["scene"] == respuesta["top"][0]["scene"]


def test_alternativas_distintas_dan_escenas_distintas(respuesta):
    geometrias = {(a["length_m"], a["width_m"], a["h_m"]) for a in respuesta["top"]}
    escenas = {(a["scene"]["B_m"], a["scene"]["L_m"], a["scene"]["h_m"]) for a in respuesta["top"]}
    assert len(escenas) == len(geometrias)


def test_el_armado_orientativo_viaja_con_cada_escena(respuesta):
    for alt in respuesta["top"]:
        assert alt["scene"]["bars"], alt["id"]
        assert alt["scene"]["bars_note"]


def test_dibujar_las_escenas_no_cambia_el_calculo(respuesta):
    """El resto de cada alternativa no depende de que lleve escena."""
    from api import schemas

    for alt in respuesta["top"]:
        sin = {k: v for k, v in alt.items() if k != "scene"}
        assert schemas.CombinedAlternativeOut.model_validate(sin).scene is None
    # Las filas de la tabla comparativa no llevan escena: no se ha añadido nada ahí.
    assert all("scene" not in fila for fila in respuesta["comparison"])
