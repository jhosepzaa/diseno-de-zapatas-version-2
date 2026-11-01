"""Contexto curado del proyecto; no es entrenamiento ni cambia criterios de cálculo.

Cada ficha identifica procedencia y estado. Se devuelve una copia para que una sesión no
pueda convertir por accidente una propuesta pendiente en una regla global.
"""

from copy import deepcopy


_FICHAS = (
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
        "fecha": "2026-10-31",
        "estado": "pendiente",
        "alcance": "propuesta aproximada del proyectista; no es dato confirmado",
        "contenido": (
            "Se propuso aproximadamente 1,00 m como aviso geometrico. No esta fijado en el "
            "proyecto y no demuestra independencia geotecnica. Las referencias extranjeras "
            "sobre separacion relativa al ancho no son exigencias RNE ni valores por defecto. "
            "Pedir al proyectista el dato definitivo; no rellenarlo por memoria."
        ),
        "fuente": "docs/investigacion_placas_holgura_vecinos_2026_10_31.md#3",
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
)


def consultar() -> list[dict]:
    """Fichas revisables que puede leer el agente, sin promoverlas a datos de proyecto."""
    return deepcopy(list(_FICHAS))
