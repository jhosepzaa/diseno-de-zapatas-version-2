# Pestaña 04 · Agente · 2026-10-31

Pedido de la sesión de planta (C3): montar `ui/src/agente/PanelAgente.tsx` en la interfaz. El
proyectista lo puso después de la fase 7. Es un montaje de interfaz y no cambia el motor ni la
API.

## Qué hay

- **Pestaña 04 «Agente»** (`ui/src/components/PestanaAgente.tsx`). Monta el panel con su
  contrato, `<PanelAgente proyecto={v2} onProyecto={…} />`.
- **El proyecto que recibe** es el archivo v2 del borrador (`proyectoV2`). Si faltan lote, qa,
  γ, Df, f'c o fy, la pestaña lo dice y no abre la sesión: el agente no completa datos.
- **Una tarjeta aceptada** devuelve el proyecto cambiado. Vuelve al borrador
  (`desdeProyectoV2`) como **un paso del historial**, y se puede deshacer.
- **Grupos, criterios, registro y plantillas**, que estas pestañas no editan, se guardan en
  `borrador.resto` y vuelven tal cual en el siguiente v2. Así no se pierde lo que el agente
  creó.
- **Antes de activarlo,** el panel dice qué datos salen hacia la API de Anthropic.
- **Sin clave** (`ANTHROPIC_API_KEY` en el servidor), lo dice y el programa sigue en modo
  manual.

## Pruebas

- `ui/src/lib/proyectoPlanta.test.ts`: ida y vuelta v2 → borrador → v2 con grupos y registro.
- Comprobado en el navegador: la pestaña sin clave muestra el aviso de privacidad y el de
  falta de clave, y la consola queda sin errores.
- La conversación real con el agente espera la clave del proyectista (C4,
  `docs/c4_evaluacion_agente.md`).
