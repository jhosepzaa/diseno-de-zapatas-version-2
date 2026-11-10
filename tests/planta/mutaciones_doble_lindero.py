"""Mutaciones deliberadas en memoria; no cambia la entrega del motor ni los baselines."""
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
import pytest
from planta import doble_lindero as dl


def main(op):
    prueba='tests/planta/test_doble_lindero.py::'
    if op=='contencion':
        dl.precontencion=lambda *a,**k:[]
        prueba+='test_calle_no_se_convierte_en_conforme_y_no_lanza_motor_sin_necesidad'
    elif op=='cruces':
        dl.cruces=lambda *a,**k:[]
        prueba+='test_cruces_L8_de_los_ejes_reales_no_se_silencian'
    elif op=='L9':
        original=dl._columna
        def sin_declaracion(*a,**k):
            return {**original(*a,**k),'tension_punching_declared':False}
        dl._columna=sin_declaracion
        prueba+='test_L9_es_de_cada_elemento_no_predeterminada_ni_perdida_en_actualizacion'
    elif op=='memoria':
        from agente import memoria
        original=memoria.contexto
        def promover_tarjetas(p):
            r=original(p)
            r['decisiones_declaradas']+=r['respuestas_revisadas']
            return r
        import tests.agente.test_memoria_revisada as pruebas_memoria
        pruebas_memoria.contexto=promover_tarjetas
        prueba='tests/agente/test_memoria_revisada.py::test_aceptar_una_tarjeta_no_infiere_una_preferencia_ni_aprueba_pendientes'
    else:
        src=Path(dl.__file__).read_text(encoding='utf8')
        antiguo,nuevo,caso={
            'reacciones':("entrada['columns'] = [_columna(c, s(c)-s(cols[0]), t(c)) for c in cols]", "entrada['columns'] = [_columna(c, s(c)-s(cols[0]), t(c)) for c in cols+cols[:1]]",'test_resultante_original_independiente_para_224_vectores_sin_sumar_panos'),
            'peralte':("v['axis_distance_m']/7","v['axis_distance_m']/6",'test_predimensionamiento_requiere_regla_de_este_proyecto_y_conserva_d_pendiente'),
        }[op]
        assert antiguo in src
        ns=dict(vars(dl));exec(src.replace(antiguo,nuevo,1),ns)
        for nombre in ('derivar','predimensionar'):setattr(dl,nombre,ns[nombre])
        prueba+=caso
    codigo=pytest.main(['-q','-p','no:cacheprovider',prueba])
    if codigo!=1:raise SystemExit(f'Mutación no detectada: {op}: {codigo}')
    print('MUTACION DETECTADA: '+op)


if __name__=='__main__':main(sys.argv[1])
