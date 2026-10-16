# Evidencia de ejecución C3/C4

Ejecuciones propias del 15–16-10-2026 en `D:\zapata-codex`, rama `codex/tarea`.
No se reutilizan como validación los recuentos de ciclos anteriores.
La suite final corresponde al código con la guarda explícita de detalle sísmico.

| Ejecución | Comando real / directorio | Resultado | Evidencia |
|---|---|---|---|
| Python final | raíz: `py -3 -B -m pytest -q --tb=short --junitxml=docs/analisis/c3_c4/python.xml` | **2430 pasan, 2 omisiones, 0 fallos, 304,33 s**, salida 0 | `python.txt`, `python.xml` |
| Dirigidas C3/C4, freeze y presupuesto conectado | raíz: `py -3 -B -m pytest -q tests/test_column_transfer.py tests/test_beam_layout.py tests/freeze tests/test_connected_search_budget.py --tb=short --junitxml=docs/analisis/c3_c4/dirigidas.xml` | **316 pasan, 2 omisiones, 0 fallos, 2,30 s** | `dirigidas.txt`, `dirigidas.xml` |
| UI | `ui`: `npm run test` | **47 pasan, 9 archivos, 50,92 s** | `ui_test.txt` |
| Cliente Node | raíz: `node --test tests/ui_api_error.test.mjs` | **5 pasan, 0 fallos, 1,768 s** | `node.txt` |
| TypeScript | `ui`: `npx tsc --noEmit -p .` | salida 0 | `types.txt`, `ui_exit_codes.json` |
| Build | `ui`, `NODE_OPTIONS=--max-old-space-size=4096`: `npm run build` | salida 0; 17,75 s; aviso de chunk three 683,67 kB | `build.txt`, `ui_exit_codes.json` |
| Lint UI | `ui`: `npm run lint` | salida 0 | `lint.txt`, `ui_exit_codes.json` |
| API/oráculo | raíz: `py -3 -B docs/analisis/c3_c4/reproducir.py` | 5 capturas reales, un 422, 13 comparaciones correctas; salida 0 | `oraculo.json`, [contratos](../../contratos/c3_c4/README.md) |

Las dos omisiones son únicamente las pruebas de **regeneración desactivada** de
baseline aislado y conectado (`test_regenerar_linea_base`). No se habilitó
`FREEZE_REGEN`. Los tests de comparación sí se ejecutan; la suite completa cubre
las tres tipologías, API/contratos y regresiones históricas.
Los recuentos se extrajeron del XML: [resultados.json](resultados.json).
92 casos nuevos (65 C3 + 27 C4) forman parte de esas suites; no se suman otra vez
a los totales para inflar el resultado.

`python_pre_cierre.*` conserva la ejecución previa de esta misma misión:
2429 correctas, 2 omisiones, 263,88 s. Le faltaba el último caso/guarda de detalle
sísmico. Queda como historia de ejecución y **no** se usa como resultado final.
La diferencia 2430−2429 es una prueba nueva, no una omitida que se hizo pasar.
La UI no cambió después de sus comprobaciones, por lo que sus ejecuciones siguen
correspondiendo a los archivos finales.

## Reproducción y oráculo

[reproducir.py](reproducir.py) llama a FastAPI TestClient con el motor real, genera
entrada/salida/HTML y OpenAPI; no modifica baselines. Reutiliza únicamente las
factorías de datos de los tests. El esperado numérico usa expresiones manuales
y compatibilidad de deformaciones independiente (sin llamar helpers productivos
bajo prueba). Hipótesis, ecuaciones y fuente en [acta](../../c3_c4_2026_10_15.md).
Tolerancia de los nuevos casos: rel 1e-9, abs 1e-10, por redondeo aritmético.
El máximo error absoluto observado en las 13 comparaciones es del orden de 1e-13.
Las dos pruebas de mutación cambian funciones solo en memoria y las restauran;
se comprueba que el oráculo detecta la alteración.

[Capturas y contrato](../../contratos/c3_c4/README.md). Las memorias guardadas son
HTML real de los endpoints. Se verifican datos, estados, ecuaciones y escape;
no se afirma haber inspeccionado el navegador ni la impresión de esas memorias.
No existe aún UI C3/C4. Las pruebas UI anteriores son regresión de la interfaz
existente y no sustituyen las pruebas futuras de los nuevos consumidores.

## Integridad

`codigo_validado_sha256.json` identifica los tres archivos numéricos del motor
nuevos. Se verificaron de nuevo al reanudar y se conservaron durante la suite final.
`integridad.json` conserva HEAD al capturar, main y estos hashes SHA-256:

- `baseline.json`: `3e5b4c38b09d513ca47dabc8124bd85c921cc980c8a766879ff7e62346ecd270`.
- `baseline_connected.json`: `9ac23c21466772ac8f3988084493afd010f69f7beae518bc4d5a01d9baff9a8e`.
- `reference_pre_5a_non_beam.json`: `89f4f228d1c8fe6a0687e1292143b6d93a2613967c6e0c55f5c30b28d63fbbe7`.

La comparación contra HEAD inicial no encuentra cambios en `tests/freeze`,
`connected_generator.py`, `beam_diagram.py`, `connecting_beam.py`,
`beam_flexure.py`, `axial_flexure.py` ni `ui/src`. No cambian estados de aceptación,
solvers previos, tolerancias ni dependencias. El único cambio existente productivo
es el registro del router en `api/server.py`.
Los registros generados se conservan deliberadamente como evidencia revisable;
no se incluyen compilados, temporales ni renders auxiliares del PDF.

Cierre funcional: `4cb8c82b35a9d5c787568e24a98f06c28e3ad9c1`. Tras la suite
solo se quitaron dos líneas vacías al final de `mechanism.py`; se comprobó
igualdad de AST antes/después. No se cambió comportamiento ni código numérico.
