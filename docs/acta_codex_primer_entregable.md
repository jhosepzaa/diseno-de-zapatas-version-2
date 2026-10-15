# Acta técnica del candidato Codex — primer entregable

> Registro histórico del 13-10. El único merge local autorizado el 14-10 es
> `69c37e5`; sus pruebas nuevas y límites están en
> [acta_integracion_cima_2026_10_14.md](acta_integracion_cima_2026_10_14.md).
> Las referencias a C6 pendiente describen la situación anterior.

2026-10-13. **Motor/API y contratos listos para integrar; entrega visual integrada
pendiente de C6.** Rama `codex/tarea`, worktree `D:\zapata-codex`, origen
`b39b320483903fe64b97ed0fee5ed6818dd97df3`. No se realizó merge ni publicación.

## Resultado entregado

Se conserva la arquitectura `engine → api → ui` y los tres motores existentes.
El candidato permite diseñar por las API de aislada, combinada y conectada,
comparar alternativas, conservar la petición y sus unidades, consultar traza y
pedir la memoria por identidad. La viga mantiene su módulo auxiliar existente.
Se entregan tres proyectos sintéticos completos y respuestas reales en
`contratos/ejemplos/`, y OpenAPI exportado en
`contratos/openapi_primer_entregable.json`.

Cambios de ingeniería/contrato aprobados en esta conversación:

| Decisión | Resultado y evidencia |
|---|---|
| C1 A | Cortante longitudinal en secciones críticas conservado, concreto solo; reconstrucción independiente de 540 geometrías y Aragón. Freeze dirigido de 12 claves K1–K4 |
| H2 A + freeze A | Momento del cuerpo libre local respecto del centroide resistente, con el mismo campo de presión; envolvente de factorizadas y aprovechamiento gobernante transportado. 10 pruebas independientes y 3 mutaciones detectadas. Freeze de 29 casos/338 claves y 49 dispensas exactas por caso |
| D9 A | Bloques de suelo/materiales y cinco datos técnicos explícitos en las cuatro peticiones, memorias y apertura. 422 con campo si faltan; 88 pruebas y respuestas completas equivalentes |

H1 mantiene la comparación literal del fy convertido; sigue documentado como
interpretación abierta en `h1_unidades_y_cuantia_minima.md`. No se aplicó ninguna
equivalencia de grado, cambio de fórmula o actualización de baseline por H1.

## Adaptaciones de transporte y presentación

- Aislada: `status_label` en Top-N y tabla, proveniente del vocabulario único.
- Combinada: `top[].trace` de cada alternativa, reutilizando el traductor común;
  `(scope,id)` coincide con la memoria del mismo id. La comparación sigue compacta.
- H2: `punching_governing_ratio`/`governing_ratio` aditivos; los ratios anteriores
  conservan cortante directo. Traza, memoria y vistas muestran el gobernante.
- Catálogo y titular conectados distinguen C1 por declaración, C4 por rechazo y
  C11 abierto; describen la evaluación requerida sin afirmar ausencia de norma.
- Errores API: se conserva mensaje/campo para texto, objeto y lista. Se reutiliza
  el normalizador de Claude, idéntico por hash. Al abrir un proyecto no se pierde
  `ErrorDeApi`. Las ayudas de borde y recubrimiento del formulario se actualizaron.

No se añadieron dependencias al frontend ni ecuaciones al transporte/UI. Las
dependencias instaladas corresponden al lockfile existente; los tests Node usan
Node y esbuild ya incluido por Vite. Los tests/lint de Claude siguen en su rama.

## Validación comprobada

| Comando/comprobación | Resultado |
|---|---|
| `py -3 -B -m pytest -q --tb=short` | **2292 pasan, 2 omisiones, 0 fallos**, 457,07 s |
| `py -3 -B -m pytest -q tests/freeze tests/test_connected_beam_statics_phase5a.py tests/test_punching_failure_cause_phase5b.py --tb=short` | 300 pasan, 2 omisiones, después de freeze H2 |
| `py -3 -B -m pytest -q tests/test_d9_datos_tecnicos_explicitados.py tests/test_contratos_primer_entregable.py --tb=short` | 106 pasan; D9 88 + contratos 18 |
| `node --experimental-strip-types --test tests/ui_api_error.test.mjs` | 5 pasan, incluido error por campo al abrir proyecto |
| `$env:NODE_OPTIONS='--max-old-space-size=4096'; npm --prefix ui run build` | TypeScript y Vite correctos, 662 módulos, build final 27,02 s |
| `git diff --check` | Correcto |

Las dos omisiones son los tests de regeneración de baseline, deliberadamente
desactivados sin `FREEZE_REGEN`. No son verificaciones de ingeniería omitidas.
No se cambió ninguna tolerancia. La suite incluye benchmarks, invariantes,
reconstrucciones, golden cases y freeze.

La UI conserva la advertencia de tamaño del bundle (~1,28 MB sin comprimir).
Claude tiene carga diferida en su rama; su efecto se verifica después de C6.

## Referencias y trazabilidad de la autorización

| Archivo | SHA-256 final |
|---|---|
| `tests/freeze/baseline.json` | `3e5b4c38b09d513ca47dabc8124bd85c921cc980c8a766879ff7e62346ecd270` |
| `tests/freeze/baseline_connected.json` | `9ac23c21466772ac8f3988084493afd010f69f7beae518bc4d5a01d9baff9a8e` |
| `tests/freeze/reference_pre_5a_non_beam.json` | `89f4f228d1c8fe6a0687e1292143b6d93a2613967c6e0c55f5c30b28d63fbbe7` |

Los hashes H2 coinciden con la propuesta aprobada. La referencia histórica
permanece intacta. Sus 49 claves H2 se comprueban contra valores aprobados;
ninguna otra clave histórica queda dispensada por H2. Expediente exacto:
`analisis/h2_diff_freeze.json`, hash
`4b1cc58ac626703b201b58060b907be6381f8cb82ccd148ed707c33b29a81bd6`.

Los scripts dirigidos verificaron los cambios por caso y conservaron los bytes
de casos ajenos. D9 y las adaptaciones aditivas no modificaron esas referencias.
Análisis y cierres individuales: `decision_c1_cortante_longitudinal.md`,
`decision_h2_punzonamiento_centroides.md`, `decision_d9_datos_tecnicos_omitidos.md`.

## Comprobación visual y límite concreto

Se sirvió `ui/dist` por Uvicorn en `127.0.0.1:8013`: raíz, assets y `/api/reference`
respondieron 200; se observó el formulario CIMA de aislada en el navegador. La
acción Generar alternativas produjo `/api/design` HTTP 200 en el log del servidor.

El selector de archivos no produjo un evento utilizable y el control de navegador
agotó el tiempo al leer el resultado; después dejó de estar disponible. **No se
afirma haber validado visualmente los resultados ni apertura/reapertura/memoria
en las tres tipologías.** La validación API y los tests del cliente sí están
comprobados. El servidor temporal se detiene al terminar la comprobación.

Los cambios de Claude no están incorporados. La revisión de solo lectura identifica
HEAD `5c7cf75`, árbol limpio, y las conciliaciones concretas en
`integracion_codex_claude_c6.md`. Esa etapa debe consumir campos nuevos, regenerar
sus fixtures y verificar el recorrido visual completo antes de cerrar la entrega
integrada. El encargo original del usuario dice expresamente no hacer merge.

## Arranque y próxima operación

Desde la raíz, usar el lanzador existente `Abrir programa.bat` o ejecutar
`py -3 -m uvicorn api.server:app --host 127.0.0.1 --port 8000` con `ui/dist`
compilado, y abrir `http://127.0.0.1:8000`. Guía existente: `guia_de_uso.html`.
Los ejemplos están identificados como sintéticos y declaran todos sus datos.

C0–C5 técnicos y la regresión de Codex quedan cerrados. C6 y el cierre visual
de C7 esperan el encargo de integración, sin modificar el worktree de Claude,
sin publicar y conservando los baselines aquí aprobados.
