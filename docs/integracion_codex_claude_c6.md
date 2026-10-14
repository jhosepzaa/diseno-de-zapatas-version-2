# C6 — Candidato preparado para integración secuencial

2026-10-13. Preparación y revisión de solo lectura; **no se ha realizado merge**.
El encargo original del usuario lo prohíbe expresamente. La integración final
necesita otro encargo que autorice esa operación.

## Estados contrastados

- Codex: `D:\zapata-codex`, `codex/tarea`, origen `b39b320`; motor/API/contratos
  terminados con C1, H2 y D9 aprobados. Acta: `acta_codex_primer_entregable.md`.
- Claude: `D:\zapata-claude`, `claude/tarea`, HEAD **5c7cf75**, árbol limpio al
  revisar. Commits **f28d478** y **5c7cf75**: interfaz integral y pruebas/lint.
  44 archivos cambiados frente al origen. No se modificó su worktree.

Se leyeron sus rutas, interfaz integral y `contratos_ui_codex.md`. Coinciden en
el recorrido de aceptación, la separación motor/API/UI, petición calculada frente
a formulario editado, identidad de alternativa y estados fieles al motor.

## Respuesta a las necesidades UI-D

| Id | Estado en Codex | Consumo pendiente al integrar |
|---|---|---|
| D1 | `status_label` en top y table de aislada; fuente `vocabulary.status_label` | Usar el campo recibido y actualizar fixtures/tests de UI |
| D2 | `top[].trace` en combinada, sin traza por comparison | Conectar `fuenteTraza` de App a la alternativa elegida; su rama todavía remite solo al HTML |
| D3 | Catálogo: C11 abierto; C1 por declaración y C4 por rechazo explicados | Actualizar captura del catálogo |
| D4 | Titular y descripción C1 corregidos; cuenta de NO VERIFICADAS/observaciones | Mostrar el texto actual del motor |
| D7 | Tipos TS de posición/estado de combinada propagados | Retirar ampliaciones locales redundantes si procede |
| D8 | C1 y H2 resueltos, congelados con autorización y regresión completa | Mostrar aprovechamiento gobernante H2 y nuevas muestras |
| D9 | A aprobada; cinco datos y bloques obligatorios | Rechazar archivos incompletos, conservar el error y su campo |
| D10 | 422 de rewrite incluye lista y ruta `[body,request,...]` | Normalizador ya compatible |
| D11 | Todos los clientes API usan `errorDeRespuesta` | Mismo helper de Claude, copia idéntica |
| D6 | Viga sigue como módulo auxiliar; no nueva tipología | Mantener su separación en inicio |
| D5 | Recientes/archivo existentes; no nuevos servicios de persistencia | No bloquea este hito |

El ejemplo de combinada del Top-1 contiene 15 entradas de traza. JSON UTF-8 compacto:
5 041 bytes sin ese campo y 29 604 con él; solo se entrega en Top-N, no por cada fila.
Contrato completo exportado: `contratos/openapi_primer_entregable.json` (162 587 bytes).

## Archivos compartidos y conciliación concreta

- `ui/src/lib/errores.ts`: SHA-256 idéntico en ambas ramas:
  `268db5e4ad721f1450b3d581323f98eefb6ad46528d3555f067a9e7e8de9e663`.
  No mantener dos normalizadores.
- `AlternativeDetailView.tsx` y `CombinedResultsView.tsx`: Codex cambia el ratio
  mostrado y su título; Claude añade lazy/Suspense. Son cambios distintos, que
  deben conservarse juntos, sin elegir una versión completa del archivo.
- `InputPanel.tsx`: Codex corrige las ayudas de borde/esquina y usa la nota de
  recubrimiento de `/api/reference`. El archivo en el HEAD revisado de Claude
  mantiene esas ayudas antiguas: conservar la corrección al integrar.
- `project.ts`: Codex conserva `ErrorDeApi` al rechazar apertura, con campo y HTTP.
  Aplicar esa adaptación sobre el manejo de proyectos de la interfaz integrada.
- `api.ts`: Claude lo reservó; contiene los tipos aditivos y el cliente actual de Codex.
- `docs/estado_proyecto.md`: conservar las filas de ambos y reflejar el estado final.

## Secuencia después de autorizar integración

1. Registrar/revisar el candidato de Codex y los dos commits de Claude; trabajar
   en una rama/checkout de integración, conservando independientes sus worktrees.
2. Integrar los cambios de UI de Claude y las conciliaciones anteriores, sin
   cambios de ingeniería. Consumir D1/D2/H2/D9; no deducir estados ni ecuaciones.
3. Regenerar sus fixtures desde la API real con `ui/scripts/capturar_fixtures.py`;
   revisar cada nueva expectativa de presentación y ejecutar tests/lint/tipos/build.
4. Ejecutar recorrido visual servido desde `ui/dist`: tres ejemplos, viga,
   conversión, apertura/reapertura, alternativa distinta, traza/memoria del mismo id,
   D9 y NO VERIFICADO. Comprobar también que editar el formulario no cambia la
   petición usada por la memoria del cálculo ya efectuado.
5. Regresión y freeze, hashes iguales, guía/manual de la interfaz final y acta de
   entrega integrada. La publicación sigue fuera del encargo.

Esta revisión no afirma que el consumidor de Claude haya incorporado los nuevos
campos, ni que su UI haya pasado con el motor actual. Eso debe comprobarse después
de integrar y recalcular sus capturas.
