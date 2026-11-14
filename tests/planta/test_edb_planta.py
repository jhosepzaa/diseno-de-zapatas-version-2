"""EDB y F2K comparten nudos únicos. Reconstrucción desde JointReact, sin reparto supuesto."""
import copy
import json
from pathlib import Path

import pytest

from etabs.asignacion import asignar
from etabs.elementos import aplicar_elementos, proponer_elementos
from etabs.lectura import desde_json
from planta import corrida, edb_planta, modelo
from tests.etabs.test_correspondencia_y_asignacion import _proyecto

ROOT=Path(__file__).resolve().parents[2]
CORR=dict(CM=['Dead'],CV=['Live'],SX=['MODOX'],SY=['MODOY'])


def base():
    lect=json.loads((ROOT/'tests/etabs/datos/proyecto_final_modos.json').read_text(encoding='utf8'))
    l=desde_json(lect)
    p=_proyecto([]).model_dump(mode='json')
    lote=[(0,0),(7,0),(7,18.5),(0,18.5)]
    p['terreno']['lote']['vertices']=[dict(x_m=x,y_m=y) for x,y in lote]
    propuesta=proponer_elementos(l.geometria,'22',lote)
    p=aplicar_elementos(p,propuesta,[f['elemento']['id'] for f in propuesta['elementos']])
    return p,lect


@pytest.fixture(scope='module')
def preparado():
    p,l=base()
    muros=[dict(id=e['id'],confinado=True) for e in p['elementos'] if e['tipo']=='placa']
    return edb_planta.preparar(p,l,CORR,muros,['216'])['proyecto']


def test_las_reglas_de_main_se_conservan_y_la_escalera_es_explicita(preparado):
    p,l=base()
    assert len(p['elementos'])==37
    assert asignar(modelo.abrir(p),desde_json(l))['apoyos_sin_elemento']==['216']
    tipos=[e['tipo'] for e in preparado['elementos']]
    assert tipos.count('columna')==24 and tipos.count('muro')==13 and tipos.count('apoyo_sin_seccion')==1
    assert any(abs(c['P_kN'])>0 for e in preparado['elementos'] if e['id']=='216' for c in e['cargas'])
    # Cambiar el rótulo no vuelve a mover las piezas importadas entre caras y al ras.
    actuales={e['id']:e for e in preparado['elementos']}
    for e in p['elementos']:
        assert all(e[k]==actuales[e['id']][k] for k in ('x_m','y_m','theta_deg','seccion'))


def test_cada_nudo_y_su_resultante_se_conservan_una_vez(preparado):
    p=modelo.abrir(preparado)
    d=edb_planta.archivo(p)
    nudos=[n for ns in d['asignacion'].values() for n in ns]
    assert len(nudos)==len(set(nudos))==71
    originales={a['nombre']:a for a in d['lectura']['apoyos']}
    # A mano: reacción→carga y traslado global al origen de las dos lecturas.
    for tipo,caso in [('CM','Dead'),('CV','Live'),('SX','MODOX'),('SY','MODOY')]:
        esperado=[0.,0.,0.]
        for r in d['lectura']['reacciones']:
            if r['caso']!=caso:
                continue
            a=originales[r['apoyo']]
            esperado[0]+=r['F3']
            esperado[1]+=-r['M2']+r['F3']*a['x_m']
            esperado[2]+=r['M1']+r['F3']*a['y_m']
        actual=[0.,0.,0.]
        for e in p.elementos:
            c=next(c for c in e.cargas if c.tipo==tipo)
            actual[0]+=c.P_kN;actual[1]+=c.Mx_kNm+c.P_kN*e.x_m;actual[2]+=c.My_kNm+c.P_kN*e.y_m
        assert actual==pytest.approx(esperado,rel=1e-11,abs=1e-8)


def test_corrida_edb_recupera_nudos_sin_archivo_f2k(preparado):
    p=modelo.abrir(preparado)
    lineas=corrida.lineas(p)
    assert len(lineas)==5 and all(l['error'] is None for l in lineas)
    assert [l['nudos'] for l in lineas]==[26,26,4,4,4]
    assert not any(r.accion=='importar_f2k_excel' for r in p.registro)
    assert modelo.guardar(modelo.abrir(modelo.guardar(p)))==modelo.guardar(p)
    for l in lineas:
        cols,_=corrida.columnas(p,l['miembros'])
        assert len(cols)==len({c.id for c in cols})


def test_cada_corrida_conserva_la_resultante_nodal_global(preparado):
    p=modelo.abrir(preparado)
    doc=edb_planta.archivo(p)
    apoyos={a['nombre']:a for a in doc['lectura']['apoyos']}
    for linea in corrida.lineas(p):
        nudos={n for id_ in linea['miembros'] for n in doc['asignacion'][id_]}
        columnas,_=corrida.columnas(p,linea['miembros'])
        for tipo,caso in [('CM','Dead'),('CV','Live'),('SX','MODOX'),('SY','MODOY')]:
            esperado=[0.,0.,0.]
            for r in doc['lectura']['reacciones']:
                if r['apoyo'] not in nudos or r['caso']!=caso:continue
                a=apoyos[r['apoyo']]
                esperado[0]+=r['F3']
                esperado[1]+=-r['M2']+r['F3']*a['x_m']
                esperado[2]+=r['M1']+r['F3']*a['y_m']
            actual=[0.,0.,0.]
            for c in columnas:
                carga=next(v for v in c.casos if v['name']==tipo)
                actual[0]+=carga['P_kN']
                actual[1]+=carga['Mx_kNm']+carga['P_kN']*c.x
                actual[2]+=carga['My_kNm']+carga['P_kN']*c.y
            assert actual==pytest.approx(esperado,rel=1e-11,abs=1e-8)


def test_no_se_infiere_albanileria_y_no_se_pisa_una_carga_editada(preparado):
    p,l=base()
    r=edb_planta.preparar(p,l,CORR,[],[])
    assert sum(e['tipo']=='placa' for e in r['proyecto']['elementos'])==13
    editado=copy.deepcopy(preparado)
    editado['elementos'][0]['cargas'][0]['P_kN']+=1
    with pytest.raises(ValueError,match='editadas'):
        corrida.columnas(modelo.abrir(editado),corrida.lineas(modelo.abrir(preparado))[0]['miembros'])
    with pytest.raises(ValueError,match='difieren'):
        edb_planta.preparar(editado,l,CORR,[],[])


def test_no_se_duplica_un_apoyo_y_el_confinamiento_se_conserva(preparado):
    p,l=base()
    with pytest.raises(ValueError,match='únicos'):
        edb_planta.preparar(p,l,CORR,[],['216','216'])
    p=modelo.abrir(preparado)
    assert all(e.confinado is True for e in p.elementos if e.tipo=='muro')
    assert all(e.vertical_bar is None for e in p.elementos) # El supuesto aprobado sigue siendo derivado, no dato declarado.


def test_el_archivo_nodal_sigue_en_si_al_cambiar_unidades(preparado):
    from planta.unidades import reescribir
    otras={**preparado['unidades'],'length':'cm','force':'tonf','moment':'tonf·m'}
    p=modelo.abrir(reescribir(preparado,otras))
    ls=corrida.lineas(p)
    assert [l['nudos'] for l in ls]==[26,26,4,4,4]
    assert all(l['error'] is None for l in ls)


def test_la_linea_edb_no_usa_un_archivo_f2k_anterior(preparado):
    from planta.manual import registrar
    p=modelo.abrir(registrar(preparado,'importar_f2k_excel','Archivo previo de otra lectura.','{}'))
    assert [l['nudos'] for l in corrida.lineas(p)]==[26,26,4,4,4]


def test_el_agente_recibe_un_resumen_y_no_cientos_de_kb_de_nudos(preparado):
    from agente.sesion import Sesion
    s=Sesion(preparado)
    antes=copy.deepcopy(s.proyecto)
    r=s.ejecutar('leer_proyecto',{})
    entrada=next(v for v in r['registro'] if v['accion']==edb_planta.ACCION)
    assert entrada['detalle_archivado'] is True
    assert len(entrada['justificacion'])<250
    assert s.proyecto==antes


def test_propuesta_edb_cubre_todos_los_elementos_y_apoyos(monkeypatch,preparado):
    from planta import total
    from planta.evaluacion import Evaluacion
    def pendientes(p,clave,t,ms,base=None,**_):
        return Evaluacion(clave,t,ms,fuera_de_alcance='Ensayo de cobertura: barrido no ejecutado.')
    monkeypatch.setattr(total,'evaluar',pendientes)
    r=total.proponer(preparado)
    ids=[m for g in r['grupos'] for m in g['miembros']]+[e['elemento'] for e in r['sin_propuesta']]
    assert len(ids)==len(set(ids))==38
    assert sorted(ids)==sorted(e['id'] for e in preparado['elementos'])
    nudos=[f['apoyo'] for f in r['cobertura']['fuentes']]
    assert len(nudos)==len(set(nudos))==71
    assert r['cobertura']['duplicados']==[] and r['cobertura']['apoyos_sin_elemento']==[]
    assert r['status_label']=='NO VERIFICADA'
