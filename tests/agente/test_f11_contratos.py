"""F11-3: el agente pide datos del proyectista antes de emitir una tarjeta creable."""
import copy
from datetime import datetime, timezone

import pytest

from agente.sesion import ErrorHerramienta, Sesion, Tarjeta
from planta import herramientas, motor
from tests.planta.test_c2_motor import PLANTA, _datos

PROPUESTA = {'accion': 'crear_grupo', 'resumen': 'Combinar columnas', 'justificacion': 'Alternativa de prueba',
             'tipologia': 'combinada', 'miembros': ['C3', 'C2']}


def sesion_con(cubierta):
    datos = _datos(PLANTA)
    datos['plantillas']['combinada'].pop('top_cover', None)
    datos['plantillas']['combinada']['search'].pop('first_column_edge_distance_m', None)
    if cubierta is not None:
        datos['plantillas']['combinada']['top_cover'] = cubierta
    return Sesion(datos)


@pytest.mark.parametrize('cubierta', [None, {}, {'case': None, 'explicit_mm': None},
                                     {'explicit_mm': 0}, {'explicit_mm': -1}, {'case': 'inventado'}])
def test_sin_declaracion_valida_pide_recubrimiento_sin_tarjeta_ni_disenar(cubierta, monkeypatch):
    s = sesion_con(cubierta); antes = copy.deepcopy(s.proyecto)
    monkeypatch.setattr(motor, 'disenar', lambda *a, **kw: pytest.fail('La validación de la propuesta no debe diseñar'))
    with pytest.raises(ErrorHerramienta, match='top_cover') as exc:
        s.ejecutar('proponer', PROPUESTA)
    assert '03 Cimentaciones' in str(exc.value)
    assert s.proyecto == antes and s.tarjetas == {}


@pytest.mark.parametrize('cubierta', [{'explicit_mm': 50}, {'case': 'no_expuesto'},
                                     {'case': 'contacto_suelo_barras_pequenas'}])
def test_declaracion_del_proyectista_se_conserva_y_posicion_no_declarada_es_automatica(cubierta):
    s = sesion_con(cubierta)
    tid = s.ejecutar('proponer', PROPUESTA)['tarjeta']
    assert s.proyecto['grupos'] == []
    p = s.responder_tarjeta(tid, True)
    assert p['grupos'][0]['peticion']['top_cover'] == cubierta
    assert p['grupos'][0]['peticion']['search']['first_column_edge_distance_m'] is None
    assert p['grupos'][0]['miembros'] == ['C2', 'C3']


def test_aceptar_una_tarjeta_antigua_tampoco_elude_la_declaracion():
    s = sesion_con(None); antes = copy.deepcopy(s.proyecto)
    # Simula una tarjeta emitida por una versión que no exigía la declaración.
    s.tarjetas['T1'] = Tarjeta('T1', herramientas.ProponerEntrada.model_validate(PROPUESTA),
                              datetime.now(timezone.utc), revision_proyecto=s.revision_proyecto)
    with pytest.raises(ValueError, match='top_cover'):
        s.responder_tarjeta('T1', True)
    assert s.proyecto == antes and s.tarjetas['T1'].estado == 'pendiente'


def test_el_agente_no_inventa_recubrimiento_en_una_plantilla():
    s = sesion_con(None)
    with pytest.raises(ErrorHerramienta, match='dato del proyectista'):
        s.ejecutar('proponer', {'accion': 'cambiar_dato', 'resumen': 'Completar dato', 'justificacion': 'j',
                               'cambios': [{'ruta': 'plantillas.combinada.top_cover.explicit_mm', 'valor': 50}]})
    assert s.tarjetas == {}


def test_pendientes_reutiliza_la_guia_unica_de_la_api():
    from api.pendientes import ContextoPendientes, pendientes_no_verificado
    from agente.sesion import _traza_motor
    s = Sesion(_datos(PLANTA))
    s.ejecutar('comparar_alternativas', {'opciones': [[{'tipologia': 'conectada', 'miembros': ['C1', 'C2']}]]})
    ev = s.evaluaciones['O1.1']
    esperados = pendientes_no_verificado(_traza_motor(ev), ContextoPendientes(modoDirecto=False, muDeclarado=False))
    salida = s.ejecutar('leer_pendientes', {'grupo': 'O1.1'})['pendientes']
    assert esperados
    por_id = {p['id']: p for p in salida}
    for p in esperados:
        assert por_id[p.clave.split(':', 1)[1]]['accion_que_lo_resuelve'] == p.comoResolver
