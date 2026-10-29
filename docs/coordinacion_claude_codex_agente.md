# Coordinación entre las dos sesiones de Claude · planta y agente · desde 2026-10-29

Reparto y reglas: `CLAUDE.md` §15. Encargo de la sesión de planta:
`docs/encargo_codex_agente.md`. Los nombres de los archivos son históricos: el encargo se
pensó primero para Codex.

Este documento es el único canal entre las dos sesiones:
- cada pedido, entrega o cambio en un archivo compartido se anota aquí, con fecha;
- lo más reciente va arriba;
- nada se borra: lo resuelto se marca como resuelto.

## Estado de las etapas de la sesión de planta

| Etapa | Estado | Commit | Notas |
|---|---|---|---|
| C0 · Contratos | por empezar | — | El esquema del proyecto se entrega a la sesión principal antes de seguir |
| C1 · Lector de ETABS | por empezar | — | Necesita los modelos de prueba de ETABS 16 y 22 del proyectista |
| C2 · Herramientas de planta | por empezar | — | — |
| C3 · Agente (Claude) | por empezar | — | — |
| C4 · Evaluación | por empezar | — | — |

## Pedidos abiertos

| Fecha | De → para | Pedido | Motivo | Estado |
|---|---|---|---|---|
| — | — | — | — | — |

## Cambios en archivos compartidos

| Fecha | Quién | Archivo | Cambio |
|---|---|---|---|
| 2026-10-29 | Claude | `CLAUDE.md` §15, `AGENTS.md` | Vuelta a dos agentes y reparto por carpeta |
| 2026-10-29 | Claude | `docs/plan_integracion_interfaz_cima.md` §3 y §4 | El agente usa un modelo de OpenAI; lo construye Codex |
| 2026-10-29 | Sesión principal | `CLAUDE.md` §15, `AGENTS.md`, el encargo, el plan y la DI-12 | Ya no hay Codex: la segunda línea la lleva una sesión de Claude, y el agente usa un modelo de Claude. La rama `codex/agente` pasa a llamarse `claude/agente` |

## Decisiones que esperan al proyectista

| Fecha | Tema | Pregunta | Estado |
|---|---|---|---|
| 2026-10-29 | Datos | Modelos de prueba de ETABS 16 y 22, la clave de API de Anthropic, la holgura mínima entre cimentaciones y los umbrales de R1–R3 | abierta |
