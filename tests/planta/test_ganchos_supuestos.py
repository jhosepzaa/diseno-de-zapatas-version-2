"""M5 (2026-11-23): gancho de 90° supuesto en la parrilla inferior por la planta, nunca por el motor."""
from planta.ganchos import GANCHO_SUPUESTO, MARCA, completar, trazas


def test_sin_declarar_la_planta_supone_90_y_lo_marca():
    salida = {"search": {"B_min_m": 1.0}}
    completar("aislada", salida, {})
    assert salida["search"]["hook_type_x"] == salida["search"]["hook_type_y"] == GANCHO_SUPUESTO
    assert salida[MARCA] == {"search.hook_type_x": "90", "search.hook_type_y": "90"}
    t = trazas(salida, "G1")
    assert len(t) == 1 and t[0].description.startswith("SUPUESTO") and t[0].result_value == 2


def test_lo_declarado_prevalece_incluida_la_barra_recta():
    salida = {"search": {"hook_type_x": "ninguno", "hook_type_y": "180"}}
    completar("aislada", salida, {"search": {"hook_type_x": "ninguno", "hook_type_y": "180"}})
    assert salida["search"] == {"hook_type_x": "ninguno", "hook_type_y": "180"}
    assert MARCA not in salida and trazas(salida, "G1") == []


def test_al_volver_a_derivar_el_supuesto_sigue_siendolo():
    primera = {"exterior": {}, "interior": {"hook_type_x": "ninguno"}}
    completar("conectada", primera, {})
    assert primera["interior"]["hook_type_x"] == "ninguno"                 # declarado: no se toca
    assert set(primera[MARCA]) == {"exterior.hook_type_x", "exterior.hook_type_y", "interior.hook_type_y"}
    segunda = {k: (dict(v) if isinstance(v, dict) else v) for k, v in primera.items()}
    completar("conectada", segunda, primera)
    assert segunda[MARCA] == primera[MARCA]
    # El proyectista cambia uno: deja de ser supuesto.
    tercera = {k: (dict(v) if isinstance(v, dict) else v) for k, v in segunda.items()}
    tercera["exterior"]["hook_type_x"] = "180"
    completar("conectada", tercera, segunda)
    assert tercera["exterior"]["hook_type_x"] == "180" and "exterior.hook_type_x" not in tercera[MARCA]


def test_combinada_y_corrida_usan_sus_campos_y_otras_tipologias_no_se_tocan():
    for tip in ("combinada", "corrida"):
        s = {}
        completar(tip, s, {})
        assert s["search"] == {"hook_type_longitudinal": "90", "hook_type_transverse": "90"}
    s = {"x": 1}
    completar("grupo_zapatas", s, {})
    assert s == {"x": 1}
