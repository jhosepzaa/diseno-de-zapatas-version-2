"""Importar una lectura F2K/Excel: geometría revisable y acciones con referencia explícita.

No diseña ni elige cimentaciones. La aplicación requiere aceptar una vista previa vigente.
Los números de la configuración geométrica y de la lectura están siempre en SI.
"""
from __future__ import annotations

import copy
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
import math
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from engine.results.calculation_trace import CalculationTraceEntry
from engine.results.status import CheckStatus
from engine.units.unit_registry import SI_UNITS, convert
from etabs.asignacion import trasladar
from etabs.conversion import CargaZapata
from planta import geometria, modelo, unidades


class Estricto(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)


class ColumnaRevisada(Estricto):
    x_m: float
    y_m: float
    bx_m: float = Field(gt=0)
    by_m: float = Field(gt=0)
    fuente: str = Field(min_length=1)


class MuroRevisado(Estricto):
    # Eje físico perpendicular a la línea. La otra coordenada sale de las caras de columnas.
    coordenada_transversal_m: float
    fuente: str = Field(min_length=1)
    confinado: bool | None = None


class BarraRevisada(Estricto):
    vertical_bar: str
    vertical_bar_hooked: bool
    origen: Literal['proyectista', 'supuesto_agente']


class ConfiguracionImportacion(Estricto):
    columnas: dict[str, ColumnaRevisada] = Field(default_factory=dict)
    muros: dict[str, MuroRevisado] = Field(default_factory=dict)
    barras: dict[str, BarraRevisada] = Field(default_factory=dict)
    apoyos_sin_seccion: list[str] = Field(default_factory=list)
    fuentes_geometria: list[dict[str,str]] = Field(default_factory=list)
    paños_entre_caras_confirmados: Literal[True]
    traslado_referencia_confirmado: Literal[True]
    declaracion: str = Field(min_length=1)
    sha256_f2k: str | None = None
    sha256_excel: str | None = None


# La configuración es documental SI; no se reescribe con las unidades de pantalla.
CONFIGURACION_UNIT_FIELDS = {
    'columnas.*.x_m':'length', 'columnas.*.y_m':'length',
    'columnas.*.bx_m':'length', 'columnas.*.by_m':'length',
    'muros.*.coordenada_transversal_m':'length',
}


def firma(datos) -> str:
    return sha256(json.dumps(datos,sort_keys=True,ensure_ascii=False,allow_nan=False,
                             separators=(',',':')).encode('utf8')).hexdigest()


def _traza(id_, ecuacion, sustituida, valor, unidad, hipotesis):
    return CalculationTraceEntry(id=id_,scope='proyecto',description='Importación: '+id_,
        equation_symbolic=ecuacion,equation_substituted=sustituida,result_value=valor,
        result_unit=unidad,status=CheckStatus.INFO,hypotheses=hipotesis,
        code_name='N/A (datos de entrada)',code_reference='Decisiones del proyectista de importación; etabs/asignacion.py').model_dump(mode='json')


def _cargas(lectura, ids, x, y, eid, traza):
    por={(r['apoyo'],r['tipo']):r for r in lectura['reacciones_por_apoyo_y_caso']}
    salida=[]
    for tipo in ('CM','CV','SX','SY'):
        componentes=[]
        for id_ in ids:
            d=por[id_,tipo]['carga_motor_SI']
            v={k:d[k] for k in ('P_kN','Mx_kNm','My_kNm','Hx_kN','Hy_kN')}
            punto=lectura['apoyos'][id_]
            componentes.append((punto['x_m'],punto['y_m'],CargaZapata(**v,torsion_kNm=d['torsion_kNm'])))
        c=vars(trasladar(componentes,x,y)).copy(); c.pop('torsion_kNm')
        casos=sorted({por[id_,tipo]['caso'] for id_ in ids})
        salida.append(dict(tipo=tipo,**c,origen='archivo',archivo=dict(
            fuentes=lectura['fuentes'],casos=casos,apoyos=ids,leido_en=lectura['leido_en'],
            referencia=f'Acciones en el centro del elemento {eid}; ejes globales; traslado desde los nudos fuente.')))
        traza.append(_traza(f'importar.{eid}.{tipo}',
            'P=ΣPi; Mx=Σ[Mxi+Pi(xi−x0)]; My=Σ[Myi+Pi(yi−y0)]; H=ΣHi',
            f'nudos={ids}; centro SI=({x},{y}); resultado SI={c}',c['P_kN'],'kN',[
                'El proyectista aprobó el traslado de referencia conservando la resultante global.',
                'La inserción ya está incluida en la fuente: no se agrega otro P·e.',
                'Una reacción se asigna a un solo elemento. Los sismos se conservan como vectores completos.',
                'M3 y sus ausencias se archivan en la lectura; la torsión no es verificada por el motor.']))
    return salida


def candidatos(lectura: dict, cfg: ConfiguracionImportacion) -> tuple[list[dict],list[dict],dict]:
    if lectura.get('formato')!='zapata-intercambio' or lectura.get('version')!=1:
        raise ValueError('Se requiere una lectura de intercambio válida.')
    for i,h in enumerate((cfg.sha256_f2k,cfg.sha256_excel)):
        if h is not None and lectura['fuentes'][i]['sha256']!=h:
            raise ValueError('La configuración geométrica pertenece a otros archivos de carga.')
    puntos=lectura['apoyos']; secciones=lectura['columnas']; traza=[]; salida=[]
    if lectura['agrupacion_geometrica']['apoyos_compartidos']:
        raise ValueError('Hay apoyos compartidos entre líneas: declare su pertenencia antes de importar.')
    if set(cfg.columnas)-secciones.keys() or set(cfg.barras)-secciones.keys():
        raise ValueError('La configuración nombra columnas que no están en el F2K.')
    if set(cfg.muros)-{g['id']for g in lectura['agrupacion_geometrica']['lineas']}:
        raise ValueError('La configuración nombra líneas de muro inexistentes.')
    if set(cfg.apoyos_sin_seccion)!=set(lectura['agrupacion_geometrica']['apoyos_sin_seccion_ni_linea']):
        raise ValueError('Identifique explícitamente todos los apoyos sin sección; no se omiten cargas.')
    columnas={}
    for id_,dim in secciones.items():
        p=puntos[id_]; r=cfg.columnas.get(id_)
        x,y,bx,by=(r.x_m,r.y_m,r.bx_m,r.by_m) if r else (p['x_m'],p['y_m'],*dim)
        c=dict(id=id_,tipo='columna',x_m=x,y_m=y,theta_deg=0,
               seccion=dict(forma='cuadrada' if math.isclose(bx,by,rel_tol=1e-12) else 'rectangular',bx_m=bx,by_m=by),
               cargas=_cargas(lectura,[id_],x,y,id_,traza),clave_importacion='apoyo:'+id_)
        if id_ in cfg.barras:
            b=cfg.barras[id_]
            c.update(vertical_bar=b.vertical_bar,vertical_bar_hooked=b.vertical_bar_hooked,
                     vertical_bar_origin=b.origen,vertical_bar_hooked_origin=b.origen)
        columnas[id_]=c; salida.append(c)
    usados_muro=[]
    for g in lectura['agrupacion_geometrica']['lineas']:
        ps=[puntos[n]for n in g['apoyos']]
        xs,ys=[p['x_m']for p in ps],[p['y_m']for p in ps]
        if not g['regular_recta'] or (max(xs)-min(xs)>1e-9 and max(ys)-min(ys)>1e-9):
            raise ValueError(f"{g['id']}: solo se importan muros rectos paralelos a los ejes del proyecto.")
        eje='y_m' if max(ys)-min(ys)>=max(xs)-min(xs) else 'x_m'
        transversal='x_m' if eje=='y_m' else 'y_m'
        cols=sorted(g['columnas'],key=lambda n:columnas[n][eje])
        for n in cols: columnas[n]['linea_fuente']=g['id']
        if len(cols)<2:
            raise ValueError(f"{g['id']}: declare los extremos del paño; esta importación requiere columnas de borde.")
        r=cfg.muros.get(g['id'])
        trans=r.coordenada_transversal_m if r else g['referencia_m'][transversal]
        espesores={t['espesor_m']for t in lectura['tramos']if t['id']in g['tramos']}
        if len(espesores)!=1: raise ValueError('Una línea con espesores distintos requiere revisión.')
        espesor=espesores.pop()
        nodos=set(g['apoyos'])-set(cols)
        asignados=set()
        for i,(a,b) in enumerate(zip(cols,cols[1:]),1):
            dim='by_m' if eje=='y_m' else 'bx_m'
            inicio=columnas[a][eje]+columnas[a]['seccion'][dim]/2
            fin=columnas[b][eje]-columnas[b]['seccion'][dim]/2
            if fin<=inicio: raise ValueError(f'{a}/{b}: las caras no dejan un paño de muro positivo.')
            ids=sorted([n for n in nodos if inicio<=puntos[n][eje]<=fin],key=lambda n:puntos[n][eje])
            if not ids: raise ValueError(f"{g['id']}/{i}: paño sin reacciones propias; requiere representación explícita.")
            if asignados.intersection(ids): raise ValueError('Una reacción de muro se asignaría dos veces.')
            asignados.update(ids)
            x,y=(trans,(inicio+fin)/2) if eje=='y_m' else ((inicio+fin)/2,trans)
            bx,by=(espesor,fin-inicio) if eje=='y_m' else (fin-inicio,espesor)
            eid=f"{g['id']}_P{i}"
            salida.append(dict(id=eid,tipo='muro',x_m=x,y_m=y,theta_deg=0,
                seccion=dict(forma='rectangular',bx_m=bx,by_m=by),linea_fuente=g['id'],
                confinado=r.confinado if r else None,clave_importacion='paño:'+eid,
                cargas=_cargas(lectura,ids,x,y,eid,traza)))
        if nodos!=asignados:
            raise ValueError(f"{g['id']}: nudos fuera de los paños libres: {sorted(nodos-asignados)}. No se descartan.")
        usados_muro+=list(asignados)
    for id_ in cfg.apoyos_sin_seccion:
        p=puntos[id_]
        salida.append(dict(id=id_,tipo='apoyo_sin_seccion',x_m=p['x_m'],y_m=p['y_m'],theta_deg=0,
            seccion=dict(forma='sin_seccion',bx_m=0,by_m=0),clave_importacion='apoyo:'+id_,
            cargas=_cargas(lectura,[id_],p['x_m'],p['y_m'],id_,traza)))
    cuenta=Counter(n for e in salida for n in e['cargas'][0]['archivo']['apoyos'])
    if set(cuenta)!=set(puntos) or any(v!=1 for v in cuenta.values()):
        raise ValueError('La importación no conserva una asignación única de todos los apoyos.')
    for e in salida: modelo.Elemento.model_validate(e)
    from planta.derivacion import _iguales
    for tipo in ('CM','CV','SX','SY'):
        originales=[r for r in lectura['reacciones_por_apoyo_y_caso'] if r['tipo']==tipo]
        for campo,unidad in [('P_kN','kN'),('Hx_kN','kN'),('Hy_kN','kN'),('Mx_kNm','kN·m'),('My_kNm','kN·m')]:
            coord='x_m' if campo=='Mx_kNm' else 'y_m'
            momento=campo in ('Mx_kNm','My_kNm')
            a=sum(r['carga_motor_SI'][campo]+(r['carga_motor_SI']['P_kN']*puntos[r['apoyo']][coord] if momento else 0) for r in originales)
            b=sum(next(c for c in e['cargas'] if c['tipo']==tipo)[campo]+
                  (next(c for c in e['cargas'] if c['tipo']==tipo)['P_kN']*e[coord] if momento else 0) for e in salida)
            if not _iguales(a,b): raise ValueError(f'No se conserva la resultante global: {tipo}/{campo}.')
            t=_traza(f'importar.conservacion.{tipo}.{campo}','resultante_global_fuente = resultante_global_importada',
                f'fuente={a}; importada={b}; diferencia={b-a}',b-a,unidad,[
                    'Control numérico de conservación de datos, no verificación de seguridad.',
                    'Momentos llevados al origen global mediante M+P·coordenada; no se suma otra inserción.',
                    'Se usa el comparador numérico existente de derivación, no una tolerancia geotécnica.'])
            t['status']=CheckStatus.PASS.value; traza.append(t)
    return salida,traza,{'apoyos_fuente':len(cuenta),'columnas':len(columnas),
                         'paños':len(salida)-len(columnas)-len(cfg.apoyos_sin_seccion),
                         'apoyos_sin_seccion':len(cfg.apoyos_sin_seccion)}


def _en_unidades(elementos, u):
    salida=copy.deepcopy(elementos)
    def convertir(v,m): return convert(v,m,SI_UNITS[m],getattr(u,m))
    for e in salida:
        for k in ('x_m','y_m'): e[k]=convertir(e[k],'length')
        for k in ('bx_m','by_m'): e['seccion'][k]=convertir(e['seccion'][k],'length')
        for c in e['cargas']:
            for k in ('P_kN','Hx_kN','Hy_kN'): c[k]=convertir(c[k],'force')
            for k in ('Mx_kNm','My_kNm'): c[k]=convertir(c[k],'moment')
    return salida


def vista_previa(proyecto: dict, lectura: dict, cfg: ConfiguracionImportacion) -> dict:
    p=modelo.abrir(proyecto)
    elementos,traza,resumen=candidatos(lectura,cfg)
    convertidos=_en_unidades(elementos,p.unidades)
    existentes={e.id:e for e in p.elementos}; filas=[]; errores=[]
    vinculados={e.clave_importacion:e for e in p.elementos if e.clave_importacion}
    if len(vinculados)!=sum(e.clave_importacion is not None for e in p.elementos):
        raise ValueError('Una clave de importación se repite en varios elementos; revise las copias antes de actualizar.')
    for c in convertidos:
        vinculado=vinculados.get(c['clave_importacion'])
        if vinculado is not None: c['id']=vinculado.id
        previo=existentes.get(c['id'])
        if previo is not None:
            c['tension_punching_declared']=previo.tension_punching_declared
            if c['tipo']=='muro' and c.get('confinado') is None:
                c['confinado']=previo.confinado
            for k in ('vertical_bar','vertical_bar_hooked'):
                if getattr(previo,k) is not None and getattr(previo,k+'_origin')!='supuesto_agente':
                    c[k]=getattr(previo,k); c[k+'_origin']='proyectista'
        conflicto=previo is not None and previo.clave_importacion!=c['clave_importacion']
        filas.append({'elemento':c,'accion':'conflicto' if conflicto else 'actualiza' if previo else 'nuevo'})
        if conflicto: errores.append(f"{c['id']}: el identificador ya pertenece a un elemento ajeno a esta importación.")
    resultado=copy.deepcopy(proyecto)
    por_id={e['id']:e for e in resultado.get('elementos',[])}
    por_id.update({e['id']:e for e in convertidos})
    resultado['elementos']=list(por_id.values())
    try:
        unidades.regenerar_peticiones(resultado)
    except ValueError as exc:
        errores.append(str(exc))
    return {'filas':filas,'resumen':resumen,'errores':errores,'puede_aplicar':not errores,
            'traza':traza,'revision_proyecto':firma(modelo.guardar(p)),
            'revision_entrada':firma({'lectura':{k:v for k,v in lectura.items() if k!='leido_en'},'configuracion':cfg.model_dump(mode='json')}),
            'avisos':['Importar no aprueba cimentaciones ni declara conforme el proyecto.',
                      'Los paños conservan su línea de origen; la corrida y el doble lindero siguen pendientes.',
                      'Las cargas se trasladan al centro físico; los originales y M3 se archivan íntegros.']}


def aplicar(proyecto,lectura,cfg,revision_proyecto,revision_entrada):
    vista=vista_previa(proyecto,lectura,cfg)
    if vista['revision_proyecto']!=revision_proyecto or vista['revision_entrada']!=revision_entrada:
        raise ValueError('La vista previa quedó obsoleta: revise de nuevo el proyecto y los archivos.')
    if not vista['puede_aplicar']: raise ValueError('No se aplica una importación con errores: '+' '.join(vista['errores']))
    salida=copy.deepcopy(proyecto); anteriores={e['id']:e for e in salida.get('elementos',[])}
    nuevos={f['elemento']['id']:f['elemento'] for f in vista['filas']}
    def ingenieria(e):
        d=copy.deepcopy(e)
        for k in ('clave_importacion','vertical_bar_origin','vertical_bar_hooked_origin'): d.pop(k,None)
        for c in d.get('cargas',[]):
            for k in ('archivo','etabs','origen'):c.pop(k,None)
        return d
    modificados={i for i,e in nuevos.items() if i not in anteriores or ingenieria(modelo.Elemento.model_validate(anteriores[i]).model_dump())!=ingenieria(modelo.Elemento.model_validate(e).model_dump())}
    anteriores.update(nuevos); salida['elementos']=list(anteriores.values())
    for g in salida.get('grupos',[]):
        if modificados.intersection(g['miembros']):
            g['aprobacion']={'estado':'pendiente','nota':'Datos importados: requiere revisar y aprobar de nuevo.'}
            g['alternativa_elegida']=None
    ahora=datetime.now(timezone.utc).isoformat()
    from uuid import uuid4
    archivo={'lectura':lectura,'configuracion_SI':cfg.model_dump(mode='json'),'traza':vista['traza']}
    salida.setdefault('registro',[]).append(dict(id='importacion.'+uuid4().hex,
        fecha=ahora,autor='proyectista',accion='importar_f2k_excel',respuesta='aceptada',respondida_en=ahora,
        resumen='Importación de columnas, paños de albañilería y apoyos sin sección, aceptada por el proyectista.',
        justificacion=json.dumps(archivo,ensure_ascii=False,allow_nan=False)))
    return unidades.regenerar_peticiones(salida)
