# Contratos que la interfaz necesita de Codex

Fecha: 2026-10-13. Autor: Claude Code (`claude/tarea`). Destinatario: Codex
(`codex/tarea`). Documento de COORDINACIÓN: pide, no decide. Ninguna de estas peticiones
autoriza a cambiar ecuaciones, estados, baselines ni criterios; si alguna lo exigiera, es
decisión de ingeniería (CLAUDE.md §3) y va primero al usuario.

Evidencia leída el 2026-10-13 en `b39b320` (sin commits posteriores en ninguna rama) y,
sin modificarla, la auditoría de Codex `docs/auditoria_arquitectura_contratos_2026_10_13.md`.

Cada petición indica: endpoint y esquema, campos, semántica, compatibilidad con las
tipologías, qué entrega Codex, qué hace la UI mientras tanto y cómo se prueba la
integración. Todo lo pedido es **aditivo** (CLAUDE.md §2).

---

## UI-D1 — Rótulo de estado en la aislada

- **Endpoint/esquema:** `POST /api/design` → `AlternativeDetailOut` (`api/schemas.py:386`)
  y `ComparisonRowOut` (`:446`). Hoy solo `status`.
- **Campo:** `status_label: str`, opcional con `""` por defecto, igual que
  `CombinedAlternativeOut.status_label` (`:697`).
- **Semántica:** `engine.results.vocabulary.status_label(status, open_tbds)`; la aislada no
  tiene TBD, así que es el mapa directo. Fuente única: no duplicar el mapa.
- **Compatibilidad:** combinada y conectada ya lo envían; viga no aplica (una sección).
- **Mientras tanto (UI):** se muestra el `CheckStatus` crudo y se explica la ausencia
  (`ComparadorAlternativas.tsx`, `vistaAislada.sinRotulo`). La UI no deriva el rótulo.
- **Prueba de integración:** el rótulo de cada fila coincide con
  `vocabulary.status_label` del estado de esa fila; snapshot sin cambios numéricos (es
  prosa de presentación; confirmar si `status_label` entra en `PROSE_FIELDS` o en
  `OPTIONAL_WHEN_NONE_FIELDS` del freeze).

## UI-D2 — Traza de la combinada por API

- **Endpoint/esquema:** `POST /api/design-combined` → `CombinedDesignResponse`
  (`schemas.py:789`). No hay `trace`.
- **Campo propuesto:** `trace: list[TraceEntryOut]` en cada `CombinedAlternativeOut` del
  Top-N (no en `comparison`, por tamaño), con `scope` por elemento cuando haya varios
  (`columna:C1`, `zapata`…) — la clave es `(scope, id)` (CLAUDE.md §7).
- **Semántica:** la misma traza que ya consume la memoria HTML de la combinada.
- **Compatibilidad:** aislada (en `top[i].trace`) y conectada (en `trace`, de la mejor por
  costo) ya la exponen. Aclarar en el contrato a QUÉ alternativa pertenece cada traza.
- **Mientras tanto:** el explorador de traza remite a la memoria HTML de la alternativa
  (accesible ya desde el comparador, ver §«Ya integrado»).
- **Prueba:** las entradas por `(scope, id)` coinciden con las de la memoria HTML de la
  misma alternativa; tamaño de respuesta medido.
- **Dependencia:** la traza incluye el cortante longitudinal en discusión (C1 de Codex):
  conviene exponerla después de conciliarlo.

## UI-D3 — Catálogo de tipologías: TBD de la conectada

- **Endpoint:** `GET /api/typologies` ← `engine/integration/typology_catalog.py:159`
  `open_tbds=["TBD-C1","TBD-C4","TBD-C11"]` y `:151` «Mientras TBD-C1 siga abierto
  ninguna alternativa alcanza PASS».
- **Discrepancia:** CLAUDE.md §6 da C1 cerrado por declaración (decisión 4) y C4 por
  rechazo (decisión 5). La auditoría de Codex corrigió el docstring de
  `design_connected`, no el catálogo.
- **Pedido:** que Codex confirme la fuente de verdad y, si procede, actualice el texto del
  catálogo (es texto del motor: requiere su revisión).
- **Mientras tanto:** el inicio muestra los pendientes «según el catálogo del motor»,
  rotulados con su fuente.

## UI-D4 — Titular de la conectada

- **Origen:** `engine/reports/connected_report.py:224`: «pendientes sin criterio
  normativo que aplicar». Llega a la UI en `ConnectedDesignResponse.headline`.
- **Discrepancia:** CLAUDE.md §8 advierte de no decir «sin respaldo normativo» de una
  pregunta que la norma plantea (§15.2.6 para C1).
- **Pedido:** revisión del texto por Codex.
- **Mientras tanto:** se muestra tal cual.

## UI-D5 — Proyectos y documentación

- No existe endpoint de proyectos ni se publica `docs/`. Es AMPLIACIÓN, no bloqueo.
- **Mientras tanto:** recientes en `localStorage` (declarado en pantalla), archivo
  `.zapata.json` validado por `/api/units/rewrite`; los manuales se citan por ruta.
- **Si se decide servir los manuales:** un `StaticFiles` de solo lectura para
  `docs/manual_usuario.html` y `docs/guia_de_uso.html` bastaría; la UI enlazaría a ellos.

## UI-D6 — Viga de conexión en el catálogo

- La viga tiene `/api/design-beam` y `/api/report-beam` pero no figura en el catálogo.
  Codex propone tratarla como módulo auxiliar. La UI ya la presenta así (acceso
  secundario en el inicio). **Pedido:** confirmar; si se quiere en el catálogo, una
  entrada `auxiliary_modules` aparte de `typologies` evitaría presentarla como tipología.

## UI-D7 — Tipos de `api.ts` de la combinada

- `CombinedComparisonRowOut` (`ui/src/lib/api.ts:614`) no declara `status_label`,
  `first_column_edge_distance_m` ni `transverse_shift_m`, que `schemas.py:706-730` sí
  envía. `api.ts` está reservado por Codex: **pedido** añadirlos, opcionales.
- **Mientras tanto:** el comparador los lee con un tipo ampliado local.

---

## Nuevas, encontradas al integrar

### UI-D8 — Alcance declarado de H2 y del cortante longitudinal de la combinada

- **Evidencia:** `GET /api/reference` publica 12 limitaciones (`limitations`); ninguna
  cubre el punzonamiento de borde y esquina (H2) ni el cortante longitudinal de la
  combinada mientras se concilia.
- **Por qué importa a la UI:** la interfaz muestra `Vu/φVc` de punzonamiento por columna
  (`CombinedResultsView.tsx`, columna «Vu/φVc») y `punching_ratio` en la aislada, y en la
  combinada de ejemplo presenta «89 conformes» que dependen del cortante en discusión. La
  UI NO puede advertirlo por su cuenta: sería afirmar un estado de ingeniería que el
  motor no declara.
- **Pedido:** si Codex y el usuario lo aprueban, entradas en `LIMITATION_REGISTRY` con
  `can_cause_false_pass` y `enforced_by` (ids de traza), como las existentes. La UI ya
  consume `limitations` y las mostraría junto a esos valores.
- **Es decisión de ingeniería** (cambia lo que se declara del alcance): no se implementa
  sin aprobación.

### UI-D9 — Valores por omisión del suelo en el contrato

- **Evidencia:** `soil: SoilInput = Field(default_factory=SoilInput)` en
  `schemas.py:196, 607, 925, 1204`, con `qadm_kPa = 150`, `gamma_kNm3 = 18`, `Df_m = 1.20`.
  Comprobado contra la API real: `POST /api/design` **sin** `soil` responde 200 y calcula.
- **Riesgo:** CLAUDE.md §1 prohíbe inventar parámetros geotécnicos. La UI siempre envía el
  suelo, pero abrir un archivo de proyecto valida con `/api/units/rewrite`, que rellena
  los campos que falten: un archivo sin `soil` se abriría con un suelo que nadie declaró.
- **Pedido:** que Codex lo evalúe (¿`soil` obligatorio?, ¿defaults solo para campos no
  geotécnicos?). Cambiar la obligatoriedad es cambio de contrato: decisión.
- **Mientras tanto:** ninguna acción en la UI; registrado.

### UI-D10 — Errores de `/api/units/rewrite` sin campo

- **Evidencia:** `api/server.py:137`: `HTTPException(422, f"La petición no es válida:
  {exc.error_count()} errores.")`. Se pierde qué campo falla; al abrir un archivo mal
  formado, el usuario no sabe qué corregir.
- **Pedido:** devolver `exc.errors()` (forma de lista de Pydantic, `loc` + `msg`), que el
  normalizador de la UI ya interpreta (`ui/src/lib/errores.ts`).

### UI-D11 — Normalizador de errores en los clientes

- `ui/src/lib/errores.ts` (nuevo) interpreta las tres formas de `detail` y conserva la ruta
  del campo; probado contra respuestas reales (404 texto, 422 objeto, 422 lista de
  Pydantic). Los clientes de `api.ts` siguen leyendo solo `detail.detail`.
- **Pedido:** cuando `api.ts` se libere, sustituir el tratamiento de error de los clientes
  por `throw await errorDeRespuesta(res)`. Lo puede hacer cualquiera de los dos; propongo
  que lo haga quien integre, en un solo cambio.

---

## Ya integrado sin pedir nada (contratos existentes)

- **Memoria de cualquier alternativa aceptada** desde el comparador: `POST /api/report`,
  `/api/report-combined`, `/api/report-connected` con `alternative_id`. Verificado: la
  aislada busca en `ranking.all_scored` (`server.py:411`), la combinada en `comparison`, la
  conectada en `accepted`. Probado contra la API real con ALT-001 (puesto 108, fuera del
  Top-5) y COMB-089 (última aceptada).
- **Petición calculada:** resultados, comparador y memoria usan la petición ENVIADA al
  motor, no la del formulario; si esta cambia, la UI lo avisa. Corrige un desfase latente:
  antes, editar un dato después de calcular hacía que la memoria se generara con datos
  distintos de los de la tabla.
- `/api/health` y `/api/typologies` en el inicio.
