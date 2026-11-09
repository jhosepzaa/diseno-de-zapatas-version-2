"""La memoria conjunta del proyecto con una corrida: pedido de la sesión de planta (2026-11-08).

La corrida se presenta como corrida y no como combinada, con su armado transversal por metro.
"""

import json
from pathlib import Path

from fastapi.testclient import TestClient

from api.server import app
from planta import evaluacion, modelo, unidades

RAIZ = Path(__file__).resolve().parents[1]
cliente = TestClient(app)


def _proyecto(declaracion="CUERPO_RIGIDO"):
    v1 = json.loads((RAIZ / "ui/e2e/fixtures/corrida.zapata.json").read_text(encoding="utf8"))
    v1["peticion"]["strip"]["rigid_body_declaration"] = declaracion
    p = modelo.guardar(modelo.abrir(v1))
    p["terreno"]["lote"] = {"vertices": [dict(x_m=x, y_m=y) for x, y in [(-5, -5), (25, -5), (25, 5), (-5, 5)]]}
    p["grupos"][0]["aprobacion"] = {"estado": "aprobado", "decidido_en": "2026-11-08T00:00:00Z"}
    return unidades.regenerar_peticiones(p)


def _memoria(d):
    r = cliente.post("/api/proyecto-planta/memoria", json={"proyecto": d})
    assert r.status_code == 200, r.text[:500]
    return r.text


def test_la_corrida_se_presenta_como_corrida_y_no_como_combinada():
    t = _memoria(_proyecto())
    assert "Zapata corrida" in t and "1 zapata corrida" in t
    assert "Zapata combinada" not in t and "zapatas combinadas" not in t and "zapata combinada" not in t


def test_el_armado_transversal_es_el_de_su_traza_por_metro():
    d = _proyecto()
    p = modelo.abrir(d)
    g = p.grupos[0]
    ev = evaluacion.evaluar(p, g.id, g.tipologia, g.miembros, g.peticion)
    fila = next(a for a in ev.resultado.respuesta["top"] if a["id"] == ev.elegida.id)
    entrada = next(e for e in fila["trace"] if e["id"].startswith("transverse_strip_"))
    t = _memoria(d)
    assert f"As = {entrada['result_value']:.2f} cm²/m (transversal, por metro)" in t
    assert "armado corre en toda la longitud" in t


def test_el_recubrimiento_superior_de_la_corrida_se_declara():
    assert "Recubrimiento de la cara superior (corridas)" in _memoria(_proyecto())


def test_sin_rigidez_declarada_la_memoria_no_la_presenta_como_conforme():
    t = _memoria(_proyecto("NO_EVALUADA"))
    assert "NO VERIFICADA" in t
    assert "Rigidez longitudinal de la corrida" in t
