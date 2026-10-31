"""Lectura de reacciones por apoyo y por caso (C1), con la lectura real del modelo
«MOD 01 1908 V1 PLACA 1a» del proyectista, hecha por la API de ETABS 22 y guardada en
`tests/etabs/datos/placa1a_lectura.json`. Las pruebas no necesitan ETABS."""

import copy
import json
from dataclasses import replace
from pathlib import Path

import pytest

from etabs.lectura import contrastar_base, desde_json

DATOS = json.loads((Path(__file__).parent / "datos" / "placa1a_lectura.json").read_text(encoding="utf-8"))
ESTATICOS = ["Carga Muerta", "Carga Viva", "Peso Propio", "Sismox", "Sismoy", "CM", "CV"]
PEDIDOS = ESTATICOS + ["SDX AMP", "SDY AMP"]


@pytest.fixture
def lectura():
    return desde_json(copy.deepcopy(DATOS))


def test_lo_leido(lectura):
    assert lectura.version_etabs.startswith("22.") and lectura.via == "api22"
    assert len(lectura.apoyos) == 92 and sum(a.empotrado for a in lectura.apoyos) == 32
    assert {round(a.z_m, 3) for a in lectura.apoyos} == {-0.9}
    assert lectura.avisos == [] and lectura.base_comprobada == ESTATICOS


def test_conservacion_frente_a_la_base_de_etabs(lectura):
    contrastar_base(lectura, PEDIDOS)
    assert lectura.avisos == [] and lectura.base_comprobada == ESTATICOS


def _avisos_tras(lectura, cambio):
    cambio(lectura)
    lectura.avisos = []
    contrastar_base(lectura, PEDIDOS)
    return " ".join(lectura.avisos)


def test_falta_un_apoyo_se_detecta(lectura):
    avisos = _avisos_tras(lectura, lambda L: L.reacciones.pop(("278", "Carga Muerta")))
    assert "Carga Muerta: ΣFZ" in avisos


def test_coordenada_equivocada_se_detecta(lectura):
    def mover(L):
        L.apoyos = [replace(a, x_m=a.x_m + 1.0) if a.nombre == "278" else a for a in L.apoyos]
    assert "ΣMY" in _avisos_tras(lectura, mover)


def test_signo_de_momento_equivocado_se_detecta(lectura):
    def girar(L):
        v = L.reacciones[("278", "Sismox")][0]
        L.reacciones[("278", "Sismox")][0] = replace(v, reaccion=replace(v.reaccion, M2=-v.reaccion.M2))
    assert "Sismox: ΣMY" in _avisos_tras(lectura, girar)


def test_espectro_y_envolvente_sin_signo(lectura):
    pasos = [v.paso for v in lectura.reacciones[("278", "SDX AMP")]]
    assert pasos == ["Max", "Min"]


def test_carga_sobre_la_zapata_con_la_conversion_confirmada(lectura):
    ((paso, c),) = lectura.carga("278", "Carga Muerta")
    r = lectura.reacciones[("278", "Carga Muerta")][0].reaccion
    assert (c.P_kN, c.Mx_kNm, c.My_kNm, c.Hx_kN, c.Hy_kN) == (r.F3, -r.M2, r.M1, -r.F1, -r.F2)
    sin_confirmar = replace(lectura, version_etabs="16.2.0")
    with pytest.raises(PermissionError, match="no se habilita"):
        sin_confirmar.carga("278", "Carga Muerta")
