# Auditoría de arquitectura y contratos — 2026-10-13

Este documento conserva la evidencia del punto de partida. Posteriormente se aprobó
y cerró C1 en `decision_c1_cortante_longitudinal.md`; sus 12 diferencias de freeze
se aplicaron de forma dirigida. Evidencia nueva de la figura normativa para H2 en
`decision_h2_punzonamiento_centroides.md`. El estado actual está en `estado_proyecto.md`.

## Alcance y evidencia

Revisión del checkout `D:\zapata-codex`, rama `codex/tarea`, commit inicial
`b39b320483903fe64b97ed0fee5ed6818dd97df3`. Árbol inicialmente limpio.
Se leyeron `CLAUDE.md`, `AGENTS.md`, `docs/estado_proyecto.md`,
`docs/colaboracion_git.md`, los contratos y su consumo en UI, las implementaciones
de análisis y los documentos de decisiones y freeze enlazados por el estado.
Esta auditoría describe implementación y cobertura; no certifica un proyecto
estructural ni resuelve las interpretaciones H1 y H2.

La etapa de construcción de las tres tipologías ya existe. No procede reconstruirla
ni crear una API genérica nueva. Se conserva `engine → api → ui` y el catálogo
`engine/integration/typology_catalog.py`, servido por `/api/typologies`.

## Arquitectura real

| Capa | Responsabilidad y archivos existentes |
|---|---|
| Dominio | `engine/domain/`: materiales, suelo, columna y posición, cargas directas y por casos, layouts combinada/conectada, linderos y parámetros de búsqueda |
| Unidades | `engine/units/unit_registry.py`: equivalencias y redondeo; `api/unit_fields.py`: clasificación de campos; `api/mapping.py`: conversión de DTO a dominio SI |
| Análisis | `engine/analysis/beam_diagram.py`: diagrama longitudinal de combinada; `connected_statics.py`: reparto del sistema conectado; `connecting_beam_statics.py`: diagrama propio de la viga |
| Verificación | `engine/foundation/`: solvers, peso propio, peralte, flexión, cortante, punzonamiento, contacto unilateral y estabilidad de combinada; `engine/soil/stability.py`: núcleo común de estabilidad |
| Armado y viga | `engine/reinforcement/`: selección y desarrollo; `engine/beam/`: flexión, cortante, requisitos y traza de viga |
| Búsqueda | `engine/optimization/`: generadores separados, rangos automáticos, métricas, descartes, ranking y Pareto; búsqueda conectada por sistema completo |
| Estados y traza | `engine/results/status.py`, `vocabulary.py`, `calculation_trace.py`, `limitations.py` |
| Reportes y escenas | `engine/reports/` y `engine/visualization/`; los DTO de escena llevan geometría resuelta por el motor |
| API | `api/schemas.py`, `mapping.py`, `server.py`; FastAPI y Pydantic, validación de dominio posterior al DTO |
| UI | `ui/src/lib/api.ts`: interfaces y clientes; paneles y resultados por tipología; CIMA y visores consumen DTO |

## Implementación por tipología

| Tipología | Modelo y entrada específica | Búsqueda, salida y cobertura |
|---|---|---|
| Aislada | `depth_solver.py`, columna con offsets X/Y, geometría B/L/h, servicio y resistencia separados; presiones, flexión, cortante, punzonamiento, desarrollo y estabilidad | `alternative_generator.py`, `ranker.py`; `test_api.py`, golden cases, pruebas de contacto, desarrollo, estabilidad y freeze |
| Combinada | `combined_layout.py`, `combined_solver.py`, varias columnas y resultante; diagrama longitudinal, acero inferior/superior, cortante en dos direcciones y punzonamiento por columna; estabilidad en `combined_stability.py` | `combined_generator.py`, `combined_discards.py`; pruebas `test_combined_*`, `test_api_combined_phase2.py`, validación Aragón y casos K del freeze |
| Conectada | `connected_layout.py`, `connected_statics.py`, `connecting_beam_statics.py`, `connected_solver.py`; exterior, interior y viga como sistema; ARTICULADO o CUERPO_RIGIDO declarados | `connected_generator.py`, métricas del sistema y barrido paralelo; pruebas `test_connected_*`, peso propio, composición y `baseline_connected.json` |

La viga también tiene `/api/design-beam` y `/api/report-beam`; es un módulo auxiliar
con contrato propio, no una cuarta tipología principal de cimentación.

### Integridad del sistema conectado

No se reutiliza el diagrama de la combinada para la viga sin apoyo. El reparto,
el diagrama y los solvers de zapata son piezas distintas. Las convenciones y
decisiones permanecen en `docs/convenciones_ejes.md`, `fase5a_estatica_viga.md`,
`fase9ac_peso_propio_viga.md`, `fase9b_vano_libre_y_metricas_viga.md` y
`fase10c_composicion_cargas_conectada.md`.

- El origen longitudinal está en el lindero; fuerzas positivas hacia arriba.
- CUERPO_RIGIDO con PAR_PURO_EN_ZAPATA se rechaza; no hay conversión implícita.
- EQUILIBRIO_EN_CIMENTACION cierra el equilibrio en la cimentación. PAR_PURO conserva
  la rama transmitida al pórtico y su residuo esperado; no impone residuo bruto cero.
- El peso explícito distingue las partes sobre zapatas y vano físico. No se usa la
  sección de corte como límite de peso ni se duplica el peso de las zapatas.
- El peso de zapatas conserva CM en modo por casos. El factor de CM de la viga en
  modo directo debe declararse; su ausencia conserva NO VERIFICADO.
- `APOYA_EN_SUELO` se rechaza. El despegue del sistema y la carga neta ascendente
  producen rechazo estructurado, sin impedir que el barrido continúe.
- La declaración de rigidez levanta solo C1. C11 sigue afectando PAR_PURO; no se
  deduce que la superestructura recoge esa rama.

Estas propiedades tienen pruebas específicas y referencias congeladas; la existencia
de pruebas no equivale a haberlas ejecutado en esta sesión (véase validación).

## Contrato disponible para Claude Code

Fuente de verdad de transporte: `api/schemas.py`; consumo actual:
`ui/src/lib/api.ts`. OpenAPI de FastAPI permite consultar los esquemas en ejecución.
Los contratos de dominio siguen en `engine/domain/`; no sustituirlos por interfaces
de presentación ni introducir fórmulas en UI.

| Operación | Aislada | Combinada | Conectada |
|---|---|---|---|
| Diseño POST | `/api/design`, `DesignRequest → DesignResponse` | `/api/design-combined`, `CombinedDesignRequest → CombinedDesignResponse` | `/api/design-connected`, `ConnectedDesignRequest → ConnectedDesignResponse` |
| Memoria POST | `/api/report` | `/api/report-combined` | `/api/report-connected` |
| Entrada propia | `column`, `search`, `weights`, `min_depth_interpretation` | `columns`, `search`, `top_cover`, `site_limits` | `analysis_model`, `couple_transfer_mode`, `exterior`, `interior`, `anchor`, `beam`, `axis_distance_m`, `longitudinal_axis`, `search`, `site_limits` |
| Alternativas | `top` con detalle/traza; `table` compacta | `top`, `comparison`, grupos de descarte y particiones de aceptación | `accepted` limitado a top_n, `comparison` de aceptadas; listas de ids y recuentos por estado |
| Escena/traza JSON | Escena y traza en cada alternativa detallada | `scene` de la primera alternativa; no hay traza completa por alternativa en la respuesta de diseño | `scene` y `trace` de la primera por costo; no interpretarlas como pertenecientes a todas las filas |
| Memoria por id | `alternative_id` opcional; inexistente devuelve 404 | `alternative_id` opcional; inexistente devuelve 422 | `alternative_id` opcional; inexistente devuelve 422 |

Las tres comparten materiales, suelo y unidades. Aislada recibe cargas en la raíz;
combinada y conectada las reciben por columna y comparten las definiciones en la raíz.
Modo directo: combinaciones SERVICIO/FACTORIZADA. Modo por casos: casos sin factorizar
y factores declarados; ambos modos son excluyentes. No generar factores en el frontend.

Los sufijos `_m`, `_kN`, `_MPa`, etc. de la **entrada** no sustituyen a `units`: el
mapping interpreta los números en las unidades declaradas. El motor y los resultados
estructurales serializados trabajan en SI; la presentación usa los factores recibidos
en `/api/reference`. Las unidades de obra (mm, cm², kg, m³) conservan su contrato.

`POST /api/units/rewrite` recibe `{typology, units, request}` y devuelve
`{request, rounding_note}`. `units` es el destino; la petición conserva sus unidades
de origen. No crear otra tabla de conversión. La traza permanece en SI.

`GET /api/reference` entrega barras, unidades, limitaciones, condiciones y notas;
`GET /api/typologies` entrega capacidades, endpoints, vocabulario y diferencias.

### Estados, errores y alcance del detalle

La aceptación es NO_FAIL en las tres tipologías. PASS/INFO, WARNING,
NO VERIFICADO y FAIL tienen significado común; el rótulo de presentación procede de
`vocabulary.py`. Sobrevivir al barrido no demuestra conformidad. En conectada se
conservan `overall_status`, `implemented_checks_status` y `open_tbds` por alternativa.
`can_claim_compliance` de una respuesta no autoriza a rotular conforme cada fila.

La traza conserva `(scope, id)`, ecuación simbólica/sustituida, resultado/unidad,
hipótesis, combinación gobernante, referencia y `open_tbd`. Un dato del proyecto
faltante puede producir NO VERIFICADO sin ser un TBD del motor.

Los errores HTTP existentes son heterogéneos: `detail` puede ser texto, objeto
con `detail`/`error` o lista de validación Pydantic. Los clientes actuales que solo
leen `body?.detail?.detail` pierden detalle en las otras formas. Recomendación de
integración: normalizador de errores de presentación que conserve los mensajes y
rutas de campo; no cambiar estados HTTP ni validaciones estructurales en esta fase.

No hay endpoint JSON general de detalle/traza por id para combinada y conectada.
La memoria HTML sí permite solicitar alternativas aceptadas fuera del top visible.
No inventar datos de armado, posiciones o cantidades que no entregue el DTO. Para
un inspector JSON completo, acordar después un contrato aditivo basado en el resultado
existente del motor. Los rechazos conectados del diseño son una muestra: máximo 50,
con `detail` recortado a 400 caracteres; los recuentos globales no están limitados a ella.

## Hallazgos y decisiones conservadas

| Hallazgo | Evidencia | Impacto / acción |
|---|---|---|
| H2 pendiente: momento por excentricidad del cortante en borde/esquina | `punching_shear.py`: `has_moment` depende de Mux/Muy; `docs/practica/README.md`, E2 | Prioridad alta, posible lado inseguro documentado. No corregido sin interpretación aprobada; preparar decisión y diff por caso |
| H1 pendiente: umbral fy | `e060_concrete.py`: comparación literal `fy_MPa >= 420`; práctica H1 | Interpretación de grado frente a valor convertido. No introducir tolerancias ni equiparar grados automáticamente |
| Descripciones obsoletas C1/D4 | Docstring de `design_connected`, descripción de `CombinedDesignResponse.not_verified`, comentarios TS | Corregidos solo textos; no cambia la clasificación, los campos ni los valores |
| Detalle JSON asimétrico y errores heterogéneos | DTO y endpoints descritos arriba | Dependencia explícita para UI; reutilizar memorias y normalizar errores antes de ampliar API |
| H5 auditabilidad combinada | `docs/auditoria_paridad_tipologias.md` y estado vivo | No falta cálculo; ampliar entradas de traza requiere revisar impacto sobre freeze, no hacerlo incidentalmente |
| Huellas documentales históricas | `CLAUDE.md` §15 dice que no hay Git; este checkout sí lo tiene; hashes del estado no coinciden con bytes actuales | Conservar historial y registrar evidencia actual; no inferir corrupción ni regenerar referencias |

La combinada usa concreto solo en cortante longitudinal; no anunciar verificación
completa Vc+Vs. El checkout ya usa `critical_one_way_shear` en secciones críticas,
con comentario de decisión fechado 2026-09-29 en `combined_solver.py`; la práctica
H3 y los baselines todavía reflejan el criterio anterior de máximo del diagrama.
No se encontró en la tabla de fases el cierre equivalente de esa transición.
Es una discrepancia entre implementación, pruebas y expediente que debe revisarse,
no una autorización para regenerar. La conectada no admite apoyo
de viga en suelo, despegue de una zapata completa ni diseño de zapata colgada.
El relleno sobre vano y otros datos faltantes conservan sus limitaciones explícitas.
Las fuentes normativas adoptadas siguen siendo las locales indicadas en `CLAUDE.md`;
esta auditoría no incorpora versiones, artículos ni coeficientes nuevos.

## Referencias y protección

SHA-256 de los bytes del checkout al comenzar:

| Archivo | SHA-256 |
|---|---|
| `tests/freeze/baseline.json` | `f8eb32f26c242e3610b14be12262eb19fac9829d50ebec57d42f9196b725934c` |
| `tests/freeze/baseline_connected.json` | `d1e856b7d412c1f320ee64c5769f391033e60740b505a71042efb8fbb01e10c5` |
| `tests/freeze/reference_pre_5a_non_beam.json` | `89f4f228d1c8fe6a0687e1292143b6d93a2613967c6e0c55f5c30b28d63fbbe7` |

Estos hashes describen este checkout, no reemplazan los históricos del estado vivo.
No se activa FREEZE_REGEN, no se modifican snapshots, tolerancias ni referencias.
`tests/freeze/test_freeze_isolated.py` cubre aislada, combinada y viga;
`test_freeze_connected.py` cubre conectada y microbarridos. `tests/validation/` y
`tests/golden_cases/` complementan el freeze con referencias e invariantes.

## Cambios e integración

- `api/server.py`: docstring de conectada coherente con la declaración de rigidez.
- `api/schemas.py`: descripción de NO VERIFICADO en combinada coherente con la estabilidad implementada.
- `ui/src/lib/api.ts`: comentarios de estado y Pareto coherentes con la semántica actual.
- Este documento y el enlace en `docs/estado_proyecto.md`: contrato y entrega auditables.

No se modifican ecuaciones, hipótesis, valores por defecto, validaciones, estados,
formatos de respuesta ni resultados. La descripción Pydantic sí cambia texto en
OpenAPI; los nombres, tipos y valores serializados se conservan.

Claude Code puede trabajar en componentes, estilos y presentación de errores dentro
de su worktree. `ui/src/lib/api.ts`, `api/schemas.py`, `api/server.py`, catálogo y
conversión de unidades necesitan integración secuencial si ambos trabajos los tocan.
Reservar esos tres archivos cambiados para integrar este diff antes de otro cambio
sobre ellos. No se inspecciona ni modifica `D:\zapata-claude`, no se envían mensajes,
no se realiza merge ni publicación.

Siguiente tarea de integración: conciliar la transición del cortante longitudinal
ya presente en HEAD con su decisión, pruebas y referencias, antes de declarar la
regresión cerrada. Alternativas: conservar el cálculo de secciones críticas tras
revisión y freeze dirigido aprobado, o restaurar el criterio anterior mediante una
decisión explícita. No se elige una de ellas en esta auditoría: cambian resultados,
aceptaciones y combinación gobernante.

Prioridad de ingeniería: decisión H2, con reconstrucción independiente,
contraste contra las fuentes locales y diff de casos de borde/esquina de las tres
tipologías. La corrección del motor y cualquier freeze dependen de aprobación expresa.

## Validación de esta sesión

Preparación: el aislamiento bloqueó `py.exe` y operaciones realpath de Vite; los
comandos se ejecutaron después fuera del aislamiento con la revisión de permisos.
`npm ci --no-audit --no-fund` instaló las dependencias fijadas, sin cambiar el lockfile.

- `py -3 -m pytest tests/test_api_unit_fields.py -q -x`: **26 pasan**.
- `py -3 -m pytest tests/freeze -q --tb=short`: **216 pasan, 2 se saltan, 4 fallan**.
- `npm run build`, con `NODE_OPTIONS=--max-old-space-size=4096`: **correcto**;
  incluye `tsc -b`. Vite advierte del tamaño del bundle, sin impedir la compilación.
- `git diff --check`: sin errores. Baselines y referencia histórica conservan los
  tres hashes iniciales y no tienen diff en Git.
- `py -3 -m pytest -q`: **2156 pasan, 2 se saltan, 12 fallan**, en 390,69 s.
- Diagnóstico de C-V y citas (`test_combined_shear_concrete_only_cv.py` y
  `test_auditoria_citas_normativas.py`): **11 pasan, 5 fallan**; los fallos son de C-V.

Los 12 fallos de la suite se distribuyen en cuatro archivos: cuatro numéricos en
freeze, uno en `test_combined_footing_phase2.py`, cinco en
`test_combined_shear_concrete_only_cv.py` y dos en
`test_validacion_aragon_3_5_combinada.py`. Además de la demanda de cortante cambian
los recuentos de fallo A/B/C (94→57, 214→145, 140→108), una geometría antes rechazada
queda sin verificaciones degradadas, la geometría histórica no aparece en el top
esperado y la combinación gobernante de cortante del caso Aragón pasa de U1 a U3.
No es solo un desfase cosmético del freeze: afecta la selección y el expediente.

Los cuatro fallos del freeze son numéricos en K1–K4: `Vu_kN`, `ratio` y valor de traza
del cortante longitudinal (12 diferencias). No fallan sus estados congelados.

| Caso | Vu del baseline (kN) | Vu del checkout (kN) |
|---|---:|---:|
| K1 | 945 | 640.395 |
| K2 | 1636.886 | 1185.02474 |
| K3 | 927.5 | 592.766103 |
| K4 | 630 | 325.395 |

`engine/foundation/combined_solver.py` y `engine/analysis/beam_diagram.py` no tienen
diff frente al commit inicial. La implementación de secciones críticas ya estaba
en HEAD; los cambios de esta auditoría son únicamente descriptivos. No se restaura
el criterio anterior ni se actualiza el freeze sin revisión y aprobación.
