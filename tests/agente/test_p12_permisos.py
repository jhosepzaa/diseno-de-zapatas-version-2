"""El conocimiento P12 no autoriza a completar datos del proyectista."""
import copy

import pytest

from agente.sesion import ErrorHerramienta, Sesion
from tests.planta.test_p12_elementos import datos


@pytest.mark.parametrize('ruta,valor', [
    ('elementos.C2.vertical_bar', '3/4"'), ('elementos.C2.vertical_bar_hooked', False),
    ('plantillas.aislada.column.vertical_bar', '3/4"'),
    ('grupos.G1.peticion.columns.0.vertical_bar_hooked', True),
    ('terreno.suelo.FS_overturning_seismic_required', 1.2),
    ('plantillas.aislada.soil.FS_overturning_seismic_required', 1.2),
])
def test_agente_no_propone_barra_gancho_ni_fs(ruta, valor):
    s = Sesion(datos()); antes = copy.deepcopy(s.proyecto)
    with pytest.raises(ErrorHerramienta, match='declaración explícita' if ruta.startswith('elementos.') else 'dato del proyectista'):
        s.ejecutar('proponer', {'accion': 'cambiar_dato', 'resumen': 'cambio', 'justificacion': 'j',
                               'cambios': [{'ruta': ruta, 'valor': valor}]})
    assert s.proyecto == antes and s.tarjetas == {}


def test_agente_lee_datos_de_placa_y_decisiones_sin_modificarlos():
    s = Sesion(datos()); antes = copy.deepcopy(s.proyecto)
    salida = s.ejecutar('leer_proyecto', {})
    assert 'C2' not in salida['fuera_de_alcance']
    assert {'P12-1', 'P12-4', 'P12-5', 'P12-6', 'P12-9'} <= {f['id'] for f in salida['conocimiento_contextual']}
    assert s.proyecto == antes
