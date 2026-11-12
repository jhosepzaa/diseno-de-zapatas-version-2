"""Criterios preliminares autorizados el 2026-11-12, con procedencia por campo."""
from __future__ import annotations

import copy
import hashlib
import json
from datetime import datetime, timezone

from engine.beam.beam_depth_search import effective_depth_m
from engine.codes.peru.rebar_catalog_peru import rebar_by_designation
from engine.results.calculation_trace import CalculationTraceEntry
from engine.results.status import CheckStatus
from engine.units.unit_registry import from_si, to_si

HABILITADOS = 'preliminares_habilitados'
ORIGENES = 'preliminares_origenes'
RUTA_AGENTE = 'plantillas.doble_lindero.' + HABILITADOS
REFERENCIA = 'docs/criterios_preliminares_vigas_2026_11_12.md'
RECUBRIMIENTO_SUPERIOR_MM = 50.0
RECUBRIMIENTO_VIGA_MM = 75.0
ESTRIBO = '3/8"'
BARRA_INICIAL = '5/8"'


def catalogo():
    return dict(
        alcance='Doble lindero. Supuestos editables autorizados el 2026-11-12.',
        recubrimiento_superior_mm=RECUBRIMIENTO_SUPERIOR_MM,
        recubrimiento_viga_mm=RECUBRIMIENTO_VIGA_MM,
        estribo=ESTRIBO, barra_inicial_para_d=BARRA_INICIAL,
        apoyo='SIN_APOYO, pendiente de confirmar la solución constructiva',
        peso='EXPLICITO. En ejes vía queda pendiente del soporte del motor.',
        rigidez='NO_EVALUADA. La evaluación corresponde al proyectista.',
        referencia=REFERENCIA,
    )


def _firma(valor):
    def normalizar(v):
        if isinstance(v, bool):
            return v
        if isinstance(v, (float, int)):
            return format(v, '.12g')
        if isinstance(v, dict):
            return {k: normalizar(x) for k, x in v.items()}
        if isinstance(v, list):
            return [normalizar(x) for x in v]
        return v
    texto = json.dumps(normalizar(valor), ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(texto.encode('utf8')).hexdigest()


def _campo(datos, ruta):
    partes = ruta.split('.')
    destino = datos
    for parte in partes[:-1]:
        destino = destino[int(parte)] if isinstance(destino, list) else destino[parte]
    return destino, partes[-1]


def completar(proyecto, peticion):
    """Conserva las entradas explícitas y recalcula únicamente supuestos identificados."""
    if not peticion.get(HABILITADOS):
        return
    anteriores = peticion.pop(ORIGENES, {})
    origenes = {}

    def adoptar(ruta, valor, hipotesis, pendiente=False):
        destino, campo = _campo(peticion, ruta)
        anterior = anteriores.get(ruta, {})
        es_supuesto = anterior.get('firma') == _firma(destino.get(campo))
        vacio = destino.get(campo) is None
        if ruta == 'top_cover':
            vacio = not any((destino.get(campo) or {}).values())
        if vacio or es_supuesto:
            destino[campo] = copy.deepcopy(valor)
            origenes[ruta] = dict(firma=_firma(valor), hipotesis=hipotesis,
                                  requiere_confirmacion=pendiente)

    adoptar('top_cover', {'explicit_mm': RECUBRIMIENTO_SUPERIOR_MM},
            'Cara superior enterrada bajo relleno. Revisar exposición y agresividad, E.060 §7.7.1 b y §7.7.5.')
    for i, linea in enumerate(peticion.get('far_lines') or []):
        for campo in ('hook_type_longitudinal', 'hook_type_transverse'):
            adoptar(f'far_lines.{i}.{campo}', '90',
                    'Gancho inferior preliminar de 90°. El motor debe verificar desarrollo y geometría.')
    from planta.doble_cuatro import secciones_iniciales
    for i, viga in enumerate(peticion['beams']):
        prefijo = f'beams.{i}.beam.'
        vanos = list(secciones_iniciales(proyecto, viga, peticion['line_a']['edge'][0]))
        anchos = [v[4] for v in vanos]
        if all(b is not None for b in anchos):
            adoptar(prefijo+'b_m', max(anchos), 'Ancho preliminar V1, calculado por el motor para los vanos físicos.')
        adoptar(prefijo+'h_m', max(v[5] for v in vanos),
                'h inicial = L entre ejes/7 del vano físico mayor. El motor verifica la sección.')
        adoptar(prefijo+'support_mode', 'SIN_APOYO',
                'Modelo sin reacción bajo la viga. Confirmar el detalle constructivo que permite esta condición.', True)
        unidad = proyecto.unidades.length
        rec = to_si(RECUBRIMIENTO_VIGA_MM, 'length', 'mm')
        est = to_si(rebar_by_designation(ESTRIBO).diameter_mm, 'length', 'mm')
        db = rebar_by_designation(BARRA_INICIAL).diameter_mm
        h = to_si(viga['beam']['h_m'], 'length', unidad)
        d = effective_depth_m(h, rec, est, db)
        adoptar(prefijo+'d_m', from_si(d, 'length', unidad),
                'd inicial = h − 75 mm − diámetro de estribo 3/8 − diámetro inicial 5/8 dividido entre 2. '
                'Confirmar el armado efectivo. V2 lo recalcula donde está disponible.', True)
        if not viga.get('via_line'):
            adoptar(prefijo+'self_weight_mode', 'EXPLICITO',
                    'Se cuenta el peso propio de la viga en los vanos con soporte implementado.')
            if viga['beam'].get('self_weight_mode') == 'EXPLICITO':
                adoptar(prefijo+'soffit_above_base_m', from_si(0, 'length', unidad),
                        'Fondo de viga a nivel de la base de cimentación como geometría preliminar.', True)
            if 'depth_search' not in viga or f'beams.{i}.depth_search' in anteriores:
                adoptar(f'beams.{i}.depth_search',
                        dict(cover={'explicit_mm': RECUBRIMIENTO_VIGA_MM}, stirrup_designation=ESTRIBO),
                        'V2 con recubrimiento de 75 mm y estribo 3/8. Pasos y tope son los del motor.')
    peticion[ORIGENES] = origenes


def trazas(peticion, clave):
    salida = []
    for ruta, origen in peticion.get(ORIGENES, {}).items():
        destino, campo = _campo(peticion, ruta)
        if _firma(destino.get(campo)) != origen['firma']:
            continue
        pendiente = origen['requiere_confirmacion']
        if ruta.startswith('beams.') and ruta.endswith('.d_m'):
            pendiente = pendiente and not peticion['beams'][int(ruta.split('.')[1])].get('depth_search')
        etiquetas = {'b_m':'ancho', 'h_m':'peralte inicial', 'd_m':'peralte efectivo inicial',
                     'support_mode':'apoyo', 'self_weight_mode':'peso propio',
                     'soffit_above_base_m':'cota del fondo', 'depth_search':'búsqueda de peralte',
                     'hook_type_longitudinal':'gancho longitudinal', 'hook_type_transverse':'gancho transversal'}
        partes = ruta.split('.')
        nombre = 'Recubrimiento superior'
        if partes[0] in ('beams','far_lines'):
            pieza = peticion[partes[0]][int(partes[1])]['label']
            nombre = f'{pieza} · {etiquetas.get(partes[-1], partes[-1])}'
        unidad = peticion.get('units',{}).get('length','m') if campo in ('b_m','h_m','d_m','soffit_above_base_m') else ''
        salida.append(CalculationTraceEntry(
            id=f'{clave}.preliminar.{ruta}', scope='proyecto',
            description=f'SUPUESTO · {nombre}',
            equation_symbolic='entrada efectiva = declaración explícita o criterio preliminar autorizado',
            equation_substituted=f'{nombre} = {destino[campo]} {unidad}'.strip(),
            result_value=1, result_unit='dato supuesto',
            status=CheckStatus.NOT_VERIFIED if pendiente else CheckStatus.INFO,
            hypotheses=[origen['hipotesis'], 'Origen SUPUESTO DEL PROGRAMA. Autorización del proyectista 2026-11-12.',
                        'Para resolver el pendiente, revise la condición y el armado indicados y confirme el dato '
                        'en SUPUESTOS del programa, pantalla Doble lindero. Puede declarar otro valor y guardar la plantilla.'],
            code_name='Criterio preliminar autorizado', code_reference=REFERENCIA))
    return salida


def activar(datos):
    from planta import modelo, unidades
    nuevo = copy.deepcopy(datos)
    nuevo.setdefault('plantillas', {}).setdefault('doble_lindero', {})[HABILITADOS] = True
    for grupo in nuevo.get('grupos', []):
        if grupo['tipologia'] == 'doble_lindero' and not grupo['peticion'].get(HABILITADOS):
            grupo['peticion'][HABILITADOS] = True
            grupo['aprobacion'] = {'estado': 'pendiente'}
            grupo['alternativa_elegida'] = None
    ahora = datetime.now(timezone.utc).isoformat()
    nuevo.setdefault('registro', []).append(dict(
        id='criterios-preliminares-'+ahora, fecha=ahora, autor='proyectista',
        accion='autorizar_criterios_preliminares', respuesta='aceptada', respondida_en=ahora,
        resumen='Uso de criterios preliminares de vigas y recubrimiento, con origen SUPUESTO.',
        justificacion=REFERENCIA+'; la autorización del perfil conserva pendientes las evaluaciones físicas.'))
    return modelo.guardar(modelo.abrir(unidades.regenerar_peticiones(nuevo)))


def actualizar_firmas_unidades(antes, despues):
    """Actualiza solo las firmas de supuestos convertidos por el registro de unidades."""
    for ruta, origen in despues.get(ORIGENES, {}).items():
        a, campo = _campo(antes, ruta)
        b, _ = _campo(despues, ruta)
        if _firma(a.get(campo)) == origen['firma']:
            origen['firma'] = _firma(b.get(campo))
