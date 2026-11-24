"""Solución A (decisión del proyectista, 2026-11-24): la fusión AC-7 no colapsa el sistema en una sola zapata."""
from planta import grupo_zapatas, motor
from planta.grupo_zapatas import PLATEA_MOTIVO, SIN_EXIGENCIA_SISMICA, colapsa


def test_colapsa_si_queda_una_zapata_o_ninguna_viga():
    assert colapsa({"sistema": {"zapatas": [{"label": "A"}], "vigas": []}})
    assert colapsa({"sistema": {"zapatas": [{"label": "A"}, {"label": "B"}], "vigas": []}})
    assert not colapsa({"sistema": {"zapatas": [{"label": "A"}, {"label": "B"}], "vigas": [{"a": "A", "b": "B"}]}})


def test_el_motor_del_grupo_recibe_un_mensaje_claro_y_no_el_de_validacion():
    dto, faltan = motor.validar_peticion("grupo_zapatas", {"footings": [{"label": "A"}], "beams": []})
    assert dto is None and faltan == [PLATEA_MOTIVO]
    assert "platea" in PLATEA_MOTIVO


def test_la_marca_sin_exigencia_sismica_no_llega_al_motor():
    assert SIN_EXIGENCIA_SISMICA in grupo_zapatas.CAMPOS_DE_PLANTA
    peticion = {"footings": [], SIN_EXIGENCIA_SISMICA: True, "sistema": {}}
    assert SIN_EXIGENCIA_SISMICA not in grupo_zapatas.peticion_del_motor(peticion)


def test_la_traza_de_la_platea_es_no_verificada_y_mide_la_cobertura():
    from types import SimpleNamespace
    from engine.results.status import CheckStatus
    from planta.modelo import UnitsInput
    proyecto = SimpleNamespace(
        unidades=UnitsInput(),
        terreno=SimpleNamespace(lote=SimpleNamespace(puntos=lambda: [(0, 0), (10, 0), (10, 10), (0, 10)])))
    fila = {"footings": [{"B_m": 4.0, "L_m": 5.0}, {"B_m": 3.0, "L_m": 10.0}]}
    t = grupo_zapatas.traza_platea(proyecto, fila, [("A", "B", "V A-B: ℓn = 0.10 m < 4h = 2.40 m (§21.5)")], "T0001")
    assert t.status is CheckStatus.NOT_VERIFIED
    # (4·5 + 3·10) / (10·10) = 50 %.
    assert "50.0 m² de 100.0 m² del lote (50 %)" in t.equation_substituted
