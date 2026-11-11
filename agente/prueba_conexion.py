"""Prueba mínima con costo, solo cuando la autorice el proyectista.

py -3 -m agente.prueba_conexion
No lee archivos de proyecto ni ejecuta herramientas. Una llamada, sin reintentos de SDK.
"""

from __future__ import annotations

import os

from agente import config
from agente.bucle import definiciones
from agente.transporte import error_publico, mensaje_api, solicitar


def main(*, cliente=None) -> int:
    # Solo presencia; el valor lo utiliza la SDK al ejecutar la llamada autorizada.
    presente = "ANTHROPIC_API_KEY" in os.environ
    print(f"Clave detectada: {'sí' if presente else 'no'}")
    if not presente:
        print("Sin clave: no se llama a la API. El programa sigue en modo manual.")
        return 2
    import anthropic

    try:
        cfg = config.leer()
    except ValueError:
        print("Configuración no válida: revise AGENTE_MODELO, AGENTE_ESFUERZO y AGENTE_MAX_RONDAS.")
        return 2
    puntos = ["modelo", "output_config.effort", "herramientas strict"]
    if cfg.respaldo:
        puntos += [f"beta {config.BETA_RESPALDO}", 'fallbacks="default"']
    try:
        cliente = cliente if cliente is not None else anthropic.Anthropic(max_retries=0)
        r = solicitar(cliente, cfg, mensajes=[{"role": "user", "content": "Prueba de conexión. Responde solo OK; no uses herramientas."}],
                      sistema=[{"type": "text", "text": "Prueba técnica sin datos de proyecto."}],
                      herramientas=definiciones(), max_tokens=256)
    except (anthropic.APIConnectionError, anthropic.APIStatusError) as exc:
        motivo, aviso = error_publico(exc)
        print(f"Resultado: {motivo}. {aviso}")
        print("Modelo respondido: NO VERIFICADO (no hubo respuesta válida)")
        detalle = mensaje_api(exc)
        nombres = {'modelo': ('model', 'modelo'), 'output_config.effort': ('output_config', 'effort'),
                   'herramientas strict': ('strict', 'input_schema', 'tools'),
                   f'beta {config.BETA_RESPALDO}': ('beta', config.BETA_RESPALDO),
                   'fallbacks="default"': ('fallbacks',)}
        for punto in puntos:
            # Un rechazo global no demuestra que cada otro parámetro sea admitido.
            rechazado = motivo == "peticion_rechazada" and any(n in detalle.lower() for n in nombres[punto])
            print(f"{punto}: {'rechazado según el mensaje API' if rechazado else 'NO VERIFICADO (petición sin respuesta válida)'}")
        print(f"Mensaje API (redactado): {detalle}")
        return 1
    print(f"Modelo respondido: {r.model}")
    for punto in puntos:
        print(f"{punto}: aceptado por la API")
    if not cfg.respaldo:
        print("Beta de respaldo y fallbacks: no enviados (AGENTE_RESPALDO=0)")
    print(f"Fin: {r.stop_reason}; esta prueba no evalúa el criterio del agente ni activa herramientas.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
