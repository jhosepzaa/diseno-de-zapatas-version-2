"""Petición común y errores públicos de Anthropic. Nunca publica excepciones/cabeceras."""

from __future__ import annotations

import re

from agente.config import BETA_RESPALDO, Config


def solicitar(cliente, cfg: Config, *, mensajes, sistema, herramientas, max_tokens=None):
    peticion = dict(model=cfg.modelo, max_tokens=cfg.max_tokens if max_tokens is None else max_tokens,
                    system=sistema, tools=herramientas, messages=mensajes,
                    output_config={"effort": cfg.esfuerzo})
    if cfg.respaldo:
        return cliente.beta.messages.create(betas=[BETA_RESPALDO], fallbacks="default", **peticion)
    return cliente.messages.create(**peticion)


def mensaje_api(exc) -> str:
    """Solo el mensaje del cuerpo JSON, acotado y redactado; nunca str(exc)/request/headers."""
    cuerpo = getattr(exc, "body", None)
    error = cuerpo.get("error", cuerpo) if isinstance(cuerpo, dict) else {}
    texto = error.get("message", "") if isinstance(error, dict) else ""
    if not isinstance(texto, str):
        return "La API no proporcionó un mensaje utilizable."
    texto = re.sub(r"sk-[A-Za-z0-9_-]+", "[credencial omitida]", texto)
    texto = re.sub(r"(?i)(?:authorization|x-api-key|api[_ -]?key|bearer)[^\r\n]*",
                   "[credencial omitida]", texto)
    return " ".join(texto.split())[:500] or "La API no proporcionó un mensaje utilizable."


def error_publico(exc) -> tuple[str, str]:
    import anthropic

    if isinstance(exc, anthropic.AuthenticationError):
        motivo, texto = "sin_clave", "Anthropic rechazó la autenticación. Revise la configuración de acceso del servidor y reinicie el programa."
    elif isinstance(exc, anthropic.APIConnectionError):
        motivo, texto = "sin_conexion", "No se pudo conectar con Anthropic. Revise la conexión e inténtelo de nuevo."
    else:
        estado = exc.status_code
        if estado == 402 or (estado == 400 and any(p in mensaje_api(exc).lower()
                                                 for p in ("credit balance", "insufficient credit", "billing"))):
            motivo, texto = "sin_credito", "Anthropic indica un problema de crédito o facturación. Revise el saldo de la cuenta en su consola."
        elif estado == 429:
            motivo, texto = "limite_de_uso", "Se alcanzó un límite de uso de Anthropic. Espere antes de reintentar y revise los límites de la cuenta."
        elif estado == 403:
            motivo, texto = "permiso_denegado", "Anthropic denegó el acceso. Revise los permisos de la cuenta y del modelo en su consola."
        elif estado == 404:
            motivo, texto = "modelo_no_disponible", "Anthropic no encontró el recurso o modelo solicitado. Revise AGENTE_MODELO y el acceso de la cuenta."
        elif estado in (400, 422):
            motivo, texto = "peticion_rechazada", "Anthropic rechazó un parámetro o el formato de la petición. Ejecute la prueba de conexión autorizada y revise la configuración del agente."
        elif estado == 413:
            motivo, texto = "peticion_demasiado_grande", "La petición supera el tamaño admitido por Anthropic. Inicie una conversación nueva con menos contexto."
        elif estado == 529:
            motivo, texto = "sobrecarga", "Anthropic está sobrecargado. Espere e inténtelo de nuevo."
        else:
            motivo, texto = "error_del_servicio", "Anthropic devolvió un error del servicio. Inténtelo más tarde; si persiste, revise el estado del proveedor."
    return motivo, texto + " El programa sigue disponible en modo manual."
