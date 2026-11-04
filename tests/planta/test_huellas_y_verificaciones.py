"""Huellas en coordenadas del proyecto y verificaciones de planta, sin llamar al motor.

Las filas del motor son sintéticas (mismos campos que la API) y las esquinas esperadas
se calculan a mano en cada caso."""

import pytest

from api import schemas
from engine.results.status import CheckStatus
from planta import geometria, modelo, verificaciones
from planta.huellas import Huella, huellas_alternativa

SUELO = {"qadm_kPa": 220.0, "gamma_kNm3": 18.0, "Df_m": 1.0}


def _p(elementos, unidades=None, lado=12.0):
    datos = {"formato": "zapata-proyecto", "version": 2, "materiales": {"fc_MPa": 21.0, "fy_MPa": 420.0},
             "terreno": {"lote": {"vertices": [{"x_m": 0, "y_m": 0}, {"x_m": lado, "y_m": 0},
                                               {"x_m": lado, "y_m": 10 * lado / 12}, {"x_m": 0, "y_m": 10 * lado / 12}]},
                         "suelo": SUELO},
             "elementos": elementos}
    if unidades:
        datos["unidades"] = unidades
    return modelo.abrir(datos)


def _col(i, x, y, b=0.45):
    return {"id": i, "tipo": "columna", "seccion": {"forma": "cuadrada", "bx_m": b, "by_m": b}, "x_m": x, "y_m": y}


def _caja(h: Huella):
    xs, ys = [p[0] for p in h.vertices], [p[1] for p in h.vertices]
    return pytest.approx((min(xs), max(xs), min(ys), max(ys)))


def test_aislada_con_columna_descentrada():
    p = _p([_col("C1", 5, 5)])
    pet = schemas.DesignRequest.model_validate({"column": {"bx_m": 0.45, "by_m": 0.45, "offset_x_m": 0.3, "offset_y_m": -0.2},
                                                "materials": {"fc_MPa": 21, "fy_MPa": 420}, "soil": SUELO,
                                                "combinations": []})
    (h,) = huellas_alternativa(p, "aislada", ["C1"], pet, {"B_m": 2.0, "L_m": 3.0})
    # Centro = columna − desplazamiento = (4,7; 5,2).
    assert _caja(h) == (3.7, 5.7, 3.7, 6.7)


def test_aislada_en_otra_unidad_de_longitud():
    p = _p([_col("C1", 500, 500, 45)], unidades={"length": "cm"}, lado=1200)
    pet = schemas.DesignRequest.model_validate({"column": {"bx_m": 45, "by_m": 45, "offset_x_m": 30},
                                                "materials": {"fc_MPa": 21, "fy_MPa": 420}, "soil": SUELO,
                                                "units": {"length": "cm"}, "combinations": []})
    (h,) = huellas_alternativa(p, "aislada", ["C1"], pet, {"B_m": 2.0, "L_m": 3.0})
    assert _caja(h) == (3.7, 5.7, 3.5, 6.5)    # SI, siempre


def _combinada(eje, offsets=(0.0, 0.0), borde=0.25):
    cols = [{"label": "A", "bx_m": 0.45, "by_m": 0.45, "distance_from_first_m": 0.0, "transverse_offset_m": offsets[0]},
            {"label": "B", "bx_m": 0.45, "by_m": 0.45, "distance_from_first_m": 3.0, "transverse_offset_m": offsets[1]}]
    return schemas.CombinedDesignRequest.model_validate({
        "columns": cols, "materials": {"fc_MPa": 21, "fy_MPa": 420}, "soil": SUELO,
        "search": {"longitudinal_direction": eje, "first_column_edge_distance_m": borde}})


def test_combinada_en_x_con_corrimiento():
    p = _p([_col("A", 4, 5), _col("B", 7, 5.4)])
    pet = _combinada("X", offsets=(0.1, 0.5))   # línea de referencia: y = 5 − 0,1 = 4,9
    fila = {"length_m": 4.0, "width_m": 2.0, "first_column_edge_distance_m": 0.5, "transverse_shift_m": 0.3}
    (h,) = huellas_alternativa(p, "combinada", ["A", "B"], pet, fila)
    # Largo: de 4 − 0,5 = 3,5 a 7,5. Eje transversal en 4,9 + 0,3 = 5,2; ancho 2 → [4,2; 6,2].
    assert _caja(h) == (3.5, 7.5, 4.2, 6.2)


def test_combinada_en_y_sin_borde_en_la_fila_usa_el_declarado():
    p = _p([_col("A", 6, 2), _col("B", 6, 5)])
    pet = _combinada("Y", borde=0.25)
    fila = {"length_m": 3.5, "width_m": 1.5, "first_column_edge_distance_m": None, "transverse_shift_m": 0.0}
    (h,) = huellas_alternativa(p, "combinada", ["A", "B"], pet, fila)
    assert _caja(h) == (5.25, 6.75, 1.75, 5.25)


def _conectada(eje, edge, fc):
    c = {"bx_m": 0.45, "by_m": 0.45, "combinations": []}
    return schemas.ConnectedDesignRequest.model_validate({
        "analysis_model": "CUERPO_RIGIDO", "couple_transfer_mode": "EQUILIBRIO_EN_CIMENTACION",
        "exterior": {**c, "label": "E"}, "interior": {**c, "label": "I"},
        "anchor": {"edge": edge, "face_clearance_m": fc},
        "beam": {"b_m": 0.35, "h_m": 1.0, "d_m": 0.9, "support_mode": "SIN_APOYO", "self_weight_mode": "DESPRECIADO"},
        "axis_distance_m": 5.5, "longitudinal_axis": eje,
        "materials": {"fc_MPa": 21, "fy_MPa": 420}, "soil": SUELO, "search": {}})


FILA_CON = {"exterior_B_m": 2.5, "exterior_L_m": 4.0, "interior_B_m": 3.0, "interior_L_m": 2.0}


def test_conectada_en_x_desde_el_lindero_menor():
    p = _p([_col("E", 1, 5), _col("I", 6.5, 5)])
    ext, inn, viga = huellas_alternativa(p, "conectada", ["E", "I"], _conectada("X", "X_MIN", 0.775), FILA_CON)
    # Borde del lindero: 1 − 0,775 − 0,225 = 0. Exterior [0; 2,5] × [3; 7].
    assert _caja(ext) == (0.0, 2.5, 3.0, 7.0)
    assert _caja(inn) == (5.0, 8.0, 4.0, 6.0)
    assert _caja(viga) == (2.5, 5.0, 4.825, 5.175)


def test_conectada_en_x_desde_el_lindero_mayor():
    p = _p([_col("E", 11, 5), _col("I", 5.5, 5)])
    ext, inn, viga = huellas_alternativa(p, "conectada", ["E", "I"], _conectada("X", "X_MAX", 0.0), FILA_CON)
    # Borde en 11 + 0,225 = 11,225; la exterior va hacia −X.
    assert _caja(ext) == (8.725, 11.225, 3.0, 7.0)
    assert _caja(inn) == (4.0, 7.0, 4.0, 6.0)
    assert _caja(viga) == (7.0, 8.725, 4.825, 5.175)


def test_conectada_en_y_y_sin_vano():
    p = _p([_col("E", 6, 1), _col("I", 6, 3)])
    fila = {"exterior_B_m": 4.0, "exterior_L_m": 2.5, "interior_B_m": 2.0, "interior_L_m": 3.0}
    piezas = huellas_alternativa(p, "conectada", ["E", "I"], _conectada("Y", "Y_MIN", 0.775), fila)
    assert [h.pieza for h in piezas] == ["zapata_exterior", "zapata_interior"]   # vano ≤ 0: sin viga
    assert _caja(piezas[0]) == (4.0, 8.0, 0.0, 2.5)
    assert _caja(piezas[1]) == (5.0, 7.0, 1.5, 4.5)


# ----------------------------------------------------------------- verificaciones

LOTE_U = [(0, 0), (10, 0), (10, 10), (7, 10), (7, 5), (3, 5), (3, 10), (0, 10)]


def _entrada_valida(t):
    assert t.scope == "proyecto"
    assert t.hypotheses and all(h.strip() for h in t.hypotheses)
    assert t.equation_symbolic and t.equation_substituted and t.result_unit and t.code_reference


def test_contencion_traza_y_vertice_que_sale():
    dentro = Huella("zapata", geometria.rectangulo(1.5, 2, 2, 2))
    sale = Huella("viga", geometria.rectangulo(9.5, 2, 2, 2))
    muesca = Huella("zapata_interior", [(3, 5), (7, 5), (7, 10), (3, 10)])
    a, b, c = verificaciones.contencion("G1.ALT-1", [dentro, sale, muesca], LOTE_U)
    for t in (a, b, c):
        _entrada_valida(t)
    assert (a.status, b.status, c.status) == (CheckStatus.PASS, CheckStatus.FAIL, CheckStatus.FAIL)
    assert b.result_value == 2 and "vértice 2 (10.500; 1.000)" in b.equation_substituted
    assert c.result_value == 0 and "atraviesa" in c.equation_substituted
    assert a.id == "contencion_lote.G1.ALT-1.zapata"


def test_interferencia_estados():
    a = [Huella("zapata", geometria.rectangulo(0, 0, 2, 2))]
    pegada = [Huella("zapata", geometria.rectangulo(2, 0, 2, 2))]
    cerca = [Huella("zapata", geometria.rectangulo(2.2, 0, 2, 2))]
    lejos = [Huella("zapata", geometria.rectangulo(3, 0, 2, 2))]
    encima = [Huella("viga", geometria.rectangulo(1.5, 0, 2, 0.3))]
    casos = [
        (encima, 0.3, CheckStatus.FAIL),
        (pegada, None, CheckStatus.NOT_VERIFIED),   # sin holgura: solo la superposición
        (cerca, 0.3, CheckStatus.WARNING),          # 0,2 < 0,3
        (lejos, 0.3, CheckStatus.PASS),             # 1,0 ≥ 0,3
        (pegada, 0.0, CheckStatus.PASS),            # tocarse no es superponerse
    ]
    for b, holgura, esperado in casos:
        t = verificaciones.interferencia("G1", a, "G2", b, holgura)
        _entrada_valida(t)
        assert t.status is esperado, (b, holgura)
        assert t.open_tbd is None
    assert verificaciones.interferencia("G1", a, "G2", cerca, 0.3).result_value == pytest.approx(0.2)


def test_columnas_ajenas():
    h = [Huella("zapata", geometria.rectangulo(5, 5, 3, 3))]
    t = verificaciones.sobre_columnas_ajenas("G1", h, {"C9": [geometria.rectangulo(6.4, 5, 0.4, 0.4)],
                                                       "C8": [geometria.rectangulo(6.7, 5, 0.4, 0.4)]})
    _entrada_valida(t)
    assert t.status is CheckStatus.FAIL and "C9" in t.equation_substituted and "C8" not in t.equation_substituted


def test_sin_holgura_declarada_se_usa_la_del_programa_y_la_traza_lo_dice():
    """Decisión del proyectista (2026-11-03): 0,10 m cuando el proyecto no declara otra."""
    from types import SimpleNamespace
    assert verificaciones.HOLGURA_MINIMA_PROGRAMA_M == 0.10

    def proyecto(h, unidad="m"):
        return SimpleNamespace(criterios=SimpleNamespace(holgura_minima_m=h), unidades=SimpleNamespace(length=unidad))
    assert verificaciones.holgura_minima_m(proyecto(None)) == (0.10, False)
    assert verificaciones.holgura_minima_m(proyecto(0.3)) == (0.3, True)
    h, declarada = verificaciones.holgura_minima_m(proyecto(25.0, "cm"))   # lo declarado manda, en sus unidades
    assert h == pytest.approx(0.25) and declarada

    a = [Huella("zapata", geometria.rectangulo(0, 0, 2, 2))]
    a_5cm = [Huella("zapata", geometria.rectangulo(2.05, 0, 2, 2))]
    a_15cm = [Huella("zapata", geometria.rectangulo(2.15, 0, 2, 2))]
    t = verificaciones.interferencia("G1", a, "G2", a_5cm, 0.10, holgura_declarada=False)
    _entrada_valida(t)
    assert t.status is CheckStatus.WARNING and verificaciones.HIPOTESIS_HOLGURA_PROGRAMA in t.hypotheses
    t = verificaciones.interferencia("G1", a, "G2", a_15cm, 0.10, holgura_declarada=False)
    assert t.status is CheckStatus.PASS and verificaciones.HIPOTESIS_HOLGURA_PROGRAMA in t.hypotheses
    # Declarada, la traza no atribuye el valor al programa.
    t = verificaciones.interferencia("G1", a, "G2", a_15cm, 0.10)
    assert verificaciones.HIPOTESIS_HOLGURA_PROGRAMA not in t.hypotheses
