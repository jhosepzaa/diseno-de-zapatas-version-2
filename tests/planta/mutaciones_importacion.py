"""Mutaciones en memoria: ejecutar una por proceso, sin cambiar fuentes ni baselines."""
import inspect
import json
from pathlib import Path
import sys
import textwrap

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
import pytest
from planta import importacion


def main(op):
    if op=='rechazar':
        import agente.sesion as sesion
        src=textwrap.dedent(inspect.getsource(sesion.Sesion.responder_tarjeta))
        assert 'if aceptar:' in src
        exec(src.replace('if aceptar:','if True:',1),vars(sesion))
        sesion.Sesion.responder_tarjeta=sesion.responder_tarjeta
        prueba='tests/agente/test_importacion_archivos.py::test_lee_y_propone_sin_mutar_rechazar_no_aplica_y_aceptar_importa'
    elif op=='mz':
        original=importacion.aplicar
        def perder_mz(*args,**kwargs):
            d=original(*args,**kwargs)
            archivo=json.loads(d['registro'][-1]['justificacion'])
            r=next(r for r in archivo['lectura']['reacciones_por_apoyo_y_caso']if r['apoyo']=='835' and r['tipo']=='CM')
            r['reaccion_SI']['M3']=0  # fallo deliberado: la prueba debe impedir que se pierda None
            d['registro'][-1]['justificacion']=json.dumps(archivo)
            return d
        importacion.aplicar=perder_mz
        prueba='tests/planta/test_importacion_archivos.py::test_aplicacion_archivo_sin_perdidas_fuente_mz_desconocida_y_actualizacion'
    else:
        src=Path(importacion.__file__).read_text(encoding='utf8')
        viejo,nuevo={
            'referencia':('trasladar(componentes,x,y)','trasladar(componentes,0,0)'),
            'duplicar':("nodos=set(g['apoyos'])-set(cols)","nodos=set(g['apoyos'])"),
            'revision':("if vista['revision_proyecto']!=revision_proyecto or vista['revision_entrada']!=revision_entrada:",
                        "if False:")}[op]
        assert viejo in src
        ns=dict(vars(importacion));exec(src.replace(viejo,nuevo),ns)
        for k in ('_cargas','candidatos','vista_previa','aplicar'):setattr(importacion,k,ns[k])
        prueba='tests/planta/test_importacion_archivos.py::'+(
            'test_vista_obsoleta_conflicto_y_cambio_de_fuente_no_se_aplican' if op=='revision'
            else 'test_38_elementos_71_nudos_traslado_reconstruido_y_conservacion_independiente')
    codigo=pytest.main(['-q','-p','no:cacheprovider',prueba])
    if codigo!=1: raise SystemExit(f'Mutación {op} no detectada: {codigo}')
    print('MUTACION DETECTADA: '+op)


if __name__=='__main__':main(sys.argv[1])
