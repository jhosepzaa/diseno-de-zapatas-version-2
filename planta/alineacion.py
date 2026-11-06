"""Escala, giro y traslación propuestos desde correspondencias explícitas.

Mínimos cuadrados de una similitud orientada en 2D. No busca vecinos en silencio,
no deforma el CAD ni mueve cargas. El error mide el ajuste, no certifica propiedad
ni identidad física. Sin umbral de aceptación inventado: todos los residuos se muestran.
"""
from math import atan2, cos, degrees, fsum, hypot, isfinite, radians, sin, sqrt

from engine.results.calculation_trace import CalculationTraceEntry
from engine.results.status import CheckStatus
from planta.lindero_modelo import AlineacionCAD, CorrespondenciaCAD


def transformar(a: AlineacionCAD, x: float, y: float) -> tuple[float, float]:
    c, s = cos(radians(a.giro_grados)), sin(radians(a.giro_grados))
    dx, dy = x - a.origen_cad.x, y - a.origen_cad.y
    q = (a.origen_proyecto_m.x_m + a.escala_m_por_unidad * (c * dx - s * dy),
         a.origen_proyecto_m.y_m + a.escala_m_por_unidad * (s * dx + c * dy))
    if not all(isfinite(v) for v in q):
        raise ValueError('La transformación produce coordenadas no finitas.')
    return q


def estimar(referencias: list[CorrespondenciaCAD]) -> AlineacionCAD:
    if len(referencias) < 2:
        raise ValueError('Se necesitan al menos dos correspondencias distintas para estimar escala y giro.')
    if len({r.id for r in referencias}) != len(referencias):
        raise ValueError('Identificadores de correspondencia repetidos.')
    n = len(referencias)
    px, py = fsum(r.cad.x for r in referencias) / n, fsum(r.cad.y for r in referencias) / n
    qx, qy = fsum(r.proyecto_m.x_m for r in referencias) / n, fsum(r.proyecto_m.y_m for r in referencias) / n
    centrados = [(r.cad.x - px, r.cad.y - py, r.proyecto_m.x_m - qx, r.proyecto_m.y_m - qy)
                 for r in referencias]
    d = fsum(x*x + y*y for x, y, _, _ in centrados)
    u = fsum(x*X + y*Y for x, y, X, Y in centrados)
    v = fsum(x*Y - y*X for x, y, X, Y in centrados)
    h = hypot(u, v)
    if d <= 0 or h <= 0 or not all(isfinite(t) for t in (d, u, v, h)):
        raise ValueError('Correspondencias degeneradas: no permiten estimar una escala positiva y un giro.')
    return AlineacionCAD(origen_cad={'x': px, 'y': py}, origen_proyecto_m={'x_m': qx, 'y_m': qy},
                         escala_m_por_unidad=h/d, giro_grados=degrees(atan2(v, u)),
                         procedencia='estimada', referencias=referencias)


def diagnostico(a: AlineacionCAD) -> dict:
    residuos = []
    for r in a.referencias:
        x, y = transformar(a, r.cad.x, r.cad.y)
        dx, dy = x - r.proyecto_m.x_m, y - r.proyecto_m.y_m
        residuos.append({'id': r.id, 'fuente': r.fuente, 'x_transformado_m': x, 'y_transformado_m': y,
                         'dx_m': dx, 'dy_m': dy, 'error_m': hypot(dx, dy)})
    rms = sqrt(fsum(r['error_m']**2 for r in residuos) / len(residuos)) if residuos else None
    maximo = max((r['error_m'] for r in residuos), default=None)
    avisos = ['La escala y alineación son una propuesta corregible; el ajuste no demuestra que los puntos sean homólogos.',
              'No se eliminan referencias ni se deforman ejes para hacer coincidir el dibujo.',
              'Las coordenadas de destino deben venir del modelo o de una cota conocida; las fuerzas del Excel no dan distancias.']
    if len(residuos) < 3:
        avisos.append('Con menos de tres referencias no existe un control redundante de la alineación.')
    t = CalculationTraceEntry(
        id='lindero.ajuste_cad', scope='proyecto', description='Ajuste documental de escala, giro y posición CAD',
        equation_symbolic='q = q0 + s R(θ)(p − p0); s = hypot(Σ(u·v), Σ(u×v))/Σ||u||²; RMS = sqrt(Σ||q−q_ref||²/n)',
        equation_substituted=f'p0={a.origen_cad.model_dump()}; q0={a.origen_proyecto_m.model_dump()}; '
                             f's={a.escala_m_por_unidad}; θ={a.giro_grados}°; n={len(residuos)}; RMS={rms}; máximo={maximo}',
        result_value=rms if rms is not None else 0, result_unit='m' if rms is not None else 'referencias', status=CheckStatus.INFO,
        hypotheses=[f'Procedencia: {a.procedencia}. Escala uniforme positiva; sin reflexión ni deformación anisótropa.',
                    'La fórmula de mínimos cuadrados estima parámetros; con corrección manual solo se evalúan los residuos.',
                    *avisos], code_name='N/A (registro geométrico)',
        code_reference='Decisión del proyectista 2026-11-05: inferir dimensiones y permitir corrección; DI-5',
    )
    return {'residuos': residuos, 'rms_m': rms, 'error_maximo_m': maximo, 'avisos': avisos,
            'traza': t.model_dump(mode='json')}
