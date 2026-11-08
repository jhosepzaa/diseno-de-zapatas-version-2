"""Vista previa y aplicación al borrador, sin pedir suelo ni diseñar cimentaciones."""
from datetime import datetime, timezone
from uuid import uuid4

from pydantic import ValidationError

from engine.results.calculation_trace import CalculationTraceEntry
from engine.results.status import CheckStatus
from engine.units.unit_registry import from_si, to_si
from planta import geometria
from planta.alineacion import diagnostico, transformar
from planta.lindero_modelo import DocumentoLindero, RevisionLindero
from planta.modelo import Elemento, EntradaRegistro


def contorno_si(d: DocumentoLindero):
    if d.alineacion is not None:
        puntos = [transformar(d.alineacion, v.x_m, v.y_m) for v in d.vertices_cad]
        errores = geometria.defectos_de_poligono(puntos)
        if errores:
            raise ValueError('Contorno transformado inválido: ' + ' '.join(errores))
        return puntos
    t = d.traslacion_etabs_a_cad_m
    return [(v.x_m - t.x_m, v.y_m - t.y_m) for v in d.vertices_cad]


def _puntos(puntos, unidad):
    return [{'x_m': from_si(x, 'length', unidad), 'y_m': from_si(y, 'length', unidad)} for x, y in puntos]


def vista_previa(d: DocumentoLindero, lote_actual, elementos, unidad: str) -> dict:
    puntos = contorno_si(d)
    nuevo = _puntos(puntos, unidad)
    poligono = [(v['x_m'], v['y_m']) for v in nuevo]
    dibujados, avisos, trazas_secciones = [], [], []
    for crudo in elementos:
        try:
            e = Elemento.model_validate(crudo)
        except (ValueError, ValidationError):
            avisos.append(f"Elemento {crudo.get('id', '?')}: datos incompletos; no se verifica su contención.")
            continue
        huellas = e.huellas()
        dentro = all(geometria.convexo_dentro_de_poligono(h, poligono) for h in huellas)
        dibujados.append({'id': e.id, 'poligonos': [[{'x_m': x, 'y_m': y} for x, y in h] for h in huellas],
                          'dentro_del_lote': dentro})
        if not dentro:
            avisos.append(f'El elemento {e.id} queda fuera del contorno propuesto. El proyecto completo no podrá validarse así.')
        secciones_si = [[(to_si(x, 'length', unidad), to_si(y, 'length', unidad)) for x, y in h] for h in huellas]
        fuera = [p for h in secciones_si for i, p in enumerate(h) if i in geometria.vertices_fuera(h, puntos)]
        trazas_secciones.append(CalculationTraceEntry(
            id=f'lindero.contencion_elemento.{len(trazas_secciones)}.{e.id}', scope='proyecto',
            description=f'Contención de la sección del elemento actual {e.id}',
            equation_symbolic='sección ⊂ lote ⇔ vértices dentro ∧ borde no cruza interior ∧ centroide dentro',
            equation_substituted=f'secciones en m={secciones_si}; vértices fuera={fuera}; dentro={dentro}',
            result_value=len(fuera), result_unit='vértices fuera', status=CheckStatus.PASS if dentro else CheckStatus.FAIL,
            hypotheses=['Se comprueban las secciones declaradas en el borrador, no futuras cimentaciones.',
                        'Tocar el lindero no es salir; la tolerancia existente es solo de redondeo.',
                        'La alineación es la declarada en el documento; sus discrepancias no se resuelven por esta comprobación.',
                        *d.pendientes],
            code_name='N/A (geometría del proyecto)', code_reference='DI-1 y DI-5',
        ).model_dump(mode='json'))
    t = d.traslacion_etabs_a_cad_m
    ajuste = diagnostico(d.alineacion) if d.alineacion else None
    if ajuste:
        avisos.extend(ajuste['avisos'])
    traza = CalculationTraceEntry(
        id='lindero.transformacion', scope='proyecto', description='Transformación del contorno CAD a ejes del proyecto',
        equation_symbolic=('q = q0 + s R(θ)(p − p0)' if ajuste else 'p_ETABS = p_CAD − t; giro = 0; escala = 1'),
        equation_substituted=(f'alineación={d.alineacion.model_dump()}; vértices transformados={puntos}' if ajuste
                              else f't=({t.x_m}, {t.y_m}) m; vértices transformados={puntos}'),
        result_value=len(puntos), result_unit='vértices', status=CheckStatus.PASS,
        hypotheses=[('Los números CAD se conservan en su unidad original y se transforman a SI mediante la escala propuesta.'
                     if ajuste else 'Una unidad CAD equivale a un metro según la declaración incluida en el documento.'),
                    ('Se usa la similitud documentada; sus residuos se muestran sin atribuir conformidad física.'
                     if ajuste else 'Se utiliza la traslación declarada; no se infiere coincidencia, giro ni escala.'),
                    'El resultado verifica la transformación geométrica, no la titularidad ni la cimentación.',
                    *d.pendientes],
        code_name='N/A (geometría del proyecto)', code_reference='Documento de revisión del proyectista y DI-5',
    )
    return {'documento': d.model_dump(mode='json'), 'lote': {'vertices': nuevo},
            'lote_actual': [v.model_dump() for v in lote_actual], 'unidad': unidad,
            'area_m2': abs(geometria.area_firmada(puntos)), 'perimetro_m': geometria.perimetro(puntos),
            'elementos_actuales': dibujados, 'avisos': avisos,
            'apoyos_etabs': [{'id': a.id, **_puntos([(a.x_m, a.y_m)], unidad)[0]} for a in d.apoyos_etabs],
            'referencias_etabs': [{'id': r.id, 'poligonos': [_puntos([(v.x_m, v.y_m) for v in p.vertices], unidad) for p in r.poligonos]}
                                  for r in d.referencias_etabs], 'ajuste': ajuste,
            'frente': d.frente,
            'traza': [traza.model_dump(mode='json'), *([ajuste['traza']] if ajuste else []), *trazas_secciones]}


def aplicar(vista: dict) -> dict:
    """Devuelve un parche, nunca un proyecto completo ni elementos importados."""
    fecha = datetime.now(timezone.utc)
    revision = RevisionLindero(documento=DocumentoLindero.model_validate(vista['documento']),
                              aplicado_en=fecha, vertices_aplicados=vista['lote']['vertices'], traza=vista['traza'])
    registro = EntradaRegistro(id=f'lindero.{uuid4().hex}', fecha=fecha, autor='proyectista',
                              accion='aplicar_lindero', resumen='Aplicación explícita del contorno revisado al dibujo',
                              justificacion=f"Fuente: {revision.documento.fuente_cad.archivo}; "
                                            f"SHA-256: {revision.documento.fuente_cad.sha256}. "
                                            + ' '.join(revision.documento.pendientes),
                              respuesta='aceptada', respondida_en=fecha)
    return {'lote': vista['lote'], 'revision_lindero': revision.model_dump(mode='json'),
            'entrada_registro': registro.model_dump(mode='json'), 'traza': vista['traza']}
