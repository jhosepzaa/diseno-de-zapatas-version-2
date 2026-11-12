"""Configuración del agente. Nada de esto vive en el archivo de proyecto ni en el navegador.

Variables de entorno del servidor local:
- `ANTHROPIC_API_KEY`: la clave (o un perfil de `ant auth login`). Nunca en el proyecto ni en git.
- `AGENTE_MODELO`: el modelo de Claude; por defecto `claude-opus-5-5`. Es configuración, no código.
- `AGENTE_ESFUERZO`: `low` | `medium` | `high` | `xhigh` | `max`; por defecto `high`. Claude
  Opus 5.5 tiene `medium` por defecto, y comparar alternativas de cimentación es trabajo de
  varias herramientas encadenadas: por eso se fija explícitamente.
- `AGENTE_RESPALDO`: `1` (por defecto) activa el respaldo del lado del servidor ante un rechazo
  del modelo (`fallbacks: "default"`); `0` lo apaga.
- `AGENTE_MAX_RONDAS`: tope de rondas de herramientas por mensaje; por defecto 25. Es un límite
  del bucle, no de ingeniería: al alcanzarlo, el agente lo dice.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

MODELO_PREDETERMINADO = "claude-opus-5-5"
BETA_RESPALDO = "server-side-fallback-2026-07-01"
NIVELES_ESTRICTOS = ("todas", "simples", "ninguna")
ESTRICTO_PREDETERMINADO = "simples"

PRIVACIDAD = (
    "Al activar el agente, salen de esta máquina hacia la API de Anthropic: la geometría del "
    "proyecto (lote, elementos y grupos), las cargas, los datos de suelo y materiales y los "
    "resultados del motor que el agente consulta. La clave de la API queda en el servidor local. "
    "Sin clave o sin conexión el programa sigue completo en modo manual."
)


@dataclass(frozen=True)
class Config:
    modelo: str
    esfuerzo: str
    respaldo: bool
    max_rondas: int
    max_tokens: int = 16000
    estricto: str = ESTRICTO_PREDETERMINADO


def leer() -> Config:
    estricto = os.environ.get("AGENTE_ESTRICTO", ESTRICTO_PREDETERMINADO)
    if estricto not in NIVELES_ESTRICTOS:
        raise ValueError("AGENTE_ESTRICTO admite todas, simples o ninguna.")
    esfuerzo = os.environ.get("AGENTE_ESFUERZO", "high")
    if esfuerzo not in ("low", "medium", "high", "xhigh", "max"):
        raise ValueError(f"AGENTE_ESFUERZO no válido: {esfuerzo!r}")
    return Config(
        modelo=os.environ.get("AGENTE_MODELO", MODELO_PREDETERMINADO),
        esfuerzo=esfuerzo,
        respaldo=os.environ.get("AGENTE_RESPALDO", "1") != "0",
        max_rondas=int(os.environ.get("AGENTE_MAX_RONDAS", "25")),
        estricto=estricto,
    )


def hay_credenciales() -> bool:
    """¿Puede el servidor llamar a la API? Clave en el entorno o perfil de `ant`."""
    if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"):
        return True
    return bool(os.environ.get("ANTHROPIC_PROFILE"))
