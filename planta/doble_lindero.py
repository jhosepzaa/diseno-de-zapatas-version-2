"""Enlace de planta con el contrato de doble lindero de Claude (6185a83).

Las conexiones y declaraciones se revisan; las cargas, posiciones y cruces se derivan.
No adopta los supuestos numéricos del ensayo del motor ni modifica sus ecuaciones.
"""
from __future__ import annotations

import copy
import math

from engine.units.unit_registry import to_si
from planta.derivacion import DerivacionImposible, _casos_api, columnas_en_ejes, _holgura_lateral, Partes


def miembros(proyecto, base):
    ids = []
    for nombre in ('line_a', 'line_b'):
        linea = (base.get(nombre) or {}).get('label')
        es = [e.id for e in proyecto.elementos if e.linea_fuente == linea and linea]
        if not es:
            raise DerivacionImposible(f'{nombre}: seleccione una línea importada completa.')
        ids.extend(es)
    for v in base.get('beams') or []:
        f = v.get('far_footing')
        if f:
            ids.append(f['label'])
    if len(set(ids)) != len(ids):
        raise DerivacionImposible('Una línea o zapata lejana aparece dos veces en el sistema.')
    return ids


def _columna(c, distancia=0, offset=0):
    return dict(label=c.id, element_type=c.element_type, shape=c.forma, bx_m=c.bx, by_m=c.by,
                distance_from_first_m=distancia, transverse_offset_m=offset,
                vertical_bar=c.vertical_bar, vertical_bar_hooked=c.vertical_bar_hooked,
                tension_punching_declared=c.tension_punching_declared, load_cases=c.casos)


def derivar(proyecto, seleccion, base):
    from planta import barras, corrida
    if not proyecto.terreno.lote:
        raise DerivacionImposible('El doble lindero necesita el lote para situar sus dos bordes.')
    esperados = miembros(proyecto, base)
    if set(seleccion) != set(esperados) or len(seleccion) != len(esperados):
        raise DerivacionImposible('Los miembros no coinciden con las dos líneas completas y sus zapatas lejanas.')
    salida = copy.deepcopy(base)
    lineas = {}
    ejes = []
    for nombre in ('line_a', 'line_b'):
        entrada = salida[nombre]
        edge = entrada.get('edge', '')
        if edge not in ('X_MIN','X_MAX','Y_MIN','Y_MAX'):
            raise DerivacionImposible(f'{nombre}: declare el borde de la línea.')
        es = [e.id for e in proyecto.elementos if e.linea_fuente == entrada['label']]
        cols, datos = corrida.columnas(proyecto, es)
        eje = datos.pop('eje')
        if edge[0] == eje:
            raise DerivacionImposible('La línea no es paralela al lindero seleccionado.')
        ejes.append(eje)
        s = (lambda c: c.x) if eje == 'X' else (lambda c: c.y)
        t = (lambda c: c.y) if eje == 'X' else (lambda c: c.x)
        # Una referencia absoluta común mantiene el eje físico del muro y permite
        # reconstruir exactamente la huella. No añade excentricidad de inserción.
        entrada['columns'] = [_columna(c, s(c)-s(cols[0]), t(c)) for c in cols]
        entrada['strip'] = {**(entrada.get('strip') or {}), **datos}
        entrada['edge_clearance_m'] = _holgura_lateral(proyecto, cols, edge[0], -1 if edge.endswith('MIN') else 1, Partes())
        lineas[nombre] = {c.id:c for c in cols if c.element_type!='APOYO_SIN_SECCION'}
    if len(set(ejes)) != 1 or salida['line_a']['edge'][0] != salida['line_b']['edge'][0] or salida['line_a']['edge'] == salida['line_b']['edge']:
        raise DerivacionImposible('Se requieren dos líneas paralelas en bordes opuestos.')
    eje_viga = salida['line_a']['edge'][0]
    usados, etiquetas = set(), set()
    for v in salida.get('beams') or []:
        if v.get('label') in etiquetas:
            raise DerivacionImposible('Las etiquetas de las vigas no se repiten.')
        etiquetas.add(v.get('label'))
        a = lineas['line_a'].get(v.get('column_a'))
        b = lineas['line_b'].get(v.get('column_b'))
        if v.get('column_a') and a is None or v.get('column_b') and b is None:
            raise DerivacionImposible('Una viga nombra una columna que no pertenece a su línea.')
        f = v.get('far_footing')
        if f:
            if (a is None) == (b is None):
                raise DerivacionImposible('La viga a zapata lejana tiene un solo extremo en las corridas.')
            e = proyecto.elemento(f['label'])
            if e.tipo != 'columna' or e.linea_fuente in (salida['line_a']['label'],salida['line_b']['label']):
                raise DerivacionImposible('La zapata lejana corresponde a una columna física exterior a las dos líneas.')
            c = columnas_en_ejes(proyecto,[e.id])[0]
            br = barras.efectivos(e)
            v['far_footing'] = {**f, **{k:v for k,v in _columna(c).items() if k not in ('distance_from_first_m','transverse_offset_m')}}
            v['far_footing'].update(vertical_bar=br['vertical_bar'], vertical_bar_hooked=br['vertical_bar_hooked'])
            inicio, fin = (a or b), c
        else:
            if a is None or b is None:
                raise DerivacionImposible('La viga entre corridas necesita una columna de cada línea.')
            inicio, fin = a,b
        for c in (a,b):
            if c is not None:
                if c.id in usados:
                    raise DerivacionImposible('Una columna de corrida se conecta dos veces: duplicaría su tramo tributario.')
                usados.add(c.id)
        ds = (fin.x-inicio.x) if eje_viga=='X' else (fin.y-inicio.y)
        dt = (fin.y-inicio.y) if eje_viga=='X' else (fin.x-inicio.x)
        if not math.isclose(dt,0,abs_tol=1e-9) or math.isclose(ds,0,abs_tol=1e-9):
            raise DerivacionImposible('Los extremos deben alinearse en el eje transversal; no se proyectan ni acercan en silencio.')
        origen = salida['line_a'] if a else salida['line_b']
        signo = 1 if origen['edge'].endswith('MIN') else -1
        if signo*ds <= 0:
            raise DerivacionImposible('La viga debe ir desde su lindero hacia el interior.')
        v['axis_distance_m'] = abs(ds)
        v.setdefault('beam',{})['concrete_unit_weight_kNm3']=proyecto.materiales.concrete_unit_weight_kNm3
        regla=any(r.accion=='declarar_predimensionamiento_vigas' and r.autor=='proyectista' and r.respuesta=='aceptada' for r in proyecto.registro)
        if regla and v['beam'].get('b_m') is not None:
            limite=min(inicio.by,fin.by) if eje_viga=='X' else min(inicio.bx,fin.bx)
            if v['beam']['b_m']>limite+1e-9:
                raise DerivacionImposible(f"Viga {v['label']}: el ancho supera el límite de columna declarado por el proyectista.")
        omitidos = {e.id for e in proyecto.elementos if e.linea_fuente in (salida['line_a']['label'],salida['line_b']['label'])}
        omitidos.add(fin.id)
        v['crossings'] = cruces(proyecto, inicio, eje_viga, signo, omitidos)
    necesarias = set(lineas['line_a']) | set(lineas['line_b'])
    if usados != necesarias:
        raise DerivacionImposible(f'Faltan conexiones eje por eje para {sorted(necesarias-usados)}.')
    salida.update(project_name=proyecto.nombre, units=proyecto.unidades.model_dump(mode='json'),
                  soil=proyecto.terreno.suelo.model_dump(mode='json',exclude_unset=True),
                  materials=proyecto.materiales.model_dump(mode='json',exclude_unset=True),combination_set='E060_E030')
    salida.pop('combination_definitions',None)
    for linea in ('line_a','line_b'):
        for c in salida[linea]['columns']: c.pop('combinations',None)
    for v in salida.get('beams') or []:
        if v.get('far_footing'):v['far_footing'].pop('combinations',None)
    return salida


def cruces(proyecto, inicio, eje, signo, omitidos):
    salida=[]
    for e in proyecto.elementos:
        if e.id in omitidos or e.tipo=='apoyo_sin_seccion':
            continue
        if e.theta_deg % 90 != 0:
            raise DerivacionImposible(f'{e.id}: el contrato de cruces no representa ese giro sin aumentar su sección.')
        for i,h in enumerate(e.huellas()):
            x0,x1=min(x for x,y in h),max(x for x,y in h)
            y0,y1=min(y for x,y in h),max(y for x,y in h)
            s,t=((x0+x1)/2-inicio.x,(y0+y1)/2-inicio.y) if eje=='X' else ((y0+y1)/2-inicio.y,(x0+x1)/2-inicio.x)
            salida.append(dict(label=e.id if len(e.huellas())==1 else f'{e.id}/{i}',s_m=signo*s,t_m=t,
                               size_along_m=x1-x0 if eje=='X' else y1-y0,size_across_m=y1-y0 if eje=='X' else x1-x0))
    return salida


def predimensionar(proyecto, base):
    """Regla del proyectista: L ENTRE EJES / 7; no declara d ni peso, no diseña."""
    if not any(r.accion=='declarar_predimensionamiento_vigas' and r.autor=='proyectista' and r.respuesta=='aceptada' for r in proyecto.registro):
        raise DerivacionImposible('La regla L/7 necesita declaración del proyectista en este proyecto.')
    salida=derivar(proyecto,miembros(proyecto,base),base)
    por_id={e.id:e for e in proyecto.elementos}
    for v in salida['beams']:
        a=por_id[v.get('column_a') or v['column_b']]
        b=por_id[(v.get('far_footing') or {}).get('label') or v['column_b']]
        eje=salida['line_a']['edge'][0]
        cs=columnas_en_ejes(proyecto,[a.id,b.id])
        anchos=[c.by if eje=='X' else c.bx for c in cs]
        if not math.isclose(anchos[0],anchos[1],abs_tol=1e-9):
            raise DerivacionImposible('Los extremos tienen anchos distintos: declare cuál limita el ancho de la viga.')
        v.setdefault('beam',{}).update(b_m=anchos[0],h_m=v['axis_distance_m']/7)
    return salida


def disenar(dto):
    """Una sola búsqueda del motor, conservando trazas y geometría para planta/agente."""
    from api import doble_lindero as api_dl
    from engine.results.status import CheckStatus
    from planta.motor import Aceptada, Resultado
    conjunto=api_dl._barrer(dto)
    r=Resultado('doble_lindero',evaluadas=conjunto.evaluated_count,truncado=conjunto.truncated,nota=conjunto.search_note)
    alternativas=[api_dl._alternativa(a).model_dump(mode='json') for a in conjunto.alternatives]
    r.respuesta=dict(alternatives=alternativas,top=[],discard_summary=conjunto.discard_summary,
                     unresolved_count=conjunto.unresolved_count,discarded_count=conjunto.discarded_count)
    for a, fila in zip(conjunto.alternatives,alternativas):
        traza=[]
        for prefijo, entradas in [('sistema',a.result.trace.entries),('corrida_a',a.result.line_a.trace.entries),('corrida_b',a.result.line_b.trace.entries)]:
            for e in entradas:
                traza.append(e.model_copy(update={'scope':f'{prefijo}/{e.scope or "base"}'}).model_dump(mode='json'))
        r.respuesta['top'].append(dict(id=a.id,trace=traza))
        r.aceptadas.append(Aceptada(a.id,CheckStatus(fila['status']),fila['status_label'],
            sorted({e['open_tbd'] for e in traza if e.get('open_tbd')}),a.concrete_volume_m3,a.steel_mass_kg,fila))
    if not r.aceptadas and conjunto.unresolved_count:
        r.error=f'{conjunto.unresolved_count} sistemas no pudieron plantearse; no se presentan como rechazo demostrado. {conjunto.discard_summary}'
    return r


def huellas(proyecto, peticion, fila):
    """Geometría SI usando los mismos constructores de la entrega, sin otra fórmula de posición."""
    from api.doble_lindero import _linea
    from engine.optimization.double_edge_generator import _ventana, _lado
    from planta.huellas import Huella
    from planta import corrida, geometria
    u=proyecto.unidades
    salida=[]; rects={}
    for nombre,ancho,h in [('line_a',fila['width_a_m'],fila['h_a_m']),('line_b',fila['width_b_m'],fila['h_b_m'])]:
        entrada=getattr(peticion,nombre)
        linea=_linea(peticion,entrada)
        largo,borde,_=_ventana(linea,to_si(proyecto.terreno.suelo.Df_m,'length',u.length),to_si(peticion.search.width_step_m,'length',u.length))
        lado=_lado(linea,largo,borde,ancho,h)
        miembros_linea=[e.id for e in proyecto.elementos if e.linea_fuente==entrada.label]
        primero=corrida.columnas(proyecto,miembros_linea)[0][0]
        eje='Y' if entrada.edge[0]=='X' else 'X'
        s0=to_si(primero.y if eje=='Y' else primero.x,'length',u.length)
        p=lado.layout.columns[0]
        c0=entrada.columns[0]
        t=to_si(c0.transverse_offset_m,'length',u.length)-(p.offset_x_m if eje=='Y' else p.offset_y_m)
        s=s0-borde+largo/2
        cx,cy=(t,s) if eje=='Y' else (s,t)
        dx,dy=(ancho,largo) if eje=='Y' else (largo,ancho)
        rects[nombre]=(cx-dx/2,cx+dx/2,cy-dy/2,cy+dy/2)
        salida.append(Huella(nombre,geometria.rectangulo(cx,cy,dx,dy)))
    for z in fila.get('far_footings',[]):
        e=proyecto.elemento(z['label']);x=to_si(e.x_m,'length',u.length);y=to_si(e.y_m,'length',u.length)
        rects[z['label']]=(x-z['B_m']/2,x+z['B_m']/2,y-z['L_m']/2,y+z['L_m']/2)
        salida.append(Huella('zapata_'+z['label'],geometria.rectangulo(x,y,z['B_m'],z['L_m'])))
    for v in peticion.beams:
        na='line_a' if v.column_a else 'line_b'
        id_=v.column_a or v.column_b
        e=proyecto.elemento(id_);r0=rects[na]
        r1=rects[v.far_footing.label] if v.far_footing else rects['line_b']
        eje=peticion.line_a.edge[0]
        signo=1 if getattr(peticion,na).edge.endswith('MIN') else -1
        a,b=(r0[1] if signo>0 else r0[0],r1[0] if signo>0 else r1[1]) if eje=='X' else (r0[3] if signo>0 else r0[2],r1[2] if signo>0 else r1[3])
        if signo*(b-a)<=0:continue
        t=to_si(e.y_m if eje=='X' else e.x_m,'length',u.length)
        ancho=to_si(v.beam.b_m,'length',u.length)
        x,y=((a+b)/2,t) if eje=='X' else (t,(a+b)/2)
        dx,dy=(abs(b-a),ancho) if eje=='X' else (ancho,abs(b-a))
        salida.append(Huella('viga_'+v.label,geometria.rectangulo(x,y,dx,dy)))
    return salida


def precontencion(proyecto, peticion):
    """Poda exacta de zapatas concéntricas: si la mínima sale, las mayores también.

    La mínima procede del rango publicado del motor o de las dimensiones declaradas.
    No requiere resolver una viga ni supone que el suelo o el refuerzo cumplan.
    """
    from api.schemas import DoubleEdgeDesignRequest, DoubleEdgeSearchInput
    from api.unit_fields import fill_unit_defaults, UNIT_FIELDS
    from planta import geometria, verificaciones
    from planta.huellas import Huella
    datos=copy.deepcopy(peticion)
    fill_unit_defaults(datos,DoubleEdgeDesignRequest,UNIT_FIELDS['DoubleEdgeDesignRequest'],proyecto.unidades.model_dump())
    busqueda=DoubleEdgeSearchInput.model_validate(datos.get('search') or {})
    lote=verificaciones.lote_si(proyecto)
    if lote is None:return []
    salida=[]
    for v in datos.get('beams') or []:
        f=v.get('far_footing')
        if not f:continue
        dims=[f.get(k) for k in ('B_m','L_m','h_m')]
        if any(d is not None for d in dims) and any(d is None for d in dims):
            continue  # no completar una dimensión manual que todavía falta
        e=proyecto.elemento(f['label']);u=proyecto.unidades.length
        b=to_si(f.get('B_m') or busqueda.far_side_min_m,'length',u)
        l=to_si(f.get('L_m') or busqueda.far_side_min_m,'length',u)
        x=to_si(e.x_m,'length',u);y=to_si(e.y_m,'length',u)
        salida.extend(verificaciones.contencion(f'doble.minima.{e.id}',[Huella('zapata_'+e.id,geometria.rectangulo(x,y,b,l))],lote))
    return salida


def trazas_predimensionamiento(proyecto,peticion):
    from engine.results.calculation_trace import CalculationTraceEntry
    from engine.results.status import CheckStatus
    if not any(r.accion=='declarar_predimensionamiento_vigas' and r.autor=='proyectista' and r.respuesta=='aceptada' for r in proyecto.registro):return []
    salida=[]
    for v in peticion.get('beams') or []:
        l=to_si(v['axis_distance_m'],'length',proyecto.unidades.length)
        salida.append(CalculationTraceEntry(id=f"predimensionar.{v['label']}",scope='proyecto',
            description='Peralte inicial de viga propuesto para revisión',equation_symbolic='h0=L_entre_ejes/7',
            equation_substituted=f'h0={l}/7={l/7} m',result_value=l/7,result_unit='m',status=CheckStatus.INFO,
            hypotheses=['Regla declarada expresamente por el proyectista para este proyecto el 2026-11-09.',
                        'Solo predimensionamiento: no fija d, recubrimientos ni diámetros y no demuestra resistencia.',
                        'El aumento del peralte debe verificarse por el motor; no se amplía el ancho para hacerlo pasar.'],
            code_name='N/A (criterio del proyectista)',code_reference='Registro de decisión del proyectista; regla L entre ejes/7'))
    return salida
