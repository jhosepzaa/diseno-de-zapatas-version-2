"""La copia temporal del modelo de ETABS no se acumula (pedido del proyectista, 2026-11-19).

Sin ETABS: la lectura se sustituye por una que deja archivos en la carpeta de la copia, como hace ETABS al analizar.
"""
from __future__ import annotations

import os
import tempfile
import time

import pytest

from etabs import lector_api22
from etabs.lectura import LecturaEtabs


@pytest.fixture
def entorno(tmp_path, monkeypatch):
    temporal = tmp_path / "temp"
    temporal.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(temporal))
    monkeypatch.setattr(lector_api22, "REINTENTOS_BORRADO", 1)
    modelo = tmp_path / "Edif 4pisos.EDB"
    modelo.write_bytes(b"modelo")
    vistas = []

    def falsa(origen, tmp, casos, analizar):
        tmp.mkdir(parents=True, exist_ok=True)                 # como `_leer_copia`
        (tmp / origen.name).write_bytes(origen.read_bytes())
        (tmp / "Edif 4pisos.Y$$").write_bytes(b"resultados del analisis")
        vistas.append(tmp)
        return LecturaEtabs("22.0.0", str(origen), "api22")

    monkeypatch.setattr(lector_api22, "_leer_copia", falsa)
    return temporal, modelo, vistas


def test_la_copia_se_borra_al_terminar(entorno):
    temporal, modelo, vistas = entorno
    lector_api22.leer(modelo)
    assert vistas and not vistas[0].exists()
    assert list(temporal.iterdir()) == []
    assert modelo.exists()                                    # el archivo del proyectista no se toca


def test_la_copia_se_borra_aunque_la_lectura_falle(entorno, monkeypatch):
    temporal, modelo, _ = entorno

    def falla(origen, tmp, casos, analizar):
        (tmp / origen.name).write_bytes(b"x")
        raise RuntimeError("ETABS devolvió 1 en OpenFile.")

    monkeypatch.setattr(lector_api22, "_leer_copia", falla)
    with pytest.raises(RuntimeError):
        lector_api22.leer(modelo)
    assert list(temporal.iterdir()) == []


def test_se_limpian_los_restos_viejos_y_no_los_recientes(entorno):
    temporal, modelo, _ = entorno
    viejo = temporal / "etabs22_resto"
    viejo.mkdir()
    (viejo / "copia.EDB").write_bytes(b"x")
    antes = time.time() - (lector_api22.HORAS_RESTOS + 1) * 3600
    os.utime(viejo, (antes, antes))
    reciente = temporal / "etabs22_en_curso"                   # otra lectura en marcha: no se toca
    reciente.mkdir()
    ajeno = temporal / "otra_cosa"
    ajeno.mkdir()
    os.utime(ajeno, (antes, antes))
    lector_api22.leer(modelo)
    assert not viejo.exists() and reciente.exists() and ajeno.exists()


def test_la_carpeta_que_da_quien_llama_no_se_borra(entorno, tmp_path):
    _, modelo, vistas = entorno
    propia = tmp_path / "mia"
    lector_api22.leer(modelo, carpeta_temporal=propia)
    assert vistas[0] == propia and propia.exists()


def test_modelo_inexistente_no_crea_carpeta(entorno, tmp_path):
    temporal, _, _ = entorno
    with pytest.raises(FileNotFoundError):
        lector_api22.leer(tmp_path / "no_existe.EDB")
    assert list(temporal.iterdir()) == []
