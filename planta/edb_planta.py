"""Declaraciones y archivo nodal para usar una importación EDB en la planta completa.

La clasificación la declara el proyectista. Se conserva la geometría importada y se
archiva la lectura SI, como en F2K/Excel, para recuperar nudos sin repartir cargas.
"""
from __future__ import annotations

import copy
import json
import math

from engine.units.unit_registry import to_si, round_significant
from etabs import asignacion, correspondencia
from etabs.elementos import CLAVE_APOYO, proponer_elementos, _rect_de_recta
from etabs.lectura import a_json, desde_json
from planta import modelo
from planta.manual import registrar
from planta.verificaciones import lote_si

ACCION = 'preparar_edb_planta'


def archivo(proyecto):
    for r in reversed(proyecto.registro):
        if r.accion == ACCION and r.respuesta == 'aceptada':
            try:
                return json.loads(r.justificacion)
            except (ValueError, TypeError) as exc:
                raise ValueError('El archivo nodal EDB no es legible.') from exc
    return None


def _igual(a, b):
    return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9) or math.isclose(a, round_significant(b), rel_tol=1e-9, abs_tol=1e-9)


def comprobar_elementos(proyecto, guardados, miembros):
    """El archivo no sustituye cargas o geometría que se editaron después."""
    from planta.importacion import _en_unidades
    esperados = {e['id']: modelo.Elemento.model_validate(e) for e in _en_unidades(guardados, proyecto.unidades)}
    for id_ in miembros:
        e, anterior = proyecto.elemento(id_), esperados.get(id_)
        if anterior is None or e.tipo != anterior.tipo or e.linea_fuente != anterior.linea_fuente:
            raise ValueError(f'{id_}: la representación no corresponde al archivo nodal EDB. Revise la importación.')
        pares = [(getattr(e, k), getattr(anterior, k)) for k in ('x_m', 'y_m', 'theta_deg')]
        pares += [(e.seccion.bx_m, anterior.seccion.bx_m), (e.seccion.by_m, anterior.seccion.by_m)]
        if {c.tipo for c in e.cargas} != {c.tipo for c in anterior.cargas}:
            raise ValueError(f'{id_}: cambiaron los tipos de carga del archivo EDB.')
        for c in e.cargas:
            d = next(v for v in anterior.cargas if v.tipo == c.tipo)
            pares += [(getattr(c, k), getattr(d, k)) for k in ('P_kN', 'Mx_kNm', 'My_kNm', 'Hx_kN', 'Hy_kN')]
        if any(a is None or b is None or not _igual(a, b) for a, b in pares):
            raise ValueError(f'{id_}: geometría o cargas editadas; actualice el archivo nodal EDB antes de diseñar.')


def preparar(datos, lectura_json, corr_json, muros, apoyos_sin_seccion, lineas_columnas=None):
    """Vista preparada, aplicable por una acción explícita del usuario en la interfaz."""
    from planta import unidades
    from planta.importacion import _en_unidades
    p = modelo.abrir(datos)
    if any(g.aprobacion.estado != 'rechazado' for g in p.grupos):
        raise ValueError('Retire los grupos activos antes de cambiar la representación de sus miembros.')
    l = desde_json(lectura_json)
    if l.geometria is None:
        raise ValueError('La lectura EDB necesita su geometría y apoyos originales.')
    corr = correspondencia.Correspondencia.model_validate(corr_json)
    errores = correspondencia.validar(l, corr)
    if errores:
        raise ValueError(' '.join(errores))
    salida = modelo.guardar(p)
    por_id = {e['id']: e for e in salida['elementos']}
    if len({d['id'] for d in muros}) != len(muros):
        raise ValueError('La declaración repite un muro.')
    for d in muros:
        e = por_id.get(d['id'])
        if e is None or e['tipo'] not in ('placa', 'muro') or e['seccion']['forma'] != 'rectangular':
            raise ValueError(f"{d['id']}: solo una placa rectangular puede declararse muro de albañilería.")
        e['tipo'] = 'muro'
        if d.get('confinado') is not None:
            e['confinado'] = d['confinado']
        for k in ('vertical_bar', 'vertical_bar_hooked'):
            if d.get(k) is not None:
                e[k] = d[k]
                e[k + '_origin'] = 'proyectista'
    p = modelo.abrir(salida)
    asig = asignacion.asignar(p, l)
    libres = set(asig['apoyos_sin_elemento']) - set(asig['ambiguos'])
    if len(set(apoyos_sin_seccion)) != len(apoyos_sin_seccion) or set(apoyos_sin_seccion) - libres:
        raise ValueError('Los apoyos sin sección deben ser únicos y estar sin elemento ni asignación ambigua.')
    por_apoyo = {a.nombre: a for a in l.apoyos}
    for n in sorted(apoyos_sin_seccion):
        if n in por_id:
            raise ValueError(f'{n}: ya existe ese identificador de elemento.')
        a = por_apoyo[n]
        bruto = dict(id=n, tipo='apoyo_sin_seccion', seccion=dict(forma='sin_seccion', bx_m=0, by_m=0),
                     x_m=a.x_m, y_m=a.y_m, cargas=[], clave_importacion=CLAVE_APOYO+n)
        nuevo = _en_unidades([bruto], p.unidades)[0]
        salida['elementos'].append(nuevo)
        por_id[n] = nuevo
    p = modelo.abrir(salida)
    vista = asignacion.vista_previa(p, l, corr)
    sin_cargas = [f['elemento'] for f in vista['elementos'] if not f.get('cargas_nuevas')]
    if sin_cargas:
        raise ValueError(f'Elementos sin correspondencia inequívoca de cargas: {sin_cargas}.')
    # Las cargas ya importadas deben coincidir. La preparación no pisa una edición manual.
    for f in vista['elementos']:
        existentes = p.elemento(f['elemento']).cargas
        if not existentes:
            continue
        nuevas = {c['tipo']: c for c in f['cargas_nuevas']}
        if {c.tipo for c in existentes} != set(nuevas) or any(
            not _igual(getattr(c, k), nuevas[c.tipo][k]) for c in existentes
            for k in ('P_kN', 'Mx_kNm', 'My_kNm', 'Hx_kN', 'Hy_kN')):
            raise ValueError(f"{f['elemento']}: las cargas actuales difieren de la lectura. Revise o reimporte sus cargas primero.")
    salida = asignacion.aplicar(salida, vista)
    p = modelo.abrir(salida)
    asignados = asignacion.asignar(p, l)['por_elemento']
    filas = proponer_elementos(l.geometria, l.version_etabs.split('.')[0], lote_si(p))['elementos']
    origenes = {f['elemento']['id']: f['origen'] for f in filas}
    piers = {}
    for b in l.geometria.bordes:
        piers.setdefault(b.pier, []).append(b)
    lineas = {}
    for e in salida['elementos']:
        origen = origenes.get(e['id'], {})
        if e['tipo'] != 'muro':
            continue
        pier = origen.get('pier')
        if not pier:
            raise ValueError(f"{e['id']}: falta su pier original; no se infiere por proximidad.")
        clave = 'EDB:' + pier
        e['linea_fuente'] = clave
        lineas.setdefault(clave, dict(pier=pier, miembros=[]))['miembros'].append(e['id'])
    # El encuentro de varias líneas requiere una declaración de pertenencia; elegir
    # la más próxima o más larga podría cambiar el grupo resistente.
    decisiones, pendientes_linea = [], []
    lineas_columnas = lineas_columnas or {}
    for e in salida['elementos']:
        if e['tipo'] != 'columna':
            continue
        candidatos = []
        for clave, info in lineas.items():
            bs = piers[info['pier']]
            p0, p1, u, largo = _rect_de_recta(bs)
            if any(abs((a.x_m-p0[0])*u[1]-(a.y_m-p0[1])*u[0]) <= 1e-6 and
                   -1e-6 <= (a.x_m-p0[0])*u[0]+(a.y_m-p0[1])*u[1] <= largo+1e-6
                   for a in l.apoyos if a.nombre in asignados.get(e['id'], [])):
                candidatos.append(clave)
        if candidatos:
            candidatos = sorted(candidatos)
            elegida = lineas_columnas.get(e['id'])
            if elegida is not None and elegida not in candidatos:
                raise ValueError(f"{e['id']}: la línea declarada no pasa por su apoyo original.")
            if elegida is None and len(candidatos) == 1:
                elegida = candidatos[0]
            if elegida is None:
                pendientes_linea.append(dict(elemento=e['id'], lineas=candidatos,
                    motivo='El apoyo pertenece a varias líneas. Declare a cuál pertenece la columna.'))
                continue
            e['linea_fuente'] = elegida
            lineas[elegida]['miembros'].append(e['id'])
            decisiones.append(dict(elemento=e['id'], linea=elegida, candidatas=candidatos))
    p = modelo.abrir(salida)
    # La instantánea geométrica queda en SI, independiente de futuras preferencias de unidades.
    snapshot = []
    for e in p.elementos:
        d = e.model_dump(mode='json')
        for k in ('x_m', 'y_m'):
            d[k] = to_si(d[k], 'length', p.unidades.length)
        for k in ('bx_m', 'by_m'):
            if d['seccion'][k] is not None:
                d['seccion'][k] = to_si(d['seccion'][k], 'length', p.unidades.length)
        for c in d['cargas']:
            for k in ('P_kN', 'Hx_kN', 'Hy_kN'):
                c[k] = to_si(c[k], 'force', p.unidades.force)
            for k in ('Mx_kNm', 'My_kNm'):
                c[k] = to_si(c[k], 'moment', p.unidades.moment)
        snapshot.append(d)
    documento = dict(lectura=a_json(l), correspondencia=corr.model_dump(mode='json'),
                     elementos_SI=snapshot, asignacion=asignados, lineas=lineas,
                     pertenencia_columnas=decisiones)
    preparado = registrar(salida, ACCION, 'Declaraciones EDB y nudos originales para la planta.',
                          json.dumps(documento, ensure_ascii=False, sort_keys=True))
    return dict(proyecto=unidades.regenerar_peticiones(preparado), lineas=lineas,
                pendientes_linea=pendientes_linea, aplicable=not pendientes_linea,
                pertenencia_columnas=decisiones, apoyos_sin_elemento=sorted(set(asig['apoyos_sin_elemento'])-set(apoyos_sin_seccion)))


def columnas_corrida(proyecto, miembros, documento):
    from dataclasses import replace
    from planta import barras
    from planta.derivacion import ColumnaEnEjes, columnas_en_ejes, _casos_api
    from etabs.asignacion import trasladar
    from engine.units.unit_registry import from_si
    comprobar_elementos(proyecto, documento['elementos_SI'], miembros)
    lineas = {proyecto.elemento(i).linea_fuente for i in miembros}
    if len(lineas) != 1:
        raise ValueError('La corrida requiere una línea EDB completa.')
    clave = next(iter(lineas))
    info = documento['lineas'].get(clave)
    if not info or set(info['miembros']) != set(miembros):
        raise ValueError('Seleccione todos los miembros de la línea EDB, sin omisiones.')
    l = desde_json(documento['lectura'])
    corr = correspondencia.Correspondencia.model_validate(documento['correspondencia'])
    muros = [proyecto.elemento(i) for i in miembros if proyecto.elemento(i).tipo == 'muro']
    theta = muros[0].theta_deg % 180
    if not (math.isclose(theta, 0, abs_tol=1e-9) or math.isclose(theta, 90, abs_tol=1e-9)):
        raise ValueError('La corrida EDB requiere un muro paralelo a X o Y en el contrato actual.')
    eje = 'X' if math.isclose(theta, 0, abs_tol=1e-9) else 'Y'
    otro = 'y_m' if eje == 'X' else 'x_m'
    t = to_si(getattr(muros[0], otro), 'length', proyecto.unidades.length)
    if any(not _igual(to_si(getattr(m, otro), 'length', proyecto.unidades.length), t) for m in muros):
        raise ValueError('Los paños de la línea EDB no son colineales.')
    columnas = [proyecto.elemento(i) for i in miembros if proyecto.elemento(i).tipo == 'columna']
    cols = columnas_en_ejes(proyecto, [e.id for e in columnas])
    cols = [replace(c, vertical_bar=barras.efectivos(proyecto.elemento(c.id))['vertical_bar'],
                    vertical_bar_hooked=barras.efectivos(proyecto.elemento(c.id))['vertical_bar_hooked']) for c in cols]
    nudos_columnas = {n for e in columnas for n in documento['asignacion'].get(e.id, [])}
    nudos = [n for m in miembros for n in documento['asignacion'].get(m, [])]
    if len(nudos) != len(set(nudos)):
        raise ValueError('El archivo EDB duplica un nudo entre miembros de la corrida.')
    apoyos = {a.nombre: a for a in l.apoyos}
    for n in sorted(set(nudos)-nudos_columnas):
        a = apoyos[n]
        x,y = (a.x_m,t) if eje == 'X' else (t,a.y_m)
        cargas = []
        for tipo,c in correspondencia.cargas_por_tipo(l,corr,n).items():
            v = trasladar([(a.x_m,a.y_m,c)],x,y)
            cargas.append(dict(tipo=tipo,P_kN=from_si(v.P_kN,'force',proyecto.unidades.force),
                Mx_kNm=from_si(v.Mx_kNm,'moment',proyecto.unidades.moment), My_kNm=from_si(v.My_kNm,'moment',proyecto.unidades.moment),
                Hx_kN=from_si(v.Hx_kN,'force',proyecto.unidades.force), Hy_kN=from_si(v.Hy_kN,'force',proyecto.unidades.force)))
        e = modelo.Elemento.model_validate(dict(id='nudo:'+n,tipo='apoyo_sin_seccion',seccion=dict(forma='sin_seccion',bx_m=0,by_m=0),
            x_m=from_si(x,'length',proyecto.unidades.length), y_m=from_si(y,'length',proyecto.unidades.length), cargas=cargas))
        cols.append(ColumnaEnEjes(e.id,'rectangular',0,0,e.x_m,e.y_m,_casos_api(e),'APOYO_SIN_SECCION'))
    bs = {(barras.efectivos(m)['vertical_bar'],barras.efectivos(m)['vertical_bar_hooked']) for m in muros}
    espesores = {min(m.seccion.bx_m,m.seccion.by_m) for m in muros}
    if len(bs)!=1 or len(espesores)!=1:
        raise ValueError('La corrida requiere espesor y declaración de barra/gancho únicos.')
    b,g = next(iter(bs))
    cols.sort(key=lambda c:(c.x if eje=='X' else c.y,c.id))
    return cols,dict(wall_label=clave,wall_thickness_m=next(iter(espesores)),wall_vertical_bar=b,wall_vertical_bar_hooked=g,eje=eje)
