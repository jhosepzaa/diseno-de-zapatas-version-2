"""Herramientas/tarjetas locales; sin modelo de lenguaje, clave ni red."""
import copy
import pytest

from agente.sesion import ErrorHerramienta, ProyectoDesactualizado, Sesion
from planta.lindero_modelo import DocumentoLindero
from tests.planta.test_modelo import _proyecto
from tests.planta.test_lindero_revision import documento


def doc_con_referencias():
    d = documento()
    d['alineacion'] = {'origen_cad': {'x':10,'y':20}, 'origen_proyecto_m': {'x_m':0,'y_m':0},
                       'escala_m_por_unidad':1, 'giro_grados':0, 'procedencia':'corregida',
                       'referencias': [{'id':str(i),'fuente':f'CAD {i}/F2K {i}', 'cad':{'x':x,'y':y},
                                         'proyecto_m':{'x_m':X,'y_m':Y}}
                                        for i,(x,y,X,Y) in enumerate([(10,20,0,0),(30,20,20,0),(10,35,0,15)])]}
    return d


def preparar(s):
    return s.ejecutar('leer_proyecto', {'revisar_lindero':doc_con_referencias(), 'estimar_alineacion':True})['revision_lindero_propuesta']


def test_estimar_y_proponer_no_aplican_y_tarjeta_tiene_evidencia():
    s = Sesion(_proyecto(grupos=[])); anterior = copy.deepcopy(s.proyecto)
    v = preparar(s)
    assert s.proyecto == anterior and v['id'] == 'R1' and v['ajuste']['rms_m'] < 1e-10
    tid = s.ejecutar('proponer', {'accion':'aplicar_lindero', 'revision_lindero':'R1',
                                 'resumen':'Revisar lote', 'justificacion':'Referencias identificadas y residuos visibles.'})['tarjeta']
    assert s.proyecto == anterior
    t = s.tarjetas[tid].a_json()
    assert t['detalle_lindero']['area_m2'] == pytest.approx(300)
    assert t['detalle_lindero']['documento']['fuente_cad']['sha256'] == 'a'*64
    nuevo = s.responder_tarjeta(tid,True)
    assert nuevo['elementos'] == anterior['elementos'] and nuevo['terreno']['suelo'] == anterior['terreno']['suelo']
    assert nuevo['revision_lindero']['documento'] == DocumentoLindero.model_validate(v['documento']).model_dump(mode='json')
    assert nuevo['registro'][-1]['accion'] == 'aplicar_lindero'
    assert nuevo['registro'][-1]['respuesta'] == 'aceptada'


def test_revision_inexistente_o_antigua_no_se_propone_y_rechazar_no_aplica():
    s = Sesion(_proyecto(grupos=[])); antes = copy.deepcopy(s.proyecto)
    propuesta = {'accion':'aplicar_lindero','revision_lindero':'R1','resumen':'r','justificacion':'j'}
    with pytest.raises(ErrorHerramienta): s.ejecutar('proponer',propuesta)
    preparar(s)
    tid = s.ejecutar('proponer',propuesta)['tarjeta']
    nuevo = s.responder_tarjeta(tid,False)
    assert nuevo['terreno'] == antes['terreno'] and nuevo['revision_lindero'] is None
    with pytest.raises(ProyectoDesactualizado): s.ejecutar('proponer',propuesta)


def test_tarjeta_no_se_acepta_tras_edicion_y_no_acepta_datos_inventados_sin_referencias():
    s = Sesion(_proyecto(grupos=[])); preparar(s)
    tid = s.ejecutar('proponer', {'accion':'aplicar_lindero','revision_lindero':'R1','resumen':'r','justificacion':'j'})['tarjeta']
    s.proyecto['nombre'] = 'editado'
    with pytest.raises(ProyectoDesactualizado): s.responder_tarjeta(tid,True)
    assert s.proyecto['revision_lindero'] is None
    with pytest.raises(ErrorHerramienta,match='dos correspondencias'):
        s.ejecutar('leer_proyecto', {'revisar_lindero':documento(), 'estimar_alineacion':True})
