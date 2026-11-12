"""Geometría y miembros de las combinadas interiores atravesadas por dos ejes (V3)."""
import math

from engine.beam.beam_depth_search import initial_depth_m, minimum_beam_width_m
from engine.units.unit_registry import from_si, to_si
from planta.derivacion import DerivacionImposible, Partes, _holgura_lateral, columnas_en_ejes


def coord(c, eje):
    return c.x if eje == 'X' else c.y


def dimension(c, eje):
    return c.bx if eje == 'X' else c.by


def interiores(proyecto, salida, eje_viga, columna_dto):
    from planta import barras
    grupos = {}
    nombres = {salida['line_a']['label'], salida['line_b']['label']}
    for linea in salida.get('far_lines') or []:
        nombre = linea['label']
        eje = linea['longitudinal_direction']
        ids = [c['label'] for c in linea['columns']]
        nombre_repetido = nombre in nombres or nombre in ('line_a', 'line_b')
        eje_invalido = eje == eje_viga or eje not in ('X', 'Y')
        if nombre_repetido or eje_invalido or len(ids) != 4 or len(set(ids)) != 4:
            raise DerivacionImposible('V3 requiere una línea interior distinta con cuatro columnas y dirección paralela a las corridas.')
        nombres.add(nombre)
        if any(proyecto.elemento(i).tipo != 'columna' for i in ids):
            raise DerivacionImposible('Cada miembro de la combinada interior debe ser una columna.')
        cols = sorted(columnas_en_ejes(proyecto, ids),
                      key=lambda c: (coord(c, eje), coord(c, eje_viga)))
        lado_a = coord(cols[0], eje_viga)
        lado_b = coord(cols[1], eje_viga)
        if (math.isclose(lado_a, lado_b, abs_tol=1e-9) or
                not math.isclose(coord(cols[0],eje), coord(cols[1],eje), abs_tol=1e-9) or
                not math.isclose(coord(cols[2],eje), coord(cols[3],eje), abs_tol=1e-9) or
                not math.isclose(coord(cols[2],eje_viga), lado_a, abs_tol=1e-9) or
                not math.isclose(coord(cols[3],eje_viga), lado_b, abs_tol=1e-9)):
            raise DerivacionImposible('Las cuatro columnas deben formar dos filas alineadas con los ejes de viga.')
        centro = (lado_a + lado_b) / 2
        linea['columns'] = []
        for c in cols:
            dato = columna_dto(c, coord(c, eje)-coord(cols[0], eje), coord(c, eje_viga)-centro)
            barra = barras.efectivos(proyecto.elemento(c.id))
            dato.update(vertical_bar=barra['vertical_bar'], vertical_bar_hooked=barra['vertical_bar_hooked'])
            linea['columns'].append(dato)
        linea['start_clearance_m'] = _holgura_lateral(proyecto, cols, eje, -1, Partes())
        grupos[nombre] = cols
    return grupos


def fila_via(v, grupos, a, b, eje, signo):
    if not v.get('via_line'):
        return []
    if v.get('far_footing') or v.get('far_line') or a is None or b is None:
        raise DerivacionImposible('Un eje vía necesita ambos extremos en las corridas y una combinada interior.')
    if v.get('depth_search') is not None or v.get('beam',{}).get('self_weight_mode') == 'EXPLICITO':
        raise DerivacionImposible('En el eje de tres huellas el motor rechaza EXPLICITO y depth_search.')
    otro = 'Y' if eje == 'X' else 'X'
    cols = sorted((c for c in grupos.get(v['via_line'],[])
                   if math.isclose(coord(c,otro),coord(a,otro),abs_tol=1e-9)),
                  key=lambda c:signo*coord(c,eje))
    posiciones = [signo*coord(c, eje) for c in [a, *cols, b]]
    if len(cols) != 2 or any(fin <= inicio for inicio,fin in zip(posiciones,posiciones[1:])):
        raise DerivacionImposible('El eje debe atravesar dos centros de la combinada, entre las columnas de A y E.')
    ids = [c.id for c in cols]
    if v.get('via_columns') and list(v['via_columns']) != ids:
        raise DerivacionImposible('Las columnas vía declaradas discrepan de sus centros en el proyecto.')
    v.update(via_columns=ids,via_distance_m=abs(coord(cols[0],eje)-coord(a,eje)))
    return cols


def secciones_iniciales(proyecto, v, eje):
    """Una recomendación por vano físico, con la luz entre caras usada por el motor."""
    if v.get('far_footing'):
        ids = [v.get('column_a') or v['column_b'], v['far_footing']['label']]
    else:
        ids = [v['column_a'], *(v.get('via_columns') or []), v['column_b']]
    cols = columnas_en_ejes(proyecto, ids)
    otro = 'Y' if eje == 'X' else 'X'
    unidad = proyecto.unidades.length
    vanos = [(cols[0],cols[-1])] if len(cols)==2 else [(cols[0],cols[1]),(cols[2],cols[3])]
    for a,b in vanos:
        distancia = to_si(abs(coord(b,eje)-coord(a,eje)), 'length', unidad)
        luz = distancia - to_si((dimension(a,eje)+dimension(b,eje))/2, 'length', unidad)
        if luz <= 0:
            raise DerivacionImposible('El vano entre caras de columna debe ser positivo.')
        ancho = None
        if math.isclose(dimension(a,otro), dimension(b,otro), abs_tol=1e-9):
            ancho_si = minimum_beam_width_m(luz, to_si(dimension(a,otro),'length',unidad))
            ancho = from_si(ancho_si,'length',unidad)
        yield a.id,b.id,distancia,luz,ancho,from_si(initial_depth_m(distancia),'length',unidad)
