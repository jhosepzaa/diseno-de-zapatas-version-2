# Integración local de CIMA — 2026-10-14

Estado: candidato integrado y validado en `codex/tarea`; versión definitiva no declarada.
Autorización del usuario: integrar `claude/tarea` en `codex/tarea`, validar las
cuatro capacidades, conservar `main` y las ramas, sin publicación ni otro merge.

## Verificación previa

Se revisaron `acta_codex_primer_entregable.md`, `integracion_codex_claude_c6.md`,
`CLAUDE.md` y el estado vivo. Los resultados del 13-10 son históricos y no se
usarán como sustituto de las pruebas posteriores a este merge.

| Referencia | Hash antes de registrar el candidato |
|---|---|
| `codex/tarea` HEAD, candidato aún en archivos locales | `b39b320483903fe64b97ed0fee5ed6818dd97df3` |
| `main` | `b39b320483903fe64b97ed0fee5ed6818dd97df3` |
| `claude/tarea` HEAD | `5c7cf75a4e32656abc0cb1f9256dbc714ef07879` |
| Primer commit de UI de Claude | `f28d478c3f9a867a514d0f26b1d1c3695a4dfea4` |

Claude tiene comprometidos sus 44 archivos de interfaz/documentación; no hay
cambios locales en archivos de producto. Se encontraron dos archivos de análisis
sin registrar. El usuario autorizó expresamente conservarlos en Claude, fuera
del merge. No se modifican, eliminan, mueven ni registran desde Codex:

| Archivo en `D:\zapata-claude\docs\analisis_claude` | SHA-256 previo |
|---|---|
| `cortante_d_reconstruccion.py` | `169f1d93958290f7b26de34b023def6ac8830de029d0603bd0749fab5bb3d553` |
| `cortante_d_resultados.json` | `bcb553240005c4e90cc371f0fb3bf4398fe469ca0e511deefe06a5016ddcdebf` |

Su reconstrucción coincide con C1 en K1–K4 (640,395; 1185,024743; 592,766103;
325,395 kN). Es material auxiliar, no una nueva decisión ni cambio del motor.

## Referencias conservadas

| Archivo | SHA-256 previo al merge |
|---|---|
| `baseline.json` | `3e5b4c38b09d513ca47dabc8124bd85c921cc980c8a766879ff7e62346ecd270` |
| `baseline_connected.json` | `9ac23c21466772ac8f3988084493afd010f69f7beae518bc4d5a01d9baff9a8e` |
| `reference_pre_5a_non_beam.json` | `89f4f228d1c8fe6a0687e1292143b6d93a2613967c6e0c55f5c30b28d63fbbe7` |

C1 autoriza solo las 12 claves K1–K4. H2 tiene otra aprobación expresa de esta
conversación para 29 casos/338 claves y 49 dispensas históricas exactas. La
integración no autoriza ninguna actualización adicional. Los criterios de
aceptación, vocabulario y tolerancias no tienen diff local pendiente; la rama de
Claude no modifica `engine/`, `api/` ni `tests/` de Python.

El candidato de Codex se registró antes del merge como
`4ffb6519b6b1f8a61ff92544bb829c582801831d`, con el worktree limpio. Se ejecutó
`git merge --no-ff --no-commit claude/tarea`, contra el HEAD de Claude indicado.

No hubo conflictos textuales. Se revisaron explícitamente las combinaciones
automáticas de `estado_proyecto.md`, `AlternativeDetailView.tsx` y
`CombinedResultsView.tsx`: se conservan las filas de ambos agentes, el ratio H2
gobernante y lazy/Suspense de Claude. `project.ts`, las ayudas de `InputPanel.tsx`
y el cliente/tipos de `api.ts` conservan los cambios de Codex. El normalizador
idéntico de ambas ramas no se duplicó.

El diff de merge no toca `api/`, `engine/` ni `tests/` de Python. Los tres hashes
de referencias permanecen iguales después de combinar archivos. Se completa
este único merge local y luego se validará y adaptará el consumo de los campos
ya aprobados, sin introducir nueva ingeniería.

## Merge registrado y conciliaciones

Merge: `69c37e53ed728e0625282c078296e6abe93d4dd4`.
Padres: `4ffb6519b6b1f8a61ff92544bb829c582801831d` (Codex) y
`5c7cf75a4e32656abc0cb1f9256dbc714ef07879` (Claude).
Incorpora los commits de Claude `f28d478c3f9a867a514d0f26b1d1c3695a4dfea4`
y `5c7cf75a4e32656abc0cb1f9256dbc714ef07879`. Es el único merge de esta fase.

Los 44 archivos del diff respecto del primer padre se enumeran en
[archivos_merge.txt](validacion_cima_2026_10_14/archivos_merge.txt).
Los 82 archivos del candidato técnico previo se enumeran separadamente en
[archivos_candidato_codex.txt](validacion_cima_2026_10_14/archivos_candidato_codex.txt).
No se usaron estrategias de descarte `ours`/`theirs` ni regeneración de baselines.

El commit lineal `22b3dea343a80e4df55d1f52777f72be0bbfc399` registra nueve
archivos de conciliación; lista exacta en
[archivos_conciliacion.txt](validacion_cima_2026_10_14/archivos_conciliacion.txt):

- El comparador aislado consume `status_label` y conserva el estado crudo; si
  falta el campo, lo informa sin derivar conformidad. Se retira el cast local
  redundante de los campos de comparación de la combinada.
- El explorador consume las trazas del Top-N combinado, con selector e identidad
  de alternativa; explicita que el modelo 3D sigue siendo el de la recomendada.
- Se corrigen los textos antiguos de conectada y explorador que confundían todo
  TBD con ausencia de normativa. La descripción del motor sigue siendo la fuente
  de la causa del pendiente. TBD-C1 puede exigir declaración del proyectista.
- Se corrige una regresión demostrada en navegador: el filtro de pendiente de
  conectada ocultaba las entradas de viga sin ofrecer modo de quitarlo. Los
  filtros se reinician al cambiar la fuente; prueba conectada → viga incluida.
- Se corrige exclusivamente una hipótesis en prosa de `depth_solver.py`: un
  perímetro abierto ya no se presenta como fuera del alcance de una fase vieja.
  Remite al resultado de punzonamiento, coherente con H2 aprobado. Ninguna rama,
  ecuación, factor, magnitud, referencia o estado de cálculo cambió aquí.
- El comentario de apertura de proyectos refleja el rechazo D9 de datos técnicos
  ausentes. Las seis fixtures de UI se recapturan de la API real del commit
  `22b3dea`; son datos de pruebas de presentación y no baselines congelados.

La primera ejecución UI dio 44 pasan/1 fallo porque la prueba nueva comparaba el
elemento del estado crudo con el rótulo. Se corrigió el selector de la prueba y
se exigieron ambos campos fila a fila. La suite final incorpora además las dos
pruebas de regresión de explicaciones y navegación; no se relajó una aserción
de ingeniería ni una tolerancia para obtener verde.

## Ejecuciones posteriores al merge

Estas cifras proceden de ejecuciones de esta fase, no del acta del 13-10.
Los grupos dirigidos son subconjuntos de la suite completa; no deben sumarse.

| Comando desde la raíz (salvo UI) | Resultado comprobado |
|---|---|
| `py -3 -B -m pytest -q --tb=short` — primera ejecución posterior al merge | **2292 pasan, 2 omisiones, 0 fallos**, 259,55 s |
| Mismo comando — ejecución final tras conciliar las dos comprobaciones de prosa | **2292 pasan, 2 omisiones, 0 fallos**, 275,32 s; salida completa en `validacion_cima_2026_10_14/pytest_final.txt` |
| `py -3 -B -m pytest -q tests/freeze tests/test_connected_beam_statics_phase5a.py tests/golden_cases tests/test_audit_regressions.py --tb=short` | **312 pasan, 2 omisiones**, 6,07 s; aisladas, combinadas, conectadas e historial de estática |
| `py -3 -B -m pytest -q tests/test_api.py tests/test_api_combined_phase2.py tests/test_api_unit_fields.py tests/test_api_units_and_ranges.py tests/test_d9_datos_tecnicos_explicitados.py tests/test_connected_contract_phase4c.py tests/test_report_alternative_id_pending4.py tests/test_status_vocabulary_pendiente8.py --tb=short` | **244 pasan**, 39,18 s |
| `node --test tests/ui_api_error.test.mjs` | **5 pasan**, 0 fallos |
| En `ui`: `npm test` — consumidores y navegación con las seis fixtures finales de `22b3dea` | **47 pasan en 9 archivos**, 28,92 s |
| En `ui`: `npx tsc --noEmit -p .` | Correcto, salida 0 |
| En `ui`: `$env:NODE_OPTIONS='--max-old-space-size=4096'; npm run build` | Correcto, **672 módulos**, 9,76 s en el último build |
| En `ui`: `npm run lint` | Correcto, salida 0 |
| `py -3 -B docs/validacion_cima_2026_10_14/auditar_baselines.py` | Delta exacto C1 + H2 aprobado; ningún baseline escrito |
| `git -c core.whitespace=cr-at-eol diff --check` | Correcto; reconoce los finales CRLF nativos de Windows |

Las dos omisiones son los tests de regeneración de baselines, deliberadamente
desactivados sin `FREEZE_REGEN`; no son verificaciones de ingeniería omitidas.
El build conserva el aviso de tamaño de `three.module` (683,67 kB sin comprimir).
La entrada principal mide 377,37 kB, 109,22 kB gzip; el visor se carga de forma
diferida. No se subieron umbrales para ocultar el aviso ni se actualizaron paquetes.

La ejecución intermedia tras las correcciones de prosa produjo 2290 pasan,
2 fallos descriptivos y 2 omisiones (335,24 s). Uno exigía que la UI dijera
«no existen» y otro exigía la hipótesis histórica de perímetro fuera de alcance.
Se conciliaron en `test_connected_presentation_phase4e.py` y
`test_d9_datos_tecnicos_explicitados.py`: el primero exige causa/declaración y
descripción del motor; el segundo conserva el archivo histórico y permite
exactamente una sustitución de hipótesis en `trace/zap_ext/column_placement`,
comprobando su presencia única antes de reemplazarla en una copia en memoria.
La comparación íntegra de todos los demás campos, números y estados permanece
literal, sin tolerancias. No es una dispensa ni regeneración de freeze.
Tras esa conciliación: **362 pasan, 2 omisiones**, 9,01 s, con
`py -3 -B -m pytest -q tests/test_connected_presentation_phase4e.py tests/test_d9_datos_tecnicos_explicitados.py tests/test_offcenter_column_phase1b.py tests/freeze --tb=short`.

## Baselines y criterios

[Auditoría reproducible](validacion_cima_2026_10_14/auditoria_baselines.json):
parte de `b39b320`, aplica en memoria los 12 valores C1 reconstruidos y cada una
de las 338 diferencias del expediente H2 aprobado, y exige igualdad literal con
los dos baselines actuales. Comprueba los tres hashes anteriores y que la
referencia histórica conserve sus bytes. No escribe referencias congeladas.

Resultado: C1 limitado a K1–K4 y sus tres claves numéricas por caso; H2 limitado
a 15 + 14 casos y sus 338 claves exactas. La referencia histórica permanece
intacta y sus 49 dispensas siguen enumeradas por caso/clave y comprobadas por
las pruebas. Ningún cambio adicional de baseline durante la integración.

Sin diff respecto del candidato previo en `snapshot.py`, los dos módulos de
prueba de freeze, `results/status.py` y `results/vocabulary.py`; tampoco tienen
diff entre la base original y el candidato de Codex. Se conserva `NO_FAIL`,
las nueve cifras significativas del freeze y todas las tolerancias existentes.

## Prueba integrada en navegador

Se sirvió `ui/dist` y la API real mediante Uvicorn en `127.0.0.1:8014`, sin mocks
ni sustitución de llamadas de navegador. Se abrieron los proyectos sintéticos
completos mediante el selector de archivos de la UI y se pulsó calcular.
El formulario de viga empleó su ejemplo explícitamente rotulado.

| Capacidad | Resultado visible y comprobaciones |
|---|---|
| Aislada | 1 geometría/1 aceptada, ALT-001, `NO VERIFICADO` / `NO VERIFICADA`; 22 entradas (19 PASS, 1 INFO, 2 NO VERIFICADO); comparación e hipótesis visibles; 2,00 × 2,60 × 0,40 m |
| Combinada | 711 evaluadas, 89 aceptadas/89 conformes y 622 descartadas; Top-5; COMB-001 de 9,50 × 2,90 × 0,70 m; comparación con COMB-008; selección de su traza de 15 entradas (13 PASS, 2 INFO) e identificación del modelo recomendado |
| Conectada | 1 terna aceptada, **0 conformes**; CONN-001 `NO VERIFICADA` por TBD-C1; verificaciones implementadas PASS conservadas separadamente; 63 entradas (50 PASS, 12 INFO, 1 NO VERIFICADO), ámbitos y filtro de pendiente; §15.2.6 y necesidad de declaración visibles |
| Viga | PASS; As superior 37,45 cm², inferior 9,24 cm², Vu 220 kN, φVc 254,94 kN y estribos a 30 cm; 12 entradas (9 PASS, 3 INFO); el comparador declara que verifica una sección y no genera alternativas |

Tras corregir filtros, se recargó el build y se reprodujo conectada → filtro
de pendiente → viga: las 12 entradas permanecen visibles. Tras reiniciar la API
con el texto de H2, la traza real confirma perímetro resistente abierto y no
contiene la frase de fuera de alcance; se guarda en
[traza_perimetro_abierto.txt](validacion_cima_2026_10_14/traza_perimetro_abierto.txt).

Se rechazó `incompleta.zapata.json` sin `soil.qadm_kPa`: la UI muestra
`La petición no es válida: request.soil.qadm_kPa: Field required` y conserva
el proyecto anterior. La API responde 422; no rellena el campo.

Vista móvil con override 390 × 844: navegación, cajón de datos, resultados,
comparación/trazas en las cuatro capacidades. Ancho DOM útil 375 px y contenido
375 px en las comprobaciones, sin desbordamiento horizontal global. Los paneles
usan desplazamiento local cuando lo necesitan. Se restauró el viewport.

Lecturas de consola de la pestaña principal: lista vacía de errores y advertencias;
[console_final.json](validacion_cima_2026_10_14/console_final.json). El servidor
recibió un 404 de favicon, sin efecto en el cálculo. Evidencias PNG en la carpeta
de validación, incluida [vista integrada](validacion_cima_2026_10_14/cima_integrada.png).

La memoria de COMB-008 se solicitó desde su comparación y la API respondió 200.
El control del navegador agotó tiempo y no permitió inspeccionar la ventana
del informe. **No se declara validada visualmente esa ventana ni la impresión**.
Una comprobación HTTP separada de la misma API devolvió el HTML de COMB-008
(20 658 bytes), conservado en [memoria_COMB-008.html](validacion_cima_2026_10_14/memoria_COMB-008.html).
Las pruebas automáticas sí verifican la alternativa solicitada, la petición
calculada, la apertura dentro del clic y la propagación de errores.

Hubo interrupciones del control del navegador y tiempos largos de selección de
archivos. Se recuperó una pestaña del mismo navegador y se mostró para conseguir
la conexión; no se cambió a otra tecnología de automatización ni se sustituyeron
las comprobaciones visuales por TestClient. El recorrido requerido pudo completarse.

## Estado de dependencias UI

| Dependencia | Estado en la versión integrada |
|---|---|
| UI-D1 | Cerrada: rótulo aislado en contrato y comparador; fallback explícito, pruebas fila a fila |
| UI-D2 | Cerrada tras C1: trace por alternativa combinada, selector Top-N e identidad visibles |
| UI-D3 | Cerrada: catálogo coherente con las decisiones de C1/C4, conserva TBD-C11; C1 puede reaparecer en un caso sin declaración |
| UI-D4 | Cerrada: titular revisado del motor y explicaciones de UI coherentes con la evaluación/declaración pendiente |
| UI-D5 | Ampliación opcional pendiente: los manuales se abren desde la carpeta; no hay publicación de docs por HTTP. Recientes locales y archivo de proyecto funcionan |
| UI-D6 | Confirmada: viga auxiliar, fuera del catálogo de las tres tipologías; diseño y traza comprobados |
| UI-D7 | Cerrada: tipos opcionales de comparación alineados; sin cast local redundante; TypeScript correcto |
| UI-D8 | Cerrada para C1/H2 por las aprobaciones expresas y freeze dirigidos. No implica cerrar H1 ni los demás TBD del producto |
| UI-D9 | Cerrada, opción A: cinco datos explícitos, 422 por campo; rechazo de proyecto incompleto comprobado en UI |
| UI-D10 / UI-D11 | Cerradas: errores de rewrite con ubicación y normalizador común en los clientes; 5 Node + pruebas Vitest |

## Límites de la entrega

Es una versión **integrada y validada para este alcance**, no una versión
definitiva ni una aprobación para construir. H1 (interpretación de cuantía mínima)
y los pendientes normativos/de modelación previamente documentados siguen abiertos.
La conectada conserva sus restricciones de contacto/apoyo y declaraciones; C11
no se cierra por integrar la UI. El 3D de combinada/conectada corresponde solo
a la recomendada y no inventa la disposición de barras que el motor no entrega.

UI-D5 y la inspección visual/impresión de la ventana de memoria son límites
explícitos. La lectura de consola cubre la pestaña principal, no esa ventana.
No se detectó una regresión numérica: la regresión de filtro encontrada se
corrigió y verificó en tests y navegador.

Al revisar Claude al final, su HEAD sigue en `5c7cf75`. Durante la validación
aparecieron cambios externos en documentación: `contratos_ui_codex.md` modificado
y cinco nuevos documentos de coordinación/ruta/cortante/H1/H2. Quedan fuera
de este merge y no se tocan. Los dos análisis autorizados conservan sus hashes.
`main` sigue en `b39b320`. No se publicó, eliminó rama ni ejecutó otro merge.

El estado final del código está respaldado por la ejecución completa de 275,32 s.
Las cifras definitivas y el origen del código se conservan también en
[resultados.json](validacion_cima_2026_10_14/resultados.json).
La lista completa de archivos de esta fase respecto del candidato previo está en
[archivos_entrega.txt](validacion_cima_2026_10_14/archivos_entrega.txt).
El servidor temporal y la pestaña de pruebas se cierran al completar la entrega.
