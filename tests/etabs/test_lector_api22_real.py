"""Lectura real por la API de ETABS 22. Abre ETABS (licencia) y tarda ~1 min: solo corre si se
indica el modelo en la variable de entorno ETABS22_MODELO. Copia el modelo a una carpeta
temporal; el archivo indicado no se toca."""

import os

import pytest

MODELO = os.environ.get("ETABS22_MODELO")
pytestmark = pytest.mark.skipif(not MODELO, reason="ETABS22_MODELO no declarado: no se abre ETABS")


def test_lectura_real(tmp_path):
    from etabs.lector_api22 import leer

    lectura = leer(MODELO, casos=["Carga Muerta", "Carga Viva"], carpeta_temporal=tmp_path)
    assert lectura.apoyos and lectura.reacciones
    assert lectura.base_comprobada == ["Carga Muerta", "Carga Viva"]
    assert not [a for a in lectura.avisos if "base de ETABS" in a]
