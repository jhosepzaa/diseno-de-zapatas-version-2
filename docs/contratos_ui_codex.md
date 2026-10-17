# Contratos que la interfaz necesita de Codex

Fecha: 2026-10-13. Autor: Claude Code, rama `claude/tarea`. Destinatario: Codex, rama
`codex/tarea`, que lo leerá desde su worktree. Documento de **coordinación**: pide y
documenta; no decide. Nada de lo aquí pedido autoriza a cambiar ecuaciones, estados,
criterios de aceptación ni baselines: lo que lo exija es decisión de ingeniería
(CLAUDE.md §3) y va primero al usuario. Todo lo pedido al contrato es **aditivo**
(CLAUDE.md §2) salvo donde se dice expresamente que es una decisión.

**No se asume que nada de esto esté implementado.** Evidencia tomada el 2026-10-13 sobre
`b39b320` (el contrato no cambió en `claude/tarea`) y, sin modificarlos, los documentos de
Codex `docs/auditoria_arquitectura_contratos_2026_10_13.md` y
`docs/ruta_codex_primer_entregable.md` de su worktree.

*Revisión 2026-10-14:* UI-D8 actualizado con el análisis caso por caso de H2 y el estado
de la conciliación del cortante. UI-D9 sin cambios. Coordinación de esos dos temas en
`docs/coordinacion_claude_codex_cortante_h1_h2.md`.

**Responsabilidad del documento (decisión del usuario, 2026-10-15).** Este archivo lo
mantiene **Claude**: es el registro de los contratos que pide la interfaz.

- **Codex** responde en **su propio documento** (por ejemplo
  `docs/coordinacion_desarrollo_continuo.md` de `codex/tarea`) y coordina los cambios
  mediante el contrato compartido: esquemas, `GET /api/reference` y fixtures.
- Ninguno de los dos edita a la vez los mismos archivos.
- Las ediciones que `codex/tarea` ya hizo aquí (@ `19d788b`) combinan sin conflicto con esta
  rama (`git merge-tree`, 2026-10-15). En adelante, las respuestas de Codex se enlazan desde
  aquí, no se escriben aquí.

*Revisión 2026-10-15:* UI-D12 (memorias que pierden columnas al imprimir) y UI-D13
(definición publicada de cada métrica de metrado).

*Revisión 2026-10-16:* C2-UI1 (propuestas de combinaciones) y C2-UI2 (manuales; parte de
interfaz de UI-D5) implementados en `claude/tarea` contra el contrato de productividad v1.
Probados en vivo contra la API de `codex/tarea` @ `75f6b51`: 2 de 2, y la suite E2E completa
12 de 12. Compatibilidad, flujo y hallazgos en `docs/productividad_interfaz.md`. Hallazgo
nuevo: un caso con P = 0 da 500 en las dos ramas.

## Resumen

| Id | Asunto | Tipo | Prioridad | Bloquea |
|---|---|---|---|---|
| **UI-D9** | Suelo y materiales con valor por omisión en el contrato | **decisión de contrato** | **alta** | integridad de los proyectos abiertos desde archivo |
| **UI-D8** | Alcance no declarado de H2 y del cortante longitudinal de la combinada | **decisión de ingeniería** | **alta** | presentar CONFORME en aislada/combinada sin reservas |
| UI-D1 | `status_label` en la aislada | aditivo | media | rótulo único en las tres tipologías |
| UI-D2 | Traza de la combinada por API | aditivo, tras C1 | media | explorador de traza de la combinada |
| UI-D3 | TBD de la conectada en el catálogo | texto del motor | media | coherencia del inicio |
| UI-D4 | Titular de la conectada | texto del motor | media | coherencia del resultado |
| UI-D10 | Errores de `/api/units/rewrite` sin campo | aditivo | media | abrir proyectos mal formados |
| UI-D11 | Normalizador de errores en los clientes de `api.ts` | integración | media | mensajes de error completos |
| UI-D7 | Tipos de `api.ts` de la combinada | aditivo | baja | — |
| UI-D6 | Viga en el catálogo | confirmación | baja | — |
| **UI-D13** | Definición de cada métrica de metrado en el contrato | aditivo | media | que la pestaña Metrados diga qué incluye cada valor |
| **UI-D12** | Memorias que pierden columnas al imprimir (conectada, viga) | presentación del motor | **alta** (conectada) | memoria impresa sin la columna de estado |
| UI-D5 | Proyectos y documentación servidos | ampliación | baja | — |

---

## UI-D9 — Suelo y materiales con valor por omisión · DECISIÓN DE CONTRATO

**Contrato actual.** En las cuatro peticiones de diseño los bloques técnicos tienen valor
por omisión (`api/schemas.py`):

| Bloque | Líneas | Valores que se rellenan si faltan |
|---|---|---|
| `soil: SoilInput = Field(default_factory=SoilInput)` | 196, 607, 925, 1204 | `qadm_kPa = 150.0`, `gamma_kNm3 = 18.0`, `Df_m = 1.20`, `pressure_basis = BRUTA` (`:93-96`) |
| `materials: MaterialsInput = Field(default_factory=MaterialsInput)` | 195, 606, 924, 1203 | `fc_MPa = 21.0`, `fy_MPa = 420.0`, `concrete_unit_weight_kNm3 = 24.0` (`:86-89`) |

El valor por omisión es **por campo**, no solo por bloque.

**Evidencia reproducible** (TestClient en proceso, sin modificar nada), desde la raíz:

```python
import json; from fastapi.testclient import TestClient; from api.server import app
c = TestClient(app)
req = json.load(open("ui/src/test/fixtures/aislada.json", encoding="utf-8"))["peticion"]
sin = lambda k: {x: v for x, v in req.items() if x != k}
c.post("/api/design", json=sin("soil")).status_code                                    # 1
c.post("/api/units/rewrite", json={"typology": "aislada", "units": req["units"],
       "request": sin("soil")}).json()["request"]["soil"]                              # 2
```

Resultados obtenidos el 2026-10-13:

| # | Petición | Respuesta |
|---|---|---|
| 1 | `POST /api/design` sin `soil` | **200**, 559 alternativas aceptadas |
| 2 | `POST /api/units/rewrite` sin `soil` | **200**, devuelve `soil = {qadm_kPa: 150, gamma_kNm3: 18, Df_m: 1.2}` |
| 3 | `POST /api/units/rewrite` con `soil` sin `qadm_kPa` | **200**, devuelve `qadm_kPa = 150` |
| 4 | `POST /api/units/rewrite` sin `materials` | **200**, devuelve `fc 21, fy 420, γc 24` |
| 5 | `POST /api/design-combined` sin `soil` | **200** |

**Por qué importa.** CLAUDE.md §1: «No inventar parámetros geotécnicos». `qadm`, `γ` y `Df`
son datos del estudio de suelos y del proyecto. La interfaz siempre envía ambos bloques
completos, pero **abrir un archivo de proyecto** (`ui/src/lib/project.ts`, `abrirProyecto`)
y abrir un reciente validan con `/api/units/rewrite`, que **rellena en silencio** lo que
falte: un archivo editado a mano o de una versión anterior sin `soil.qadm_kPa` se abriría
con 150 kPa sin que nadie lo declarara, y el cálculo siguiente lo usaría. Riesgo
agravado porque los datos de ejemplo del programa (`DEFAULT_REQUEST`) usan justamente
`qadm = 150` y `Df = 1.20`: el valor inventado es indistinguible del ejemplo.

**Comportamiento esperado (a decidir).** Opciones, sin preferencia impuesta por la UI:

- **A.** `soil.qadm_kPa`, `soil.gamma_kNm3`, `soil.Df_m` (y `materials.fc_MPa`,
  `materials.fy_MPa`) **obligatorios** en el contrato: 422 con la ruta del campo si faltan.
  Rompe peticiones que hoy confían en el valor por omisión: Codex debe medir cuántas
  pruebas y golden cases lo hacen.
- **B.** Mantener el valor por omisión en `/api/design*` pero que `/api/units/rewrite`
  **informe** los campos rellenados (p. ej. `defaulted_fields: list[str]`) para que la UI
  los muestre como «no declarados» al abrir un archivo. Aditivo; no cambia cálculos.
- **C.** Dejarlo como está y declararlo como limitación del contrato.

**Campos y estados afectados.** Ningún estado de verificación cambia con B o C. Con A
cambia el código HTTP de peticiones incompletas (200 → 422), no ningún resultado de
peticiones completas.

**Qué hace la UI mientras tanto.** Nada que cambie el cálculo. Si se elige B, la UI
marcará los campos rellenados al abrir un archivo o un reciente y bloqueará el cálculo
hasta que el usuario los confirme.

**Pruebas de aceptación.**
1. Las 5 peticiones de la tabla responden según la opción elegida (A: 422 con
   `loc = ["body","soil","qadm_kPa"]`…; B: 200 con `defaulted_fields` no vacío).
2. Una petición completa da resultados idénticos bit a bit antes y después (freeze sin
   cambios).
3. Prueba de UI: abrir un archivo sin `soil.qadm_kPa` no deja el cálculo habilitado sin
   aviso.

**Criterio de cierre.** Decisión registrada por el usuario; contrato y su prueba
implementados por Codex; la UI consume el resultado; ningún baseline cambia.

---

## UI-D8 — Alcance declarado de H2 y del cortante longitudinal de la combinada · DECISIÓN DE INGENIERÍA

**Contrato actual.** `GET /api/reference` publica `limitations` (12 entradas, desde
`LIMITATION_REGISTRY`) y `pass_conditions`. Una de las condiciones para emitir PASS dice:
«Ninguna limitación relevante con capacidad de producir un falso PASS sigue pendiente».
La entrada de punzonamiento es:

```json
{"id": "punching_moment_transfer", "kind": "IMPLEMENTADO",
 "can_cause_false_pass": false, "enforced_by": "punching"}
```

Ninguna entrada cubre:

- **H2** — punzonamiento de columnas de borde y esquina sin la excentricidad del cortante
  respecto del centroide de la sección de 3 o 2 lados. En Wight 15-5 (h = 36 in) el
  original **no cumple** y el programa da **PASS con 0,550**; con el momento referido al
  centroide da **1,024, FAIL** (Claude y Codex coinciden: 1,023845). Posible falso PASS.
  *Revisión 2026-10-14:* el efecto **no tiene un solo signo**. Análisis caso por caso en
  `docs/nota_h2_punzonamiento_borde.md`: lado inseguro en columnas de borde **sin** momento
  de columna (aislada 16: 0,315 → 0,543; combinada K2: 0,584 → 0,795); conservador en la
  zapata exterior de la conectada (Z11: 1,443 FAIL → 0,973 PASS); menos del 1 % en
  interiores. E.060 Fig. 11.12.7(b) trae `Mu − Vu·g` en columna de borde (evidencia que
  aportó Codex): el diagnóstico de `docs/practica/README.md` («la norma no lo dice») queda
  corregido en esa nota. El usuario ordenó **conservar el criterio actual** mientras no
  apruebe otro.
- **Cortante longitudinal de la combinada** en conciliación (C1 de Codex). `b39b320` ya
  aplica la sección a d de la cara; sus baselines y 8 pruebas conservan el criterio
  anterior (máx |V|). K1: `Vu` 945,0 en baseline frente a 640,395 kN del motor. Detalle,
  tabla de las 8 pruebas y resultados en `docs/informe_cortante_longitudinal_combinada.md`.
  El usuario no autoriza cambiar baselines ni expectativas hasta cerrar la conciliación.

**Por qué importa a la UI.** La interfaz muestra, fieles al motor:

- `Vu/φVc` de punzonamiento por columna en la combinada (`CombinedResultsView.tsx`) y
  `punching_ratio` en la aislada;
- el rótulo CONFORME y el recuento de conformes de la combinada (con los datos de
  ejemplo y el recubrimiento declarado: 711 evaluadas, 89 aceptadas, **89 CONFORMES**,
  `ui/src/test/fixtures/combinada.json`), que dependen del cortante en conciliación y, si
  hay columnas de borde, de H2.

La UI **no puede** añadir una reserva por su cuenta: sería declarar un estado de
ingeniería que el motor no declara. Y el motor hoy afirma lo contrario (no hay limitación
pendiente con falso PASS).

**Comportamiento esperado (a decidir con el usuario).** Que el registro de limitaciones
refleje lo que está abierto mientras lo esté. Por ejemplo, entradas como:

| id propuesto | kind | can_cause_false_pass | enforced_by |
|---|---|---|---|
| `punching_edge_corner_shear_eccentricity` (H2) | `NO_IMPLEMENTADO` o el que corresponda | `true` | ids de traza del punzonamiento |
| `combined_longitudinal_shear_section` (C1) | el que corresponda | según la conciliación | `shear_longitudinal` |

Y, si el usuario lo aprueba, que una limitación con `can_cause_false_pass = true`
aplicable a la alternativa impida CONFORME (como ya hace un TBD abierto). **Eso cambia
estados**: requiere decisión, diff por caso y freeze dirigido (CLAUDE.md §11). La mera
publicación de la limitación, sin cambiar estados, sería aditiva.

**Campos y estados afectados.** `GET /api/reference.limitations` (aditivo). Si se decide
que degrade el rótulo: `status`/`status_label`/`can_claim_compliance` de aislada y
combinada en los casos con columnas de borde o esquina — **no aditivo**.

**Qué hace la UI mientras tanto.** Muestra lo que entrega el motor. Ya consume
`limitations` (pestaña Alcance de la aislada); cuando existan las entradas nuevas, las
mostrará junto al `Vu/φVc` de punzonamiento y en el resumen de conformes, filtrando por
`enforced_by`.

**Pruebas de aceptación.**
1. `GET /api/reference` contiene las entradas con `can_cause_false_pass` coherente con
   H2 y C1 mientras sigan abiertos.
2. Wight 15-5 (`docs/practica/`): el resultado no se presenta como conforme sin la
   reserva (según la decisión: limitación visible o estado degradado).
3. Prueba de UI: con una referencia que contenga esas entradas, la vista de la combinada
   las muestra junto a la verificación afectada.

**Criterio de cierre.** H2 y C1 resueltos por decisión (y entonces las entradas se
retiran o cambian de `kind`), o publicados como limitación con su efecto aprobado.

---

## UI-D1 — Rótulo de estado en la aislada

- **Contrato actual:** `POST /api/design` → `AlternativeDetailOut` (`schemas.py:386`) y
  `ComparisonRowOut` (`:446`) solo traen `status` (CheckStatus).
- **Esperado:** `status_label: str = ""`, como `CombinedAlternativeOut.status_label`
  (`:697`), calculado con `engine.results.vocabulary.status_label(status, open_tbds)`
  (fuente única; la aislada no tiene TBD).
- **Estados afectados:** ninguno; es presentación.
- **UI mientras tanto:** muestra el `CheckStatus` crudo y explica la ausencia
  (`ComparadorAlternativas.tsx`); la prueba «no deriva un rótulo de conformidad» lo vigila.
- **Aceptación:** cada fila trae el rótulo igual a `vocabulary.status_label` de su estado;
  freeze sin cambios en `numeros`/`estados` (confirmar si el campo va a `PROSE_FIELDS` u
  `OPTIONAL_WHEN_NONE_FIELDS`).
- **Cierre:** campo publicado + prueba de API; la UI lo muestra y la prueba de UI se
  actualiza para exigirlo.

## UI-D2 — Traza de la combinada por API

- **Actual:** `CombinedDesignResponse` (`schemas.py:789`) no trae `trace`; está solo en
  la memoria HTML.
- **Esperado:** `trace: list[TraceEntryOut]` en cada `CombinedAlternativeOut` del Top-N
  (no en `comparison`, por tamaño), clave `(scope, id)` (CLAUDE.md §7). Indicar en el
  contrato a qué alternativa pertenece.
- **Estados afectados:** ninguno.
- **UI mientras tanto:** el explorador remite a la memoria HTML, ya accesible para
  cualquier alternativa desde el comparador.
- **Dependencia:** incluye el cortante longitudinal en conciliación; conviene publicarla
  después de C1.
- **Aceptación:** las entradas coinciden por `(scope, id)` con las de la memoria HTML de la
  misma alternativa; tamaño de respuesta medido.
- **Cierre:** campo publicado + prueba; el explorador lo consume.

## UI-D3 — TBD de la conectada en el catálogo

- **Actual:** `engine/integration/typology_catalog.py:159`
  `open_tbds=["TBD-C1","TBD-C4","TBD-C11"]` y `:151` «Mientras TBD-C1 siga abierto ninguna
  alternativa alcanza PASS». CLAUDE.md §6: C1 cerrado por declaración (decisión 4), C4 por
  rechazo (decisión 5). Codex corrigió el docstring de `design_connected`, no el catálogo.
- **Esperado:** que Codex confirme la fuente de verdad y actualice el texto si procede.
- **UI mientras tanto:** muestra los pendientes «según el catálogo del motor».
- **Aceptación:** `GET /api/typologies` coherente con CLAUDE.md §6; la prueba de UI del
  inicio sigue pasando (lee el catálogo, no lo fija).
- **Cierre:** catálogo actualizado o discrepancia justificada por escrito.

## UI-D4 — Titular de la conectada

- **Actual:** `engine/reports/connected_report.py:224`: «pendientes sin criterio
  normativo que aplicar», en `ConnectedDesignResponse.headline`. Con la captura de Aragón
  P2 el titular nombra TBD-C1, cuyo criterio es §15.2.6 (CLAUDE.md §8 advierte de este
  error).
- **Esperado:** texto revisado por Codex.
- **UI mientras tanto:** lo muestra tal cual.
- **Cierre:** texto revisado y su prueba.

## UI-D10 — Errores de `/api/units/rewrite` sin campo

- **Actual:** `api/server.py:137`: `HTTPException(422, f"La petición no es válida:
  {exc.error_count()} errores.")`. Comprobado: responde `{"detail": "La petición no es
  válida: 1 errores."}`.
- **Esperado:** `detail = exc.errors()` (lista Pydantic con `loc` y `msg`), que
  `ui/src/lib/errores.ts` ya interpreta (prueba «forma 3»).
- **Estados afectados:** ninguno; mismo código 422.
- **Aceptación:** abrir un archivo con `column.bx_m = "a"` devuelve la ruta
  `request.column.bx_m` o equivalente.
- **Cierre:** cambio + prueba de API; la UI muestra el campo.

## UI-D11 — Normalizador de errores en los clientes de `api.ts`

- **Actual:** los clientes leen `body?.detail?.detail` y pierden las formas texto y lista.
  `ui/src/lib/errores.ts` cubre las tres (8 pruebas).
- **Esperado:** cuando se libere `api.ts`, `if (!res.ok) throw await
  errorDeRespuesta(res);` en cada cliente. Un solo cambio, de quien integre.
- **Cierre:** clientes migrados; `npm test` en verde.

## UI-D7 — Tipos de `api.ts` de la combinada

- **Actual:** `CombinedComparisonRowOut` (`ui/src/lib/api.ts:614`) no declara
  `status_label`, `first_column_edge_distance_m`, `transverse_shift_m`, que
  `schemas.py:706-730` envía.
- **Esperado:** añadirlos como opcionales (archivo reservado por Codex).
- **UI mientras tanto:** tipo ampliado local en el comparador.

## UI-D6 — Viga en el catálogo

- La viga tiene `/api/design-beam` y `/api/report-beam` y no figura en el catálogo; Codex
  la trata como módulo auxiliar. La UI la presenta así (prueba «la viga no se presenta
  como tipología del catálogo»). **Pedido:** confirmar; si se quiere en el catálogo, una
  lista `auxiliary_modules` aparte.

## UI-D13 — Definición publicada de las métricas de metrado · ADITIVO (2026-10-15)

**Contrato actual.** Las alternativas traen `concrete_volume_m3`, `steel_mass_kg`,
`footing_area_m2` y, solo en la aislada, `excavation_volume_m3`; la conectada trae además
`system_length_m` y `beam_span_m`. Qué incluye cada una está escrito en el motor y no viaja
por la API. Ejemplos:

- `AlternativeMetrics.steel_mass_kg` de la aislada es la «parrilla inferior en ambas
  direcciones» (`engine/optimization/metrics.py`);
- el acero de la viga de la conectada se estima sin anclajes ni estribos (CLAUDE.md §13,
  Fase 9b).

**Por qué importa a la UI.** La pestaña Metrados (`docs/metrados_interfaz.md`) muestra los
valores, pero no puede decir qué abarcan sin duplicar una definición del motor. Hoy dice que
el contrato aún no la publica.

**Comportamiento esperado.** Publicarla una sola vez. Por ejemplo, en
`GET /api/reference.metric_definitions`: por tipología y campo, la unidad, qué incluye, qué
excluye y si es estimación. La UI la citaría junto a cada columna.

**Campos y estados afectados.** Ninguno de cálculo: es aditivo.

**Prueba de aceptación.**
- `GET /api/reference` trae una definición por cada campo que usa `ui/src/lib/metrados.ts`.
- Una prueba de UI comprueba que la vista la muestra en la cabecera de su columna.

---

## UI-D12 — Memorias imprimibles completas · PRESENTACIÓN DEL MOTOR (2026-10-15)

**Hecho comprobado en Edge** (`docs/validacion_navegador_memorias_2026_10_15.md` §5). Con
medios de impresión y los márgenes predeterminados de Ctrl+P (718 px útiles):

- La memoria de la **conectada** mide 956 px. La tabla de la traza (940 px) no parte la
  columna Sustitución, así que en papel se pierden **Referencia, Estado y Pendiente**: un
  NO VERIFICADO / TBD-C1 deja de verse (`docs/validacion_navegador_2026_10_15/conectada_traza_A4_cortada.png`).
- La de la **viga** corta hasta 55 px de las últimas columnas.
- Aislada y combinada (COMB-008) caben. La combinada no tiene reglas de impresión: los
  recuadros se parten entre páginas.

**Por qué lo pide la UI.** La UI abre el HTML que redacta el motor y no lo retoca: arreglarlo
en el cliente sería reescribir un documento del motor.

**Comportamiento esperado.** Que las memorias de las cuatro capacidades quepan en A4 sin
perder columnas. Por ejemplo:

- `@page` y saltos como en `html_renderer.py`;
- `word-break` o `white-space: pre-wrap` en las sustituciones;
- o la traza en bloques, como la aislada.

Es presentación: no cambia números, estados ni contratos.

**Prueba de aceptación.**

```bash
npm run test:e2e -- impresion
```

Cero desbordes a 718 px en las cuatro memorias (`e2e/salida/impresion_desbordes.json`).

---

## UI-D5 — Proyectos y documentación

- Ampliación, no bloqueo. Hoy: recientes en `localStorage` (declarado) y archivo
  `.zapata.json`. Si se decide servir los manuales, un `StaticFiles` de solo lectura para
  `docs/manual_usuario.html` y `docs/guia_de_uso.html`.
- *2026-10-16:* Codex implementó `GET /api/documentation` en `codex/tarea` (`aa1c39d`). La
  parte de interfaz está en `claude/tarea` (`DocumentacionEnlaces.tsx`) y se probó en vivo
  contra esa API. Se cierra al integrar las ramas y repetir la E2E
  (`docs/productividad_interfaz.md`).

---

## Ya integrado con contratos existentes (no requiere nada de Codex)

- Memoria de **cualquier alternativa aceptada** desde el comparador con `alternative_id`:
  la aislada busca en `ranking.all_scored` (`server.py:411`), la combinada en
  `comparison`, la conectada en `accepted`. Verificado contra la API real (ALT-001, puesto
  108; COMB-089, última aceptada).
- La memoria y las vistas usan la **petición calculada**, no la del formulario.
- `/api/health`, `/api/typologies` y `/api/reference` en el inicio y los formatos.

## Datos de prueba de la UI y cómo se regeneran

Las pruebas de la interfaz (`npm test`) usan respuestas **reales** del motor capturadas
con `py -3 ui/scripts/capturar_fixtures.py` en `ui/src/test/fixtures/`, cada una con su
procedencia (commit, versión de la API, fecha, endpoint, origen de la petición). Cuando
Codex cambie un contrato o un resultado, regenerarlas y ejecutar `npm --prefix ui test`
muestra qué espera la UI y qué cambió. No contienen ni sustituyen ningún baseline.

## Resultado de integración — 2026-10-14

El contenido anterior conserva las solicitudes y evidencia histórica del 13-10.
El merge autorizado es `69c37e5`; la conciliación de consumidores es `22b3dea`.
Estado actualizado y pruebas exactas en
[acta_integracion_cima_2026_10_14.md](acta_integracion_cima_2026_10_14.md).

| Id | Resultado |
|---|---|
| UI-D1 | `status_label` aislado publicado y consumido; conserva estado crudo y fallback explícito |
| UI-D2 | Traza combinada por alternativa Top-N; selector e identidad; modelo 3D recomendado identificado |
| UI-D3 | Catálogo coherente con C1 por declaración y C4 por rechazo; TBD-C11 permanece |
| UI-D4 | Titular del motor y explicaciones de UI corregidos; los TBD no se presentan como falta universal de norma |
| UI-D5 | Servir manuales por HTTP sigue como ampliación opcional; proyectos/recientes locales disponibles |
| UI-D6 | Viga confirmada como módulo auxiliar; no se incorpora a las tres tipologías del catálogo |
| UI-D7 | Tipos de comparación alineados; TypeScript/build correctos |
| UI-D8 | C1/H2 decididos, implementados y congelados con aprobaciones dirigidas; sin cambios adicionales en integración |
| UI-D9 | Opción A aprobada: cinco datos y bloques explícitos; 422 por campo; archivo incompleto rechazado en navegador |
| UI-D10/UI-D11 | Rewrite conserva ubicación; clientes normalizan errores sin perder mensajes; probado en Node/Vitest |

Se recapturaron las seis fixtures reales desde `22b3dea`; la UI ejecuta 47 pruebas.
Se corrigió además el arrastre de filtros de pendiente entre trazas de distinta
fuente: un filtro de conectada ya no oculta la traza de viga.
No se declara inspeccionada visualmente la ventana emergente de memoria; la
solicitud de COMB-008 y su HTML sí fueron comprobados contra la API real.

## Desarrollo continuo, ciclo 1 — 2026-10-14

UI-D1–D4 y D7–D9 conservan el cierre anterior; D6 conserva su carácter auxiliar.
**UI-D5 cambia solo en su parte backend:** `/api/documentation` enumera los cuatro
manuales permitidos; `/api/documentation/{document_id}` sirve HTML/PDF inline,
con disponibilidad y 404 si falta el archivo. El enlace desde Inicio queda para
Claude y no se declara cerrado el recorrido visual.

También están implementados `/api/load-templates` y `/api/load-templates/preview`,
con propuestas E.060 §9.2, niveles y casos explícitos; siempre requieren revisión
y confirmación antes de incorporarlas al proyecto. No sustituyen combinaciones
de servicio ni certifican un conjunto completo. Los contratos de diseño y
estados actuales permanecen. Cliente/selector de UI quedan para Claude.

Contrato, OpenAPI y ejemplos:
[contratos/ciclo1/README.md](contratos/ciclo1/README.md).
Prioridades, archivos y aceptación para Claude, con dos ciclos paralelos:
[coordinacion_desarrollo_continuo.md](coordinacion_desarrollo_continuo.md).
Resultados nuevos: 39 pruebas backend, 2331 Python completas y 2 omisiones;
47 Vitest, 5 Node, tipos/build/lint correctos.

## Conciliación y paquete paralelo — 2026-10-15

C1/H2 se contrastaron con `b39b320`, los mensajes de aprobación posteriores y
los archivos reales. No hay nuevo cambio de resultados/estados por la
conciliación: el diff protegido sigue siendo exactamente el C1/H2 aprobado.
La memoria HTML corrige el rótulo obsoleto de cortante longitudinal y conserva
la ecuación del motor. La búsqueda conectada elimina trabajo sobrante al llegar
al presupuesto, con salida completa y ranking idénticos en seis escenarios.
Ninguna ruta/campo cambia por esa optimización.

UI-D1–D4 y D7–D9 mantienen su cierre en el candidato integrado; D6 permanece
auxiliar. D5 y el selector de plantillas conservan sus servicios de backend
listos y la integración visual pendiente. La existencia de botones de memoria
no sustituye la prueba real de ventana/impresión.

Claude dispone de asignaciones concretas UI-PROD/UI-MEM, contratos, archivos,
dependencias y dos ciclos siguientes en
[paquete_paralelo_claude_codex_2026_10_15.md](paquete_paralelo_claude_codex_2026_10_15.md).
Codex no toca `ui/src` en este ciclo; Claude puede crear el cliente de productividad
y trabajar en editor/Inicio y pruebas de memoria en su worktree. La futura
transmisión §15.8 y el armado de viga están señalados como contratos provisionales,
sin endpoints que se pretendan existentes.

Evidencia y recomendaciones:
[conciliacion_c1_h2_2026_10_15.md](conciliacion_c1_h2_2026_10_15.md).
Validación actual: 2338 Python correctas y 2 omisiones; 47 UI, 5 Node,
tipos/build/lint correctos. No hay nuevo merge ni autorización implícita de otro.

## Contratos C3/C4 implementados — 2026-10-16

Sustituye la condición provisional de C3/C4 del paquete anterior. Ya existen
cuatro POST aditivos: `/api/column-transfer/check`, `/api/column-transfer/report`,
`/api/beam-layout/check`, `/api/beam-layout/report`. Contratos exactos, OpenAPI,
cinco casos reales y 422 en [contratos/c3_c4/README.md](contratos/c3_c4/README.md).
Lectura desde este worktree; no implica otro merge ni ediciones en Claude.

La entrada es local y SI explícito. `alternative_id` identifica lo declarado,
no consulta una alternativa ni acredita correspondencia. Faltantes/null no se
rellenan. `checks` diferencia aplicable/calculado/verificado/conforme, demanda,
capacidad, ratio, unidad, causa, faltantes y TBD. FAIL puede estar verificado;
NO VERIFICADO no es conforme. `foundation_compliance_assessed=false` siempre.
En viga, `section_status` y `overall_status` son distintos;
`complete_beam_design=false` preserva el límite de anclajes/continuidad/detallado.
`geometry_valid=false` exige no dibujar barras. Coordenadas del DTO, sin recalcular
d, áreas ni capacidades en UI. Memorias desde la petición calculada.

UI-D1–D4 y D7–D9 mantienen el cierre previo en esta rama; D6 sigue auxiliar;
D5 tiene backend disponible. No se reclama cierre visual de los consumidores de
la rama externa de Claude. El commit observado `52f9dca` corresponde a su trabajo
externo de memoria/impresión, no incorporado ni revalidado aquí.
C3/C4 son capacidades aditivas con UI pendiente, no regresiones de D1–D9.

[Acta, fuentes y límites](c3_c4_2026_10_15.md).
[Asignaciones siguientes](paquete_c3_c4_siguiente_ciclo.md): Codex prepara
adaptación de identidad y detalle bilateral; Claude prepara cliente/formularios,
tabla de mecanismos, sección comercial y pruebas reales de memorias C3/C4.
No se reencargan sin comprobación sus tareas de impresión históricas.
