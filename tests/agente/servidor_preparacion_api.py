"""API y bucle reales, cliente Anthropic simulado; solo para E2E de parte A en 8025."""
import os
from pathlib import Path
from types import SimpleNamespace as N


def main():
    if os.environ.get('AGENTE_PRUEBA_LOCAL') != '1':
        raise SystemExit('Requiere AGENTE_PRUEBA_LOCAL=1; no usar con proyectos reales.')
    import anthropic
    import httpx2
    import uvicorn
    from fastapi.staticfiles import StaticFiles
    from agente import config
    from agente.sesion import Sesion
    from api.server import app

    class Cliente:
        def __init__(self):
            self.n = 0
            self.messages = N(create=self.crear)

        def crear(self, **kw):
            self.n += 1
            if self.n == 2:
                raise anthropic.RateLimitError('simulado', body=None,
                    response=httpx2.Response(429, request=httpx2.Request('POST','https://api.anthropic.com')))
            contenido = [N(type='tool_use', id='prueba_1', name='leer_proyecto', input={})] if self.n == 1 else [N(type='text', text='Conversación recuperada sin aplicar cambios.')]
            return N(content=contenido, stop_reason='tool_use' if self.n == 1 else 'end_turn',
                     usage=N(input_tokens=0, output_tokens=0))

    cliente = Cliente()
    anthropic.Anthropic = lambda: cliente
    config.hay_credenciales = lambda: True
    config.leer = lambda: config.Config('simulado-local-parte-A', 'high', False, 6)
    def rota(self, datos):
        raise RuntimeError('Detalle interno simulado: no publicar')
    Sesion._leer_proyecto = rota
    app.mount('/', StaticFiles(directory=str(Path(__file__).resolve().parents[2] / 'ui/dist'), html=True), name='ui-prueba')
    uvicorn.run(app, host='127.0.0.1', port=8025)


if __name__ == '__main__':
    main()
