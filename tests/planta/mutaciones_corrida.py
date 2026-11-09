"""Fallos deliberados en memoria: cada prueba debe detectarlos, sin tocar el motor."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import pytest
from planta import corrida


def main(op):
    src = Path(corrida.__file__).read_text(encoding='utf8')
    viejo, nuevo, prueba = {
        'nudo_duplicado': ("if n in fuente['columnas']:", "if False:",
            'test_lineas_originales_y_resultante_reconstruida_sin_llamar_al_traslado'),
        'referencia': ("_cargas(lectura, [n], x, y, 'nudo:'+n, [])", "_cargas(lectura, [n], 0, 0, 'nudo:'+n, [])",
            'test_lineas_originales_y_resultante_reconstruida_sin_llamar_al_traslado'),
        'archivo_obsoleto': ("if any(not (math.isclose", "if False and any(not (math.isclose",
            'test_rechaza_distribucion_vieja_linea_parcial_y_mezcla_de_lineas'),
    }[op]
    assert viejo in src
    ns = dict(vars(corrida)); exec(src.replace(viejo, nuevo, 1), ns)
    corrida.columnas = ns['columnas']
    codigo = pytest.main(['-q','-p','no:cacheprovider',f'tests/planta/test_corrida.py::{prueba}'])
    if codigo != 1:
        raise SystemExit(f'Mutación {op} no detectada: {codigo}')
    print('MUTACION DETECTADA: '+op)


if __name__ == '__main__': main(sys.argv[1])
