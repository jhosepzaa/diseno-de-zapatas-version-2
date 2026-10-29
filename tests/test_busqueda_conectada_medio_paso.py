"""Hallazgo AR-3 (opción A, aprobada el 2026-10-29): si la pasada gruesa de la búsqueda
automática de la conectada no encuentra ninguna terna, se repite una vez con la misma malla
corrida medio paso antes de rendirse. Es heurística de búsqueda: no cambia ninguna
verificación, y cuando la gruesa encuentra algo el resultado es el de siempre."""

import copy
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import engine.optimization.auto_search as auto
from api.server import app

EJES = ["ext_long", "ext_transv", "int_long", "int_transv"]
CAMPOS = {
    "ext_long_min_m": 1.0, "ext_long_max_m": 4.0, "ext_long_step_m": 1.0,
    "ext_transv_min_m": 1.0, "ext_transv_max_m": 5.0, "ext_transv_step_m": 1.0,
    "int_long_min_m": 1.0, "int_long_max_m": 8.0, "int_long_step_m": 1.0,
    "int_transv_min_m": 2.0, "int_transv_max_m": 2.0, "int_transv_step_m": 1.0,
    "h_min_m": 0.5, "h_max_m": 0.9, "h_step_m": 0.2,
}


def test_la_malla_corrida_va_medio_paso_adelante_sin_salir_del_rango():
    c = auto.shift_half_step(CAMPOS, EJES)
    # Reconstrucción a mano: mínimo + paso/2, y el último punto que no pasa del máximo.
    assert (c["ext_long_min_m"], c["ext_long_max_m"]) == (1.5, 3.5)
    assert (c["ext_transv_min_m"], c["ext_transv_max_m"]) == (1.5, 4.5)
    assert (c["int_long_min_m"], c["int_long_max_m"]) == (1.5, 7.5)
    assert (c["h_min_m"], c["h_max_m"]) == (0.6, 0.8)
    # Un eje de un solo punto no tiene punto intermedio: se queda como está.
    assert (c["int_transv_min_m"], c["int_transv_max_m"]) == (2.0, 2.0)
    # Los pasos no cambian: el costo es el de la gruesa.
    assert all(c[f"{e}_step_m"] == CAMPOS[f"{e}_step_m"] for e in [*EJES, "h"])


def _conjunto(aceptadas):
    return SimpleNamespace(accepted=aceptadas)


def _terna(B, h):
    g = SimpleNamespace(exterior_B_m=B, exterior_L_m=3.0, interior_B_m=3.0, interior_L_m=3.0, exterior_h_m=h)
    return SimpleNamespace(alternative=SimpleNamespace(geometry=g))


@pytest.fixture
def estimacion(monkeypatch):
    monkeypatch.setattr(auto, "estimate_connected_search", lambda *a, **k: (dict(CAMPOS), "Nota."))
    return SimpleNamespace(longitudinal_axis="X")


def test_si_la_gruesa_encuentra_algo_no_se_corre_la_malla(estimacion):
    llamadas = []

    def ejecutar(campos):
        llamadas.append(campos)
        return _conjunto([_terna(2.0, 0.7)])

    _, nota = auto.auto_connected_search(estimacion, None, None, ejecutar, lambda a: a)
    assert len(llamadas) == 2  # gruesa y fina, como antes
    assert llamadas[0] == CAMPOS
    assert "corrida medio paso" not in nota


def test_si_la_gruesa_no_encuentra_nada_se_repite_corrida_y_se_refina(estimacion):
    llamadas = []

    def ejecutar(campos):
        llamadas.append(campos)
        return _conjunto([] if len(llamadas) == 1 else [_terna(1.5, 0.6)])

    _, nota = auto.auto_connected_search(estimacion, None, None, ejecutar, lambda a: a)
    assert len(llamadas) == 3
    assert llamadas[1] == auto.shift_half_step(CAMPOS, EJES)
    # La fina se centra en la mejor de la pasada corrida.
    assert llamadas[2]["ext_long_min_m"] <= 1.5 <= llamadas[2]["ext_long_max_m"]
    assert "se repitió con la malla corrida medio paso" in nota


def test_si_tampoco_la_corrida_encuentra_nada_se_dice(estimacion):
    llamadas = []

    def ejecutar(campos):
        llamadas.append(campos)
        return _conjunto([])

    conjunto, nota = auto.auto_connected_search(estimacion, None, None, ejecutar, lambda a: a)
    assert len(llamadas) == 2
    assert conjunto.accepted == []
    assert "tampoco la misma malla corrida medio paso" in nota


def test_aragon_p1_en_automatico_ya_encuentra_ternas():
    """El caso que destapó AR-3: con rangos automáticos no encontraba ninguna terna."""
    archivo = json.loads(Path("proyectos/Aragon-CR2-problema-1-conectada.zapata.json").read_text(encoding="utf-8"))
    p = copy.deepcopy(archivo["peticion"])
    p["search"]["auto_ranges"] = True
    # Declaraciones obligatorias sin valor por defecto: las del contraste con el libro
    # (docs/aragon_ejemplos_2026_10_27.md §1).
    p["analysis_model"], p["couple_transfer_mode"] = "ARTICULADO", "EQUILIBRIO_EN_CIMENTACION"
    p["beam"]["support_mode"], p["beam"]["self_weight_mode"] = "SIN_APOYO", "DESPRECIADO"
    r = TestClient(app).post("/api/design-connected", json=p)
    assert r.status_code == 200, r.text[:300]
    j = r.json()
    assert j["accepted_count"] > 0
    assert "se repitió con la malla corrida medio paso" in j["search_note"]
