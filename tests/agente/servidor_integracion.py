"""Servidor de prueba de UI/API, con conversación local simulada. No llama a Anthropic.

Uso explícito: AGENTE_PRUEBA_LOCAL=1 python -m tests.agente.servidor_integracion
Sirve solo 127.0.0.1:8023. No usar para proyectos reales: devuelve una propuesta de nombre.
"""
import os
from pathlib import Path


def main():
    if os.environ.get('AGENTE_PRUEBA_LOCAL') != '1':
        raise SystemExit('Requiere AGENTE_PRUEBA_LOCAL=1; este servidor es solo de pruebas.')
    from agente import bucle, config
    from api.server import app
    from fastapi.staticfiles import StaticFiles
    import uvicorn

    def conversar(s, texto):
        entrada = {'accion': 'cambiar_dato', 'resumen': 'Renombrar ejemplo',
                   'justificacion': 'Propuesta simulada para probar la aprobación explícita.',
                   'cambios': [{'ruta': 'nombre', 'valor': 'Ejemplo revisado por el proyectista'}]}
        tid = s.ejecutar('proponer', entrada)['tarjeta']
        return {'respuesta': 'Preparé una propuesta de nombre. Los datos de ingeniería permanecen iguales.',
                'motivo_fin': 'end_turn', 'herramientas': [{'herramienta': 'proponer', 'entrada': entrada, 'ok': True}],
                'tarjetas_nuevas': [s.tarjetas[tid].a_json()], 'uso': {}}
    bucle.conversar = conversar
    config.hay_credenciales = lambda: True
    config.leer = lambda: config.Config('simulado-local', 'high', False, 6)
    config.PRIVACIDAD = 'PRUEBA LOCAL CON RESPUESTAS SIMULADAS. En el modo real salen de esta máquina los datos indicados en el aviso de privacidad. Este servidor de prueba no llama a Anthropic.'
    app.mount('/', StaticFiles(directory=str(Path(__file__).resolve().parents[2] / 'ui' / 'dist'), html=True), name='ui-prueba')
    uvicorn.run(app, host='127.0.0.1', port=8023)


if __name__ == '__main__':
    main()
