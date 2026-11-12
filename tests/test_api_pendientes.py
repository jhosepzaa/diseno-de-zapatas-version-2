"""Tabla «por qué dice NO VERIFICADO y cómo se resuelve» (`api/pendientes.py`, 2026-10-31).

Pasó de la interfaz a la API para que la usen la pantalla y el agente sin duplicar el mapa.
Mismas pruebas que tenía `ui/src/lib/pendientes.test.ts`, más la ruta.
"""

from fastapi.testclient import TestClient

from api.pendientes import ContextoPendientes, pendientes_no_verificado
from api.server import app


def entrada(id_, status="NO VERIFICADO", scope=None):
    return {"id": id_, "scope": scope, "description": f"desc {id_}", "equation_symbolic": "",
            "equation_substituted": "", "result_value": 0, "result_unit": "",
            "hypotheses": [f"hipótesis del motor para {id_}"], "governing_combo": None,
            "code_name": "", "code_reference": "", "status": status, "open_tbd": None}


BASE = dict(modoDirecto=False, muDeclarado=True)


def ctx(**k):
    return ContextoPendientes(**{**BASE, **k})


def test_solo_toma_las_no_verificado_una_por_ambito_e_id_con_la_explicacion_del_motor():
    p = pendientes_no_verificado(
        [entrada("flexure_x", "PASS"), entrada("sliding", scope="zap_ext"),
         entrada("sliding", scope="zap_ext"), entrada("sliding", scope="zap_int")],
        ctx(muDeclarado=False))
    assert [x.clave for x in p] == ["zap_ext:sliding", "zap_int:sliding"]
    assert p[0].porque == "hipótesis del motor para sliding"


def test_deslizamiento_sin_mu_pide_mu_y_con_mu_en_modo_directo_pide_el_modo_por_tipos():
    sin_mu = pendientes_no_verificado([entrada("sliding")], ctx(muDeclarado=False))[0]
    assert sin_mu.tipo == "dato" and "μ" in sin_mu.comoResolver
    directo = pendientes_no_verificado([entrada("sliding")], ctx(modoDirecto=True))[0]
    assert "CM, CV y sismo" in directo.comoResolver
    assert pendientes_no_verificado([entrada("overturning_x")], ctx(modoDirecto=True))[0].tipo == "dato"


def test_conectada_rigidez_par_puro_y_peso_propio_de_la_viga():
    rigidez, par, factor = pendientes_no_verificado(
        [entrada("uniform_pressure_premise", scope="sistema"), entrada("couple_transfer_mode", scope="sistema"),
         entrada("beam_self_weight_mode", scope="sistema")],
        ctx(modoDirecto=True, factorPesoVigaDeclarado=False))
    assert "§15.2.6" in rigidez.comoResolver
    assert "Equilibrio en la cimentación" in par.comoResolver
    assert "factor de carga muerta" in factor.comoResolver
    zb = pendientes_no_verificado([entrada("beam_self_weight_mode")], ctx(factorPesoVigaDeclarado=True))[0]
    assert "z_b" in zb.comoResolver


def test_la_premisa_de_rigidez_tiene_la_misma_accion_en_los_dos_modelos_de_analisis():
    """Pedido de planta (2026-11-12, caso T2 de C4): con CUERPO_RIGIDO la premisa se llama
    `rigid_body_premise` y salía como limitación sin acción, cuando la levanta la misma declaración."""
    articulado = pendientes_no_verificado([entrada("uniform_pressure_premise", scope="sistema")], ctx())[0]
    rigido = pendientes_no_verificado([entrada("rigid_body_premise", scope="sistema")], ctx())[0]
    assert rigido.tipo == "dato" and "§15.2.6" in rigido.comoResolver
    assert rigido.comoResolver == articulado.comoResolver
    assert rigido.clave == "sistema:rigid_body_premise"


def test_lo_que_no_depende_de_un_dato_se_dice_como_limitacion():
    for id_ in ("punching", "transverse_strip_C1", "beam_confinement"):
        p = pendientes_no_verificado([entrada(id_)], ctx())[0]
        assert p.tipo == "limitacion", id_
        assert "no tiene implementada" in p.comoResolver
    assert pendientes_no_verificado([entrada("beam_lateral_system")], ctx(sistemaLateralDeclarado=False))[0].tipo == "dato"
    assert pendientes_no_verificado([entrada("beam_lateral_system")], ctx(sistemaLateralDeclarado=True))[0].tipo == "limitacion"


def test_sin_entradas_no_verificado_no_hay_nada():
    assert pendientes_no_verificado([entrada("flexure_x", "PASS"), entrada("x", "WARNING")], ctx()) == []
    assert pendientes_no_verificado(None, ctx()) == []


def test_acepta_la_traza_del_motor_y_la_ruta_da_lo_mismo():
    """La función recibe tanto entradas `CalculationTraceEntry` como su JSON; la ruta, el JSON."""
    from engine.results.calculation_trace import CalculationTraceEntry
    from engine.results.status import CheckStatus

    motor = CalculationTraceEntry(
        id="sliding", description="Deslizamiento", equation_symbolic="", equation_substituted="",
        result_value=0.0, result_unit="", hypotheses=["sin μ"], code_name="E.020",
        code_reference="art. 22", status=CheckStatus.NOT_VERIFIED)
    directa = pendientes_no_verificado([motor], ctx(muDeclarado=False))
    assert [(p.clave, p.tipo) for p in directa] == [(":sliding", "dato")]

    r = TestClient(app).post("/api/pendientes", json={
        "traza": [motor.model_dump(mode="json")], "contexto": {**BASE, "muDeclarado": False}})
    assert r.status_code == 200
    assert r.json()["pendientes"] == [p.model_dump() for p in directa]
