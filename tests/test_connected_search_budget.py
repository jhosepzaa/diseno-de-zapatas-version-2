"""El tope limita el trabajo secuencial real, además del contador publicado."""
import pytest
from fastapi.testclient import TestClient

from api import server
from engine.optimization import connected_generator as generator
from tests.test_barrido_paralelo_conectada import _montaje
from tests.freeze.cases import CONNECTED_SWEEP_CASES


@pytest.mark.parametrize("budget", [1, 5, 37])
def test_no_calcula_geometrias_que_el_tope_impide_consumir(monkeypatch, budget):
    layout, params, kwargs = _montaje(budget)
    case = CONNECTED_SWEEP_CASES[1]
    layout = case.layout
    params = case.params.model_copy(update={"max_systems": budget})
    kwargs["soil"] = case.soil
    actual_solver = generator.solve_connected_footing
    calculated = []

    def instrumented(layout, geometry, **kw):
        calculated.append(geometry.model_dump())
        return actual_solver(layout, geometry, **kw)

    monkeypatch.setattr(generator, "solve_connected_footing", instrumented)
    result = generator.generate_connected_alternatives(layout, params, workers=1, **kwargs)
    assert len(calculated) == result.evaluated_count <= budget
    assert result.truncated
    assert len(result.accepted) + len(result.rejected) == result.evaluated_count


def test_el_tope_en_la_api_conserva_respuesta_y_evitar_trabajo_sobrante(monkeypatch):
    from pathlib import Path
    import json
    # Ejemplo completo existente; acotamos únicamente el presupuesto de búsqueda.
    root = Path(__file__).resolve().parents[1]
    payload = json.loads((root / "docs/contratos/ejemplos/conectada.zapata.json").read_text(encoding="utf-8"))
    request = payload["peticion"]
    request["search"].update(max_systems=1, h_min_m=.6, h_max_m=1,
                             h_step_m=.2, same_depth_both_footings=False)
    actual_generator = generator.generate_connected_alternatives
    actual_solver = generator.solve_connected_footing
    count = 0

    def instrumented(*args, **kwargs):
        nonlocal count
        count += 1
        return actual_solver(*args, **kwargs)

    def sequential(*args, **kwargs):
        return actual_generator(*args, workers=1, **kwargs)

    monkeypatch.setattr(generator, "solve_connected_footing", instrumented)
    monkeypatch.setattr(generator, "generate_connected_alternatives", sequential)
    response = TestClient(server.app).post("/api/design-connected", json=request)
    assert response.status_code == 200, response.text
    assert count == 1
    assert response.json()["evaluated_count"] == 1
    assert response.json()["truncated"]
