"""Mutantes en memoria: no escribe fuentes ni bytecode; prueba real en proceso separado."""
import importlib
from pathlib import Path
import sys

import pytest

CASOS = {
    'estado_api': ('agente.bucle', [('except (anthropic.APIConnectionError, anthropic.APIStatusError)', 'except anthropic.APIConnectionError')], 'test_estado_api_no_es_500_local_y_permite_siguiente_mensaje'),
    'herramienta_inesperada': ('agente.bucle', [('except Exception:', 'except ArithmeticError:')], 'test_toda_herramienta_tiene_resultado_aunque_falle_inesperadamente[True]'),
    'resultado_error': ('agente.bucle', [(', "is_error": True}', '}')], 'test_toda_herramienta_tiene_resultado_aunque_falle_inesperadamente[False]'),
    'turno_parcial': ('agente.bucle', [('sesion.mensajes.append({"role": "assistant", "content": aviso})', 'pass')], 'test_fallo_a_mitad_conserva_resultados_y_cierra_turno'),
    'retiro_inicial': ('agente.bucle', [('del sesion.mensajes[inicio:]', 'pass')], 'test_estado_api_no_es_500_local_y_permite_siguiente_mensaje'),
    'reintentos_probe': ('agente.prueba_conexion', [('anthropic.Anthropic(max_retries=0)', 'anthropic.Anthropic(max_retries=2)')], 'test_prueba_desactiva_reintentos_de_sdk'),
    'esfuerzo': ('agente.transporte', [('output_config={"effort": cfg.esfuerzo}', 'output_config={"effort": "low"}')], 'test_prueba_una_sola_llamada_mismos_parametros_sin_datos'),
    'redaccion': ('agente.transporte', [('texto = re.sub(r"(?i)(?:authorization|x-api-key|api[_ -]?key|bearer)[^\\r\\n]*",', 'texto = re.sub(r"NO_COINCIDE",')], 'test_diagnostico_no_publica_cabeceras'),
}

nombre = sys.argv[1]
modulo, cambios, prueba = CASOS[nombre]
mod = importlib.import_module(modulo)
fuente = Path(mod.__file__).read_text(encoding='utf8')
for antes, despues in cambios:
    assert antes in fuente, (nombre, 'Mutación no aplicada')
    fuente = fuente.replace(antes, despues)
exec(compile(fuente, mod.__file__, 'exec'), mod.__dict__)
codigo = pytest.main(['-q', f'tests/agente/test_preparacion_api.py::{prueba}'])
print(f'MUTACION {nombre}: pytest={codigo}')
raise SystemExit(0 if codigo == 1 else 1)
