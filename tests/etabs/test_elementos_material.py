"""Placa o muro de albañilería por el material del muro en ETABS (pedido del proyectista, 2026-11-17).

El tipo del material del pier en ETABS decide: «Masonry» → muro de albañilería; «Concrete» → placa; otro material, o
tipos distintos en un mismo pier → no se importa. Sin material leído (lecturas archivadas antes de la regla) se propone
placa, como antes, con un aviso. Los valores esperados se escriben a mano.
"""

from etabs import elementos as el
from etabs.lectura import a_json, desde_json
from planta import modelo
from tests.etabs.test_elementos_caras import _col


def _borde(pier, a, b, t, tipo_material, material="M"):
    return el.BordeMuro(pier, pier + "-1", t, a, b, material, tipo_material)


def _proponer(columnas=(), muros=()):
    r = el.proponer_elementos(el.GeometriaEtabs(columnas=list(columnas), bordes=list(muros)), "22")
    return r, {f["elemento"]["id"]: f for f in r["elementos"]}


def test_albanileria_es_muro_y_concreto_es_placa():
    r, por_id = _proponer(muros=[_borde("MY1", (0.0, 0.0), (0.0, 4.0), 0.13, "Masonry", "Albañileria"),
                                 _borde("PL1", (3.0, 0.0), (3.0, 2.0), 0.25, "Concrete", "f'c 210")])
    assert por_id["MY1"]["elemento"]["tipo"] == "muro"
    assert por_id["MY1"]["origen"]["material"] == "Albañileria"
    assert por_id["PL1"]["elemento"]["tipo"] == "placa"
    # El muro propuesto es un elemento válido del proyecto (rectangular y alargado).
    e = modelo.Elemento.model_validate(por_id["MY1"]["elemento"])
    assert e.tipo_motor == "MURO_ALBANILERIA"
    assert not r["no_importados"]


def test_el_muro_de_albanileria_tambien_va_entre_caras():
    # Columna 0,40 × 0,25 en (0,2; 0,125) y muro de albañilería de 0,13 de (0,2; 0,125) a (0,2; 4,4): empieza en la cara
    # superior de la columna (y = 0,25) y es un muro, no una placa.
    _, por_id = _proponer([_col("C1", 0.2, 0.125, 0.4, 0.25)],
                          [_borde("MY1", (0.2, 0.125), (0.2, 4.4), 0.13, "Masonry")])
    e = por_id["MY1"]["elemento"]
    assert e["tipo"] == "muro"
    assert round(e["seccion"]["bx_m"], 9) == round(4.4 - 0.25, 9)


def test_otro_material_o_materiales_mezclados_no_se_importan():
    r, por_id = _proponer(muros=[
        _borde("A1", (0.0, 0.0), (0.0, 3.0), 0.2, "Steel"),
        el.BordeMuro("A2", "A2-1", 0.2, (5.0, 0.0), (5.0, 1.0), "M1", "Concrete"),
        el.BordeMuro("A2", "A2-2", 0.2, (5.0, 1.0), (5.0, 2.0), "M2", "Masonry")])
    assert not por_id
    motivos = {n["etabs"]: n["motivo"] for n in r["no_importados"]}
    assert "Steel" in motivos["A1"]
    assert "distintos" in motivos["A2"]


def test_albanileria_en_l_no_se_importa():
    r, por_id = _proponer(muros=[
        el.BordeMuro("L1", "L1-1", 0.13, (0.0, 0.0), (2.0, 0.0), "Alb", "Masonry"),
        el.BordeMuro("L1", "L1-2", 0.13, (0.0, 0.0), (0.0, 2.0), "Alb", "Masonry")])
    assert "L1" not in por_id
    assert "rectos" in r["no_importados"][0]["motivo"]


def test_lectura_sin_material_propone_placa_y_lo_avisa():
    r, por_id = _proponer(muros=[el.BordeMuro("P1", "P1-1", 0.2, (0.0, 0.0), (0.0, 3.0))])
    assert por_id["P1"]["elemento"]["tipo"] == "placa"
    assert any("Sin material leído en P1" in h for h in r["hipotesis"])


def test_el_material_se_conserva_al_archivar_la_lectura():
    from etabs.lectura import LecturaEtabs
    lectura = LecturaEtabs("22.0.0", "x.EDB", "api22")
    lectura.geometria = el.GeometriaEtabs(bordes=[_borde("MY1", (0.0, 0.0), (0.0, 4.0), 0.13, "Masonry", "Alb")])
    otra = desde_json(a_json(lectura))
    assert otra.geometria.bordes[0].tipo_material == "Masonry"
    # Y una lectura archivada antes de la regla, sin esos campos, sigue abriéndose.
    datos = a_json(lectura)
    for b in datos["geometria"]["bordes"]:
        del b["material"], b["tipo_material"]
    assert desde_json(datos).geometria.bordes[0].tipo_material == ""
