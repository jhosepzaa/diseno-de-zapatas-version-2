"""Ediciones manuales frente a mensajes y tarjetas en curso; no llama a Anthropic."""
import copy
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest
from fastapi.testclient import TestClient

from agente import bucle, config
from agente.sesion import Sesion
from api import planta_agente as rutas
from api.server import app
from tests.planta.test_c2_motor import PLANTA, _datos


def abrir():
    cliente = TestClient(app)
    respuesta = cliente.post('/api/planta/agente/sesion', json={'proyecto': _datos(PLANTA)})
    assert respuesta.status_code == 200
    return cliente, respuesta.json()


def proponer(s):
    r = s.ejecutar('proponer', {'accion': 'cambiar_dato', 'resumen': 'Nombre propuesto',
                              'justificacion': 'Preferencia del proyectista',
                              'cambios': [{'ruta': 'nombre', 'valor': 'Nombre propuesto'}]})
    return r['tarjeta']


def test_revision_canonica_no_depende_del_orden_pero_si_de_los_datos():
    p = _datos(PLANTA)
    s = Sesion(p)
    otro = Sesion(dict(reversed(list(p.items()))))
    assert otro.revision_proyecto == s.revision_proyecto
    otro.proyecto['nombre'] = 'Edición manual'
    assert otro.revision_proyecto != s.revision_proyecto


def test_edicion_manual_invalida_tarjeta_anterior_sin_perder_datos_y_permite_rechazarla():
    c, abierta = abrir(); sid = abierta['sesion']; s = rutas._SESIONES[sid]
    tid = proponer(s)
    p = copy.deepcopy(s.proyecto); p['nombre'] = 'Nombre manual'
    s.evaluaciones['anterior'] = object()
    r = c.put(f'/api/planta/agente/{sid}/proyecto', json={'proyecto': p, 'revision': abierta['revision']})
    assert r.status_code == 200
    revision = r.json()['revision']
    assert revision != abierta['revision'] and not s.evaluaciones
    antes = copy.deepcopy(s.proyecto)
    vieja = c.post(f'/api/planta/agente/{sid}/tarjetas/{tid}', json={'aceptar': True, 'revision': revision})
    assert vieja.status_code == 409 and 'otros datos' in vieja.text
    assert s.proyecto == antes and s.tarjetas[tid].estado == 'pendiente'
    rechazo = c.post(f'/api/planta/agente/{sid}/tarjetas/{tid}', json={'aceptar': False, 'revision': revision})
    assert rechazo.status_code == 200
    assert rechazo.json()['proyecto']['nombre'] == 'Nombre manual'
    assert rechazo.json()['proyecto']['registro'][-1]['respuesta'] == 'rechazada'
    assert rechazo.json()['revision'] != revision


def test_peticion_vieja_no_llama_al_modelo_y_actualizacion_invalida_no_borra_el_proyecto(monkeypatch):
    c, abierta = abrir(); sid = abierta['sesion']; s = rutas._SESIONES[sid]
    monkeypatch.setattr(config, 'hay_credenciales', lambda: True)
    def prohibido(*args, **kwargs):
        pytest.fail('No debe consultar el modelo con una revisión antigua')
    monkeypatch.setattr(bucle, 'conversar', prohibido)
    r = c.post(f'/api/planta/agente/{sid}/mensaje', json={'texto': 'Hola', 'revision': 'revision-antigua'})
    assert r.status_code == 409
    antes = copy.deepcopy(s.proyecto)
    r = c.put(f'/api/planta/agente/{sid}/proyecto', json={'proyecto': {}, 'revision': abierta['revision']})
    assert r.status_code == 422 and s.proyecto == antes


def test_una_tarjeta_se_registra_una_sola_vez_y_no_sobrescribe_con_revision_antigua():
    c, abierta = abrir(); sid = abierta['sesion']; s = rutas._SESIONES[sid]
    tid = proponer(s)
    r = c.post(f'/api/planta/agente/{sid}/tarjetas/{tid}', json={'aceptar': True, 'revision': abierta['revision']})
    assert r.status_code == 200
    revision = r.json()['revision']
    assert r.json()['proyecto']['nombre'] == 'Nombre propuesto'
    assert c.post(f'/api/planta/agente/{sid}/tarjetas/{tid}', json={'aceptar': True, 'revision': revision}).status_code == 422
    assert c.put(f'/api/planta/agente/{sid}/proyecto', json={'proyecto': _datos(PLANTA), 'revision': abierta['revision']}).status_code == 409
    assert s.proyecto['nombre'] == 'Nombre propuesto' and len(s.proyecto['registro']) == 1


def test_mensaje_y_edicion_concurrentes_no_se_pisan_y_el_indicador_sigue_accesible(monkeypatch):
    c, abierta = abrir(); sid = abierta['sesion']; s = rutas._SESIONES[sid]
    dentro, terminar = Event(), Event()
    monkeypatch.setattr(config, 'hay_credenciales', lambda: True)
    def simulado(s, texto):
        s.en_curso = 'leer_proyecto'; dentro.set()
        assert terminar.wait(10), 'El mensaje de prueba no fue liberado'
        s.en_curso = None
        return {'respuesta': 'Leído', 'tarjetas_nuevas': [], 'herramientas': []}
    monkeypatch.setattr(bucle, 'conversar', simulado)
    p = copy.deepcopy(s.proyecto); p['nombre'] = 'Cambio durante mensaje'
    with ThreadPoolExecutor(max_workers=1) as pool:
        mensaje = pool.submit(c.post, f'/api/planta/agente/{sid}/mensaje', json={'texto': 'Leer', 'revision': abierta['revision']})
        try:
            assert dentro.wait(10)
            assert c.get(f'/api/planta/agente/{sid}/en-curso').json()['herramienta'] == 'leer_proyecto'
            assert c.put(f'/api/planta/agente/{sid}/proyecto', json={'proyecto': p, 'revision': abierta['revision']}).status_code == 409
            assert s.proyecto['nombre'] != p['nombre']
        finally:
            terminar.set()
        assert mensaje.result().status_code == 200
    assert c.put(f'/api/planta/agente/{sid}/proyecto', json={'proyecto': p, 'revision': abierta['revision']}).status_code == 200
