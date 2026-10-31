"""Bucle del agente con la API de Anthropic, dirigido por el servidor local (C3).

Bucle propio y no el «tool runner» de la SDK: las herramientas viven en la sesión, cada una se
valida con su modelo Pydantic antes de correr, y las tarjetas y el registro son nuestros.

- Herramientas con `strict: true`: el esquema que se envía es el de `planta/herramientas.py`
  sin las restricciones que la API no admite en modo estricto (longitudes, mínimos…), que se
  validan igualmente en la sesión con Pydantic. Todas las propiedades van en `required`; las
  opcionales admiten `null`.
- Pensamiento adaptativo (siempre activo en Claude Opus 5.5) y esfuerzo explícito.
- Respaldo del lado del servidor ante un rechazo del modelo (`fallbacks: "default"`), apagable
  con `AGENTE_RESPALDO=0`.
- El contenido de cada respuesta se devuelve ENTERO al historial (bloques de pensamiento
  incluidos), como pide la API.
"""

from __future__ import annotations

import copy
import json
from typing import Any

from agente import config as cfg_mod
from agente.instrucciones import SISTEMA
from agente.sesion import ErrorHerramienta, Sesion
from planta import herramientas

_NO_ADMITIDAS_EN_ESTRICTO = {"minLength", "maxLength", "minItems", "maxItems", "minimum", "maximum",
                             "exclusiveMinimum", "exclusiveMaximum", "multipleOf", "pattern", "default", "title"}


def _estricto(esquema: Any) -> Any:
    if isinstance(esquema, dict):
        limpio = {k: _estricto(v) for k, v in esquema.items()
                  if k not in _NO_ADMITIDAS_EN_ESTRICTO and k != "properties"}
        if "properties" in esquema:
            # Los nombres de las propiedades son campos, no palabras clave: no se filtran.
            limpio["properties"] = {k: _estricto(v) for k, v in esquema["properties"].items()}
        if limpio.get("type") == "object" and "properties" in limpio:
            limpio["additionalProperties"] = False
            limpio["required"] = list(limpio["properties"])
        return limpio
    if isinstance(esquema, list):
        return [_estricto(v) for v in esquema]
    return esquema


def definiciones() -> list[dict]:
    salida = []
    for d in herramientas.definiciones_para_anthropic():
        d = copy.deepcopy(d)
        d["input_schema"] = _estricto(d["input_schema"])
        d["strict"] = True
        salida.append(d)
    return salida


def _texto(contenido) -> str:
    return "\n".join(b.text for b in contenido if getattr(b, "type", None) == "text").strip()


def conversar(sesion: Sesion, texto: str, cliente=None, cfg: cfg_mod.Config | None = None) -> dict:
    """Un mensaje del proyectista y la respuesta del agente, con lo que hizo por el camino."""
    import anthropic

    cfg = cfg or cfg_mod.leer()
    cliente = cliente or anthropic.Anthropic()
    herramientas_api = definiciones()
    sistema = [{"type": "text", "text": SISTEMA, "cache_control": {"type": "ephemeral"}}]
    tarjetas_antes = set(sesion.tarjetas)
    usadas: list[dict] = []
    uso = {"input_tokens": 0, "output_tokens": 0, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}
    sesion.mensajes.append({"role": "user", "content": texto})
    respuesta, motivo_fin = "", "end_turn"

    for _ in range(cfg.max_rondas):
        peticion = dict(model=cfg.modelo, max_tokens=cfg.max_tokens, system=sistema, tools=herramientas_api,
                        messages=sesion.mensajes, output_config={"effort": cfg.esfuerzo})
        try:
            if cfg.respaldo:
                r = cliente.beta.messages.create(betas=[cfg_mod.BETA_RESPALDO], fallbacks="default", **peticion)
            else:
                r = cliente.messages.create(**peticion)
        except anthropic.AuthenticationError:
            _quitar_si_es_el_ultimo(sesion, texto)
            return _salida("No hay una clave de API válida: el agente no está disponible. El programa sigue "
                           "completo en modo manual.", "sin_clave", usadas, uso, sesion, tarjetas_antes)
        except anthropic.APIConnectionError:
            _quitar_si_es_el_ultimo(sesion, texto)
            return _salida("Sin conexión con la API de Anthropic: el agente no está disponible. El programa "
                           "sigue completo en modo manual.", "sin_conexion", usadas, uso, sesion, tarjetas_antes)
        for k in uso:
            uso[k] += getattr(r.usage, k, 0) or 0
        sesion.mensajes.append({"role": "assistant", "content": r.content})
        motivo_fin = r.stop_reason
        if r.stop_reason == "tool_use":
            resultados = []
            for b in r.content:
                if getattr(b, "type", None) != "tool_use":
                    continue
                sesion.en_curso = b.name
                try:
                    salida = sesion.ejecutar(b.name, dict(b.input))
                    resultados.append({"type": "tool_result", "tool_use_id": b.id,
                                       "content": json.dumps(salida, ensure_ascii=False, default=str)})
                    usadas.append({"herramienta": b.name, "entrada": dict(b.input), "ok": True})
                except ErrorHerramienta as exc:
                    resultados.append({"type": "tool_result", "tool_use_id": b.id, "content": str(exc), "is_error": True})
                    usadas.append({"herramienta": b.name, "entrada": dict(b.input), "ok": False, "error": str(exc)})
                finally:
                    sesion.en_curso = None
            sesion.mensajes.append({"role": "user", "content": resultados})
            continue
        if r.stop_reason == "pause_turn":
            continue
        respuesta = _texto(r.content)
        if r.stop_reason == "refusal":
            respuesta = respuesta or "El modelo declinó responder a este mensaje."
        elif r.stop_reason == "max_tokens":
            respuesta += "\n\n[La respuesta se cortó por longitud.]"
        break
    else:
        respuesta = (f"Alcancé el tope de {cfg.max_rondas} rondas de herramientas en este mensaje sin terminar. "
                     "Puedes pedirme que continúe.")
        motivo_fin = "tope_de_rondas"
    return _salida(respuesta, motivo_fin, usadas, uso, sesion, tarjetas_antes)


def _quitar_si_es_el_ultimo(sesion: Sesion, texto: str) -> None:
    """Sin clave o sin conexión, el mensaje no llegó: no queda en el historial."""
    if sesion.mensajes and sesion.mensajes[-1] == {"role": "user", "content": texto}:
        sesion.mensajes.pop()


def _salida(respuesta, motivo, usadas, uso, sesion, tarjetas_antes) -> dict:
    nuevas = [t.a_json() for k, t in sesion.tarjetas.items() if k not in tarjetas_antes]
    return {"respuesta": respuesta, "motivo_fin": motivo, "herramientas": usadas,
            "tarjetas_nuevas": nuevas, "uso": uso}
