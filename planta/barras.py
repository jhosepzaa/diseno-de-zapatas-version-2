"""Excepción aprobada: barra de anclaje supuesta en la planta, nunca en engine.

La lectura de datos no muta el elemento. Un valor explícito, incluido gancho=False,
siempre prevalece. Orígenes separados para no atribuir al usuario un gancho omitido.
"""
from engine.results.calculation_trace import CalculationTraceEntry
from engine.results.status import CheckStatus

BARRA_PREDETERMINADA = '1/2"'
GANCHO_PREDETERMINADO = True


def declarar(elementos, ids, todos, barra, gancho):
    from planta.modelo import Elemento
    if bool(ids) == todos or (barra is None and gancho is None):
        raise ValueError('Elija elementos o todos, y al menos una barra o un gancho.')
    modelos=[Elemento.model_validate(e) for e in elementos]
    if len({e.id for e in modelos}) != len(modelos): raise ValueError('Identificadores de elemento repetidos.')
    if set(ids or [])-{e.id for e in modelos}: raise ValueError('La declaración nombra elementos inexistentes.')
    salida=[]
    for e in modelos:
        d=e.model_dump(mode='json')
        if e.tipo == 'apoyo_sin_seccion':
            if not todos and e.id in (ids or []):
                raise ValueError('El apoyo sin sección no tiene barra ni gancho que declarar.')
        elif todos or e.id in (ids or []):
            for k,v in [('vertical_bar',barra),('vertical_bar_hooked',gancho)]:
                if v is not None: d[k]=v; d[k+'_origin']='proyectista'
        salida.append(Elemento.model_validate(d).model_dump(mode='json'))
    return salida


def efectivos(elemento) -> dict:
    barra, gancho = elemento.vertical_bar, elemento.vertical_bar_hooked
    if elemento.tipo == 'apoyo_sin_seccion':
        return dict(elemento=elemento.id,vertical_bar=None,vertical_bar_hooked=None,
                    vertical_bar_origin='no_aplica',vertical_bar_hooked_origin='no_aplica')
    if elemento.tipo == 'muro':
        supuesto = barra is None and elemento.confinado is True
        return dict(elemento=elemento.id,vertical_bar='SIN_REFUERZO' if supuesto else barra,
                    vertical_bar_hooked=None if supuesto or barra == 'SIN_REFUERZO' else gancho,
                    vertical_bar_origin='supuesto_agente' if supuesto else elemento.vertical_bar_origin or ('proyectista' if barra else 'pendiente'),
                    vertical_bar_hooked_origin='no_aplica' if supuesto or barra == 'SIN_REFUERZO' else elemento.vertical_bar_hooked_origin or ('proyectista' if gancho is not None else 'pendiente'))
    return {'elemento':elemento.id,
            'vertical_bar':barra if barra is not None else BARRA_PREDETERMINADA,
            'vertical_bar_hooked':gancho if gancho is not None else GANCHO_PREDETERMINADO,
            'vertical_bar_origin':(elemento.vertical_bar_origin or 'proyectista') if barra is not None else 'supuesto_agente',
            'vertical_bar_hooked_origin':(elemento.vertical_bar_hooked_origin or 'proyectista') if gancho is not None else 'supuesto_agente'}


def trazas(proyecto, miembros, clave):
    salida=[]
    for id_ in miembros:
        b=efectivos(proyecto.elemento(id_))
        supuestos=[k for k in ('vertical_bar','vertical_bar_hooked') if b[k+'_origin']=='supuesto_agente']
        salida.append(CalculationTraceEntry(
            id=f'{clave}.{id_}.barra_vertical',scope='proyecto',description=f'Procedencia de la barra de anclaje de {id_}',
            equation_symbolic='dato efectivo = declaración o supuesto aprobado; n_supuestos = cantidad de campos no declarados',
            equation_substituted=f'{b}; campos SUPUESTOS={supuestos}',result_value=len(supuestos),result_unit='datos supuestos',
            status=CheckStatus.INFO,hypotheses=[
                'Decisión del proyectista 2026-11-05: 1/2 pulgada con gancho como supuesto modificable de la planta.',
                'Se conserva toda declaración explícita; False significa sin gancho y no es un dato faltante.',
                'El anclaje lo verifica el motor con este dato. La existencia de un supuesto no demuestra que cumpla.',
                'Esta política no cambia la entrada directa del motor: sin dato sigue NO VERIFICADO.'],
            code_name='N/A (procedencia del dato)',code_reference='docs/prompt_codex_barra_vertical_por_defecto.md'))
    return salida
