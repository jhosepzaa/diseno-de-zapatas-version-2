# Revisión general del programa · 2026-11-19

Pedido del proyectista: «haz una revisión de todo, evaluando posibles errores que haya, y entrégame un informe de todo
lo que podría mejorarse o eliminarse; no estamos en la etapa de optimización».

Este informe es una **auditoría**: hallazgo, evidencia, impacto y recomendación. No cambia ingeniería. Lo que necesita
una decisión del proyectista está marcado como tal.

## Cómo se revisó

- Batería completa de Python: **3530 aprobadas**, 4 omitidas (las omitidas son las de regenerar el congelamiento y la
  lectura real de ETABS, que se saltan a propósito). Duración: 17 min.
- Pruebas de la interfaz (Vitest): **214 aprobadas**. Tipos de TypeScript: sin errores. Compilación: correcta.
- Pruebas de navegador (Playwright): **47 aprobadas, 6 fallidas, 3 omitidas** en 40 min. Ninguna falla es un error de
  ingeniería; detalle en §7.
- Análisis estático propio con el módulo `ast` (no hay herramientas instaladas y no se descargó ninguna): código muerto,
  importaciones sin uso, funciones duplicadas, `except` que silencian errores, marcas TODO.
- Lectura del estado del repositorio, de las ramas y de la auditoría que dejó la sesión de planta el 15-11
  (`docs/revision_avances_claude_2026_11_15.md` en la rama `claude/agente`). Sus hallazgos se volvieron a comprobar
  sobre `main`.

Resultado general: el código está **sano**. No hay errores de sintaxis, ni funciones duplicadas, ni excepciones
tragadas en silencio; el código muerto es poco. Los problemas reales están en el **agente** (va por detrás del motor)
y en el **flujo de entrada** (lo que el proyectista tiene que hacer a mano para que el botón funcione).

---

## 1. Errores confirmados (corregir)

| # | Severidad | Hallazgo | Evidencia | Recomendación |
|---|---|---|---|---|
| E1 | Alta | **El agente puede marcar por su cuenta las declaraciones del sistema de zapatas** (rigidez §15.2.6, punzonamiento con tracción L9, despegue en resistencia E10, supuestos). Esas cuatro son decisiones del proyectista. | `planta/herramientas.py:104`, `RUTAS_PROHIBIDAS_AL_AGENTE` no incluye `plantillas.grupo_zapatas.*`. Lo encontró la sesión de planta el 15-11 y sigue igual en `main`. | Agregar `plantillas.grupo_zapatas*` y `grupos.*.peticion.plantilla*` a las rutas prohibidas, con una prueba que intente la trampa. |
| E2 | Alta | **El agente no lee la traza del sistema de zapatas.** Al explicar por qué algo quedó NO VERIFICADO o RECHAZADO, no ve las verificaciones del motor. | `agente/sesion.py::_traza_motor` busca `accepted[0].id`; la respuesta del grupo no tiene `accepted`, así que devuelve una lista vacía. | Leer `trace` directamente para `grupo_zapatas` (y revisar el eje y la corrida), con una prueba por tipología. |
| E3 | Media | **El conocimiento del agente está desactualizado.** Dice que el cimiento simple o ciclópeo no está disponible y no conoce E4 a E13, el núcleo, el material de ETABS ni TBD-C18. | `agente/conocimiento.py:166`. El agente aprende de `docs/criterios_diseno_para_agente.md` §5 y §6 solo cuando la sesión de planta los carga. | Que la sesión de planta cargue esas fichas. Mientras no lo haga, el agente no conoce las decisiones de los últimos días. |
| E4 | Media, a confirmar | **Las casillas de declaración del panel no llegan a los grupos ya guardados.** Si se desmarca una declaración después de guardar el sistema, el grupo guardado conserva la anterior. | `ProponerTodo.tsx:60` cambia la plantilla del proyecto; el grupo guardado deriva de la copia de la plantilla que lleva su petición (`planta/grupo_zapatas.py::derivar`). Lo diagnosticó la sesión de planta; hoy el panel vuelve a calcular la propuesta, pero no toca un grupo ya aprobado. | Decidir el alcance: si las casillas valen para el sistema guardado, actualizarlo, registrar la acción e invalidar su aprobación; si solo valen para propuestas nuevas, decirlo en pantalla. |
| E5 | Media | **El apoyo de la escalera no se crea al importar.** Un nudo de ETABS con restricción y sin columna ni muro solo se incorpora en «Preparar EDB», un panel plegado que es fácil no abrir. Así faltó en el proyecto 16-11. | `etabs/elementos.py::proponer_elementos` solo propone columnas y muros. Hoy hay un aviso, la suma de las cargas del sismo, que detecta la falta, pero no la corrige. | Proponer el apoyo sin sección ya en la importación de elementos, marcado y desmarcable, igual que el material. |

### Corregidos en esta sesión (para registro)

- Viga descartada por la regla «una viga por par de zapatas», que dejaba el núcleo atado por un solo extremo
  (→ núcleo con una sola zapata, decisión A).
- Losa entre los muros del núcleo sin verificar (TBD-C18, cerrado).
- Muros de albañilería importados como placas (→ material de ETABS).
- Copias de ETABS que se acumulaban en `%TEMP%` (16 carpetas, 152 MB; se borran desde ahora y las viejas en la
  próxima lectura).
- En la grilla, un valor rechazado quedaba escrito en el campo.

## 2. Decisiones de ingeniería pendientes (del proyectista)

| # | Tema | Situación | Opciones |
|---|---|---|---|
| D1 | **Acero superior entre los muros del núcleo** | En el 16-11 lo gobiernan las vigas de C3 y C9, que entregan ±885 kN·m. Hoy se reparte en el ancho total (E.060 §15.4.3): 30 ∅3/4" @ 0,12. | (a) Dejarlo en el ancho total, lectura literal. (b) Tratar la viga como continua a través del núcleo y concentrar ese acero en su línea. |
| D2 | **Placa esbelta entre dos columnas** | Una placa de largo ≥ 4 veces su espesor con columnas en los dos extremos se trata como muro y descansa en una viga (regla `ESBELTEZ_MURO`). Se puso antes de leer el material. Una placa de concreto que toma sismo quizá merezca su propia zapata. | (a) Aplicar la regla solo a la albañilería, ahora que el material se lee. (b) Mantenerla para las dos. |
| D3 | **Muro sin columnas en sus extremos** | El botón lo deja «sin propuesta»: el cimiento corrido simple existe en el motor, pero el botón no lo usa. | Enlazarlo con el corrido simple o ciclópeo (E5). |
| D4 | **Torsión** (TBD-C17, L7) | Por encima del umbral queda NO VERIFICADO. | Aplazado por decisión del proyectista; sigue abierto. |
| D5 | **Lindero propuesto desde el modelo** | Es una propuesta de dibujo, no la propiedad. | Contrastarlo con el plano del terreno en cada proyecto. |

## 3. Integración y repositorio

| # | Hallazgo | Recomendación |
|---|---|---|
| R1 | La rama `claude/agente` tiene **4 commits sin integrar en `main`**: identidad visual «Foundix» (logo, favicon y estilos en 16 archivos de la interfaz) y la auditoría del 15-11. | Integrarlos. Tocan `App.tsx`, `styles.css` y `Cima.tsx`, que también cambiaron en `main`: revisar los conflictos. |
| R2 | La rama `perf/diagrama-campo-combinada` (commit `1614b2e`, 2026-11-11, «resultados idénticos bit a bit», combinada de 40 s a 22–24 s) **nunca se integró** y su copia de trabajo ocupa 70 MB en `.claude/worktrees/`. Es la mejora que más falta hace (§7). | Integrarla con el congelamiento como control y borrar después la copia de trabajo. |
| R3 | **Commits locales sin subir**: `70df031` (TBD-C18) y `4d3b9a2` (grilla y copia de ETABS). | Subirlos cuando lo indique. |
| R4 | **Ramas viejas**: `fase12-placas`, `fase13-*` (6), `integracion-planta-20261108` y dos respaldos `codex/respaldo-*`. | Si ya están en `main`, se pueden borrar (el borrado de ramas se confirma antes). |
| R5 | **Restos en la raíz**: `memoria_calculo.html`, `memoria_combinada.html`, `memoria_conectada.html` (ignorados por git) y la carpeta `output/`. | Borrarlos o moverlos a `proyectos/`. |

## 4. Código que se puede eliminar

Ninguno de estos elementos tiene uso; quitarlos no cambia ningún resultado.

- **Motor sin ningún uso**: `engine/optimization/discard_explainer.py::explain_alternative`,
  `engine/reinforcement/face_reinforcement.py::FaceReinforcementResult`, `api/schemas.py::ErrorResponse`.
- **Interfaz sin ningún uso**: `openReport`, `openCombinedReport`, `openBeamReport` y `openConnectedReport`
  (`lib/api.ts`, antes de la memoria del proyecto), `STATUS_ORDER` y `fetchCatalogo` (`lib/catalogo.ts`).
- **Importaciones sin uso**: 17 en 15 archivos (por ejemplo `math` en `beam/axial_flexure.py`, `CheckStatus` en
  `api/server.py`, `copy` en `planta/edb_planta.py`). Lista completa en el anexo.
- **Usadas solo por las pruebas** (herencia de la Fase 4, informes en texto): `arming_ranker`
  (`rank_arming_solutions`, `render_arming_ranking_text`), `comparison_table`, `ranker.render_ranking_text`,
  `arming_solutions.generate_all_arming_solutions`. Revisar si alguna pantalla las va a usar; si no, retirarlas junto
  con sus pruebas.

## 5. Documentación desactualizada

- `docs/estado_proyecto.md`: última actualización el 2026-11-13. Le faltan la Fase 14 completa (T5, E10 a E13), el
  núcleo, TBD-C18, el material de ETABS, la grilla y la copia temporal.
- `CLAUDE.md` §13, Fase 13: dice «Paso 1 implementado; lo demás, sin implementar», pero los pasos 2 a 6 están
  implementados.
- Hay 188 documentos en `docs/`. Muchos son históricos y valiosos, pero falta un índice que distinga los vigentes de
  los cerrados.

## 6. Mejoras de producto (no son optimización)

1. **Una sola importación desde ETABS.** Hoy son tres pasos separados: leer el modelo, importar elementos y «Preparar
   EDB» (muros, apoyos, archivo nodal). El proyecto 16-11 falló por saltarse el tercero. Propuesta: un asistente que
   lea el modelo y proponga todo junto (elementos con su material, apoyos sin sección, lote, casos de carga) y se
   acepte de una vez.
2. **Revisión de la entrada antes de calcular.** Una lista visible con: cargas del sismo que suman casi cero, ningún
   apoyo sin elemento, cada muro con su tipo, declaraciones marcadas y datos del suelo completos (μ, FS). Hoy esos
   problemas aparecen como un rechazo después de varios minutos.
3. **Tiempo de la propuesta.** El botón tarda de 3 a 8 minutos en el 16-11. No es la etapa de optimizar, pero sí
   conviene mostrar en qué etapa va y permitir cancelar.
4. **Pruebas con el modelo real.** La lectura del material y la limpieza de la copia temporal se probaron sin ETABS.
   Falta una corrida con `D:\Modelos de entrenamiento\Edif 4pisos.EDB`.
5. **Coordenadas negativas fuera de la pestaña Terreno.** La grilla y el lote ya las aceptan, y el motor también. Falta
   revisar a ojo la vista 3D, el plano de la propuesta y la memoria con un lote que empiece en negativo.
6. **Comparación con el PDF de la sesión 17**, zapata por zapata: sigue pendiente.
7. **Duración de la batería de pruebas**: 17 min. Separar las pruebas lentas (búsquedas del grupo) para correrlas
   aparte ayudaría a probar más seguido.

## 7. Pruebas de navegador: las 6 fallas

| Prueba | Causa | Recomendación |
|---|---|---|
| `etabs` y `flujo_completo` | Esperan **29** elementos propuestos desde ETABS y salen **30**: desde la regla «muros entre caras» del 2026-11-12, el muro P6A se parte en P6A-1 y P6A-2 por la columna que tiene en medio. Las pruebas quedaron desactualizadas; el programa hace lo decidido. | Actualizar las dos pruebas a 30 y nombrar P6A-1 y P6A-2. |
| `tipologias` (combinada y conectada) y `metrados` | **Tiempo agotado** esperando el cálculo (más de 5 min). Medido aparte: la combinada de ejemplo tarda **103 s** y la conectada Aragón P2 **100 s**; dentro de la batería, con otras pruebas en paralelo, pasan de 300 s. El commit sin integrar `1614b2e` (§3, R2) bajaba la combinada de 40 s a 22–24 s sin cambiar ningún resultado. | Integrar `1614b2e` (con el congelamiento como control) y, si hace falta, medir dónde se va el tiempo de la conectada. Es el problema de producto más visible: el proyectista espera casi 2 minutos por cálculo. |
| `experiencia_proyecto` (contraste) | La prueba espera que el visor 3D llegue como archivo compilado (`/assets/FoundationViewer-…`), pero la configuración de Playwright arranca el servidor de desarrollo, que lo sirve como `/src/components/FoundationViewer.tsx`. Solo puede pasar contra la versión compilada (`E2E_BASE_URL`). El contraste de colores, que es lo que nombra la prueba, sí pasó. | Hacer que la prueba acepte los dos nombres, o correrla solo contra la versión compilada. |

---

## Anexo · importaciones sin uso

```
engine/beam/axial_flexure.py:47 math
engine/foundation/combined_solver.py:47 STRIP_NODES_NOTE
engine/foundation/connected_solver.py:70 BeamSelfWeightMode
engine/foundation/depth_solver.py:80 compute_eccentricity
engine/foundation/depth_solver.py:92 STANDARD_PRACTICE_REFERENCE
engine/foundation/flexure.py:37 mm_to_m
engine/foundation/footing_axis.py:56 LoadCombinationType
engine/foundation/footing_group.py:42 LoadCombination
engine/foundation/plain_strip.py:42 LoadCombination
engine/optimization/arming_ranker.py:23 CheckStatus
engine/reinforcement/rebar_selector.py:19 RebarSize
engine/reports/report_model.py:21 STATUS_VOCABULARY, VOCABULARY_NOTE
api/server.py:48 CheckStatus
planta/doble_lindero.py:13 _casos_api
planta/edb_planta.py:8 copy
planta/importacion.py:23 geometria
```
