import copy

import pytest

from api.schemas import DoubleEdgeDesignRequest
from engine.results.status import CheckStatus
from planta import doble_lindero as dl, modelo, motor, unidades, verificaciones
from planta.huellas import Huella
from tests.planta.test_doble_lindero import C, preview, proyecto_actual
from tests.planta.test_unidades_y_lote import OTRAS
from tests.test_fase13_doble_lindero_sistema import _peticion_por_la_combinada


def test_filas_reales_busqueda_y_reapertura():
    d = proyecto_actual()
    v = preview(d)
    p = v['peticion']
    z, = p['far_lines']
    assert [c['label'] for c in z['columns']] == ['79','84','89','94']
    assert [c['transverse_offset_m'] for c in z['columns']] == pytest.approx([-.65,.65,-.65,.65])
    assert [b.get('via_columns') for b in p['beams'][:2]] == [['79','84'],['89','94']]
    assert [b['via_distance_m'] for b in p['beams'][:2]] == pytest.approx([2.65]*2)
    assert [b['beam']['b_m'] for b in p['beams']] == pytest.approx([.25]*2+[.35]*4)
    assert [b['beam']['h_m'] for b in p['beams']] == pytest.approx([2.65/7]*2+[6.6/7]*4)
    assert not v['puede_crear'] and not v['contencion_previa']
    assert len(v['predimensionamiento']) == 16
    assert '106' in [c['label'] for c in p['beams'][2]['crossings']]
    assert '79' not in [c['label'] for c in p['beams'][0]['crossings']]
    assert preview(unidades.reescribir(d,OTRAS))['peticion']['beams'][0]['via_distance_m'] == pytest.approx(265)

    # Declaraciones exclusivas del caso de prueba.
    p['top_cover'] = {'explicit_mm':50}
    for b in p['beams']:
        b['beam'].update(d_m=b['beam']['h_m']-.08,support_mode='SIN_APOYO',self_weight_mode='DESPRECIADO')
    z.update(hook_type_longitudinal='90',hook_type_transverse='90',width_min_m=2.4,width_max_m=2.4,
             width_step_m=.2,h_min_m=.8,h_max_m=.8,h_step_m=.1)
    cuerpo = {'proyecto':d,'peticion':p}
    base = '/api/planta/doble-lindero/'
    guardado = C.post(base+'guardar-plantilla',json=cuerpo).json()['proyecto']
    template = guardado['plantillas']['doble_lindero']
    assert template['far_lines'][0]['columns'] == [{'label':i} for i in ['79','84','89','94']]
    assert 'via_distance_m' not in template['beams'][0]
    vista = preview(guardado)
    assert vista['puede_crear'] and vista['peticion'] == p
    cuerpo.update(proyecto=guardado,revision_proyecto=vista['revision_proyecto'],revision_peticion=vista['revision_peticion'])
    creado = C.post(base+'crear',json=cuerpo)
    assert creado.status_code == 200, creado.text[:400]
    archivo = creado.json()['proyecto']
    assert archivo['grupos'][0]['aprobacion']['estado'] == 'pendiente'
    assert modelo.guardar(modelo.abrir(archivo)) == archivo


@pytest.mark.parametrize('mutacion',['omitir','repetir','fila','invertir','EXPLICITO','depth_search'])
def test_rechaza_mutaciones_sin_modificar_el_proyecto(mutacion):
    d = proyecto_actual()
    t = copy.deepcopy(d['plantillas']['doble_lindero'])
    z = t['far_lines'][0]
    v = t['beams'][0]
    if mutacion=='omitir': z['columns'].pop()
    if mutacion=='repetir': z['columns'].append(z['columns'][0])
    if mutacion=='fila': v['via_columns']=['89','94']
    if mutacion=='invertir': v['via_columns']=['84','79']
    if mutacion=='EXPLICITO': v['beam']['self_weight_mode']='EXPLICITO'
    if mutacion=='depth_search': v['depth_search']={'cover':{'explicit_mm':50},'stirrup_designation':'3/8"'}
    respuesta=C.post('/api/planta/doble-lindero/vista-previa',json={'proyecto':d,'peticion':t})
    assert respuesta.status_code==422


def test_huella_final_y_cuatro_vanos_reales_en_coordenadas_del_proyecto():
    p = _peticion_por_la_combinada()
    elementos = []
    def elemento(c,x,y,linea=None):
        nodal = c.get('element_type')=='APOYO_SIN_SECCION'
        return dict(id=c['label'],tipo='apoyo_sin_seccion' if nodal else 'columna',linea_fuente=linea,
                    x_m=x,y_m=y,seccion=dict(forma='sin_seccion' if nodal else 'rectangular',
                                              bx_m=c['bx_m'],by_m=c['by_m']))
    for nombre,x in [('line_a',15),('line_b',22.3)]:
        l=p[nombre]
        l['columns'].sort(key=lambda c:c['distance_from_first_m'])
        for c in l['columns']:
            c['transverse_offset_m']+=x
            elementos.append(elemento(c,c['transverse_offset_m'],30+c['distance_from_first_m'],l['label']))
    for c in p['far_lines'][0]['columns']:
        elementos.append(elemento(c,18.65+c['transverse_offset_m'],32+c['distance_from_first_m']))
    lote={'vertices':[{'x_m':x,'y_m':y} for x,y in [(0,0),(40,0),(40,45),(0,45)]]}
    pr=modelo.Proyecto.model_validate(dict(elementos=elementos,materiales=p['materials'],terreno={'suelo':p['soil'],'lote':lote}))
    dto=DoubleEdgeDesignRequest.model_validate(p)
    r=motor.disenar('doble_lindero',dto)
    assert r.aceptadas, r.error
    fila=r.aceptadas[0].fila
    hs=dl.huellas(pr,dto,fila)
    assert [h.pieza for h in hs]==['line_a','line_b','combinada_Z','viga_1/A','viga_1/E','viga_2/A','viga_2/E']
    z=fila['far_lines'][0]
    x0,x1=18.65-z['width_m']/2,18.65+z['width_m']/2
    y0=32-z['start_to_first_column_m']
    for actual,esperado in zip(sorted(hs[2].vertices),sorted((x,y) for x in (x0,x1) for y in (y0,y0+z['length_m'])),strict=True):
        assert actual == pytest.approx(esperado)
    for h,b,(izq,der),yc in zip(hs[3:],fila['beams'],[(15+fila['width_a_m'],x0),(x1,22.3-fila['width_b_m'])]*2,[32,32,38,38],strict=True):
        assert [min(x for x,y in h.vertices), max(x for x,y in h.vertices)]==pytest.approx([izq,der])
        assert der-izq==pytest.approx(b['clear_span_m'])
        assert (min(y for x,y in h.vertices)+max(y for x,y in h.vertices))/2==pytest.approx(yc)
    # El borde lejano se corta solo 1 cm. El lindero debe evaluar el largo final.
    limite=y0+z['length_m']-.01
    lote=[(0,0),(40,0),(40,limite),(0,limite)]
    assert verificaciones.contencion('G',hs[2:3],lote)[0].status is CheckStatus.FAIL
    for h in hs:
        otro=Huella('vecina',h.vertices)
        assert verificaciones.interferencia('G',[h],'H',[otro],.1).status is CheckStatus.FAIL
