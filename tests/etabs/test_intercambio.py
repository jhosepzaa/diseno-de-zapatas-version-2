"""Datos reales y corrupciones de entrada. Ningún ensayo llama a ETABS ni a IA."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient
from api.server import app
from etabs.intercambio import CorrespondenciaArchivos, leer, leer_f2k, agrupar, NS, _redondeo

B=Path(__file__).parent/'datos'
F=B/'edificio4.f2k'; X=B/'edificio4_signos.xlsx'
C=CorrespondenciaArchivos(CM='CM_ABOVE',CV='CV_ABOVE',SX='SXDISEÑO',SY='SYDISEÑO',
    hoja_SX='SIGNO X',hoja_SY='SIGNO Y',hoja_servicio='SERVICIO',caso_servicio='Pm=CM+CV',sismo_final_confirmado=True)


def test_archivos_reales_unidades_signos_y_agrupacion_sin_duplicar_columnas():
    hashes=[sha256(p.read_bytes()).hexdigest() for p in (F,X)]
    d=leer(str(F),str(X),C)
    assert len(d['apoyos'])==71 and len(d['columnas'])==24 and len(d['tramos'])==59
    assert len(d['reacciones_por_apoyo_y_caso'])==284 and d['version_etabs'] is None
    por={(r['apoyo'],r['tipo']):r for r in d['reacciones_por_apoyo_y_caso']}
    # Reconstrucción manual desde los valores originales, escrita sin el conversor probado.
    assert por['125','CM']['carga_motor_SI']['P_kN']==pytest.approx(32.2803)
    assert por['125','CM']['carga_motor_SI']['Mx_kNm']==pytest.approx(-.07970959)
    assert por['125','CM']['carga_motor_SI']['My_kNm']==pytest.approx(1.710967)
    sx=por['125','SX']['carga_motor_SI']
    assert sx['P_kN']==pytest.approx(203.787090325)
    assert sx['Mx_kNm']==pytest.approx(-17.949111495)
    assert sx['My_kNm']==pytest.approx(-2.65564082)
    assert sx['Hx_kN']==pytest.approx(-72.024940925)
    assert sx['Hy_kN']==pytest.approx(-173.38745599)
    assert por['835','CM']['reaccion_SI']['M3'] is None  # dato no escrito, no cero supuesto
    assert por['835','CM']['carga_motor_SI']['torsion_kNm'] is None
    a=d['agrupacion_geometrica']
    assert len(a['lineas'])==5 and all(g['regular_recta'] for g in a['lineas'])
    assert sorted(len(g['apoyos'])for g in a['lineas'])==[4,4,4,26,26]
    assert sorted(len(g['columnas'])for g in a['lineas'])==[2,2,2,6,6]
    assert set(a['columnas_sueltas'])=={'66','71','79','84','89','94'}
    assert a['apoyos_sin_seccion_ni_linea']==['125'] and a['apoyos_compartidos']=={}
    cuenta=Counter(n for g in a['lineas'] for n in g['apoyos'])
    cuenta.update(a['columnas_sueltas']); cuenta.update(a['apoyos_sin_seccion_ni_linea'])
    assert len(cuenta)==71 and set(cuenta.values())=={1}
    assert all(set(g['columnas'])<=set(g['apoyos'])for g in a['lineas'])
    assert hashes==[sha256(p.read_bytes()).hexdigest() for p in (F,X)]
    assert all(t['hypotheses'] and t['equation_symbolic'] and t['equation_substituted'] and t['code_reference']
               and t['scope']=='proyecto' for t in d['traza']+a['traza'])
    assert len({(t['scope'],t['id'])for t in d['traza']+a['traza']})==len(d['traza']+a['traza'])
    assert next(t for t in d['traza']if t['id']=='archivos.servicio.MZ')['status']=='NO VERIFICADO'
    for k in ('FX','FY','FZ','MX','MY'):
        assert max(abs(v['diferencias_SI'][k])for v in d['control_servicio'])<.0005


def editar_celda(destino,hoja,celda,valor):
    with ZipFile(X) as z, ZipFile(destino,'w') as out:
        for nombre in z.namelist():
            datos=z.read(nombre)
            if nombre==f'xl/worksheets/sheet{hoja}.xml':
                root=ET.fromstring(datos)
                c=next(c for c in root.iter('{'+NS['s']+'}c')if c.attrib['r']==celda)
                v=c.find('s:v',NS)
                if valor is None: c.remove(v)
                else: v.text=str(valor)
                datos=ET.tostring(root)
            out.writestr(nombre,datos)


@pytest.mark.parametrize('hoja,celda,valor,motivo',[(1,'AJ27',None,'numérico'),(1,'AJ27','NaN','finito'),
    (3,'H3',100,'SERVICIO'),(1,'C3',None,'apoyos sin correspondencia')])
def test_no_inventa_caches_ni_cargas_y_rechaza_fuentes_incompatibles(tmp_path,hoja,celda,valor,motivo):
    x=tmp_path/'signos.xlsx'; editar_celda(x,hoja,celda,valor)
    with pytest.raises(ValueError,match=motivo): leer(str(F),str(x),C)


def test_carga_repetida_o_unidad_desconocida_y_no_busca_vecinos(tmp_path):
    texto=F.read_text(encoding='cp1252')
    fila=next(v for v in texto.splitlines()if 'POINTLOAD' in v)
    f=tmp_path/'datos.f2k'; f.write_text(texto+'\n'+fila,encoding='utf-8')
    with pytest.raises(ValueError,match='repetida'): leer_f2k(str(f))
    f.write_text(texto.replace('UNITS  N  mm','UNITS  N  desconocida'),encoding='utf-8')
    with pytest.raises(ValueError,match='Unidad'): leer_f2k(str(f))
    f.write_text(texto.replace('LINE  "W17-W"  0  0  0  733.3334','LINE  "W17-W"  0  0  0  733.3335'),encoding='utf-8')
    with pytest.raises(ValueError,match='POINT único'): leer_f2k(str(f))


def test_api_lectura_solo_admite_tabla_final_confirmada_y_no_escribe_proyectos():
    req={'ruta_f2k':str(F),'ruta_excel':str(X),'correspondencia':C.model_dump()}
    r=TestClient(app).post('/api/planta/etabs/archivos/leer',json=req)
    assert r.status_code==200,r.text
    assert 'proyecto' not in r.json() and r.json()['formato']=='zapata-intercambio'
    req['correspondencia']['sismo_final_confirmado']=False
    assert TestClient(app).post('/api/planta/etabs/archivos/leer',json=req).status_code==422


def test_cambio_de_caso_no_se_acepta_como_si_fuera_el_mismo():
    c=C.model_copy(update={'SX':'OTRO_SISMO'})
    with pytest.raises(ValueError,match='caso distinto'): leer(str(F),str(X),c)


def test_no_omite_cargas_lineales_ni_admite_desborde_al_convertir(tmp_path):
    f=tmp_path/'cargas.f2k'
    f.write_bytes(F.read_bytes()+b'\nLINELOAD "CM_ABOVE" "W17-W" FZ 10\n')
    with pytest.raises(ValueError,match='LINELOAD no admitida'): leer_f2k(str(f))
    x=tmp_path/'signos.xlsx'; editar_celda(x,1,'AJ27','1e308')
    with pytest.raises(ValueError,match='convertido a SI: valor no finito'): leer(str(F),str(x),C)


def test_precision_conserva_ceros_y_exponente_y_solo_retira_ruido_binario():
    assert _redondeo('0.0000')==pytest.approx(.00005)
    assert _redondeo('1.550346E+07')==pytest.approx(5)
    assert _redondeo('0.26979999999999998')==pytest.approx(.00005)


def test_resultante_de_linea_reconstruida_a_mano_y_columna_contada_una_vez():
    lectura={'apoyos':{'a':{'x_m':0,'y_m':0},'b':{'x_m':0,'y_m':2},'c':{'x_m':0,'y_m':4}},
        'columnas':{'b':[.25,.25]},'tramos':[
            {'id':'ab','propiedad':'muro','apoyos':['a','b']},
            {'id':'bc','propiedad':'muro','apoyos':['b','c']}],
        'reacciones_por_apoyo_y_caso':[
            {'apoyo':id_,'tipo':tipo,'carga_motor_SI':{'P_kN':10*i,'Mx_kNm':i,'My_kNm':i+3,
                'Hx_kN':i,'Hy_kN':-i,'torsion_kNm':None}}
            for i,id_ in enumerate(('a','b','c'),1)for tipo in ('CM','CV','SX','SY')]}
    grupo=agrupar(lectura)['lineas'][0]
    assert grupo['columnas']==['b'] and grupo['referencia_m']=={'x_m':0,'y_m':2}
    # P=10+20+30=60; Mx=1+2+3=6; My=4-20+5+6+60=55.
    assert grupo['cargas_por_tipo_SI']['CM']=={'P_kN':60,'Mx_kNm':6,'My_kNm':55,'Hx_kN':6,'Hy_kN':-6}


def test_herramienta_del_agente_lee_archivos_sin_aplicarlos():
    from agente.sesion import Sesion,ErrorHerramienta
    from tests.planta.test_modelo import _proyecto
    import copy
    s=Sesion(_proyecto(grupos=[])); antes=copy.deepcopy(s.proyecto)
    r=s.ejecutar('leer_etabs',{'archivo':str(F),'ruta_excel':str(X),'correspondencia_archivos':C.model_dump(),'apoyos_archivos':['125']})
    assert r['lectura']=='A1' and r['resumen']['vectores']==284 and r['propuesta']['solo_revision'] is True
    assert len(r['resumen']['reacciones_solicitadas'])==4 and s.proyecto==antes
    with pytest.raises(ErrorHerramienta):
        s.ejecutar('proponer',{'accion':'aplicar_cargas_etabs','lectura_etabs':'A1','resumen':'r','justificacion':'j'})
