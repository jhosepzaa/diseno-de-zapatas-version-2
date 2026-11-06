"""SAFE 12 F2K + tabla final de sismo declarada: lectura determinista en SI.

No abre ETABS, no evalúa fórmulas de Excel, no diseña y no modifica proyectos.
Las dos fuentes producen Reaccion en la misma convención de etabs/conversion.py.
No se asigna una versión de ETABS que el archivo no declara.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from math import isfinite, ulp
from pathlib import Path, PurePosixPath
import re
import shlex
from typing import Literal
from zipfile import BadZipFile, ZipFile
import io
import xml.etree.ElementTree as ET

from pydantic import BaseModel, ConfigDict, Field

from engine.results.calculation_trace import CalculationTraceEntry
from engine.results.status import CheckStatus
from engine.units.unit_registry import to_si
from etabs.conversion import Reaccion, reaccion_a_carga
from etabs.asignacion import trasladar
from planta import geometria
from etabs.conversion import CargaZapata


class Estricto(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)


class CorrespondenciaArchivos(Estricto):
    CM: str = Field(min_length=1)
    CV: str = Field(min_length=1)
    SX: str = Field(min_length=1)
    SY: str = Field(min_length=1)
    hoja_SX: str = Field(min_length=1)
    hoja_SY: str = Field(min_length=1)
    hoja_servicio: str = Field(min_length=1)
    caso_servicio: str = Field(min_length=1)
    sismo_final_confirmado: Literal[True]


COMPONENTES = ('FX', 'FY', 'FZ', 'MX', 'MY', 'MZ')
NS = {'s': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
REL = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id'
MAX_BYTES = 32 * 1024 * 1024  # límite de entrada del programa; no criterio de ingeniería


def _numero(v, lugar):
    try:
        n = float(v)
    except (TypeError, ValueError) as exc:
        raise ValueError(f'{lugar}: falta un valor numérico guardado válido.') from exc
    if not isfinite(n):
        raise ValueError(f'{lugar}: valor no finito.')
    return n


def _bytes(ruta, extension):
    p = Path(ruta)
    if p.suffix.lower() != extension:
        raise ValueError(f'Se esperaba un archivo {extension}.')
    with p.open('rb') as f:
        contenido = f.read(MAX_BYTES + 1)
    if len(contenido) > MAX_BYTES:
        raise ValueError('El archivo supera el límite de 32 MiB.')
    return contenido, {'archivo': str(p), 'sha256': sha256(contenido).hexdigest()}


def leer_f2k(ruta: str) -> dict:
    contenido, fuente = _bytes(ruta, '.f2k')
    try:
        texto = contenido.decode('utf-8-sig')
    except UnicodeDecodeError:
        texto = contenido.decode('cp1252')
    filas = []
    for numero, linea in enumerate(texto.splitlines(), 1):
        if not linea.strip() or linea.lstrip().startswith('$'):
            continue
        try:
            filas.append((numero, shlex.split(linea, posix=True)))
        except ValueError as exc:
            raise ValueError(f'F2K línea {numero}: {exc}') from exc
    versiones = [t[1] for _, t in filas if t[0] == 'SAFE' and len(t) == 2]
    unidades = [t[1:] for _, t in filas if t[0] == 'UNITS']
    if len(versiones) != 1 or not versiones[0].startswith('12.') or len(unidades) != 1 or len(unidades[0]) != 2:
        raise ValueError('Formato admitido: exportación SAFE 12 con una declaración UNITS fuerza longitud.')
    fuerza, longitud = unidades[0]
    to_si(1, 'force', fuerza); to_si(1, 'length', longitud)
    puntos, cargas, secciones, lineas, propiedades, asignaciones = {}, {}, {}, {}, {}, {}
    for numero, t in filas:
        lugar = f'F2K línea {numero}'
        if t[0] in ('LINELOAD', 'AREALOAD'):
            raise ValueError(f'{lugar}: {t[0]} no admitida; no se descartan cargas silenciosamente.')
        if t[0] == 'POINT':
            if len(t) != 4 or t[1] in puntos:
                raise ValueError(f'{lugar}: POINT inválido o repetido.')
            puntos[t[1]] = {'x_m': to_si(_numero(t[2], lugar), 'length', longitud),
                            'y_m': to_si(_numero(t[3], lugar), 'length', longitud)}
        elif t[0] == 'POINTLOAD':
            if len(t) < 3 or len(t[3:]) % 2:
                raise ValueError(f'{lugar}: POINTLOAD incompleto.')
            pares = dict(zip(t[3::2], t[4::2]))
            if len(pares) != len(t[3:]) // 2 or not set(COMPONENTES[:-1]) <= pares.keys():
                raise ValueError(f'{lugar}: componentes repetidas o faltantes.')
            clave = (t[2], t[1])
            if clave in cargas:
                raise ValueError(f'{lugar}: carga repetida para apoyo/caso {clave}.')
            valores = {k: (None if k not in pares else
                           to_si(_numero(pares[k], lugar), 'force', fuerza) if k.startswith('F') else
                           to_si(_numero(pares[k], lugar), 'force', fuerza) * to_si(1, 'length', longitud))
                       for k in COMPONENTES}
            cargas[clave] = {'valores': valores, 'lexemas': {k: pares.get(k) for k in COMPONENTES}, 'fila': numero}
            if ('XDIM' in pares) != ('YDIM' in pares):
                raise ValueError(f'{lugar}: sección incompleta.')
            if 'XDIM' in pares:
                dim = [to_si(_numero(pares[k], lugar), 'length', longitud) for k in ('XDIM','YDIM')]
                if min(dim) <= 0 or (t[2] in secciones and secciones[t[2]] != dim):
                    raise ValueError(f'{lugar}: dimensiones inconsistentes para {t[2]}.')
                secciones[t[2]] = dim
        elif t[0] == 'LINE':
            if len(t) != 6 or t[1] in lineas:
                raise ValueError(f'{lugar}: LINE inválida o repetida.')
            lineas[t[1]] = [tuple(to_si(_numero(v,lugar), 'length', longitud) for v in t[i:i+2]) for i in (2,4)]
        elif t[0] == 'BEAM' and len(t) == 3:
            if t[1] in asignaciones and asignaciones[t[1]] != t[2]:
                raise ValueError(f'{lugar}: asignación de sección contradictoria.')
            asignaciones[t[1]] = t[2]
        elif t[0] == 'BEAMPROP' and len(t) > 3 and t[2] == 'TYPE':
            p = dict(zip(t[2::2],t[3::2]))
            if p.get('TYPE') != 'R' or not {'B','D'} <= p.keys():
                raise ValueError(f'{lugar}: sección lineal no rectangular no admitida.')
            dim = [to_si(_numero(p[k], lugar),'length',longitud) for k in ('B','D')]
            if min(dim) <= 0 or (t[1] in propiedades and propiedades[t[1]] != dim):
                raise ValueError(f'{lugar}: propiedad repetida con dimensiones distintas.')
            propiedades[t[1]] = dim
    if not puntos or not cargas:
        raise ValueError('El F2K no contiene puntos y cargas.')
    if any(a not in puntos for a, _ in cargas):
        raise ValueError('El F2K contiene cargas en puntos inexistentes.')
    # Una entrada finita también puede desbordar durante la conversión de unidades.
    convertidos = [v for p in puntos.values() for v in p.values()]
    convertidos += [v for c in cargas.values() for v in c['valores'].values() if v is not None]
    convertidos += [v for d in list(secciones.values()) + list(propiedades.values()) for v in d]
    convertidos += [v for extremos in lineas.values() for p in extremos for v in p]
    for v in convertidos: _numero(v, 'F2K convertido a SI')
    por_posicion = defaultdict(list)
    for id_, p in puntos.items(): por_posicion[(p['x_m'],p['y_m'])].append(id_)
    tramos = []
    for id_, extremos in lineas.items():
        if extremos[0] == extremos[1]: raise ValueError(f'LINE {id_}: longitud nula.')
        nodos = [por_posicion[p] for p in extremos]
        if any(len(v) != 1 for v in nodos):
            raise ValueError(f'LINE {id_}: extremo sin POINT único; no se asigna al más cercano.')
        prop = asignaciones.get(id_)
        if prop not in propiedades: raise ValueError(f'LINE {id_}: falta propiedad rectangular BEAM.')
        tramos.append({'id': id_, 'apoyos': [v[0] for v in nodos], 'propiedad': prop,
                       'espesor_m': propiedades[prop][0], 'altura_m': propiedades[prop][1]})
    return {'fuente': fuente, 'version_safe': versiones[0], 'fuerza': fuerza, 'longitud': longitud,
            'apoyos': puntos, 'cargas': cargas, 'secciones': secciones, 'tramos': tramos}


def leer_xlsx(ruta: str) -> tuple[dict, dict]:
    contenido, fuente = _bytes(ruta, '.xlsx')
    try:
        with ZipFile(io.BytesIO(contenido)) as z:
            if sum(i.file_size for i in z.infolist()) > 128 * 1024 * 1024:
                raise ValueError('El contenido descomprimido del Excel supera 128 MiB.')
            cadenas = []
            if 'xl/sharedStrings.xml' in z.namelist():
                cadenas = [''.join(t.text or '' for t in e.iter('{'+NS['s']+'}t'))
                           for e in ET.fromstring(z.read('xl/sharedStrings.xml'))]
            relaciones = {r.attrib['Id']: r.attrib['Target'] for r in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
            hojas = {}
            for s in ET.fromstring(z.read('xl/workbook.xml')).find('s:sheets', NS):
                destino = relaciones[s.attrib[REL]]
                parte = str(PurePosixPath(destino.lstrip('/') if destino.startswith('/') else 'xl/'+destino))
                if '..' in PurePosixPath(parte).parts or not parte.startswith('xl/'):
                    raise ValueError('Referencia de hoja fuera del libro.')
                celdas = {}
                for c in ET.fromstring(z.read(parte)).iter('{'+NS['s']+'}c'):
                    v = c.find('s:v', NS); valor = v.text if v is not None else None
                    tipo = c.attrib.get('t')
                    if tipo == 's' and valor is not None: valor = cadenas[int(valor)]
                    if tipo == 'inlineStr': valor = ''.join(t.text or '' for t in c.iter('{'+NS['s']+'}t'))
                    if tipo == 'e': raise ValueError(f'Excel {s.attrib["name"]}!{c.attrib["r"]}: error {valor}.')
                    celdas[c.attrib['r']] = valor
                hojas[s.attrib['name']] = celdas
    except (BadZipFile, KeyError, IndexError, ET.ParseError) as exc:
        raise ValueError(f'Excel XLSX no legible: {exc}') from exc
    return hojas, fuente


def _tabla(celdas, hoja, caso, servicio=False):
    columnas = ('F','G','H','I','J','K') if servicio else ('AJ','AK','AL','AM','AN','AO')
    unidades_cols = columnas if servicio else ('G','H','I','J','K','L')
    filas = sorted({int(re.search(r'\d+', k)[0]) for k in celdas if re.fullmatch(r'C\d+', k) and int(k[1:]) >= 3
                    and celdas[k] is not None})
    unidades = [str(celdas.get(c+'2') or '').replace(' ', '').lower() for c in unidades_cols]
    if unidades != ['tonf']*3 + ['tonf-m']*3:
        raise ValueError(f'{hoja}: se requieren unidades explícitas tonf y tonf-m en la fila 2.')
    salida = {}
    for fila in filas:
        lugar = f'{hoja}, fila {fila}'
        id_ = str(celdas['C'+str(fila)])
        if id_ in salida: raise ValueError(f'{lugar}: apoyo repetido {id_}.')
        if celdas.get('A'+str(fila)) != 'Base' or celdas.get('D'+str(fila)) != caso:
            raise ValueError(f'{lugar}: nivel o caso distinto del declarado.')
        lexemas = [celdas.get(c+str(fila)) for c in columnas]
        vector = [to_si(_numero(v,lugar), 'force' if i < 3 else 'moment', 'tonf' if i < 3 else 'tonf·m')
                  for i,v in enumerate(lexemas)]
        for v in vector: _numero(v, lugar+' convertido a SI')
        salida[id_] = {'reaccion': Reaccion(*vector), 'lexemas': lexemas, 'fila': fila,
                        'rango': f'{columnas[0]}{fila}:{columnas[-1]}{fila}'}
    if not salida: raise ValueError(f'{hoja}: no contiene apoyos.')
    return salida


def _redondeo(lexema):
    """Semiancho del intervalo de redondeo decimal escrito por la fuente; no una tolerancia geotécnica."""
    try:
        valor = _numero(lexema, 'Precisión de fuente')
        # Excel serializa decimales como 0.26979999999999998. Recuperar el decimal
        # más corto a <= 1 ULP evita interpretar esa cola binaria como precisión del ETABS.
        texto = str(lexema)
        original = Decimal(texto)
        for decimales in range(18):
            limpio = round(valor, decimales)
            if abs(limpio-valor) <= ulp(valor):
                # Mantener ceros decimales y exponente científico que la fuente sí
                # escribió. Solo retirar la cola cuando cambia el decimal exacto.
                if original != Decimal(str(limpio)):
                    texto = f'{limpio:.{decimales}f}'
                break
        return float(Decimal(1).scaleb(Decimal(texto).as_tuple().exponent) / 2)
    except (ValueError, InvalidOperation) as exc: raise ValueError('Precisión decimal de la fuente no válida.') from exc


def _traza(id_, descripcion, simbolica, sustituida, valor, unidad, estado, hipotesis):
    return CalculationTraceEntry(id=id_, scope='proyecto', description=descripcion,
        equation_symbolic=simbolica, equation_substituted=sustituida, result_value=valor,
        result_unit=unidad, status=estado, hypotheses=hipotesis,
        code_name='N/A (importación de datos)', code_reference='D13 y declaración del proyectista; no verificación normativa').model_dump(mode='json')


def leer(ruta_f2k: str, ruta_excel: str, correspondencia: CorrespondenciaArchivos) -> dict:
    c = correspondencia
    if c.CM == c.CV or c.SX == c.SY or c.hoja_SX == c.hoja_SY:
        raise ValueError('Correspondencia de casos/hojas duplicada.')
    f = leer_f2k(ruta_f2k); hojas, fuente_excel = leer_xlsx(ruta_excel)
    if not {c.hoja_SX,c.hoja_SY,c.hoja_servicio} <= hojas.keys():
        raise ValueError('Faltan las hojas declaradas de sismo o SERVICIO.')
    sx = _tabla(hojas[c.hoja_SX],c.hoja_SX,c.SX)
    sy = _tabla(hojas[c.hoja_SY],c.hoja_SY,c.SY)
    servicio = _tabla(hojas[c.hoja_servicio],c.hoja_servicio,c.caso_servicio,True)
    ids = set(f['apoyos'])
    for nombre, tabla in [(c.SX,sx),(c.SY,sy),(c.caso_servicio,servicio)]:
        if set(tabla) != ids:
            raise ValueError(f'{nombre}: apoyos sin correspondencia; faltan {sorted(ids-set(tabla))}, sobran {sorted(set(tabla)-ids)}.')
    for caso in (c.CM,c.CV):
        presentes = {a for a,k in f['cargas'] if k == caso}
        if presentes != ids: raise ValueError(f'{caso}: faltan/sobran cargas respecto de POINT.')
    filas, controles, traza = [], [], []
    signos = (-1,-1,1,-1,-1,-1)  # matriz de cambio de convención confirmada con SERVICIO; no factores de carga
    for id_ in sorted(ids, key=lambda x:(len(x),x)):
        for tipo, caso in [('CM',c.CM),('CV',c.CV)]:
            v = f['cargas'][(id_,caso)]['valores']
            reaccion = Reaccion(*(signos[i]*(v[k] if v[k] is not None else 0.0) for i,k in enumerate(COMPONENTES)))
            # M3 no participa en los cinco valores del motor. El cero interno solo permite
            # usar su conversor; en el archivo se conserva como desconocido, nunca como cero.
            crudo, carga = vars(reaccion).copy(), vars(reaccion_a_carga(reaccion)).copy()
            if v['MZ'] is None: crudo['M3'] = None; carga['torsion_kNm'] = None
            filas.append({'apoyo':id_, 'tipo':tipo, 'caso':caso, 'fuente':f['fuente']['archivo'],
                          'fila':f['cargas'][(id_,caso)]['fila'], 'reaccion_SI':vars(reaccion),
                          'carga_motor_SI':carga})
            filas[-1]['reaccion_SI'] = crudo
        for tipo, caso, tabla in [('SX',c.SX,sx),('SY',c.SY,sy)]:
            r = tabla[id_]
            filas.append({'apoyo':id_, 'tipo':tipo, 'caso':caso, 'fuente':fuente_excel['archivo'],
                          'hoja':c.hoja_SX if tipo=='SX' else c.hoja_SY,'rango':r['rango'],
                          'reaccion_SI':vars(r['reaccion']), 'carga_motor_SI':vars(reaccion_a_carga(r['reaccion']))})
        r = servicio[id_]
        control = {'apoyo':id_, 'diferencias_SI':{}, 'limites_redondeo_SI':{}}
        for i,k in enumerate(COMPONENTES):
            cm,cv = (f['cargas'][(id_,caso)] for caso in (c.CM,c.CV))
            if cm['valores'][k] is None or cv['valores'][k] is None:
                control['diferencias_SI'][k]=None; control['limites_redondeo_SI'][k]=None
                continue
            suma = cm['valores'][k] + cv['valores'][k]
            esperado = signos[i]*list(vars(r['reaccion']).values())[i]
            d = suma-esperado
            a = to_si(_redondeo(cm['lexemas'][k])+_redondeo(cv['lexemas'][k]),'force',f['fuerza'])
            if i >= 3: a *= to_si(1,'length',f['longitud'])
            b = to_si(_redondeo(r['lexemas'][i]),'force' if i<3 else 'moment','tonf' if i<3 else 'tonf·m')
            limite = a+b+ulp(suma)+ulp(esperado)
            if abs(d) > limite:
                raise ValueError(f'SERVICIO no corresponde al F2K: apoyo {id_}, {k}, diferencia {d} supera el redondeo escrito {limite}.')
            control['diferencias_SI'][k]=d; control['limites_redondeo_SI'][k]=limite
        controles.append(control)
    for k in COMPONENTES:
        mayor = max((abs(r['diferencias_SI'][k]) for r in controles if r['diferencias_SI'][k] is not None),default=0.0)
        faltan = [r['apoyo'] for r in controles if r['diferencias_SI'][k] is None]
        traza.append(_traza('archivos.servicio.'+k,'Control de fuente CM+CV frente a SERVICIO, '+k,
            'Δ = CM_F2K + CV_F2K − T(reacción_SERVICIO); |Δ| ≤ intervalos de redondeo de las fuentes',
            f'{len(ids)} apoyos; máximo |Δ|={mayor}; apoyos sin componente exportada={faltan}; límites archivados.',mayor,'kN' if k.startswith('F') else 'kN·m',CheckStatus.NOT_VERIFIED if faltan else CheckStatus.PASS,
            ['Solo se contrasta identidad numérica de fuentes, no seguridad de cimentaciones.',
             'Intervalo de los decimales escritos, eliminando colas binarias de Excel a <= 1 ULP; más ULP de la suma. No es tolerancia de diseño.',
             'SERVICIO es control de CM+CV y no se agrega como una carga adicional.']))
    traza.append(_traza('archivos.signos','Convenciones de reacciones y acciones importadas',
        'r_F2K=(-FX,-FY,+FZ,-MX,-MY,-MZ); carga=reaccion_a_carga(r); sismo=tabla_final_declarada',
        f'{len(filas)} vectores en SI; SX/SY ya escalados; unidades F2K={f["fuerza"]}/{f["longitud"]}',len(filas),'vectores',CheckStatus.INFO,
        ['El proyectista declara la tabla final con signos y escalamiento; no se eligen modos ni se recalcula CQC.',
         'Las componentes sísmicas se conservan juntas; la asignación de signos no acredita simultaneidad exacta.',
         'La excentricidad de inserción declarada ya viene en las acciones: no se agrega 0,15·P.',
         'M3 se conserva y se informa, pero los motores actuales no verifican esa torsión.',
         'La versión de ETABS y la cota real de la base no constan en este formato 2D.']))
    salida = {'formato':'zapata-intercambio','version':1,'leido_en':datetime.now(timezone.utc).isoformat(),
            'fuentes':[f['fuente'],fuente_excel], 'version_safe':f['version_safe'],'version_etabs':None,
            'correspondencia':c.model_dump(mode='json'),'apoyos':f['apoyos'], 'columnas':f['secciones'],
            'tramos':f['tramos'],'reacciones_por_apoyo_y_caso':filas,'control_servicio':controles,'traza':traza,
            'avisos':['Lectura documental en SI. No aplica cargas ni diseña cimentaciones.',
                      'Los puntos del muro y sus columnas son las mismas reacciones: no deben contarse dos veces.',
                      'No se infiere una sección para los apoyos que no la tienen.']}
    sin_mz=[f'{r["apoyo"]}/{r["tipo"]}' for r in filas if r['reaccion_SI']['M3'] is None]
    if sin_mz: salida['avisos'].append('MZ no escrita en '+', '.join(sin_mz)+': se conserva como desconocida; no se verifica torsión.')
    salida['agrupacion_geometrica'] = agrupar(salida)
    return salida


def agrupar(lectura: dict) -> dict:
    """Componentes conectadas por propiedad, sin asignar cargas al vecino más cercano.

    Agrupa datos de entrada; no selecciona tipología ni decide una cimentación.
    Las columnas de una línea son un subconjunto de sus puntos, no cargas adicionales.
    """
    puntos = lectura['apoyos']; tramos = lectura['tramos']
    adyacentes = defaultdict(set)
    for i,t in enumerate(tramos):
        for n in t['apoyos']: adyacentes[(t['propiedad'],n)].add(i)
    restantes = set(range(len(tramos))); grupos=[]; propietarios=defaultdict(list); traza=[]
    por_carga={(r['apoyo'],r['tipo']):r['carga_motor_SI'] for r in lectura['reacciones_por_apoyo_y_caso']}
    while restantes:
        pendientes=[min(restantes)]; elegidos=set()
        while pendientes:
            i=pendientes.pop()
            if i in elegidos: continue
            elegidos.add(i); restantes.discard(i)
            for n in tramos[i]['apoyos']:
                pendientes.extend(adyacentes[(tramos[i]['propiedad'],n)]-elegidos)
        ids=sorted({n for i in elegidos for n in tramos[i]['apoyos']},key=lambda x:(len(x),x))
        ps=[(puntos[n]['x_m'],puntos[n]['y_m']) for n in ids]
        a,b=(puntos[n] for n in tramos[min(elegidos)]['apoyos'])
        A,B=(a['x_m'],a['y_m']),(b['x_m'],b['y_m'])
        largo=((B[0]-A[0])**2+(B[1]-A[1])**2)**.5
        regular=all(abs(geometria._orientacion(A,B,p)) <= geometria._escala(ps)*largo for p in ps)
        origen={'x_m':(min(x for x,y in ps)+max(x for x,y in ps))/2,
                'y_m':(min(y for x,y in ps)+max(y for x,y in ps))/2}
        gid=f'linea_{len(grupos)+1}'
        cargas={}
        if regular:
            for tipo in ('CM','CV','SX','SY'):
                componentes=[]
                for id_ in ids:
                    carga=dict(por_carga[(id_,tipo)])
                    carga['torsion_kNm']=0.0  # el traslado existente solo calcula P,Mx,My,Hx,Hy
                    componentes.append((puntos[id_]['x_m'],puntos[id_]['y_m'],CargaZapata(**carga)))
                r=vars(trasladar(componentes,origen['x_m'],origen['y_m'])).copy()
                r.pop('torsion_kNm')  # no afirmar torsión cero: la función no la verifica
                cargas[tipo]=r
                traza.append(_traza(f'archivos.{gid}.{tipo}',f'Resultante de datos de {gid}, {tipo}',
                    'P=ΣPi; Mx=Σ[Mxi+Pi(xi−x0)]; My=Σ[Myi+Pi(yi−y0)]; H=ΣHi',
                    f'apoyos únicos={ids}; referencia={origen}; resultante={r}',r['P_kN'],'kN',CheckStatus.INFO,
                    ['Resultante de entrada en ejes globales; no selecciona tipología ni comprueba una cimentación.',
                     'Las reacciones de columnas dentro de la línea se cuentan una vez, como nudos de la misma.',
                     'Se usa el traslado existente de planta; no se añade la excentricidad de inserción de las columnas.',
                     'La torsión M3 se conserva por punto, pero no se distribuye en este modelo.']))
        for id_ in ids: propietarios[id_].append(gid)
        grupos.append({'id':gid,'propiedad':tramos[min(elegidos)]['propiedad'],'regular_recta':regular,
                       'tramos':[tramos[i]['id'] for i in sorted(elegidos)],'apoyos':ids,
                       'columnas':[n for n in ids if n in lectura['columnas']],
                       'referencia_m':origen,'cargas_por_tipo_SI':cargas,
                       'alcance':'datos de línea; clasificación corrida/zapata bajo muro pendiente del motor'})
    alineaciones=defaultdict(list)
    for id_ in lectura['columnas']: alineaciones[puntos[id_]['y_m']].append(id_)
    return {'lineas':grupos,'columnas_sueltas':sorted(set(lectura['columnas'])-propietarios.keys(),key=lambda x:(len(x),x)),
            'alineaciones_candidatas_x':[{'y_m':y,'columnas':sorted(ns,key=lambda n:puntos[n]['x_m']),
                'alcance':'alineación geométrica; no acredita conectividad ni define una viga'} for y,ns in sorted(alineaciones.items()) if len(ns)>1],
            'apoyos_sin_seccion_ni_linea':sorted(set(puntos)-lectura['columnas'].keys()-propietarios.keys(),key=lambda x:(len(x),x)),
            'apoyos_compartidos':{n:g for n,g in propietarios.items() if len(g)>1},'traza':traza,
            'aviso':'Una línea o agrupación geométrica no es una cimentación aprobada. No sumar de nuevo sus columnas.'}
