# Integración CIMA — 2026-10-16

Integración local autorizada por el usuario para reunir Claude y Codex en `codex/tarea`. No es una versión definitiva ni una publicación.

## Origen y alcance

- Codex al empezar: `ac19f2cbc395cc80d3e4fb3f15cc6b25f5449f78`.
- Avance Codex previo al merge: `e1458aa918d106b603a07ad5d9a462a81b06ad9e` (UI C3/C4 aditiva y texto C1).
- Claude incorporado: `31b06ff956873f94f1c782e34b324d216eef018d`, con `75d5786`, `52f9dca`, `22ef0f6` y `31b06ff` desde el ancestro compartido `5c7cf75`.
- `main`: `b39b320483903fe64b97ed0fee5ed6818dd97df3`, se conserva.
- Worktree Codex limpio antes de iniciar el merge. Claude conserva archivos pendientes: excepción autorizada por el usuario para incorporar una copia revisada sin modificar su checkout. La procedencia y hashes exactos están en `analisis/integracion_2026_10_16/origen_claude.json`.

Se revisaron las actas del primer entregable y C6, el diff comprometido de Claude y la copia de sus cambios pendientes. No se aceptó una rama completa para resolver conflictos ni se descartó trabajo.

## Conflictos del merge

Solo `ui/src/App.tsx`, cuatro bloques de navegación/presentación:

1. Estado de pestañas: se conserva la sesión de detalle Codex y se añade `metrados` de Claude.
2. Lista de pestañas: se incluyen Resultados, Alternativas, Metrados, Traza y C3 / C4.
3. Rótulos: se conservan ambos rótulos nuevos.
4. Contenido: se conservan íntegros los consumidores MetradosView y DetailChecks, cada uno condicionado a su pestaña.

No hubo conflictos de cálculos, contratos API, pruebas de ingeniería ni baselines. La fusión automática de las vistas combinada/conectada se revisó: conserva el aprovechamiento gobernante H2 de Codex y añade el transporte de memorias de Claude. El contrato compartido conserva las aportaciones previas; las respuestas nuevas de Codex permanecen en documentos propios.

La incorporación posterior de la copia pendiente añadirá CSS y pruebas de impresión exclusivamente; no sustituirá el archivo completo de la memoria combinada, para conservar el texto C1 corregido en Codex.

## Validación

En preparación. Las cifras previas de Codex y Claude no sustituyen las ejecuciones posteriores sobre el conjunto final. Los resultados se registrarán en el directorio de análisis de esta integración.

## Copia pendiente autorizada

Aplicada sobre el merge `8db284c0bd2f5ae244f98af34b2d6f7cfa3f85c3`. Se incorporan CSS de impresión y sus pruebas de Python/navegador, así como las notas de coordinación capturadas. No se reemplazan completos los informes de combinada/conectada: se conservan el ratio gobernante H2, los atributos de traza, el texto C1 y la explicación vigente de §15.2.6/estados. Se conserva también el historial Codex del contrato compartido. Los demás archivos coinciden en texto con la copia; los hashes por bytes y la diferencia deliberada constan en `copia_claude_integrada.json`.

La comparación inicial que exigía igualdad total del informe conectado se detuvo porque detectó precisamente las correcciones Codex anteriores; se revisó el diff y se verificó la aplicación únicamente del CSS, conservando esas correcciones. No fue un fallo de cálculo ni se resolvió descartando contenido.
