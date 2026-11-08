"""Flujo manual: los grupos se derivan, se aprueban explícitamente y se reabren sin pérdida."""

import copy

from fastapi.testclient import TestClient

from api.server import app
from tests.planta.test_c2_motor import PLANTA, _datos, PLANTILLAS

C = TestClient(app)


def test_crear_requiere_tipologia_y_miembros():
    r = C.post('/api/planta/grupos/manual', json={'proyecto': _datos(PLANTA), 'accion': 'crear', 'id': 'G'})
    assert r.status_code == 422 and 'tipología y miembros' in r.text


def test_candidata_conserva_regla_y_no_se_aprueba_al_prepararla():
    r = C.post('/api/planta/grupos/manual', json={
        'proyecto': _datos(PLANTA), 'accion': 'crear', 'id': 'K1', 'tipologia': 'combinada',
        'miembros': ['C2', 'C3'], 'peticion': PLANTILLAS['combinada'],
        'regla': 'R1', 'motivo': 'Las huellas se superponen.',
    })
    assert r.status_code == 200, r.text
    g = r.json()['grupos'][0]
    assert g['propuesta']['origen'] == 'regla' and g['propuesta']['regla'] == 'R1'
    assert g['propuesta']['justificacion'] == 'Las huellas se superponen.'
    assert g['aprobacion']['estado'] == 'pendiente'


def test_crear_aprobar_guardar_abrir_y_disenar():
    inicial = _datos(PLANTA)
    crear = C.post('/api/planta/grupos/manual', json={
        'proyecto': inicial, 'accion': 'crear', 'id': 'G23', 'tipologia': 'combinada',
        'miembros': ['C2', 'C3'], 'peticion': PLANTILLAS['combinada'],
    })
    assert crear.status_code == 200, crear.text
    p = crear.json()
    assert p['grupos'][0]['aprobacion']['estado'] == 'pendiente'
    assert p['grupos'][0]['peticion']['columns'][1]['distance_from_first_m'] == 3.0
    r = C.post('/api/planta/grupos/manual', json={'proyecto': p, 'accion': 'aprobar', 'id': 'G23'})
    assert r.status_code == 200, r.text
    p = r.json()
    reabierto = C.post('/api/planta/proyecto/abrir', json=p)
    assert reabierto.status_code == 200 and reabierto.json() == p
    diseno = C.post('/api/planta/disenar', json={'proyecto': p})
    assert diseno.status_code == 200, diseno.text
    assert diseno.json()['grupos']['G23']['status_label'] == 'NO VERIFICADA'  # P12-5: anclaje sin datos
    # C1 sigue sin cimentación: no se llama conforme a la planta incompleta.
    assert diseno.json()['status_label'] == 'NO VERIFICADA'
    assert [e['autor'] for e in p['registro']] == ['proyectista', 'proyectista']
    assert inicial.get('grupos') == []


def test_editar_retira_aprobacion_y_no_modifica_el_original():
    p = C.post('/api/planta/grupos/manual', json={
        'proyecto': _datos(PLANTA), 'accion': 'crear', 'id': 'G', 'tipologia': 'aislada',
        'miembros': ['C2'], 'peticion': PLANTILLAS['aislada'],
    }).json()
    p = C.post('/api/planta/grupos/manual', json={'proyecto': p, 'accion': 'aprobar', 'id': 'G'}).json()
    antes = copy.deepcopy(p)
    r = C.post('/api/planta/grupos/manual', json={
        'proyecto': p, 'accion': 'editar', 'id': 'G', 'peticion': PLANTILLAS['aislada'],
    })
    assert r.status_code == 200, r.text
    assert r.json()['grupos'][0]['aprobacion']['estado'] == 'pendiente'
    assert p == antes
    doble = C.post('/api/planta/grupos/manual', json={
        'proyecto': p, 'accion': 'crear', 'id': 'G', 'tipologia': 'aislada', 'miembros': ['C2'],
    })
    assert doble.status_code == 422


def test_no_aprobar_grupos_superpuestos_en_miembros():
    p = _datos(PLANTA)
    for gid in ('G1', 'G2'):
        r = C.post('/api/planta/grupos/manual', json={
            'proyecto': p, 'accion': 'crear', 'id': gid, 'tipologia': 'aislada',
            'miembros': ['C2'], 'peticion': PLANTILLAS['aislada'],
        })
        assert r.status_code == 200
        p = r.json()
    p = C.post('/api/planta/grupos/manual', json={'proyecto': p, 'accion': 'aprobar', 'id': 'G1'}).json()
    r = C.post('/api/planta/grupos/manual', json={'proyecto': p, 'accion': 'aprobar', 'id': 'G2'})
    assert r.status_code == 422 and 'más de un grupo aprobado' in r.text
