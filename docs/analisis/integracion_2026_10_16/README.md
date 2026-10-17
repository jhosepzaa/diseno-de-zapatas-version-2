# CIMA integrado — evidencia del 16/17 de octubre de 2026

Código final: `ea2016e0b73e8420089446bc5ba635baf6482725`, rama `codex/tarea`. Merge: `8db284c0bd2f5ae244f98af34b2d6f7cfa3f85c3`. Las cifras de ejecuciones previas no sustituyen las de esta carpeta. `resultados.json` y los XML/JSON originales fijan los recuentos finales; `codigo_validado_sha256.json` identifica código y build usados.

## Ejecuciones finales

| Comprobación | Resultado real |
|---|---|
| Suite completa Python final | **2521 aprobadas, 2 omitidas**, 0 fallos; 712,62 s |
| Freeze + regresiones C1/H2/estática/punzonamiento | **309 aprobadas, 2 omitidas**, 0 fallos |
| API y contratos, selección posterior al merge/R1 | **176 aprobadas**, 0 fallos; incluidas también en la suite completa final |
| UI unitaria | **86 aprobadas**, 14 archivos; 50,54 s, un worker |
| Node, normalización de errores | **5 aprobadas**, 0 fallos |
| Navegador real final | **21 aprobadas**, 0 fallos, 0 omitidas, 0 reintentos inestables; 538,972 s |
| TypeScript, build y lint | Aprobados; aviso de tamaño de three conservado |
| Auditoría npm | 0 vulnerabilidades conocidas en el informe conservado |
| Auditoría exacta C1/H2/historial | Aprobada; 12/338/49 claves conforme a autorizaciones |

Comandos desde la raíz salvo indicación contraria:

```powershell
py -3 -B -m pytest -q --junitxml=docs/analisis/integracion_2026_10_16/python.xml
py -3 -B -m pytest -q tests/freeze tests/test_connected_beam_statics_phase5a.py tests/test_punching_failure_cause_phase5b.py tests/test_c1_cortante_reconstruccion.py tests/test_conciliacion_c1_h2_2026_10_15.py --junitxml=docs/analisis/integracion_2026_10_16/freeze.xml
py -3 -B -m pytest -q tests -k 'api or contrato' --junitxml=docs/analisis/integracion_2026_10_16/api_contratos.xml
node --test tests/ui_api_error.test.mjs
npm --prefix ui test -- --maxWorkers=1
npm --prefix ui run lint
ui/node_modules/.bin/tsc.cmd --noEmit -p ui
$env:NODE_OPTIONS='--max-old-space-size=4096'
npm --prefix ui run build
npm --prefix ui audit --json
```

La suite completa se repite después del parche final de CSS de Claude (añade una prueba Python). Las selecciones de freeze/API se ejecutaron después del merge y R1; sus pruebas también están incluidas en la suite completa final. El build corresponde al App corregido; el parche posterior de CSS vive en el servidor de informes y no altera el bundle. Lint/tipos se ejecutaron sobre el commit final. El timeout de Vitest conserva su valor original; el ejecutor queda limitado a un worker.

## Navegador real

Instancia propia `127.0.0.1:8026`, API FastAPI y archivos reales de `ui/dist`; Chrome instalado. Sin mocks ni reutilización de servidores de otros puertos. Bloqueador de ventanas activo. Desde `ui/`:

```powershell
$env:E2E_BASE_URL='http://127.0.0.1:8026'
$env:E2E_API_URL='http://127.0.0.1:8026'
$env:E2E_CHANNEL='chrome'
$env:E2E_REPORT_DIR='../docs/analisis/integracion_2026_10_16'
npm run test:e2e -- --max-failures=1
```

Los 21 casos abarcan C3 local/C4, asociación real por las tres tipologías, cuatro memorias A4, traza/móvil de las cuatro capacidades, rechazo visible de aislada, metrados, documentación/propuesta confirmada y cálculo/comparación/memoria por alternativa. `e2e.json/xml/txt` contienen cada resultado y duración. `api_servidor_cierre.txt` conserva las respuestas de la instancia probada. Los estados locales FAIL/NO VERIFICADO de los ejemplos C3 se comprueban expresamente: no se ocultan para pasar la prueba de asociación.

Las comprobaciones de consola excluyen únicamente el HTTP 422 esperado del caso inválido, que sí comprueba excepciones JS y mensaje visible. No se informa ese rechazo esperado como error interno. Adaptación: 390 y 768 px sin desborde horizontal del documento. La impresión exige cero desbordes a 718 px y ninguna palabra partida en cabeceras/estados. Son criterios visuales; no se modifican tolerancias estructurales.

Artefactos regenerables (HTML/PDF/capturas) en `ui/e2e/salida/`, ignorados por Git. `pdf_integridad.json` conserva el recuento de páginas A4 y la presencia de entradas; `inspeccionar_impresion.py` lo reproduce con pypdf/Poppler. Esta QA comprueba lectura y presencia, no certifica el cálculo. Las capturas `impresion_conectada_antes.png`/`despues.png` documentan el ajuste intermedio; `impresion_conectada_final.png` corresponde al CSS definitivo.

## Ingeniería protegida y procedencia

```powershell
py -3 -B docs/analisis/integracion_2026_10_16/auditar_referencias.py
py -3 -B docs/analisis/integracion_2026_10_16/inspeccionar_impresion.py
py -3 -B docs/analisis/integracion_2026_10_16/capturar_cierre.py
```

`auditoria_baselines.json`: 12 claves C1, 338 H2 y 49 dispensas históricas exactas; SHA conservados y ningún cambio ajeno. `origen_claude.json`, `claude_pendiente.diff`, `copia_claude_integrada.json` y `parche_impresion_claude_final.json` identifican commits, copia autorizada y parche posterior de impresión. `r1_antes.json`/`r1_casos_peticion.json` documentan el error original y su petición. `r1_combinada_fixture_claude.json` reproduce el caso de la nota posterior de Claude: 1764 no resueltas con motivo explícito; no es una respuesta sin explicación.

`archivos_modificados.txt` enumera el diff del producto desde el origen Codex; `commits_incorporados.txt` lista commits locales incorporados. `cierre_integridad.json` registra main, rama/commit de código, entorno, observación final de Claude y referencias. Los commits posteriores de documentación no alteran ese código.

## Intentos anteriores conservados

- `*_premerge.*`: solo Codex antes de incorporar Claude (2502 Python + 2 omisiones; 54 UI). No validan el conjunto.
- `antes_correccion_clave_e2e.*`: 17 aprobadas/3 fallidas por la copia del id visible del apoyo; corregida y protegida con prueba de identidad.
- `antes_alerta_visible_e2e.*`: intento detenido por el error oculto tras el dock cerrado; no es una pasada completa.
- `alerta_antes_fin_build.txt`: prueba iniciada por error antes de acabar el build, todavía con bundle anterior; se conserva. `alerta_dirigida.txt` y su subcarpeta contienen la repetición correcta después del build (1 aprobada).
- `ui_dos_workers_timeout.txt`, `antes_correcciones_finales_test.txt` y otros `antes_*`: timeouts de interacción bajo carga. No se ampliaron timeouts ni se retiraron aserciones; la ejecución final es serial.
- `e2e_reinicio_interrumpida.txt`: servidor no disponible durante reinicio, intento interrumpido.
- `previo_dependencias_*`, `actualizar_*`, `npm_audit_intermedio.json`: instalación/auditoría anteriores a las herramientas corregidas. El informe vigente es `npm_audit.json`.
- `antes_*_python.*`: suites completas sobre estados anteriores del candidato; sirven de historial, no se suman al recuento final.
- `entorno_codigo_python.json`: captura intermedia antigua, identificada con su propio commit; la captura de cierre vigente es `cierre_integridad.json`.

No hay push/publicación. Los análisis de Claude permanecen en su checkout; las copias aquí no los eliminan ni modifican. El candidato y sus límites se describen en `docs/integracion_cima_2026_10_16.md`.
