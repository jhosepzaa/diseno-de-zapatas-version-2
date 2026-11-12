from dataclasses import replace
from types import SimpleNamespace

import pytest

from agente import bucle, config, prueba_conexion
from agente.sesion import Sesion
from planta.herramientas import definiciones_para_anthropic
from tests.agente.test_agente import CFG, _herramienta, _texto
from tests.agente.test_preparacion_api import Cliente, error
from tests.planta.test_c2_motor import PLANTA, _datos


def nodos(esquema):
    if isinstance(esquema, dict):
        yield esquema
        for hijo in esquema.values():
            yield from nodos(hijo)
    elif isinstance(esquema, list):
        for hijo in esquema:
            yield from nodos(hijo)


@pytest.mark.parametrize('nivel,numero,uniones', [('todas',8,25),('simples',5,3),('ninguna',0,0)])
def test_limites_y_esquema_original(nivel, numero, uniones):
    herramientas = bucle.definiciones(nivel)
    estrictas = [h['input_schema'] for h in herramientas if h.get('strict')]
    assert len(herramientas) == 8 and len(estrictas) == numero <= 20
    assert all(not {'anyOf','oneOf','allOf'}.intersection(h['input_schema']) for h in herramientas)
    objetos = list(nodos(estrictas))
    assert sum('anyOf' in n or isinstance(n.get('type'),list) for n in objetos) == uniones
    assert (uniones <= 16) == (nivel != 'todas')
    assert sum(len(set(n.get('properties',{}))-set(n.get('required',[]))) for n in objetos) <= 24
    for h, original in zip(herramientas, definiciones_para_anthropic(), strict=True):
        if not h.get('strict'):
            assert h == original


@pytest.mark.parametrize('nivel', config.NIVELES_ESTRICTOS)
def test_permisos_al_proponer_y_aplicar(nivel):
    s = Sesion(_datos(PLANTA))
    cambio = {'accion':'cambiar_dato','resumen':'r','justificacion':'j',
              'cambios':[{'ruta':'terreno.suelo.mu_friction_soil_concrete','valor':0.5}]}
    cli = Cliente(([_herramienta('proponer',cambio)],'tool_use'), ([_texto('Dato reservado')],'end_turn'))
    r = bucle.conversar(s, 'Prueba', cliente=cli, cfg=replace(CFG, estricto=nivel))
    assert cli.peticiones[0]['tools'] == bucle.definiciones(nivel)
    assert s.mensajes[2]['content'][0]['is_error'] and not r['tarjetas_nuevas']
    revision = s.revision_proyecto
    cambio['cambios'][0]['ruta'] = 'nombre'
    cambio['cambios'][0]['valor'] = 'Ejemplo'
    tid = s.ejecutar('proponer', cambio)['tarjeta']
    s.tarjetas[tid].propuesta.cambios[0].ruta = 'terreno.suelo.qadm_kPa'
    with pytest.raises(ValueError, match='Ruta prohibida'):
        s.responder_tarjeta(tid, True)
    assert s.revision_proyecto == revision


def test_no_estricta_invalida_no_llega_al_despacho(monkeypatch):
    s = Sesion(_datos(PLANTA))
    llamadas = []
    monkeypatch.setattr(s, '_leer_etabs', lambda datos: llamadas.append(datos))
    cli = Cliente(([_herramienta('leer_etabs',{'archivo':''})],'tool_use'), ([_texto('Falta archivo')],'end_turn'))
    bucle.conversar(s,'Leer',cliente=cli,cfg=replace(CFG,estricto='ninguna'))
    assert llamadas == []
    assert s.mensajes[2]['content'][0]['is_error']


def test_escalera_tres_peticiones_y_solo_por_esquema(monkeypatch,capsys):
    monkeypatch.setattr(prueba_conexion,'os',SimpleNamespace(environ={'ANTHROPIC_API_KEY':None}))
    monkeypatch.setattr(config,'leer',lambda:replace(CFG,estricto='todas'))
    cli = Cliente(error(400,'compiled grammar too large'),error(400,'tool schema too large'),([_texto('OK')],'end_turn'))
    assert prueba_conexion.main(cliente=cli) == 0
    assert [sum(h.get('strict',False) for h in p['tools']) for p in cli.peticiones] == [8,5,0]
    assert 'Nivel aceptado: ninguna' in capsys.readouterr().out
    for falla in (error(403),error(429),error(400,'output_config.effort invalid')):
        cli = Cliente(falla)
        assert prueba_conexion.main(cliente=cli) == 1
        assert len(cli.peticiones) == 1
