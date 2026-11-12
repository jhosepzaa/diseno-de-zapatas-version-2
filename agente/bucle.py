"""Bucle del agente con la API de Anthropic, dirigido por el servidor local (C3).

Bucle propio y no el «tool runner» de la SDK: las herramientas viven en la sesión, cada una se
valida con su modelo Pydantic antes de correr, y las tarjetas y el registro son nuestros.

- Herramientas con `strict: true`: el esquema que se envía es el de `planta/herramientas.py`
  sin las restricciones que la API no admite en modo estricto (longitudes, mínimos…), que se
  validan igualmente en la sesión con Pydantic. Todas las propiedades van en `required`;
  se conserva `null` solo donde el tipo Pydantic lo admite.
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
from agente.sesion import ErrorHerramienta, ProyectoDesactualizado, Sesion
from agente.transporte import error_publico, solicitar
from planta import herramientas

# Subconjunto conservador: pattern, default y minItems 0/1 sí están admitidos hoy,
# pero se omiten también; Pydantic sigue validando la entrada completa en el servidor.
_OMITIDAS_EN_ESTRICTO = {"minLength", "maxLength", "minItems", "maxItems", "minimum", "maximum",
                             "exclusiveMinimum", "exclusiveMaximum", "multipleOf", "pattern", "default", "title"}


def _estricto(esquema: Any) -> Any:
    if isinstance(esquema, dict):
        limpio = {k: _estricto(v) for k, v in esquema.items()
                  if k not in _OMITIDAS_EN_ESTRICTO and k != "properties"}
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


SIMPLES = frozenset(("listar_candidatas", "comparar_alternativas", "disenar_planta",
                     "leer_pendientes", "explicar_rechazo"))


def definiciones(nivel: str = cfg_mod.ESTRICTO_PREDETERMINADO) -> list[dict]:
    if nivel not in cfg_mod.NIVELES_ESTRICTOS:
        raise ValueError("Nivel de estrictez desconocido")
    salida = []
    for d in herramientas.definiciones_para_anthropic():
        d = copy.deepcopy(d)
        if nivel == "todas" or (nivel == "simples" and d["name"] in SIMPLES):
            d["input_schema"] = _estricto(d["input_schema"])
            d["strict"] = True
        salida.append(d)
    return salida


def _texto(contenido) -> str:
    return "\n".join(b.text for b in contenido if getattr(b, "type", None) == "text").strip()


def conversar(sesion: Sesion, texto: str, cliente=None, cfg: cfg_mod.Config | None = None,
              permitir_llamada=None) -> dict:
    """Un mensaje del proyectista y la respuesta del agente, con lo que hizo por el camino."""
    import anthropic

    cfg = cfg or cfg_mod.leer()
    cliente = cliente or anthropic.Anthropic()
    herramientas_api = definiciones(cfg.estricto)
    sistema = [{"type": "text", "text": SISTEMA, "cache_control": {"type": "ephemeral"}}]
    tarjetas_antes = set(sesion.tarjetas)
    usadas: list[dict] = []
    uso = {"input_tokens": 0, "output_tokens": 0, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}
    inicio = len(sesion.mensajes)
    sesion.mensajes.append({"role": "user", "content": texto})
    respuesta, motivo_fin = "", "end_turn"

    for _ in range(cfg.max_rondas):
        if permitir_llamada and not permitir_llamada(uso, sesion.mensajes, sistema, herramientas_api):
            respuesta = "Presupuesto C4 insuficiente para reservar otra ronda."
            motivo_fin = "tope_costo"
            sesion.mensajes.append({"role": "assistant", "content": respuesta})
            break
        try:
            r = solicitar(cliente, cfg, mensajes=sesion.mensajes, sistema=sistema, herramientas=herramientas_api)
        except (anthropic.APIConnectionError, anthropic.APIStatusError) as exc:
            motivo, aviso = error_publico(exc)
            if len(sesion.mensajes) == inicio + 1:
                # Ninguna respuesta recibida: se puede volver a enviar el mensaje.
                del sesion.mensajes[inicio:]
            else:
                # Conservar resultados y tarjetas ya producidos, con TODOS los pares de
                # herramientas. Cerrar localmente el turno; el siguiente mensaje no repite
                # ni una llamada al motor ni una propuesta que sí se llegó a crear.
                aviso += " Se conservan las herramientas y propuestas ya obtenidas; puede pedir que continúe."
                sesion.mensajes.append({"role": "assistant", "content": aviso})
            return _salida(aviso, motivo, usadas, uso, sesion, tarjetas_antes, error_api=True)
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
                entrada = b.input if isinstance(b.input, dict) else {}
                try:
                    salida = sesion.ejecutar(b.name, dict(b.input))
                    resultados.append({"type": "tool_result", "tool_use_id": b.id,
                                       "content": json.dumps(salida, ensure_ascii=False, default=str)})
                    usadas.append({"herramienta": b.name, "entrada": entrada, "ok": True})
                except (ErrorHerramienta, ProyectoDesactualizado) as exc:
                    resultados.append({"type": "tool_result", "tool_use_id": b.id, "content": str(exc), "is_error": True})
                    usadas.append({"herramienta": b.name, "entrada": entrada, "ok": False, "error": str(exc)})
                except Exception:
                    # También protege fallos inesperados del despacho o de serialización.
                    # No reenviar str(exc): podría contener datos internos o credenciales.
                    aviso = "Fallo interno de la herramienta. No se pudo completar; revise los datos o informe el fallo antes de reintentar. No suponga un resultado de ingeniería."
                    resultados.append({"type": "tool_result", "tool_use_id": b.id,
                                       "content": aviso, "is_error": True})
                    usadas.append({"herramienta": b.name, "entrada": entrada, "ok": False, "error": aviso})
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
        sesion.mensajes.append({"role": "assistant", "content": respuesta})
    return _salida(respuesta, motivo_fin, usadas, uso, sesion, tarjetas_antes)


def _salida(respuesta, motivo, usadas, uso, sesion, tarjetas_antes, *, error_api=False) -> dict:
    nuevas = [t.a_json() for k, t in sesion.tarjetas.items() if k not in tarjetas_antes]
    return {"respuesta": respuesta, "motivo_fin": motivo, "herramientas": usadas,
            "tarjetas_nuevas": nuevas, "uso": uso, "error_api": error_api}
