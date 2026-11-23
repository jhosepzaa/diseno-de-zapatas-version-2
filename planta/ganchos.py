"""M5 (decisión del proyectista, 2026-11-23): gancho de 90° en la parrilla inferior cuando el proyecto no lo declara.

Es un SUPUESTO de la planta, rotulado en la traza y modificable: el motor nunca supone ganchos (CLAUDE.md §13,
conectada: «se declaran por zapata y dirección; nunca se suponen»), y su entrada directa no cambia. Mismo
criterio que la barra vertical por defecto (`planta/barras.py`) y que el gancho de la línea lejana del doble
lindero (`planta/preliminares.py`).

Un valor declarado, incluida la barra recta («ninguno»), prevalece siempre. Lo supuesto se marca dentro de la
petición (`ganchos_supuestos`, que los DTO del motor ignoran) para que, al volver a derivarla, siga reconociéndose
como supuesto y no como declaración. Solo la parrilla INFERIOR: el gancho de la barra superior se declara aparte
(P12-21 B) y no se extiende desde la inferior.
"""
from __future__ import annotations

from engine.results.calculation_trace import CalculationTraceEntry
from engine.results.status import CheckStatus

GANCHO_SUPUESTO = "90"
MARCA = "ganchos_supuestos"
REFERENCIA = "docs/mejoras_evaluacion_externa_m1_m10.md (M5)"

RUTAS: dict[str, list[tuple[str, str]]] = {
    "aislada": [("search", "hook_type_x"), ("search", "hook_type_y")],
    "combinada": [("search", "hook_type_longitudinal"), ("search", "hook_type_transverse")],
    "corrida": [("search", "hook_type_longitudinal"), ("search", "hook_type_transverse")],
    "conectada": [("exterior", "hook_type_x"), ("exterior", "hook_type_y"),
                  ("interior", "hook_type_x"), ("interior", "hook_type_y")],
}


def completar(tipologia: str, salida: dict, base: dict) -> None:
    """Escribe el gancho supuesto en `salida` donde la petición del grupo no lo declara."""
    rutas = RUTAS.get(tipologia)
    if not rutas:
        return
    anteriores = (base.get(MARCA) or {}) if isinstance(base, dict) else {}
    marcas = {}
    for padre, campo in rutas:
        destino = salida.get(padre)
        if destino is None:
            destino = salida[padre] = {}
        if not isinstance(destino, dict):
            continue
        clave = f"{padre}.{campo}"
        valor = destino.get(campo)
        if valor is None or (clave in anteriores and valor == anteriores[clave]):
            destino[campo] = GANCHO_SUPUESTO
            marcas[clave] = GANCHO_SUPUESTO
    if marcas:
        salida[MARCA] = marcas
    else:
        salida.pop(MARCA, None)


def trazas(peticion: dict, clave: str) -> list[CalculationTraceEntry]:
    marcas = (peticion or {}).get(MARCA) or {}
    if not marcas:
        return []
    return [CalculationTraceEntry(
        id=f"{clave}.ganchos_supuestos", scope="proyecto",
        description="SUPUESTO · gancho de la parrilla inferior",
        equation_symbolic="gancho efectivo = declaración del proyecto o 90° supuesto por la planta",
        equation_substituted="; ".join(f"{k} = {v}" for k, v in sorted(marcas.items())),
        result_value=len(marcas), result_unit="datos supuestos",
        status=CheckStatus.INFO,
        hypotheses=[
            "Decisión del proyectista 2026-11-23 (M5): sin declaración, la planta supone gancho de 90° en la parrilla "
            "inferior. Es modificable en Datos de grupo; una barra recta declarada prevalece.",
            "El desarrollo lo verifica el motor con este dato (E.060 §12.5); el supuesto no demuestra que cumpla.",
            "La entrada directa del motor no cambia: allí el gancho nunca se supone.",
        ],
        code_name="N/A (procedencia del dato)", code_reference=REFERENCIA,
    )]
