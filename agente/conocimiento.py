"""Contexto curado del proyecto; no es entrenamiento ni cambia criterios de cálculo.

Cada ficha identifica procedencia y estado. Se devuelve una copia para que una sesión no
pueda convertir por accidente una propuesta pendiente en una regla global.
"""

from copy import deepcopy


_FICHAS = (
    {
        'id': 'cad_escala_y_lindero', 'fecha': '2026-11-05', 'estado': 'decidido',
        'alcance': 'propuesta de registro CAD corregible; sin suponer parámetros de ingeniería',
        'contenido': (
            'El proyectista autoriza inferir dimensiones del CAD desde correspondencias con apoyos/ejes '
            'del modelo y corregirlas con ayuda del agente. Se estima una similitud uniforme con '
            'residuos visibles; no se deforman ejes ni se reasignan apoyos en silencio. El Excel de '
            'reacciones por sí solo no contiene distancias. Las confirmaciones de propiedad y calle '
            'pertenecen al documento de cada proyecto y no se transfieren a otros edificios. '
            'La escala sigue siendo una estimación '
            'documental, corregible y revisable antes de aplicar.'
        ),
        'fuente': 'docs/continuacion_lindero_4niveles_2026_11_05.md',
    },
    {
        "id": "placa_columna_borde",
        "fecha": "2026-10-31",
        "estado": "pendiente",
        "alcance": "investigacion; fuera del diseno implementado",
        "contenido": (
            "Estudiar muro y columnas de borde como conjunto, previa revision de conectividad, "
            "pier, geometria y EMS. Una cimentacion comun o platea es una alternativa por "
            "evaluar, no una solucion aprobada. No ignorar el muro ni contar dos veces las "
            "reacciones compartidas. La coincidencia en planta no demuestra pertenencia al muro."
        ),
        "fuente": "docs/investigacion_placas_holgura_vecinos_2026_10_31.md#2",
    },
    {
        "id": "holgura_preliminar",
        "fecha": "2026-11-03",
        "estado": "decidido",
        "alcance": "criterio del programa decidido por el proyectista; ajustable con el uso",
        "contenido": (
            "Holgura minima entre cimentaciones de grupos distintos: 0,10 m cuando el proyecto "
            "no declara otra (planta.verificaciones.HOLGURA_MINIMA_PROGRAMA_M), decision del "
            "proyectista del 2026-11-03 para dar libertad al diseno; sustituye la propuesta "
            "aproximada de 1,00 m del 2026-10-31. Es criterio del programa, no exigencia RNE, y "
            "no demuestra independencia geotecnica. Un valor declarado en el proyecto manda."
        ),
        "fuente": "docs/fase11_cierre_e2e_auditoria.md (holgura minima, 2026-11-03)",
    },
    {
        "id": "busqueda_vecinos",
        "fecha": "2026-10-31",
        "estado": "pendiente",
        "alcance": "propuesta de algoritmo; aun no implementada",
        "contenido": (
            "No se identifico un radio maximo universal. Se propuso estudiar huellas y vecinos "
            "interiores elegibles por distancia y factibilidad. El codigo actual sigue "
            "necesitando el umbral declarado por el proyectista; no afirmar que ya usa una "
            "busqueda adaptativa ni asignar un radio supuesto."
        ),
        "fuente": "docs/investigacion_placas_holgura_vecinos_2026_10_31.md#4",
    },
    {
        "id": "P12-1", "fecha": "2026-11-04", "estado": "decidido",
        "alcance": "placa rectangular; tres tipologias",
        "contenido": (
            "La placa rectangular se admite como columna alargada, con element_type=PLACA. "
            "El rotulo no cambia las ecuaciones. Placas en L, T, Y e irregulares esperan "
            "P12-10 a P12-13; no sustituirlas por rectangulos. Conjuntos placa-columnas de "
            "borde y nucleos siguen fuera de alcance."
        ),
        "fuente": "docs/fase12_implementacion_placas.md#1",
    },
    {
        "id": "P12-4", "fecha": "2026-11-04", "estado": "decidido",
        "alcance": "dato opcional del proyectista",
        "contenido": (
            "soil.FS_overturning_seismic_required permite declarar el FS al volteo con sismo "
            "por separado. Sin declararlo se conserva el comportamiento del motor. El agente "
            "no propone ni escribe ese FS; lo declara el proyectista."
        ),
        "fuente": "docs/fase12_implementacion_placas.md#1",
    },
    {
        "id": "P12-5", "fecha": "2026-11-04", "estado": "decidido",
        "alcance": "anclaje de columnas y placas rectangulares; tres tipologias",
        "contenido": (
            "Cada elemento conserva vertical_bar (designacion del catalogo) y "
            "vertical_bar_hooked. Sin barra o sin declarar el gancho, el anclaje queda "
            "NO VERIFICADO sin TBD en la llamada directa. La excepción aprobada de planta usa "
            "1/2 pulgada con gancho como SUPUESTO cuando falta, conserva declaraciones y permite "
            "cambios por tarjeta a pedido explícito del usuario. Declararlos no "
            "demuestra que el anclaje cumpla: lo verifica el motor."
        ),
        "fuente": "docs/fase12_implementacion_placas.md §1.1; excepción: docs/prompt_codex_barra_vertical_por_defecto.md",
    },
    {
        "id": "P12-6", "fecha": "2026-11-04", "estado": "decidido",
        "alcance": "limitacion del refuerzo superior por levantamiento sismico",
        "contenido": (
            "Si el campo de diseno despega con sismo, uplift_top_steel queda "
            "NO VERIFICADO con TBD-C16, tambien para columnas. El motor todavia no disena "
            "ese acero superior. Declarar la barra vertical no cierra esta limitacion; "
            "P12-6 A y P12-14 a P12-19 siguen en analisis."
        ),
        "fuente": "docs/fase12_implementacion_placas.md §1.2",
    },
    {
        "id": "P12-9", "fecha": "2026-11-04", "estado": "decidido",
        "alcance": "campo de presion de diseno; tres tipologias",
        "contenido": (
            "Una resultante factorizada fuera de la huella, o Pu no positiva, deja "
            "design_field en FAIL y rechaza la geometria. Explicar la traza del motor; "
            "no recalcular el campo ni presentar esa alternativa como solucion."
        ),
        "fuente": "docs/fase12_implementacion_placas.md §1.2",
    },
)


def consultar() -> list[dict]:
    """Fichas revisables que puede leer el agente, sin promoverlas a datos de proyecto."""
    d13 = {
        'D13-1':'Corrida aprobada como cuarta tipología; el motor clasifica por su alcance, no la planta. Aún no está implementada aquí.',
        'D13-2':'MURO_ALBANILERIA es un tipo propio que cambia las secciones críticas. No sustituirlo por PLACA para diseñarlo.',
        'D13-3':'Reparto longitudinal de cuerpo rígido declarado. Sin declaración, NO VERIFICADO. No suponer k_s ni usar Winkler.',
        'D13-4':'Conectada de doble lindero, eje por eje, aprobada como configuración nueva. La conectada actual sigue modelando un solo lindero.',
        'D13-5':'Material simple/ciclópeo solo en el alcance aprobado; distinguir resistencia de diseño y de matriz. Esperar el contrato del motor.',
        'D13-6':'Apoyos sin sección se conservan como cargas, no se inventa columna ni punzonamiento. La cimentación elegida de cada caso se lee de su registro.',
        'D13-7':'La corrida debe mantener la paridad de verificaciones y trazabilidad; una decisión aprobada no significa que ya exista esa verificación.',
        'D13-8':'Los datos y supuestos aprobados se registran por proyecto con origen, unidad y fuente. Consultar datos_compartidos.json del caso; no extrapolarlos a otros edificios.',
        'P12-barra-supuesta':'Excepción aprobada 2026-11-05: la planta usa 1/2 pulgada con gancho cuando falta, como SUPUESTO. Una declaración explícita prevalece. Cambios por elemento o globales requieren petición del usuario y tarjeta; el motor directo conserva None sin dato.',
    }
    return deepcopy(list(_FICHAS)) + [
        {'id':id_, 'fecha':'2026-11-05','estado':'decidido','alcance':'contrato aprobado; consultar disponibilidad real del motor',
         'contenido':contenido,'fuente':'docs/prompt_codex_barra_vertical_por_defecto.md' if id_.startswith('P12') else 'docs/fase13_analisis_cimentacion_corrida.md §9'}
        for id_,contenido in d13.items()]
