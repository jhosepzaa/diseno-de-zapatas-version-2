"""Fila exterior del edificio que no toca el lote (decisión del proyectista, 2026-11-19).

Al ampliar el lote, las columnas que antes estaban al ras dejaban de llevar la viga de R-L hacia la fila siguiente: el
sistema cambiaba de topología, el sismo se repartía de otro modo y la propuesta se quedaba sin solución (despegue en
los extremos de los muros). La regla: la columna de la fila exterior que ya pertenece a un sistema conserva esa viga, y
su zapata se evalúa centrada y al ras del lote, con la columna retirada. Aquí se comprueban la detección, la topología,
la petición de cada posición y que un edificio sin sistema no gana vigas. La búsqueda completa (minutos) no se corre.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from planta import grupo_zapatas, modelo, motor, total
from tests.planta.test_c2_motor import _col, _datos

RAIZ = Path(__file__).resolve().parents[2]
PROYECTO = RAIZ / "proyectos/Edificio-4-niveles/proyecto-importado.zapata.json"
AMPLIACION_M = 1.0


def _datos_proyecto(ampliar_y_m: float = 0.0) -> dict:
    datos = json.loads(PROYECTO.read_text(encoding="utf-8"))
    datos["grupos"] = []
    if ampliar_y_m:
        ys = [v["y_m"] for v in datos["terreno"]["lote"]["vertices"]]
        y0, y1 = min(ys), max(ys)
        for v in datos["terreno"]["lote"]["vertices"]:
            v["y_m"] = y0 - ampliar_y_m if v["y_m"] == y0 else y1 + ampliar_y_m
    return datos


@pytest.fixture(scope="module")
def original():
    return total.preparar(_datos_proyecto())


@pytest.fixture(scope="module")
def ampliado():
    return total.preparar(_datos_proyecto(AMPLIACION_M))


def _topologia(proyecto):
    (s,), fuera = grupo_zapatas.sistemas(proyecto)
    assert fuera == {}
    return s, sorted((v["label"], v["a"], v["b"], v["rigid"], v["regla"]) for v in s.vigas)


def test_la_fila_exterior_se_detecta_con_su_holgura(original, ampliado):
    assert grupo_zapatas.fila_exterior(original) == {}           # el lote llega al edificio por los cuatro lados
    ext = grupo_zapatas.fila_exterior(ampliado)
    assert ext and {l for lados in ext.values() for l in lados} == {"Y_MIN", "Y_MAX"}
    for lados in ext.values():
        assert all(h == pytest.approx(AMPLIACION_M, abs=1e-6) for h in lados.values())
    # Solo los elementos sobre el contorno del edificio: una columna interior no está.
    interiores = [e.id for e in ampliado.elementos if e.tipo == "columna" and e.id not in ext]
    assert interiores


def test_ampliar_el_lote_no_cambia_las_vigas_del_sistema(original, ampliado):
    so, vo = _topologia(original)
    sa, va = _topologia(ampliado)
    assert va == vo
    assert [z["label"] for z in sa.zapatas] == [z["label"] for z in so.zapatas]
    # Lo único que cambia: esas zapatas ya no están al ras, y su posición queda por elegir.
    assert not any(z.get("perimetro") for z in so.zapatas)
    assert any("Y_MIN" in z.get("perimetro", []) for z in sa.zapatas)
    assert any("Y_MAX" in z.get("perimetro", []) for z in sa.zapatas)


def test_las_dos_posiciones_de_la_zapata_exterior(ampliado):
    s, _ = _topologia(ampliado)
    base = grupo_zapatas.base_de_sistema(ampliado, s)
    assert grupo_zapatas.con_fila_exterior(base)
    exteriores = {z["label"]: z["perimetro"] for z in base["sistema"]["zapatas"] if z.get("perimetro")}
    peticiones = {}
    for al_lote in (False, True):
        b = grupo_zapatas.posicion_al_lote(base, al_lote)
        pet = grupo_zapatas.derivar(ampliado, grupo_zapatas.miembros(b), b)
        dto, faltan = motor.validar_peticion("grupo_zapatas", pet)
        assert faltan == [] and dto is not None
        peticiones[al_lote] = {f.label: f for f in dto.footings}
    assert "al_lote" not in base["sistema"]                       # la base no se modifica
    for label, lados in exteriores.items():
        for lado in lados:
            eje = lado[0].lower()
            centrada, al_ras = peticiones[False][label], peticiones[True][label]
            assert getattr(centrada, "edge_" + eje) is None
            assert getattr(al_ras, "edge_" + eje) == lado[2:]
            # La cara de la columna (o de la caja de la zapata bajo muro) queda a la ampliación del lado del lote.
            assert getattr(al_ras, f"clearance_{eje}_m") == pytest.approx(AMPLIACION_M, abs=1e-6)
    # Las demás zapatas no cambian entre una posición y otra.
    for label, f in peticiones[False].items():
        if label not in exteriores:
            assert f.model_dump() == peticiones[True][label].model_dump()


def test_la_traza_dice_que_posicion_se_evaluo(ampliado):
    s, _ = _topologia(ampliado)
    base = grupo_zapatas.base_de_sistema(ampliado, s)
    for al_lote, texto in ((False, "centradas en su columna"), (True, "al ras del lote")):
        t = [e for e in grupo_zapatas.trazas(ampliado, grupo_zapatas.posicion_al_lote(base, al_lote), "T1")
             if e.id == "planta.grupo_zapatas.fila_exterior"]
        assert len(t) == 1 and texto in t[0].equation_substituted and t[0].hypotheses


def test_un_edificio_sin_sistema_no_gana_vigas_por_la_fila_exterior():
    # Tres columnas sueltas con terreno libre alrededor: sin lindero, muros ni tracción no hay sistema, aunque todas
    # estén en el contorno del edificio.
    p = modelo.abrir(_datos([_col("C1", 3.0, 5), _col("C2", 6.5, 5), _col("C3", 9.5, 5)]))
    assert grupo_zapatas.fila_exterior(p)
    sistemas, _ = grupo_zapatas.sistemas(p)
    assert sistemas == []


def test_sin_ampliar_la_base_no_lleva_posicion(original):
    s, _ = _topologia(original)
    base = grupo_zapatas.base_de_sistema(original, s)
    assert not grupo_zapatas.con_fila_exterior(base)
    antes = copy.deepcopy(base)
    grupo_zapatas.derivar(original, grupo_zapatas.miembros(base), base)
    assert base == antes


def _ev(volumen=None, acero=1.0, estado="PASS", motivo="DESPEGUE en C3"):
    from types import SimpleNamespace

    from engine.results.status import CheckStatus

    elegida = None if volumen is None else SimpleNamespace(volumen_m3=volumen, acero_kg=acero)
    return SimpleNamespace(elegida=elegida, estado=CheckStatus(estado), datos_faltantes=[],
                           motivos=[] if elegida else [motivo], fuera_de_alcance=None, error_motor=None)


def test_se_elige_la_posicion_de_menor_volumen():
    centradas, al_ras = _ev(55.24), _ev(47.68)
    nombre, ev, _, comp, aviso = total.elegir_posicion(["C1"], [("centradas", centradas, []), ("al ras del lote", al_ras, [])])
    assert nombre == "al ras del lote" and ev is al_ras
    assert comp["orden_del_motor"] == ["al ras del lote", "centradas"] and comp["sin_solucion"] == []
    assert "55.24" in aviso and "47.68" in aviso and "Se propone al ras del lote" in aviso


def test_sin_solucion_en_una_posicion_queda_la_otra():
    centradas, al_ras = _ev(None), _ev(61.41)
    nombre, ev, _, comp, aviso = total.elegir_posicion(["C1"], [("centradas", centradas, []), ("al ras del lote", al_ras, [])])
    assert ev is al_ras and comp["opciones"] == [dict(tipo="al ras del lote", volumen_concreto_m3=61.41, masa_acero_kg=1.0)]
    assert comp["sin_solucion"] == [dict(tipo="centradas", motivo="DESPEGUE en C3")]
    assert "centradas: sin solución" in aviso


def test_una_posicion_que_falla_no_se_elige_aunque_tenga_menos_volumen():
    centradas, al_ras = _ev(40.0, estado="FAIL"), _ev(61.41)
    _, ev, *_ = total.elegir_posicion(["C1"], [("centradas", centradas, []), ("al ras del lote", al_ras, [])])
    assert ev is al_ras


def test_sin_solucion_en_ninguna_se_informa_la_primera():
    centradas, al_ras = _ev(None, motivo="A"), _ev(None, motivo="B")
    nombre, ev, _, comp, aviso = total.elegir_posicion(["C1"], [("centradas", centradas, []), ("al ras del lote", al_ras, [])])
    assert nombre == "centradas" and ev is centradas and comp["opciones"] == [] and len(comp["sin_solucion"]) == 2
    assert "Se propone" not in aviso
