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
            "NO VERIFICADO sin TBD: falta un dato del proyecto. El agente pide los datos "
            "al proyectista; no elige ni propone la barra o el gancho. Declararlos no "
            "demuestra que el anclaje cumpla: lo verifica el motor."
        ),
        "fuente": "docs/fase12_implementacion_placas.md §1.1",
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
    return deepcopy(list(_FICHAS))
