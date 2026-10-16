# Evidencia del ciclo C3/C4-2

Ejecuciones propias en `D:\zapata-codex`, 2026-10-16, rama `codex/tarea`.
Los resultados históricos del ciclo anterior no sustituyen estas ejecuciones.

| Comprobación | Comando real / directorio | Resultado |
|---|---|---|
| Python final | raíz: `py -3 -B -m pytest -q --tb=short --junitxml=docs/analisis/c3_c4_ciclo2/python.xml` | **2500 pasan, 2 omisiones, 0 fallos, 536,15 s**, salida 0 |
| Dirigidas | raíz: `py -3 -B -m pytest -q tests/test_column_transfer.py tests/test_column_transfer_adapter.py tests/test_column_transfer_hooks.py tests/test_beam_layout.py tests/test_beam_layout_axial_shear.py tests/freeze tests/test_connected_search_budget.py --tb=short --junitxml=docs/analisis/c3_c4_ciclo2/dirigidas.xml` | **386 pasan, 2 omisiones, 0 fallos, 27,92 s**, salida 0 |
| UI | `ui`: `npm run test` | **47 pasan**, 9 archivos, 142,70 s, salida 0 |
| Node | raíz: `node --test tests/ui_api_error.test.mjs` | **5 pasan**, 0 fallos, 499,862 ms, salida 0 |
| Tipos | `ui`: `npx tsc --noEmit -p .` | salida 0 |
| Build | `ui`, NODE_OPTIONS=--max-old-space-size=4096: `npm run build` | salida 0, 47,08 s; aviso de chunk three 683,67 kB |
| Lint | `ui`: `npm run lint` | salida 0 |
| Capturas/oráculo | raíz: `py -3 -B docs/analisis/c3_c4_ciclo2/reproducir.py` | salida 0, tres tipologías asociadas, rechazos y dos ampliaciones locales; cinco comparaciones literales |
| Impacto legado aislado | raíz: `py -3 -B docs/analisis/c3_c4_ciclo2/impacto_minimo.py` | 48 casos comparados, 18 casos/36 claves intermedias diferentes; **no aplicado** |

Logs: `python.txt/xml`, `dirigidas.txt/xml`, `ui_test.txt`, `node.txt`, `types.txt`,
`build.txt`, `lint.txt` y `ui_exit_codes.json`. Los logs se conservan literalmente.
Los recuentos se extraen del XML en `resultados.json` al finalizar.
Las dos omisiones son las regeneraciones desactivadas de baseline aislada y
conectada; no se habilitó FREEZE_REGEN. Las comparaciones de las tres tipologías
sí se ejecutan. Las pruebas nuevas no se suman otra vez a los totales de la suite.

Son **71 casos nuevos** en tres archivos: 40 asociación, 18 ganchos y 13 cortante
comercial. El antiguo caso parametrizado Pu=+100 que esperaba cortante pendiente
se sustituye por casos independientes de compresión; Pu negativo conserva su
regresión. Hay 70 casos netos adicionales respecto de la suite de 2430 del ciclo
anterior. La prueba previa de gancho sin detalle conserva NO VERIFICADO, pero ahora
lo atribuye a datos faltantes; traslapes/dispositivos conservan TBD-C14.

## Ejecuciones parciales y correcciones de desarrollo

`python_interrumpida.*` y `python_interrumpida2.*` son intentos parciales detenidos
explícitamente para incorporar las guardas de campos desconocidos y clasificación
de múltiples apoyos. Sus XML contienen un error interno derivado de la interrupción;
**no son ejecuciones completas ni se usan como evidencia de suite correcta**.
La validación final es únicamente `python.*` sobre el código del manifiesto final.

Dos esperados nuevos se corrigieron durante el desarrollo: el estribo de mayor
diámetro cambia d, y el HTML escapa el signo menor. No se amplió tolerancia ni se
modificó el motor para acomodar un esperado equivocado. Un caso de prueba con
h=1,2 m no produjo alternativa aceptada; el caso controlado final usa h=0,8 m y
comprueba primero el diseño real. No representa una obra ni fuerza un PASS global.

## Reconstrucción, incertidumbre y rendimiento

[Contrato y ejemplos reales](../../contratos/c3_c4_ciclo2/README.md).
`reproducir.py` usa FastAPI TestClient con el motor real, sin mock numérico, y
factorías de datos de pruebas. Los esperados de `oraculo.json` usan expresiones
literales y catálogo nominal, no funciones productivas para el cálculo esperado.
Rel/abs 1e-10 solo por redondeo aritmético. En el estudio legado, el área esperada
se obtiene de la raíz cuadrática independiente; solo se sustituye una referencia
de función en memoria y se restaura con finally. No escribe código ni referencias.

`tiempos_api.json` registra contexto y check asociados para los ejemplos de una
geometría. No es un benchmark antes/después. Las rutas nuevas reconstruyen la
búsqueda desde la petición; conectada reutiliza su caché existente. Una búsqueda
grande de aislada/combinada puede repetirse al pedir contexto/check/report: una
caché acotada por petición/versionado es mejora futura, no una mejora ya medida.
El generador conectado y sus límites permanecen sin cambios y tienen regresión.

No se declara inspección nueva en navegador/impresión ni UI C3/C4 completa.
Las 47 pruebas UI son de la interfaz existente. Los contratos nuevos incluyen
HTML real y coherencia motor/API/traza/memoria; sus consumidores quedan para Claude.

## Integridad

`codigo_validado_sha256.json` contiene los 13 archivos de motor/API/pruebas de esta
fase. Se contrastan antes del commit. `integridad.json` conserva HEAD al capturar,
main, referencia externa de Claude y estas referencias SHA-256:

- baseline.json: `3e5b4c38b09d513ca47dabc8124bd85c921cc980c8a766879ff7e62346ecd270`.
- baseline_connected.json: `9ac23c21466772ac8f3988084493afd010f69f7beae518bc4d5a01d9baff9a8e`.
- reference_pre_5a_non_beam.json: `89f4f228d1c8fe6a0687e1292143b6d93a2613967c6e0c55f5c30b28d63fbbe7`.

Normativa designada (propuesta E.060 2019):
`bc4adcb2fc7199ef32de907271f1438381dd5f59cc0aead2a062c66a9957ac38`.
Sin cambios en tests/freeze, solvers históricos, C1/H2, generador conectado,
ui/src, dependencias ni contrato compartido. Los archivos generados que se
registran son evidencia deliberada; no se conservan compilados ni renders temporales.
