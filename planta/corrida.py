"""Adaptación documental de los nudos archivados al contrato de corrida armada.

No reparte cargas ni cambia su resultante. Los paños siguen siendo los miembros del
proyecto; para el motor se recuperan sus nudos, una sola vez, con la referencia aprobada.
"""
from __future__ import annotations

import json
import math

from engine.units.unit_registry import round_significant, to_si
from planta.derivacion import ColumnaEnEjes, DerivacionImposible, columnas_en_ejes, _casos_api


def columnas(proyecto, miembros):
    from planta import barras, modelo
    from planta.importacion import ConfiguracionImportacion, candidatos, _cargas, _en_unidades

    elementos = [proyecto.elemento(m) for m in miembros]
    muros = [e for e in elementos if e.tipo == 'muro']
    if not muros:
        # Archivo individual nodal: ya declara explícitamente las posiciones y cargas.
        cols = columnas_en_ejes(proyecto, miembros)
        if not any(c.element_type == 'APOYO_SIN_SECCION' for c in cols):
            raise DerivacionImposible('La corrida requiere los nudos del muro, no solo columnas.')
        return cols, {}
    lineas = {e.linea_fuente for e in elementos}
    if len(lineas) != 1 or None in lineas:
        raise DerivacionImposible('Seleccione una sola línea de muro importada completa, con sus columnas y paños.')
    linea = next(iter(lineas))
    from planta.edb_planta import archivo, columnas_corrida
    documento = archivo(proyecto)
    if documento is not None and linea in documento['lineas']:
        try:
            return columnas_corrida(proyecto, miembros, documento)
        except ValueError as exc:
            raise DerivacionImposible(str(exc)) from exc
    registros = [r for r in proyecto.registro if r.accion == 'importar_f2k_excel' and r.respuesta == 'aceptada']
    if not registros:
        raise DerivacionImposible('Falta el archivo de nudos originales de la importación; no se reconstruye un reparto supuesto.')
    try:
        archivo = json.loads(registros[-1].justificacion)
        lectura = archivo['lectura']
        cfg = ConfiguracionImportacion.model_validate(archivo['configuracion_SI'])
        originales, _, _ = candidatos(lectura, cfg)
        fuente = next(g for g in lectura['agrupacion_geometrica']['lineas'] if g['id'] == linea)
    except (ValueError, KeyError, TypeError, StopIteration) as exc:
        raise DerivacionImposible(f'Archivo de nudos de corrida inválido: {exc}') from exc
    originales = [e for e in originales if e.get('linea_fuente') == linea]
    actuales = {e.clave_importacion: e for e in elementos}
    if len(actuales) != len(elementos) or set(actuales) != {e['clave_importacion'] for e in originales}:
        raise DerivacionImposible('La corrida debe incluir la línea completa; no se omiten ni duplican paños o columnas.')
    u = proyecto.unidades.model_dump()
    # Rechaza datos editados cuya distribución nodal ya no se conoce. Se permite cambiar
    # identificación, barra y confinamiento: son datos del elemento, no de la lectura.
    for original in _en_unidades(originales, proyecto.unidades):
        e = actuales[original['clave_importacion']]
        esperado = modelo.Elemento.model_validate(original)
        pares = [(e.x_m, esperado.x_m), (e.y_m, esperado.y_m), (e.theta_deg, esperado.theta_deg),
                 (e.seccion.bx_m, esperado.seccion.bx_m), (e.seccion.by_m, esperado.seccion.by_m)]
        if e.tipo != esperado.tipo or {c.tipo for c in e.cargas} != {c.tipo for c in esperado.cargas}:
            raise DerivacionImposible(f'{e.id}: tipo o casos cambiados; revise la distribución nodal antes de crear la corrida.')
        for c in e.cargas:
            d = next(v for v in esperado.cargas if v.tipo == c.tipo)
            pares.extend((getattr(c, k), getattr(d, k)) for k in ('P_kN','Mx_kNm','My_kNm','Hx_kN','Hy_kN'))
        if any(not (math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9) or
                    math.isclose(a, round_significant(b), rel_tol=1e-9, abs_tol=1e-9)) for a, b in pares):
            raise DerivacionImposible(f'{e.id}: geometría o cargas editadas; falta una distribución nodal actualizada. No se sustituye por la archivada.')
    puntos = [lectura['apoyos'][n] for n in fuente['apoyos']]
    eje = 'X' if max(p['x_m'] for p in puntos) - min(p['x_m'] for p in puntos) > 1e-9 else 'Y'
    transversal = 'y_m' if eje == 'X' else 'x_m'
    trans = getattr(muros[0], transversal)
    if any(not math.isclose(getattr(e, transversal), trans, abs_tol=1e-9) for e in muros):
        raise DerivacionImposible('Los paños de la corrida deben compartir un eje transversal.')
    cols = columnas_en_ejes(proyecto, [e.id for e in elementos if e.tipo == 'columna'])
    for i, c in enumerate(cols):
        b = barras.efectivos(proyecto.elemento(c.id))
        from dataclasses import replace
        cols[i] = replace(c, vertical_bar=b['vertical_bar'], vertical_bar_hooked=b['vertical_bar_hooked'])
    for n in fuente['apoyos']:
        if n in fuente['columnas']:
            continue
        p = lectura['apoyos'][n]
        x, y = (p['x_m'], to_si(trans, 'length', u['length'])) if eje == 'X' else (to_si(trans, 'length', u['length']), p['y_m'])
        cargas = _cargas(lectura, [n], x, y, 'nudo:'+n, [])
        raw = dict(id='nudo:'+n, tipo='apoyo_sin_seccion', x_m=x, y_m=y,
                   seccion=dict(forma='sin_seccion', bx_m=0, by_m=0), cargas=cargas)
        e = modelo.Elemento.model_validate(_en_unidades([raw], proyecto.unidades)[0])
        cols.append(ColumnaEnEjes(e.id, 'rectangular', 0, 0, e.x_m, e.y_m, _casos_api(e), 'APOYO_SIN_SECCION'))
    cols.sort(key=lambda c: (c.x if eje == 'X' else c.y, c.id))
    if len({c.id for c in cols}) != len(cols):
        raise DerivacionImposible('Una etiqueta de columna coincide con un nudo fuente; renómbrela antes de diseñar.')
    espesores = {min(e.seccion.bx_m, e.seccion.by_m) for e in muros}
    if len(espesores) != 1:
        raise DerivacionImposible('La corrida requiere un espesor de muro único.')
    bs = {(barras.efectivos(e)['vertical_bar'], barras.efectivos(e)['vertical_bar_hooked']) for e in muros}
    if len(bs) != 1:
        raise DerivacionImposible('El contrato de corrida necesita una sola declaración de barra/gancho para el muro continuo.')
    barra, gancho = next(iter(bs))
    return cols, {'wall_label': linea, 'wall_thickness_m': next(iter(espesores)),
                  'wall_vertical_bar': barra, 'wall_vertical_bar_hooked': gancho,
                  'eje': eje}


def lineas(proyecto):
    """Selecciones documentales disponibles, sin clasificarlas ni aprobar cimentaciones."""
    salida = []
    for linea in sorted({e.linea_fuente for e in proyecto.elementos if e.tipo == 'muro' and e.linea_fuente}):
        miembros = [e.id for e in proyecto.elementos if e.linea_fuente == linea]
        try:
            cols, datos = columnas(proyecto, miembros)
            salida.append(dict(linea=linea, miembros=miembros, nudos=len(cols), eje=datos['eje'], error=None))
        except DerivacionImposible as exc:
            salida.append(dict(linea=linea, miembros=miembros, nudos=None, eje=None, error=str(exc)))
    return salida


def traza_nudos(proyecto, miembros, clave):
    from engine.results.calculation_trace import CalculationTraceEntry
    from engine.results.status import CheckStatus
    cols, _ = columnas(proyecto, miembros)
    return CalculationTraceEntry(
        id=f'{clave}.nudos_corrida', scope='proyecto', description='Nudos originales de la corrida, sin sumar sus paños',
        equation_symbolic='N = N_columnas + N_nudos_muro',
        equation_substituted=f"N = {sum(c.element_type != 'APOYO_SIN_SECCION' for c in cols)} + {sum(c.element_type == 'APOYO_SIN_SECCION' for c in cols)}; etiquetas={[c.id for c in cols]}",
        result_value=len(cols), result_unit='nudos', status=CheckStatus.INFO,
        hypotheses=['Los miembros físicos siguen en el proyecto y se comprueban frente al archivo fuente.',
                    'Se usan las cargas nodales originales; no se suman también las cargas agregadas de los paños.',
                    'El traslado de referencia conserva la resultante global según la decisión aprobada de importación.',
                    'Rigidez y anclaje no se infieren de esta correspondencia. M3 permanece archivado, sin diseño a torsión en este corte.'],
        code_name='N/A (contrato de datos)', code_reference='main 25aa1a4; docs/fase13_paso4_corrida.md; decisiones de importación 2026-11-08')
