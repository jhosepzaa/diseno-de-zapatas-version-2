# Handoff propuesto para Claude — primer entregable

2026-10-13. Este documento es material de coordinación; no presupone lectura,
aceptación ni integración en el worktree independiente de Claude.

## Disponible en la rama Codex

- Ruta propia: `docs/ruta_codex_primer_entregable.md`.
- Auditoría y matriz de contratos: `docs/auditoria_arquitectura_contratos_2026_10_13.md`.
- C1 aprobado y cerrado: `docs/decision_c1_cortante_longitudinal.md`.
- Ejemplos en formato de proyecto existente y respuestas de API:
  `docs/contratos/ejemplos/`, instrucciones en `docs/contratos/README.md`.
- Pruebas del recorrido de transporte: `tests/test_contratos_primer_entregable.py`.
- H1 conserva su lectura literal: `docs/h1_unidades_y_cuantia_minima.md`.
- H2 y su freeze dirigido/dispensas están aprobados y aplicados:
  `docs/decision_h2_punzonamiento_centroides.md`.
- D9 A exige cinco datos técnicos explícitos: `docs/decision_d9_datos_tecnicos_omitidos.md`.
- Contratos aditivos, conciliaciones y consumidores pendientes:
  `docs/integracion_codex_claude_c6.md`; OpenAPI en `docs/contratos/`.

La regresión completa final pasó: **2292 pruebas, 2 omisiones de regeneración, 0 fallos**.
El freeze suma las 12 claves C1 y las 338 claves H2 expresamente aprobadas.
La referencia histórica no cambia; 49 claves H2 se comprueban por caso contra
valores aprobados. Acta: `docs/acta_codex_primer_entregable.md`.

## Qué necesita acordarse al comparar ambos flujos

1. Recorrido común: abrir/crear → tipología → datos/unidades → analizar → comparar
   → seleccionar → detalle/memoria → guardar/reabrir.
2. Qué vistas necesitan detalle JSON por alternativa y cuáles pueden usar la memoria
   HTML existente. No reutilizar la escena/traza de la primera fila para otra.
3. Qué campos de geometría/armado ya entrega el motor. El visor no inventa posiciones
   de barras ni fórmulas para completar DTO faltantes.
4. Presentación de NO VERIFICADO, observaciones, errores de campo y causas de rechazo.
   Aceptación, ranking y Pareto no equivalen a conformidad.
5. Un autor por etapa para `ui/src/lib/api.ts`, guardado/unidades, contratos de API,
   catálogo y documentos compartidos. Codex ya tiene cambios descriptivos en API
   y `ui/src/lib/api.ts`; revisar ese diff antes de modificar los mismos archivos.

Codex también propagó mecánicamente `governing_ratio`/`punching_governing_ratio` a
`AlternativeDetailView.tsx` y `CombinedResultsView.tsx` para mostrar el aprovechamiento
que determina el estado. Los campos antiguos conservan el cortante directo; no
recalcular transferencia en UI. Estos dos archivos necesitan integración secuencial
si Claude los toca.

Codex se concentra en motor/API/integridad. Se revisaron de solo lectura la ruta
y los commits `f28d478`/`5c7cf75` de Claude: el reparto propuesto coincide y sus
peticiones UI-D están contrastadas en el paquete C6. Los cambios de un worktree no están disponibles
automáticamente en el otro. No se ha realizado merge, publicación ni modificación
de `D:\zapata-claude`.

## Demostración de integración preparada

Los tres proyectos reciben HTTP 200. Las pruebas verifican DTO de respuesta,
apertura por `/api/units/rewrite`, conversión, geometría/estado, escena/id, traza
con `(scope,id)`, memoria por alternativa, id inexistente y exclusión de modos de
cargas. La conectada de demostración conserva NO VERIFICADO sin declaración de
rigidez: debe verse así en pantalla aunque sobreviva al barrido y esté en Pareto.

Los ejemplos ya se recalcularon con H2 y su freeze está aprobado/aplicado. La aceptación visual del
primer entregable requiere además ejecutar ese recorrido en la UI integrada;
las pruebas de API no se presentan como validación del navegador.

El helper `errores.ts` de Claude se copió idéntico y todos los clientes de `api.ts`
lo usan. `project.ts` conserva su error estructurado. `InputPanel.tsx` corrige
solo ayudas de alcance/recubrimiento. Estos archivos se concilian en secuencia;
no reemplazar componentes completos y perder cambios independientes.
