import copy
import pytest
from agente.sesion import Sesion,ErrorHerramienta,ProyectoDesactualizado
from tests.planta.test_modelo import _proyecto


def test_agente_solo_propone_la_declaracion_y_aceptar_preserva_gancho_false():
    s=Sesion(_proyecto(grupos=[])); antes=copy.deepcopy(s.proyecto)
    r=s.ejecutar('leer_proyecto',{})
    assert r['barras_verticales_efectivas'][0]['vertical_bar_origin']=='supuesto_agente'
    assert s.proyecto==antes
    p={'accion':'declarar_barras','resumen':'Barra declarada','justificacion':'Petición explícita.',
       'declaracion_usuario':'C1 lleva 3/4 sin gancho','elementos':['C1'],'barra_vertical':'3/4"','gancho_vertical':False}
    tid=s.ejecutar('proponer',p)['tarjeta']
    assert s.proyecto==antes
    nuevo=s.responder_tarjeta(tid,True)
    e=nuevo['elementos'][0]
    assert (e['vertical_bar'],e['vertical_bar_hooked'])==('3/4"',False)
    assert e['vertical_bar_origin']==e['vertical_bar_hooked_origin']=='proyectista'
    assert nuevo['elementos'][1]['vertical_bar'] is None


def test_global_rechazo_catalogo_y_sin_peticion_no_se_declara():
    s=Sesion(_proyecto(grupos=[]))
    p={'accion':'declarar_barras','resumen':'r','justificacion':'j','todos_elementos':True,'barra_vertical':'5/8"',
       'declaracion_usuario':'Todas con 5/8'}
    tid=s.ejecutar('proponer',p)['tarjeta']; antes=copy.deepcopy(s.proyecto)
    r=s.responder_tarjeta(tid,False); assert r['elementos']==antes['elementos']
    tid=s.ejecutar('proponer',p)['tarjeta']; r=s.responder_tarjeta(tid,True)
    assert all(e['vertical_bar']=='5/8"' for e in r['elementos'])
    p['barra_vertical']='inventada'
    with pytest.raises(ErrorHerramienta): s.ejecutar('proponer',p)
    p['barra_vertical']='1/2"'; p.pop('declaracion_usuario')
    with pytest.raises(ErrorHerramienta): s.ejecutar('proponer',p)
