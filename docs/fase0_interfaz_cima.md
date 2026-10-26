# Fase 0 · Preparación de la integración CIMA · 2026-10-26

Plan: `docs/plan_integracion_interfaz_cima.md`. Esta fase no cambia comportamiento.

## 1. Respaldo

- Etiqueta `pre-interfaz-cima-2026-10-26` sobre `0eb008c` (`main`), anotada.
- Diseño de referencia en `docs/diseno/cima_interfaz/`, versionado en `a5070e1`.

## 2. Inventario: interfaz actual frente al diseño

### 2.1 Pantallas y piezas actuales, y su destino

| Hoy (`ui/src/`) | Qué es | En el diseño | Destino |
|---|---|---|---|
| `Inicio.tsx` | Tarjetas por tipología, proyectos recientes, enlaces a documentación | No aparece | **Decisión DI-2.** Propuesta: conservarlo como pantalla de abrir o crear proyecto |
| `Cima.tsx` · `CimaHeader` | Encabezado: selector Aislada / Combinada / Conectada / Viga, nombre, unidades, Datos, Calcular | Encabezado oscuro con proyecto y nivel, Deshacer y Rehacer, unidades; pestañas 01 Terreno, 02 Columnas y Placas, 03 Cimentación 3D | **Se sustituye.** El selector de tipología deja de ser la navegación principal (DI-1, DI-2) |
| `RielTecnico.tsx` | Riel izquierdo: Inicio, Datos, Modelo, Resultados, Alternativas, Traza, Propiedades | No aparece; en su lugar, el panel «Contenido seleccionado» | **Se sustituye** en las pestañas 01 y 02; en la 03, decisión de fase 2 |
| `InputPanel`, `CombinedInputPanel`, `ConnectedInputPanel` y `BeamInputPanel`, con `SharedInputs` | Datos por tipología: Unidades, Proyecto, Materiales, Suelo, Declaraciones, Columnas, Viga, Límites, Búsqueda | Suelo → pestaña Terreno; columnas y cargas → pestaña Columnas y Placas | **Se reparten.** Ver huecos en §2.3 |
| `CargasPorTipo`, `LoadCasesEditor`, `PropuestaCombinaciones` | Cargas CM/CV/SX/SY, modos avanzados, plantillas | Tabla de cargas por elemento y combinaciones | **Se conservan**: es la tabla de cargas del elemento. Las combinaciones vienen del motor |
| `SiteLimitsPanel` | Linderos por distancias | Polígono del lote | **Se sustituye** por el polígono; la conversión a linderos se decide en DI-5 |
| `FoundationViewer`, `viewer3d/*` y `PanelPropiedades` | Visor 3D, selector de alternativa y propiedades | Pestaña 03 Cimentación 3D (del diseño anterior, ya integrado) | **Se conserva** como pestaña 03; pasa a mostrar todas las cimentaciones de la planta (fase 8) |
| Dock: `ResultsView` (y sus variantes combinada, conectada y viga), `ComparadorAlternativas`, `MetradosView`, `ExploradorTraza`, `DetailChecks` (C3/C4) y `SteelWorkspace` (acero) | Resultados, alternativas, metrados, traza, detalle y acero | No aparece | **Se conserva** en la pestaña 03. Su ubicación exacta se decide en la fase 2 |
| `PendientesNoVerificado` | Por qué dice NO VERIFICADO y cómo se resuelve | No aparece | **Se conserva** (plan §7) |
| Memoria de cálculo (`useMemoria` y los informes del motor) | Informes HTML por alternativa | No aparece | **Se conserva**; se amplía a memoria del proyecto en la fase 10 |
| Herramienta Viga (`BeamInputPanel`, `BeamResultsView`) | Verificación de sección de viga | No aparece | **Decisión DI-2** |

### 2.2 Lo nuevo del diseño

Todo esto es nuevo en el programa:
- pestaña **Terreno**: suelo, zona y polígono del lote;
- pestaña **Columnas y Placas**: editor en planta, columnas, placas y placas en L, ejes,
  cotas y área tributaria;
- ventana **Extraer cargas de ETABS**;
- **deshacer y rehacer**, **SNAP**, **barra de estado** con coordenadas y avisos, y
  **atajos de teclado**.

### 2.3 Huecos: lo que el programa necesita y el diseño no ubica

Son datos obligatorios del cálculo. Sin un sitio en el diseño nuevo no se podría calcular, y
se resuelven en la fase 1 (decisiones) y la fase 2 (sistema visual):

| Dato | Hoy en | Por qué hace falta |
|---|---|---|
| Unidades de entrada y de presentación | Datos › Unidades | El diseño fija «SI · m · kN · kPa»; el programa deja elegir (CLAUDE.md §9 bis) |
| Materiales: f'c, fy, tipo de barra, peso unitario | Datos › Materiales | Sin ellos no hay diseño |
| Declaraciones de la conectada: modelo, reparto del par, apoyo, peso y rigidez de la viga | Datos › Declaraciones | Obligatorias y sin valor por defecto (CLAUDE.md §13) |
| Viga de conexión (b, h, d, z_b) y ganchos por zapata | Datos › Viga, Columnas | Datos del proyectista |
| Recubrimiento superior y exposición (combinada) | Datos | Obligatorio |
| Rangos de búsqueda y Top-N | Datos › Búsqueda | Opcional (hay búsqueda automática) |
| μ, cohesión, FS, área efectiva, 30 %, roca | Datos › Suelo | Estabilidad y presiones |
| Guardar, abrir y proyectos recientes | Encabezado e Inicio | Persistencia |
| Resultados, alternativas, metrados, traza, C3/C4, acero y memoria | Dock | Es el producto del programa |

## 3. Línea base de pruebas

Corridas del 2026-10-26 sobre `0eb008c`, sin ningún cambio de código:

| Suite | Resultado |
|---|---|
| pytest (`py -3 -B -m pytest -q`) | **2660 passed, 2 skipped** (7 min 15 s) |
| Vitest | **136/136** (22 archivos) |
| `npm run build` y ESLint | limpios |
| Playwright E2E (Edge) | **25/25**. En la corrida completa, 23 passed y 2 failed por tiempo agotado; las dos se repitieron solas y pasaron: «C3 asociación real desde combinada» (5,9 s) y «metrados combinada» (1,5 min). Ver F0-1 |

### 3.2 Hallazgos de la línea base

| # | Hallazgo | Evidencia | Severidad | Qué se hace |
|---|---|---|---|---|
| F0-1 | La corrida E2E completa duró «10,0 h» y dos pruebas agotaron su tiempo | El reloj de Playwright marca 3,0 h en una sola prueba: el equipo se suspendió durante la corrida. Repetidas solas, pasan | baja (entorno) | Ninguno en el programa. Antes de cada corrida larga, evitar la suspensión del equipo |
| F0-2 | El primer cálculo de la aislada en el script de capturas no respondió en 180 s; repetido, sí | Con la misma petición: 16 s por curl directo, 61 s dentro de la interfaz, y la prueba E2E de la aislada tardó 1,3 min. Quedaban 8 procesos del barrido conectado abiertos por la E2E | media (rendimiento) | Entra en la **fase 7**, que pasa a incluir la aislada y no solo la conectada; perfilar con los procesos del barrido conectado ya levantados |

## 4. Capturas de la interfaz actual

Las genera `docs/analisis/interfaz_cima/capturas_fase0.mjs` (Playwright con Edge, contra la
API en 8000 sirviendo `ui/dist`) y las deja en `docs/diseno/capturas_actuales/`:

| Archivo | Pantalla |
|---|---|
| `01_inicio.png` | Inicio |
| `02_aislada_datos.png`, `02_aislada_visor.png` | Aislada: datos y visor |
| `03_combinada_datos.png`, `03_combinada_visor.png` | Combinada: datos y visor |
| `04_conectada_datos.png`, `04_conectada_visor.png` | Conectada: datos y visor |
| `05_aislada_resultado.png` | Aislada calculada: visor con la recomendada |
| `06_aislada_dock_resultados.png` | Dock de resultados |

## 5. Estado y siguiente paso

La fase 0 queda **cerrada**: hay respaldo, referencia, inventario, línea base en verde y
capturas. La siguiente es la **fase 1**, el documento de decisiones DI-1 a DI-12, sin código.
Los huecos de §2.3 se suman a esas decisiones.
