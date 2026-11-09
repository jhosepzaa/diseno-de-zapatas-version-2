import copy
from pathlib import Path
import json

import pytest

from agente.sesion import Sesion,ErrorHerramienta,ProyectoDesactualizado
from tests.etabs.test_intercambio import C,F,X

ROOT=Path(__file__).resolve().parents[2]


def sesion_y_lectura():
    p=json.loads((ROOT/'proyectos/Edificio-4-niveles/proyecto-preparado.zapata.json').read_text(encoding='utf8'))
    s=Sesion(p)
    r=s.ejecutar('leer_etabs',dict(archivo=str(F),ruta_excel=str(X),correspondencia_archivos=C.model_dump(),
        archivo_geometria=str(ROOT/'proyectos/Edificio-4-niveles/geometria-importacion.json')))
    return s,r


def test_lee_y_propone_sin_mutar_rechazar_no_aplica_y_aceptar_importa():
    s,r=sesion_y_lectura(); antes=copy.deepcopy(s.proyecto)
    assert r['propuesta']['importacion']['resumen']['paños']==13
    assert s.proyecto==antes and s.proyecto['elementos']==[]
    entrada=dict(accion='importar_archivos',lectura_etabs=r['lectura'],resumen='Importar datos revisados',justificacion='Vista válida, fuentes y referencias conservadas.')
    t=s.ejecutar('proponer',entrada)['tarjeta']
    assert s.tarjetas[t].a_json()['detalle_importacion']['resumen']['apoyos_fuente']==71
    assert s.proyecto==antes
    s.responder_tarjeta(t,False)
    assert s.proyecto['elementos']==[]
    # Rechazar queda en el registro: volver a revisar antes de proponer otra tarjeta.
    r=s.ejecutar('leer_etabs',dict(archivo=str(F),ruta_excel=str(X),correspondencia_archivos=C.model_dump(),
        archivo_geometria=str(ROOT/'proyectos/Edificio-4-niveles/geometria-importacion.json')))
    entrada['lectura_etabs']=r['lectura']
    t=s.ejecutar('proponer',entrada)['tarjeta']
    s.responder_tarjeta(t,True)
    assert len(s.proyecto['elementos'])==38
    assert s.proyecto['registro'][-1]['autor']=='agente' and s.proyecto['registro'][-1]['respuesta']=='aceptada'
    antes=copy.deepcopy(s.proyecto)
    contexto=s.ejecutar('leer_proyecto',{'secciones':['registro']})
    registro=next(r for r in contexto['registro']if r['accion']=='importar_f2k_excel')
    assert registro['detalle_archivado'] is True and 'reacciones_por_apoyo_y_caso' not in registro['justificacion']
    assert s.proyecto==antes and 'reacciones_por_apoyo_y_caso' in next(r for r in s.proyecto['registro']if r['accion']=='importar_f2k_excel')['justificacion']


def test_importacion_inexistente_u_obsoleta_no_se_propone():
    s,r=sesion_y_lectura()
    entrada=dict(accion='importar_archivos',lectura_etabs='A999',resumen='r',justificacion='j')
    with pytest.raises(ErrorHerramienta): s.ejecutar('proponer',entrada)
    entrada['lectura_etabs']=r['lectura'];s.proyecto['nombre']='Otra revisión'
    with pytest.raises(ErrorHerramienta,match='obsoleta'):s.ejecutar('proponer',entrada)
