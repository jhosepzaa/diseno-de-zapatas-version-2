"""Parte A: fallos, recuperación y conexión mínima; ningún cliente de red real."""

import copy
import json
from types import SimpleNamespace as N

import anthropic
import httpx2 as httpx
import pytest
from fastapi.testclient import TestClient

from agente import bucle, config, prueba_conexion
from agente.sesion import Sesion
from api.server import app
from tests.agente.test_agente import CFG, _herramienta, _texto, _uso
from tests.planta.test_c2_motor import PLANTA, _datos


class Cliente:
    def __init__(self, *guion):
        self.guion = list(guion)
        self.peticiones = []
        self.messages = N(create=self.crear)
        self.beta = N(messages=N(create=self.crear))

    def crear(self, **kw):
        self.peticiones.append(copy.deepcopy(kw))
        coherente(kw['messages'])
        paso = self.guion.pop(0)
        if isinstance(paso, Exception):
            raise paso
        bloques, fin = paso
        return N(content=bloques, stop_reason=fin, usage=_uso(), model=CFG.modelo)


def coherente(mensajes):
    """Reconstrucción independiente de la regla de pares de Messages API."""
    pendientes = []
    for m in mensajes:
        bloques = m['content'] if isinstance(m['content'], list) else []
        if pendientes:
            assert m['role'] == 'user'
            assert [b['tool_use_id'] for b in bloques if isinstance(b, dict) and b.get('type') == 'tool_result'] == pendientes
            pendientes = []
        if m['role'] == 'assistant':
            pendientes = [b.id for b in bloques if getattr(b, 'type', None) == 'tool_use']
    assert not pendientes


def error(estado, mensaje='Detalle privado que no debe salir en la conversación'):
    req = httpx.Request('POST', 'https://api.anthropic.com/v1/messages')
    return anthropic.APIStatusError('No publicar esta excepción', response=httpx.Response(estado, request=req),
                                    body={'error': {'message': mensaje}})


@pytest.fixture(autouse=True)
def sin_red(monkeypatch):
    def prohibido(*a, **kw):
        raise AssertionError('No se permite crear el cliente real en estas pruebas')
    monkeypatch.setattr(anthropic, 'Anthropic', prohibido)


@pytest.mark.parametrize('estado,motivo', [(400,'peticion_rechazada'), (402,'sin_credito'),
    (403,'permiso_denegado'), (404,'modelo_no_disponible'), (413,'peticion_demasiado_grande'),
    (422,'peticion_rechazada'), (429,'limite_de_uso'), (500,'error_del_servicio'),
    (503,'error_del_servicio'), (529,'sobrecarga')])
def test_estado_api_no_es_500_local_y_permite_siguiente_mensaje(estado, motivo):
    s = Sesion(_datos(PLANTA))
    antes = copy.deepcopy(s.proyecto)
    s.mensajes = [{'role':'user','content':'Antes'}, {'role':'assistant','content':'Anterior'}]
    historial = copy.deepcopy(s.mensajes)
    cli = Cliente(error(estado), ([_texto('Recuperado')], 'end_turn'))
    r = bucle.conversar(s, 'Revisar', cliente=cli, cfg=CFG)
    assert r['motivo_fin'] == motivo and r['error_api'] is True
    assert 'modo manual' in r['respuesta'] and 'Detalle privado' not in json.dumps(r)
    assert s.mensajes == historial
    assert bucle.conversar(s, 'Otra consulta', cliente=cli, cfg=CFG)['respuesta'] == 'Recuperado'
    assert s.proyecto == antes


def test_saldo_insuficiente_tambien_llega_como_400():
    s = Sesion(_datos(PLANTA))
    r = bucle.conversar(s, 'Hola', cliente=Cliente(error(400, 'Your credit balance is too low')), cfg=CFG)
    assert r['motivo_fin'] == 'sin_credito'


@pytest.mark.parametrize('fallo', [error(429), error(529),
    anthropic.APIConnectionError(request=httpx.Request('POST','https://api.anthropic.com'))])
@pytest.mark.parametrize('pausa', [False, True])
def test_fallo_a_mitad_conserva_resultados_y_cierra_turno(fallo, pausa):
    s = Sesion(_datos(PLANTA))
    tarjeta = {'accion':'crear_grupo', 'resumen':'Revisar C2 y C3', 'justificacion':'Propuesta, no diseño',
               'tipologia':'combinada', 'miembros':['C2','C3']}
    paso = ([_texto('En curso')], 'pause_turn') if pausa else ([_herramienta('proponer', tarjeta)], 'tool_use')
    cli = Cliente(paso, fallo, ([_texto('Continuación')], 'end_turn'))
    r = bucle.conversar(s, 'Revisar', cliente=cli, cfg=CFG)
    coherente(s.mensajes)
    assert s.mensajes[-1]['role'] == 'assistant'
    assert 'Se conservan' in r['respuesta'] and r['error_api']
    if not pausa:
        assert len(r['tarjetas_nuevas']) == 1 and len(s.tarjetas) == 1
        assert len(s.proyecto['grupos']) == 0 and r['uso']['input_tokens'] == 100
    assert bucle.conversar(s, 'Continúa desde lo obtenido', cliente=cli, cfg=CFG)['respuesta'] == 'Continuación'
    assert len(s.tarjetas) == (0 if pausa else 1)
    assert len(cli.peticiones) == 3


@pytest.mark.parametrize('despacho', [False, True])
def test_toda_herramienta_tiene_resultado_aunque_falle_inesperadamente(monkeypatch, despacho):
    s = Sesion(_datos(PLANTA))
    def roto(*a, **kw):
        raise RuntimeError('Detalle privado del servidor')
    if despacho:
        original = s.ejecutar
        monkeypatch.setattr(s, 'ejecutar', lambda nombre, datos: roto() if nombre == 'leer_proyecto' else original(nombre, datos))
    else:
        monkeypatch.setattr(s, '_leer_proyecto', roto)
    cli = Cliente(([_herramienta('leer_proyecto', {}, 1), _herramienta('leer_pendientes', {}, 2)],'tool_use'),
                  ([_texto('Informe el fallo')],'end_turn'), ([_texto('Se puede seguir')],'end_turn'))
    r = bucle.conversar(s, 'Lee', cliente=cli, cfg=CFG)
    resultados = s.mensajes[2]['content']
    assert [b['tool_use_id'] for b in resultados] == ['toolu_1','toolu_2']
    assert resultados[0]['is_error'] and 'is_error' not in resultados[1]
    assert 'Fallo interno' in resultados[0]['content']
    assert 'Detalle privado' not in json.dumps(r) and s.en_curso is None
    assert [h['ok'] for h in r['herramientas']] == [False, True]
    coherente(s.mensajes)
    assert bucle.conversar(s, 'Sigue', cliente=cli, cfg=CFG)['respuesta'] == 'Se puede seguir'


def test_fallo_de_serializacion_tambien_completa_tool_result(monkeypatch):
    class Roto:
        def __str__(self):
            raise RuntimeError('Fallo al serializar')
    s = Sesion(_datos(PLANTA))
    monkeypatch.setattr(s, 'ejecutar', lambda *a: {'resultado':Roto()})
    cli = Cliente(([_herramienta('leer_proyecto', {})],'tool_use'), ([_texto('Fallo explicado')],'end_turn'))
    r = bucle.conversar(s, 'Lee', cliente=cli, cfg=CFG)
    assert not r['herramientas'][0]['ok'] and s.mensajes[2]['content'][0]['is_error']
    coherente(s.mensajes)


def test_ruta_devuelve_error_estructurado_y_recupera(monkeypatch):
    cli = Cliente(error(403), ([_texto('Reanudado')],'end_turn'))
    monkeypatch.setattr(anthropic, 'Anthropic', lambda: cli)
    monkeypatch.setattr(config, 'hay_credenciales', lambda: True)
    c = TestClient(app)
    sid = c.post('/api/planta/agente/sesion', json={'proyecto':_datos(PLANTA)}).json()['sesion']
    r = c.post(f'/api/planta/agente/{sid}/mensaje', json={'texto':'Hola'})
    assert r.status_code == 200 and r.json()['motivo_fin'] == 'permiso_denegado'
    assert r.json()['error_api'] and 'permisos' in r.json()['respuesta']
    assert c.get(f'/api/planta/agente/{sid}/en-curso').json() == {'herramienta':None}
    assert c.post(f'/api/planta/agente/{sid}/mensaje', json={'texto':'Otra vez'}).json()['respuesta'] == 'Reanudado'


def test_prueba_sin_clave_no_crea_cliente(monkeypatch, capsys):
    monkeypatch.setattr(prueba_conexion, 'os', N(environ={}))
    assert prueba_conexion.main() == 2
    assert 'Clave detectada: no' in capsys.readouterr().out


@pytest.mark.parametrize('respaldo', [False, True])
def test_prueba_una_sola_llamada_mismos_parametros_sin_datos(monkeypatch, capsys, respaldo):
    monkeypatch.setattr(prueba_conexion, 'os', N(environ={'ANTHROPIC_API_KEY':None}))
    cfg = config.Config(CFG.modelo, CFG.esfuerzo, respaldo, 6)
    monkeypatch.setattr(config, 'leer', lambda: cfg)
    cli = Cliente(([_texto('OK')], 'end_turn'))
    assert prueba_conexion.main(cliente=cli) == 0
    out = capsys.readouterr().out
    assert 'Clave detectada: sí' in out and f'Modelo respondido: {CFG.modelo}' in out
    assert len(cli.peticiones) == 1
    peticion = cli.peticiones[0]
    assert peticion['model'] == CFG.modelo and peticion['output_config'] == {'effort':'high'}
    assert len(peticion['tools']) == 8 and peticion['tools'] == bucle.definiciones(cfg.estricto)
    assert ('fallbacks' in peticion) is respaldo
    referencia = Cliente(([_texto('OK')],'end_turn'))
    bucle.conversar(Sesion(_datos(PLANTA)), 'Hola', cliente=referencia, cfg=cfg)
    for k in ('model','output_config','tools','betas','fallbacks'):
        assert peticion.get(k) == referencia.peticiones[0].get(k)
    assert peticion['max_tokens'] == 256
    assert peticion['messages'] == [{'role':'user','content':'Prueba de conexión. Responde solo OK; no uses herramientas.'}]
    assert 'elementos' not in json.dumps(peticion['system'])


def test_prueba_rechazo_sin_reintento_ni_afirmar_otros_parametros(monkeypatch, capsys):
    monkeypatch.setattr(prueba_conexion, 'os', N(environ={'ANTHROPIC_API_KEY':None}))
    cli = Cliente(error(400, 'output_config.effort invalid; x-api-key: DATO_PRIVADO'))
    assert prueba_conexion.main(cliente=cli) == 1
    out = capsys.readouterr().out
    assert 'output_config.effort: rechazado' in out
    assert 'herramientas strict: NO VERIFICADO' in out
    assert 'DATO_PRIVADO' not in out and len(cli.peticiones) == 1


def test_prueba_desactiva_reintentos_de_sdk(monkeypatch):
    monkeypatch.setattr(prueba_conexion, 'os', N(environ={'ANTHROPIC_API_KEY':None}))
    cli = Cliente(([_texto('OK')], 'end_turn'))
    def construir(**kw):
        assert kw == {'max_retries':0}
        return cli
    monkeypatch.setattr(anthropic, 'Anthropic', construir)
    assert prueba_conexion.main() == 0 and len(cli.peticiones) == 1


@pytest.mark.parametrize('detalle', ['Authorization: Bearer DATO_PRIVADO',
                                    'x-api-key: DATO_PRIVADO', 'api_key="DATO_PRIVADO"'])
def test_diagnostico_no_publica_cabeceras(detalle):
    from agente.transporte import mensaje_api
    assert 'DATO_PRIVADO' not in mensaje_api(error(400, detalle))


def test_planta_derivada_no_equivale_al_resultado_del_ensayo():
    from agente.conocimiento import consultar
    from agente.instrucciones import SISTEMA
    d = next(f for f in consultar() if f['id'] == 'D13-4')['contenido']
    for texto in (d, SISTEMA):
        assert 'motor ya resuelve' in texto
        assert 'planta deriva la combinada de cuatro columnas' in texto and '12 aceptadas' in texto
        assert 'está en desarrollo' not in texto
