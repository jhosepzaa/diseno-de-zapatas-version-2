# Evidencia — propuestas y detalle visible de acero, 17-10-2026

Base `a4b2f06`; código final `08a55e6717939e48e8e733d206dcb29d9fc32730`. Rama `codex/tarea`. La documentación posterior no cambia el código probado. Estado funcional y límites en `docs/armado_visual_2026_10_17.md`; guía en `docs/guia_acero_visible_2026_10_17.md`.

## Resultados finales

| Validación | Resultado | Tiempo registrado |
|---|---|---|
| Python completa | 2555 aprobadas, 2 omitidas | 388.58 s |
| Detalle nuevo (subconjunto) | 34 aprobadas | 3.14 s |
| API y contratos (subconjunto) | 178 aprobadas | 117.78 s |
| Freeze y regresiones (subconjunto) | 309 aprobadas, 2 omitidas | 6.44 s |
| UI unitaria | 91 aprobadas, 16 archivos | 28,96 s |
| Node | 5 aprobadas | 0,40 s |
| Navegador real completo | 25 aprobadas; cero fallidas, omitidas o inestables | 357.50 s |
| Tipos, lint y build UI | aprobados, código de salida 0 | logs conservados |

Las dos omisiones son regeneraciones de freeze deshabilitadas. Los subconjuntos no se suman al total Python. La extracción final no cambia archivos de aplicación UI ni dependencias; sus 91 pruebas y su build corresponden a la misma fuente UI. Lint y tipos se comprueban nuevamente tras el último cambio de pruebas. El build conserva el aviso de tamaño del paquete three. No se detectaron regresiones en las verificaciones ejecutadas.

Los XML/JSON originales son la fuente de los recuentos. `resultados.json` los reúne sin sumar subconjuntos al total. Dos omisiones corresponden a las regeneraciones deshabilitadas de freeze, no a verificaciones excluidas para pasar la suite.

```powershell
py -3 -B -m pytest -q --junitxml=docs/analisis/armado_visual_2026_10_17/python.xml
py -3 -B -m pytest -q tests/test_steel_detail.py --junitxml=docs/analisis/armado_visual_2026_10_17/dirigidas.xml
py -3 -B -m pytest -q tests -k 'api or contrato' --junitxml=docs/analisis/armado_visual_2026_10_17/api_contratos.xml
py -3 -B -m pytest -q tests/freeze tests/test_connected_beam_statics_phase5a.py tests/test_punching_failure_cause_phase5b.py tests/test_c1_cortante_reconstruccion.py tests/test_conciliacion_c1_h2_2026_10_15.py --junitxml=docs/analisis/armado_visual_2026_10_17/freeze.xml
node --test tests/ui_api_error.test.mjs
npm --prefix ui test
npm --prefix ui run lint
ui/node_modules/.bin/tsc.cmd --noEmit -p ui
$env:NODE_OPTIONS='--max-old-space-size=4096'
npm --prefix ui run build
```

`ui_exit_codes.json`, `build.txt`, `types.txt`, `lint.txt` conservan salidas. Sin dependencias nuevas. Sin ampliar timeout de UI, criterios de aceptación ni tolerancias numéricas de ingeniería. El aviso de tamaño de three se conserva.

## Navegador

Instancia propia en `127.0.0.1:8026`, API real y build de `ui/dist`; Chrome instalado, sin mocks. Bloqueador de ventanas activo. Desde `ui/`:

```powershell
$env:E2E_BASE_URL='http://127.0.0.1:8026'
$env:E2E_API_URL='http://127.0.0.1:8026'
$env:E2E_CHANNEL='chrome'
$env:E2E_REPORT_DIR='../docs/analisis/armado_visual_2026_10_17'
npm run test:e2e -- --max-failures=1
```

`e2e.json/xml/txt`: 25 casos disponibles, incluidos los cuatro nuevos de `acero.e2e.ts`. Los anteriores conservan cálculo, alternativas, memorias por identidad, traza, estados, productividad y móvil. Los nuevos comprueban fuente calculada, elección explícita, dibujo por trayectoria, 3D, declaración de centro de franja, memoria, retorno de pestañas, cero desborde en 390 px y C3/C4. El gancho pequeño comprueba cantidad efectiva de segmentos renderizados contra todas las cuerdas positivas del motor.

Los cinco reportes nuevos se imprimen con A4 horizontal. Se exige ancho sin desborde y cabeceras/estados/cantidades sin palabras o cifras partidas. `qa_pdf.json` registra tamaño y presencia de las tres vistas/alcance en cada PDF. La inspección visual complementa las mediciones: `tabla_memoria_antes.png` frente a `tabla_memoria_final.png`, y los cinco PNG 3D de este directorio.

Los HTML/PDF completos se regeneran en `ui/e2e/salida/` (ignorados por Git). Los títulos/planta/cortes y cifras son presentaciones del contrato; estas pruebas no certifican fabricación ni cierran las verificaciones resistentes pendientes.

## Integridad

`auditar_referencias.py` reutiliza el auditor previo de lectura, con salida en esta carpeta. `auditoria_baselines.json` comprueba 12 claves C1, 338 H2 y 49 dispensas históricas exactas, con hashes aprobados intactos. No se escribe ningún baseline. Los módulos históricos resistentes, optimización, aceptación y sus tolerancias no cambian.

`discrepancia_geometrica.json` reproduce la diferencia nominal/física que motivó la consulta; la aprobación A está en `docs/decision_armado_visual_2026_10_17.md`. `*_propuesta.json` son capturas sintéticas de desarrollo del nuevo contrato; no son una referencia congelada ni parámetros de obra. La fixture UI se capturó desde el endpoint real durante desarrollo y prueba consumo, sin recalcular ingeniería en TypeScript.

`codigo_validado_sha256.json` identifica el código/build; `cierre_integridad.json` registra rama, main, commits, entorno y observación de Claude; `archivos_modificados.txt`/`commits.txt` enumeran el delta. `capturar_cierre.py` exige los recuentos y una rama main intacta antes de escribir los manifiestos.

## Intentos anteriores

- `antes_ajuste_movil_browser.txt`: 12 px de desborde al añadir la sexta pestaña; se corrigió distribución de pestañas y se conservó exigencia de cero.
- `antes_estado_inicial_3d_browser.txt`: la señal inicial de listo no se activaba porque el visor solo notificaba transiciones; se corrigió observación del estado real de revelado.
- `antes_selector_estado_browser.txt`: selector de prueba ambiguo entre salud de API y aviso de desfase; se acotó al workspace. No se cambió el producto para ocultar un error.
- `antes_legibilidad_e2e.json/xml`: pasada con 21 aprobadas, un fallo de fetch durante el reinicio propio del servidor para corregir el CSS y tres no ejecutadas. No es una validación completa. Se repite de principio a fin con el servidor final sin reinicios.
- `antes_legibilidad_e2e.txt`: captura parcial anterior al reinicio; para el resultado terminado de ese intento usar JSON/XML.
- `antes_*_python.*`, `antes_ajuste_visual_ui.txt`: pasadas anteriores, identificadas por su momento. No se suman ni sustituyen a las finales.
- `antes_refactor_python.txt/xml`: 2555 aprobadas y dos omisiones antes de la extracción mecánica al motor; `antes_refactor_e2e.txt/json/xml`: 25 aprobadas en esa revisión. Se conservan y se repiten ambas suites sobre `08a55e6`.
- `antes_refactor_respuestas.json` y `equivalencia_refactor.json`: siete casos con igualdad estricta JSON y HTML durante la extracción; no son baselines normativos.
- `api.txt`, `api_final.txt`, `api_validada.txt`, `api_cierre.txt`: instancias previas. `api_refactor_final.txt` pertenece al servidor final de esta validación.
- `browser_dirigida.txt` y `dirigida_browser/`: cuatro casos nuevos tras el último ajuste; su recuento es subconjunto, no suma adicional a la suite completa.

No se modificó el worktree Claude, no se hizo otro merge y no hubo push/publicación.
