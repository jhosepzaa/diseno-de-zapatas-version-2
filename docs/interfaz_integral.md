# Interfaz integral — inicio, navegación técnica, comparador y traza

Fecha: 2026-10-13. Rama `claude/tarea`. Alcance: **solo `ui/` y este documento** (más una
fila en `estado_proyecto.md`). El motor, la API, los baselines y las pruebas de ingeniería
no se modificaron.

Parte de la interfaz CIMA (`docs/interfaz_cima.md`), que se conserva entera: visor 3D,
cajón de datos, panel de propiedades, dock de resultados y sus vistas por tipología.

## 1. Auditoría previa

| Pieza | Estado encontrado |
|---|---|
| Tecnología | React 18 + TypeScript + Vite 5, three / @react-three. Sin router, sin lint configurado, sin tests de UI |
| Armazón | `Cima.tsx`: cabecera con selector de tipología en pestañas, cajón de datos, panel de propiedades, dock |
| Formularios | Uno por tipología (`InputPanel`, `CombinedInputPanel`, `ConnectedInputPanel`, `BeamInputPanel`), con unidades por el motor |
| Visor 3D | `FoundationViewer` + `viewer3d/` para aislada, combinada, conectada y viga |
| Resultados | Top-N, tabla, Pareto, descartes, alcance y memoria por tipología |
| Traza | `TraceView`: grupos fijos de la aislada y filtro «solo lo que no es PASS» |
| Proyectos | Guardar/abrir archivo validado por `/api/units/rewrite`; una memoria por tipología en el navegador |
| Endpoints sin uso en la UI | `GET /api/health`, `GET /api/typologies` |

Faltaba respecto del encargo: inicio con proyectos recientes, selector de tipología como
pantalla, barra lateral técnica, comparador de alternativas común, explorador de traza,
indicador de conexión con el motor y rotulado de los datos de ejemplo.

## 2. Qué se añadió

| Componente | Archivo | Fuente de los datos |
|---|---|---|
| Inicio: selector de tipología, recientes, documentación | `components/Inicio.tsx` | `/api/typologies` (base normativa, regla de aceptación, pendientes, capacidades, diferencias conocidas), `/api/health`, registro local |
| Glifos de planta | `components/GlifoTipologia.tsx` | ninguno (icono) |
| Barra lateral técnica | `components/RielTecnico.tsx` | ninguno (navega) |
| Comparador de alternativas | `components/ComparadorAlternativas.tsx` | `table` (aislada), `comparison` (combinada, conectada), descartes y rechazos del motor |
| Explorador de traza | `components/ExploradorTraza.tsx` | `top[i].trace` (aislada), `trace` (conectada, viga) |
| Cliente de consulta | `lib/catalogo.ts` | tipos de `/api/health` y `/api/typologies` |
| Proyectos recientes | `lib/recientes.ts` | petición + resumen LITERAL del último cálculo |
| Datos de ejemplo | `lib/ejemplos.ts` (`coincideConEjemplo`) | compara con los `DEFAULT_*`, que **siguen en `App.tsx`** |

Cambios aditivos en archivos existentes:

- `App.tsx`: los `DEFAULT_*` no se movieron —`tests/test_connected_presentation_phase4e.py` comprueba allí que las declaraciones de la conectada arrancan vacías; un primer intento de extraerlos rompió esa prueba y se revirtió—. Se añade: vista `inicio | diseno`, riel, pestañas del dock (Resultados · Alternativas ·
  Traza), panel de propiedades plegable, salud del motor, anotación de recientes.
- `Cima.tsx`: props opcionales `salud`, `ejemplo`, `onInicio` en la cabecera y `pestanas`
  en el dock. Sin ellas, el comportamiento es el anterior.
- `TraceView.tsx`: `EquationBlock` exportado y muestra `open_tbd`, que antes no se veía en
  el bloque.
- `styles.css`: una sección al final; no se renombró ninguna clase.

## 3. Reglas que se respetaron

1. **Nada se calcula en la interfaz.** El comparador no ordena por ningún criterio propio
   (conserva el orden del motor), no marca «la mejor» y no recalcula puntajes ni Pareto.
   El explorador filtra y agrupa entradas ya resueltas.
2. **El rótulo del vocabulario único solo aparece si el motor lo entrega**
   (`status_label`). La aislada no lo entrega: se muestra el `CheckStatus` crudo y se dice
   por qué. Derivarlo aquí sería duplicar el mapa de `engine/results/vocabulary.py`
   (CLAUDE.md §5).
3. **Rótulo y estado crudo van juntos** en combinada y conectada; en la conectada se
   añaden los `open_tbds` y «Lo implementado» (`implemented_checks_status`) por separado,
   para que un PASS de lo implementado no se lea como conformidad.
4. **NO VERIFICADO con y sin `open_tbd`** se distinguen en el explorador: hueco del
   motor/norma frente a dato que el proyectista puede declarar (CLAUDE.md §6).
5. **Datos de ejemplo rotulados.** Mientras la petición sea idéntica al ejemplo, la
   cabecera, la tarjeta de tipología y el reciente dicen «Datos de ejemplo». «Cargar
   ejemplo» pide confirmación antes de reemplazar datos del usuario.
6. **Recientes honestos.** Viven en `localStorage`, lo dice la pantalla, y no sustituyen a
   guardar el archivo. El resumen del último cálculo copia campos de la respuesta
   (recuentos, `overall_status`, `status_label`, `can_claim_compliance`); si la petición
   cambió después, se marca «desactualizado». Al abrir, la petición se valida contra el
   contrato (`/api/units/rewrite`) igual que un archivo, y el resultado anterior se borra:
   no corresponde a los datos cargados.
7. **Unidades.** El comparador escribe longitudes, presiones y fuerzas con el
   formateador del motor (`/api/reference`); volumen y masa quedan en m³ y kg (§9 bis).

## 4. Cobertura por tipología

| | Aislada | Combinada | Conectada | Viga |
|---|---|---|---|---|
| Tarjeta en el selector, con catálogo del motor | sí | sí | sí | acceso secundario (no está en el catálogo) |
| Formulario propio | sí (existente) | sí | sí | sí |
| Visor 3D | sí (existente) | sí | sí | sí |
| Comparador | `table` | `comparison` | `comparison` | no aplica: una sola sección |
| Motivos de descarte / rechazo | `discarded` | `discard_groups` | `rejections_by_reason` + ejemplo | — |
| Hipótesis declaradas en el comparador | criterio §15.7, L/B, área efectiva, 30 %, ganchos | dirección, rangos, posición, recubrimiento superior | modelo, par, apoyo, peso propio, rigidez, sección | — |
| Explorador de traza | por alternativa del Top-N | **no**: la API no la entrega | mejor alternativa y sistema | sí |
| «Ver en el modelo» | cualquier alternativa del Top-N | la de la escena | la de la escena | — |

## 5. Verificación

- `npx tsc --noEmit -p .` limpio; `npm run build` correcto (aviso de tamaño de chunk,
  preexistente).
- Navegador, con API y UI reales: inicio con catálogo y salud; aislada de ejemplo calculada
  (804 geometrías, 559 aceptadas), comparador con tres alternativas, explorador con
  filtros; conectada Aragón CR2 P2 abierta desde recientes (validada por el motor) y
  calculada (5098 ternas, 215 aceptadas, todas NO VERIFICADAS por TBD-C1 porque el archivo
  no declara la rigidez). Consola sin errores. A 375 px, sin desplazamiento horizontal.
- Suite de Python: 2156 pasan, 12 fallan, idénticos a `HEAD` (ver §7).

## 6. Limitaciones y dependencias de contrato

Para quien trabaje en el motor o la API (Codex):

| Id | Qué falta | Efecto hoy en la UI |
|---|---|---|
| UI-D1 | `status_label` en `AlternativeDetail` y `ComparisonRow` de `/api/design` | la aislada muestra el `CheckStatus` crudo, sin rótulo CONFORME / NO VERIFICADA… |
| UI-D2 | `trace` en `/api/design-combined` (al menos de las alternativas del Top-N) | el explorador de la combinada remite a la memoria HTML |
| UI-D3 | `/api/typologies` declara `open_tbds = [TBD-C1, TBD-C4, TBD-C11]` para la conectada; CLAUDE.md §6 da C1 por cerrado por declaración y C4 por rechazo | el selector muestra lo que dice el catálogo, rotulado como tal. Es texto del motor: corregirlo exige propuesta y aprobación (§3) |
| UI-D4 | El titular de la conectada (`headline`) sigue diciendo «sin criterio normativo que aplicar (TBD-C1)», ya señalado en `interfaz_cima.md` §4 | se muestra tal cual |
| UI-D5 | No hay endpoint de proyectos ni se publica `docs/` | recientes solo locales; el inicio da la ruta de los manuales en vez de un enlace |
| UI-D6 | La viga no figura en el catálogo de tipologías | acceso secundario en el inicio |
| UI-D7 | `CombinedComparisonRowOut.status_label` y `first_column_edge_distance_m` llegan por la API pero no están en el tipo de `api.ts` | el comparador los lee con un tipo ampliado local, sin tocar `api.ts` |

Limitaciones de la propia interfaz:

- Los formularios no se partieron por secciones navegables desde el riel: siguen siendo
  los paneles existentes en el cajón. Hacerlo es refactor de los cuatro paneles.
- El comparador lista todas las aceptadas sin paginar (cientos de filas son manejables;
  miles no se han probado).
- El visor 3D no cambió: las limitaciones de `interfaz_cima.md` §2 siguen vigentes
  (armadura solo en la aislada, cargas solo en modo directo).
- No hay tests automáticos de UI ni lint en el proyecto.

## 7. Suite de Python y baselines

No se tocó ningún archivo de `engine/`, `api/` ni `tests/`. Resultado de la suite completa:
**2156 pasan, 2 se saltan, 12 fallan** — en esta rama y, con el MISMO conjunto de fallos,
en una copia limpia de `HEAD` (`b39b320`) extraída con `git archive`. Los 12 son
preexistentes y todos de la zapata **combinada**, en torno al cortante longitudinal:

- `tests/freeze/test_freeze_isolated.py::test_numeros_congelados` — K1, K2, K3, K4
  (p. ej. K1: `shear_longitudinal.Vu_kN` 945,0 → 640,395);
- `tests/test_combined_footing_phase2.py::test_el_cortante_sale_del_diagrama_y_no_de_una_formula_de_voladizo`;
- `tests/test_combined_shear_concrete_only_cv.py` — 5 pruebas;
- `tests/test_validacion_aragon_3_5_combinada.py` — 2 pruebas.

No se regeneró ni se tocó nada (CLAUDE.md §3 y §11): queda para revisión y decisión.

## 8. Iteración 2 (2026-10-13): memoria por alternativa, índice de datos, errores

Plan acordado con el usuario (puntos 1–5 de la auditoría de estado). Solo `ui/` y `docs/`;
`ui/src/lib/api.ts` no se tocó (reservado por Codex). Peticiones de contrato en
`docs/contratos_ui_codex.md`.

| Punto | Qué | Archivos |
|---|---|---|
| 1 | **Memoria de cualquier alternativa aceptada** desde el comparador, con el `alternative_id` que ya admiten los tres endpoints de informe. La pestaña se abre en el mismo clic (antes se abría tras esperar y el navegador la bloqueaba; en combinada y conectada, en silencio) y muestra el error si lo hay | `lib/memoria.ts` (nuevo), `ComparadorAlternativas.tsx`, `App.tsx` |
| 1 | **Petición calculada.** Resultados, comparador y memoria usan la petición ENVIADA al motor; si el formulario cambia después, aviso «Los datos cambiaron después del cálculo». Antes, la memoria se pedía con la petición vigente: editar un dato tras calcular daba la memoria de otros datos bajo la misma alternativa | `App.tsx` |
| 1 | Corregido: el comparador escribía la sección de la viga de la conectada como si fuera SI; es una entrada en la unidad de la petición | `ComparadorAlternativas.tsx` |
| 2 | **Índice de secciones** del cajón de datos, leído de los paneles ya renderizados (distinto por tipología, sin segunda lista), con marca en las secciones que el propio panel muestra con aviso o error y el estado «listo / faltan datos» de `onListo`. Insignia en el riel | `IndiceSecciones.tsx` (nuevo), `Cima.tsx`, `App.tsx` |
| 3 | **Normalizador de errores** para las tres formas de `detail`, con ruta de campo. Probado contra la API real; pendiente de conectarlo a los clientes de `api.ts` (UI-D11) | `lib/errores.ts` (nuevo) |
| 4 | Resumen del dock: cuántas aceptadas son CONFORMES (combinada, conectada) y «sin conformidad demostrada» si `can_claim_compliance` es falso; en la aislada, el recuento crudo `status_histogram` | `App.tsx` |
| 5 | **Carga diferida del 3D**: visor principal y escenas de resultados con `React.lazy`. Paquete inicial de 1 322 kB a 378 kB; `three` (684 kB) solo al dibujar | `App.tsx`, `AlternativeDetailView.tsx`, `CombinedResultsView.tsx`, `ConnectedResultsView.tsx` |

Dos ajustes para no romper pruebas que leen la UI como texto, sin tocar las pruebas: las
llamadas `runDesign(normalizarColumnas(request))` (y las de combinada y conectada) se
conservan literales (`tests/test_columnas_rectangulares_ui.py`), y los `DEFAULT_*` siguen
en `App.tsx`.

Verificado contra la API real (servidor local): memoria de ALT-001 (puesto 108, fuera
del Top-5) y de COMB-089; combinada calculada con recubrimiento superior declarado en la
pantalla (711 evaluadas, 89 aceptadas, 89 conformes según el motor — cifras que dependen
del cortante longitudinal en conciliación, ver UI-D8); índice en las cuatro vistas; aviso
de desfase al editar y al deshacer; 375 px sin desplazamiento horizontal. La apertura real
de la pestaña con un clic de usuario no pudo comprobarse con la ventana oculta: se probó
sustituyendo `window.open` por un iframe y, con clic sintético, que el bloqueo se informa.

## 9. Pruebas de interfaz y lint (2026-10-13)

Autorizado por el usuario. Dependencias de desarrollo nuevas (npm, `ui/package.json`):
`vitest`, `jsdom`, `@testing-library/react`, `@testing-library/dom`,
`@testing-library/jest-dom`, `@testing-library/user-event`, `eslint`, `@eslint/js`,
`typescript-eslint`, `eslint-plugin-react-hooks`, `globals`. Scripts: `npm test`
(`vitest run`), `npm run test:watch`, `npm run lint` (`eslint .`). Configuración en
`ui/vitest.config.ts` (aparte de `vite.config.ts`, que no se tocó), `ui/eslint.config.js`
y `ui/src/test/setup.ts`.

**Datos de prueba reales.** `ui/scripts/capturar_fixtures.py` llama a la API en proceso
y guarda en `ui/src/test/fixtures/` las respuestas del motor a peticiones de ejemplo, cada
una con su procedencia (commit, versión de la API, fecha, endpoint, origen de la
petición). Ningún resultado de ingeniería se inventa en las pruebas. Las pruebas de
transporte (errores, apertura de la memoria) usan cuerpos con la forma exacta observada en
la API y lo dicen.

| Archivo | Qué vigila |
|---|---|
| `lib/errores.test.ts` | las tres formas de `detail` y cuerpos no JSON |
| `lib/recientes.test.ts` | los resúmenes copian campos del motor; «desactualizado»; almacenamiento corrupto |
| `lib/memoria.test.ts` | la pestaña se abre antes de esperar; bloqueo informado; error escrito y lanzado; la viga no envía `alternative_id` |
| `components/ComparadorAlternativas.test.tsx` | no deriva CONFORME en la aislada; rótulo, estado crudo, TBD e «implementado» separados en la conectada; columnas propias de cada tipología; límite de tres; memoria por id; entradas en su unidad |
| `components/ExploradorTraza.test.tsx` | recuentos y filtros por estado, búsqueda, `open_tbd` |
| `components/IndiceSecciones.test.tsx` | secciones leídas del formulario, avisos, actualización |
| `components/Inicio.test.tsx` | tarjetas del catálogo real, viga como módulo auxiliar, motor caído, recientes |
| `viewer3d/model.test.ts` | rótulos de cota con las cotas reales de la combinada |

Comprobación por mutación (CLAUDE.md §12): reintroducir el defecto de la regex hace fallar
2 pruebas de `textoCota`; hacer que el comparador derive «CONFORME» en la aislada hace
fallar «no deriva un rótulo de conformidad». Ambas mutaciones revertidas.

**Defecto encontrado por el lint y corregido** (presentación, sin efecto en el motor):
`viewer3d/model.ts`, `textoCota`, la expresión regular llevaba un carácter de retroceso
(0x08) donde iba `\b`; los rótulos de cota del tipo «1.40 m al eje de C1» no se
reconocían y se mostraban sin sustituir el número por el medido en la unidad del usuario.

**Limitaciones.** `npm audit`: 0 vulnerabilidades en dependencias de producción; las
advertencias son de desarrollo (esbuild de Vite 5, preexistente, y la cadena de Vitest 2)
y su corrección exige saltos de versión mayor (Vite 6+/Vitest 3+), que no se hicieron. Las
capturas pesan ~1 MB y no entran en el paquete de la aplicación. No hay pruebas de
extremo a extremo con navegador: el recorrido se verificó manualmente contra la API real.
