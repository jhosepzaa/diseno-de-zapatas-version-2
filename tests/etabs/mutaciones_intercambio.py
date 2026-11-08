"""Comprobación deliberada, fuera de la suite normal; no modifica archivos ni engine.

Ejemplo: python -B tests/etabs/mutaciones_intercambio.py signos
Cada ejecución introduce un fallo en memoria y exige que la prueba falle.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import pytest
from etabs import intercambio
from planta import barras


def main(op):
    if op in ('signos', 'tabla', 'duplicacion'):
        viejo, nuevo = {
            'signos': ('signos = (-1,-1,1,-1,-1,-1)', 'signos = (1,1,1,1,1,1)'),
            'tabla': ("else ('AJ','AK','AL','AM','AN','AO')", "else ('G','H','I','J','K','L')"),
            'duplicacion': ("'apoyos':ids,", "'apoyos':ids+ids,"),
        }[op]
        src = Path(intercambio.__file__).read_text(encoding='utf8')
        assert viejo in src, op
        ns = dict(vars(intercambio))
        exec(src.replace(viejo, nuevo), ns)
        for nombre in ('leer', '_tabla', 'agrupar'):
            setattr(intercambio, nombre, ns[nombre])
        prueba = 'tests/etabs/test_intercambio.py::test_archivos_reales_unidades_signos_y_agrupacion_sin_duplicar_columnas'
    else:
        if op == 'barra':
            barras.BARRA_PREDETERMINADA = '3/8"'
        elif op == 'gancho':
            src = Path(barras.__file__).read_text(encoding='utf8')
            viejo = 'gancho if gancho is not None else GANCHO_PREDETERMINADO'
            assert viejo in src
            ns = dict(vars(barras))
            exec(src.replace(viejo, 'gancho if gancho else GANCHO_PREDETERMINADO'), ns)
            barras.efectivos = ns['efectivos']
        else:
            raise ValueError('Elija signos, tabla, duplicacion, barra o gancho.')
        prueba = 'tests/planta/test_barras_supuestas.py::test_supuesto_por_campo_y_declaracion_false_prevalecen_sin_mutar'
    codigo = pytest.main(['-q', '-p', 'no:cacheprovider', prueba])
    if codigo != 1:
        raise SystemExit(f'Mutación {op} no detectada: {codigo}')
    print('MUTACION DETECTADA: ' + op)


if __name__ == '__main__':
    main(sys.argv[1])
