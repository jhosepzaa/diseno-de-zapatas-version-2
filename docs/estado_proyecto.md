# Estado del proyecto

Documento vivo. Se actualiza al cerrar cada fase. Las reglas estables están en `CLAUDE.md`.

Última actualización: 2026-11-13.

## Corrección de identidad modal en ETABS · 2026-11-13

Entrega de planta **f3a07c3**, pendiente de integración en main. El lector conserva
ModeNumber y distingue fuentes por caso y modo. En Proyecto final.EDB, MODOX usa
Modal/1 y MODOY Modal/3. Se corrige el rechazo falso de la vista previa y se conservan
los duplicados reales. Se requiere volver a leer los EDB abiertos con el lector anterior.

Regresión de 216 aprobadas/1 omitida, 17 focales finales aprobadas, tres mutaciones
detectadas y 142 vectores reales contrastados. Cero llamadas a Anthropic.
Queda pendiente revisar las magnitudes finales del sismo y el papel de los modos como
referencia de signos. No se introdujo ningún escalamiento ni se modificó un proyecto real.
Detalle en docs/correccion_etabs_identidad_modal_2026_11_13.md.

## Criterios preliminares de vigas y recubrimiento · 2026-11-12

El proyectista autoriza defaults informados para el agente. Se activa en el edificio
actual un catálogo determinista de doble lindero, con procedencia y confirmación
individual. Cara superior enterrada 50 mm, viga con recubrimiento preliminar de 75 mm,
estribo 3/8 y barra inicial 5/8 para d. Se conservan V1/L7 y las entradas explícitas.
El agente propone activar el catálogo mediante una tarjeta, sin escribir los números.

El apoyo y el d fijo supuestos conservan NO VERIFICADO hasta confirmar sus condiciones.
La rigidez conserva su declaración, y queda pendiente si falta. El peso EXPLICITO de
los ejes vía espera una ampliación del motor. Se registró el pedido a la sesión principal.
Detalle en docs/criterios_preliminares_vigas_2026_11_12.md.

Validación local de esta entrega. Python completo 3345 aprobadas/4 omitidas con
congelamientos, 201 Vitest, lint, build, recorrido de navegador y tres mutaciones
detectadas. La tarea conserva el crédito de Anthropic para uso del proyectista.

## Fase 14 · Cimentación de toda la edificación, como la sesión 17 · 2026-11-13

Entrega de planta **5533952**, pendiente de integración en main.
La planta incorpora el botón local **Proponer toda la cimentación**, con progreso,
plano de huellas/vigas y aplicación como grupos pendientes. No usa Anthropic. Incluye
archivo nodal EDB, declaración de albañilería/confinamiento y apoyo sin sección; la
lectura de Proyecto final.EDB conserva 24 columnas, 13 paños y la escalera 216, con
71 apoyos únicos. El agente conoce las reglas y conserva el resumen de la propuesta
aplicada. E1/E2 y la corrida ciclópea todavía esperan sus contratos del motor; la planta
solo prepara ejes y tramos, sin inventar DTO. Entrega y validación:
`docs/fase14_entrega_planta_total.md` y registro común de coordinación.

Pedido del proyectista, con el PDF «Sesión 17: Diseño de cimentaciones en SAFE» como referencia de
comparación. Decisiones E1 a E3: lindero con zapata por columna al ras, viga por eje y cimiento corrido
ciclópeo; cuerpo rígido por eje; botón con reglas del programa. Hecho: importación de ETABS al ras del
lindero (`a9b0e22`; con el lote sobre los ejes se importan los 37 elementos de «Proyecto final.EDB»),
integración de la rama de planta (`5475cdd`: perfil preliminar de vigas, manual, identidad modal), análisis
y encargo a la sesión de planta. **Motor (2026-11-13/14):** eje de zapatas conectadas (E1, E2, E4), corrido simple o
ciclópeo (E5), contrapeso (E6) y grupo de zapatas con vigas en X y en Y (E7, la solución del eje 8), con sus
rutas. Corregido un defecto real de la viga de conexión (As = NaN quedaba CONFORME). Decididas el
2026-11-14: E8 (la viga toma la flexión de la zapata en su dirección), E9 (sin deslizamiento ni volteo en zapatas
atadas), cuantía máxima de §21.5.2.1 en las vigas y C3. Con ellas el eje 8 tiene solución sin FAIL (queda la
declaración L9 del punzonamiento en tracción). Regeneración del congelamiento (solo entradas nuevas en PASS) pendiente
de aprobación. Detalle en `docs/fase14_cimentacion_como_sesion17.md` §7 y §8;
criterios para el agente en `docs/criterios_diseno_para_agente.md`.

## Importación de ETABS: muros entre caras · 2026-11-12

Defecto reportado por el proyectista: los muros de ETABS llegan al eje de la columna o del muro que los recibe
y no se podían importar junto a ellos. Decisiones del mismo día: el muro empieza en la cara de la columna o del
muro continuo (T); en una esquina en L la conserva el más largo; una columna en medio parte el muro en dos
tramos. En el modelo «PLACA 1a» quedan 1 de 13 superposiciones (C18 en la placa en L P8, fuera de alcance) y
ningún apoyo ambiguo. Detalle en `docs/etabs_muros_entre_caras.md`.

## Pestaña Terreno: grilla de ejes y limpieza · 2026-11-12

Pedido del proyectista. Solo interfaz; motor, API, planta y congelamiento sin cambios. Se quitan de la
pestaña S, TP, TL, V̄s30 y Z, que la cimentación no usa; el tipo de suelo y la zona se conservan,
compactos y opcionales, porque alimentan el aviso de E.030 art. 65.1. Grilla de ejes con separaciones
editables, imán y vértices que siguen a los ejes; es ayuda de dibujo, en metros, guardada en el navegador
(no en el archivo). Detalle, pruebas y la decisión que queda abierta en `docs/terreno_grilla_y_limpieza.md`.

## Agente real y enlace de cuatro columnas · 2026-11-12

**Integrado en `main` el 2026-11-12 (merge `a979f1b`, respaldo `respaldo-main-antes-agente-parte-b-20261112`)**, con los dos pedidos de la planta resueltos en el commit siguiente: `api/pendientes.py` da a `rigid_body_premise` la misma acción que a `uniform_pressure_premise` (la levanta la misma declaración de §15.2.6), y el cuadro de la memoria conjunta toma b y h de la viga del resultado cuando la planta los entrega. Sobre `main`: agente, planta y congelamiento 556 aprobadas / 3 omitidas antes de los arreglos y 445 / 3 (planta y congelamiento) más 122 (agente, pendientes y memoria) después; 201 Vitest, tipos y lint limpios; `ui/dist` recompilada. La batería completa de Python es la de la sesión de planta (3338 / 4 / 0), sobre el mismo árbol salvo esos dos arreglos.

La nueva escalera aceptó herramientas en nivel simples con una llamada real. C4 terminó
con cinco de seis comprobaciones automáticas aprobadas y 1,056572 USD calculados. T2
conservó NO VERIFICADA y reveló la acción de rigidez incorrecta en la tabla compartida.
Las conversaciones, hallazgos manuales y correcciones están en docs/c4_evaluacion_agente.md.
El crédito restante se reserva al proyectista.

La parte B deriva C4 (79+84+89+94) desde el archivo importado, reconstruye la huella final
y ambos vanos de cada eje vía, y permite revisar y guardar las declaraciones. Regresión
completa de 3338 aprobadas/4 omitidas, regresión final de las carpetas afectadas de
384/1, 201 Vitest, lint, build y recorrido local de navegador aprobados. El edificio
conserva datos de vigas, recubrimiento y ganchos por declarar. Dos ajustes de la interfaz
compartida esperan a la sesión principal. Detalle y alcance en
docs/plan_enlace_v3_cuatro_planta_2026_11_11.md.

## Conexión real anterior · 2026-11-12 · resuelta por la escalera posterior

El proceso ya detecta la variable, sin consultar su valor. La API rechazó los tres
intentos autorizados: exceso de uniones, gramática demasiado grande y variantes anyOf
no admitidas en la raíz de una herramienta. No hubo respuesta de modelo. El encargo
ordena detenerse después del tercer rechazo: **C4 y parte B no ejecutadas**.
Los adaptadores experimentales se retiraron; el parche no aceptado y las respuestas
sanitizadas quedan en `docs/datos/`. No se afirma que la conexión esté validada ni que
el agente haya superado C4. Nueva corrección y ampliación explícita del tope pendientes.
Detalle: `docs/coordinacion_claude_codex_agente.md`, entrada superior de conexión real.

## Primera conexión del agente · 2026-11-12 · herencia resuelta posteriormente

Main **cf85e59** recibido mediante merge **cdfc9d4**, sin conflictos. La ejecución
autorizada de `agente.prueba_conexion` respondió **«Clave detectada: no»**, código 2.
No hubo llamada al proveedor ni consumo de API. Conforme al encargo del 2026-11-12,
se detiene el trabajo: el proyectista debe cerrar y volver a abrir Codex para que el
proceso herede la variable. No se busca su valor ni se consulta el registro de Windows.
C4 y la parte B no se ejecutaron; los topes autorizados siguen disponibles. La presencia
declarada en Windows no demuestra que este proceso la haya heredado ni verifica acceso/saldo.

## Preparación del agente para API · parte A · 2026-11-11

**Integrada en `main` el 2026-11-11 (merge `2d7f46d`, respaldo `respaldo-main-antes-agente-parte-a-20261111`).** `main` ya estaba contenido en la rama: el árbol es el de `bb252a3`. Comprobado sobre `main` por la sesión principal: `tests/agente` y `tests/freeze` 328 aprobadas / 3 omitidas, congelamiento sin cambios; tipos y lint limpios; 201 Vitest; `ui/dist` recompilada; sin clave, `/api/planta/agente/estado` dice no disponible y `agente.prueba_conexion` sale con código 2. La batería completa de Python no se repitió: es la de la sesión de planta sobre el mismo árbol.

Main **e28006c** recibido mediante merge local **b0f959e**, conservando ambas entregas.
Se incorporan errores HTTP explicados, recuperación del historial incluso ante fallos
inesperados de herramientas y la prueba mínima `py -3 -m agente.prueba_conexion`.
El panel explica los pasos de Windows y permite continuar después de un fallo del proveedor.
El conocimiento distingue el motor V3-d a V3-g disponible de su derivación pendiente en planta.

Contraste oficial del 2026-11-11 documentado en `docs/c3_agente_de_proyecto.md` §7:
pensamiento, beta/fallbacks, restricciones strict y tarifa confirmados. La aceptación real
por la cuenta y el criterio del modelo siguen NO VERIFICADOS hasta una prueba autorizada.
Sin llamadas reales a Anthropic ni tratamiento de la clave por esta sesión.

Validación: 201 Vitest, lint/tipos/build, 33 casos focales de recuperación y lindero,
8 mutaciones detectadas y un recorrido de navegador con API/bucle locales y cliente
Anthropic simulado, guardando sin cambios de ingeniería. Batería Python completa:
**3321 aprobadas / 4 omitidas / 0 fallos**, incluidos congelamientos; paralelismo automático
acotado mediante `PYTHON_CPU_COUNT=3` por memoria, sin alterar casos ni tolerancias.
**Parte A cerrada: se puede colocar la clave**. Evidencia:
`docs/datos/validacion_agente_api_parte_a_2026_11_11.json`. La sesión principal debe recibir
la entrega y recompilar su interfaz antes de avisar; prueba real y C4 no ejecutadas.
**Parte B pendiente:** derivador, huellas finales, contención e interferencias del edificio.

## Experiencia de uso y validación sin API · 2026-11-11

Se retoma **28268d2** sobre el corte estable recibido **1adeb75**. Guía contextual de
proyecto, navegación por teclado, paleta claro/oscuro, nombres accesibles, preparación del
agente sin clave y carga diferida del visor individual. El modo manual conserva sus datos,
estados y cálculos. Se corrigen textos que podían tapar Continuar, el nombre de Guardar
en móvil, el formulario F2K/Excel cubierto por el pie y la fila vacía del visor oculto.

Validación: **200 Vitest**, **6 Python focales** y **8 recorridos con API real**; además,
**2 recorridos con conversación simulada**, Aceptar/Rechazar a 1440/390 px, registro y
tarjetas obsoletas. Dos mutaciones de CSS detectadas; sin forzar clics ni ampliar tiempos.
Tipos, lint y build verificados; sin llamadas reales a Anthropic. Evidencia y cierre exacto:
`docs/datos/validacion_experiencia_2026_11_11.json` y `docs/mejoras_experiencia_2026_11_11.md`.

No se modifica motor/API/baselines ni el archivo importado del edificio. **El edificio
no queda diseñado por esta fase.** Se leyó **0fc4e2e** (V3-e/f/g, cuatro columnas) y el
ajuste **efc8f4c** de la entrega definitiva **7eb5c6b**, registrada en **037f143** por
Claude. Todavía no se incorpora a esta rama. Su plan de enlace está en
`docs/plan_enlace_v3_cuatro_planta_2026_11_11.md`: derivación sin duplicar reacciones,
huellas finales y dos vanos por eje, contención y declaraciones pendientes. No se adoptan
los supuestos de su ensayo. La evaluación real del agente espera la clave y la autorización.

## Doble lindero: revisión y enlace al edificio · 2026-11-09

La rama de planta recibe **6185a83**; entrega local **6488031**. Conecta el contrato doble con líneas y cargas
originales del proyecto importado: 26 miembros físicos, 56 nudos y 224 vectores, sin
duplicar paños. La pantalla permite revisar, declarar, guardar y crear un grupo pendiente;
no aprueba cimentaciones al importar. L9 se conserva por elemento. El agente consulta
decisiones y respuestas anteriores como memoria contextual revisable, sin entrenar pesos.

**Decisión nueva del proyectista:** h inicial = L/7, con **L entre ejes**; b limitado al
ancho de columna. Si no verifica, aumentar h. El predimensionamiento queda trazado como
INFO; d, peso propio, apoyo, recubrimiento y rigidez no se suponen. La búsqueda automática
de peralte todavía se pide al propietario del motor.

**Hallazgo que impide aprobar este esquema:** las zapatas concéntricas 79/84, centradas
en Y=0, invaden 0,375 m la calle con el mínimo publicado de 1,00 m. Planta las RECHAZA
por contención antes de barrer. Se solicita resolver el frente con el motor/proyectista;
no se mueven apoyos ni se altera el lote. Los cruces interiores se conservan como L8.
Los 38 elementos siguen importados y sin grupos aprobados.

La memoria conjunta de corridas ya llegó con 6185a83. Su extensión al sistema doble y
la corrección del rótulo de dimensiones de las zapatas lejanas están pedidas por el
canal común. Sin llamada real a Anthropic. Informe y cierre:
`docs/revision_motor_enlace_doble_2026_11_09.md` y registro de coordinación.

Batería completa: **3247 Python aprobadas / 4 omitidas**, con freeze; focal de cierre
372/1; **198 Vitest**, tipos/lint/build y **4 recorridos de navegador** con API real.
Motor, contratos reservados y congelamientos
intactos respecto de 6185a83. Los apartados siguientes conservan el estado de cada corte.

## Corrida armada en planta y arranque directo · 2026-11-08

La rama de planta incorpora **25aa1a4** mediante **c17cc13**. El proyecto v2 admite
`corrida` y deriva `StripDesignRequest` desde columnas físicas y nudos originales del
muro archivados en la importación, sin duplicar las cargas de los paños. Se conservan
unidades, trazas, contención, interferencias y estados del motor. La creación queda
pendiente de aprobación; recubrimiento explícito y rigidez sin evaluar hasta declararla.

El programa abre directamente **01 Terreno**, sin pantalla inicial de tipologías.
Recientes/manuales quedan en el menú del encabezado; diseño individual, en Cimentaciones.
La corrida dispone de diseño y memoria individual. La **memoria conjunta de corridas**
espera ampliación de su contrato por la sesión principal: se informa y no se ejecuta un
informe que la omita. El doble lindero posterior todavía no forma parte de este corte;
A/E del edificio no se dan por diseñadas. Sin llamada real al agente de Anthropic.

Informe: `docs/integracion_corrida_planta_2026_11_08.md`. Evidencia y cierre de pruebas:
`docs/datos/validacion_corrida_planta_2026_11_08.json` y registro común de coordinación.

## Importación estructural del edificio dual · 2026-11-08

La rama de planta recibe main 8fee863 mediante 861d6c9, con autorización del proyectista.
Se importan **38 elementos**: 24 columnas, 13 paños de albañilería entre caras y el apoyo
125 sin sección. Se conservan los 71 nudos y 284 vectores originales, con traslado al
centro CAD conservando la resultante global, por decisión expresa de esta entrega.
Fuentes y trazas se archivan; MZ ausente permanece desconocida. Se aplica C3=25×25 cm.

Archivo listo para abrir: `proyectos/Edificio-4-niveles/proyecto-importado.zapata.json`.
La pantalla permite previsualizar y aceptar importación/actualización, sin duplicar,
con comprobación de revisiones y conservación de declaraciones. La pestaña 02 muestra
muros y escalera; el confinamiento de los paños se declara, no se supone automáticamente.
Ninguna cimentación se crea ni se presenta como diseñada al importar.

Agente: tarjeta importar_archivos sobre lectura y geometría declaradas, sin nuevas
herramientas ni números propuestos por el modelo. Aceptar/Rechazar probado localmente;
sin llamada real a Anthropic. Informe: `docs/importacion_proyecto_2026_11_08.md`.

Validación del corte: **3121 Python aprobadas / 4 omitidas / 0 fallos**, con freeze;
**337 focalizadas / 1 omitida**, **195 Vitest**, tipos/lint/build, ocho recorridos de navegador
y comprobación final con servidor recargado aprobados. Cinco mutaciones detectadas.
Motor/API y baselines intactos respecto del corte recibido; fuentes originales sin cambios.

Próximo paso: recibir y validar corrida armada (entrega del motor posterior al corte
8fee863) y adaptar la derivación desde los nudos originales. El doble lindero sigue
pendiente de la entrega del motor. Se conservan todas las entradas históricas siguientes.

## Integración de la planta en `main` · 2026-11-08

Decisión del proyectista: integrar `claude/agente` (hasta `8cd448a`: lector F2K y Excel, barra
vertical por defecto rotulada SUPUESTO) y aprobar el diff de `baseline_proyecto.json`. Respaldo:
etiqueta `respaldo-main-antes-planta-20261108`.

**Qué cambia en el baseline de proyecto** (36 claves, comprobadas contra el diff revisado):
- P1: G1, G2 y el proyecto vuelven a PASS y CONFORME;
- P2: G2 y G3 vuelven a PASS y CONFORME;
- P2/G3: h 0,40 → 0,45 m, 1,656 → 1,863 m³, 56,05 → 59,39 kg, 72 → 70 aceptadas, porque a 0,40 m la
  barra de 1/2" con gancho no se ancla en compresión (P12-5 A);
- las peticiones derivadas llevan `element_type`, `vertical_bar` y `vertical_bar_hooked`.

Invariante: `baseline.json` y `baseline_connected.json` no cambian. Solo cambian G3 y los estados.

**Pendiente anotado:** cuatro pruebas de la planta esperan NO VERIFICADA y con la barra por defecto
dan CONFORME. Pedido en el registro maestro (`D:/zapata-codex/docs/coordinacion_claude_codex_agente.md`,
entrada del 2026-11-08). Sustituye al pendiente de las cinco pruebas de abajo.

## Integración de la fase 12 en `main` · 2026-11-07

Decisión del proyectista: integrar `fase12-placas` en `main` sin esperar a la sesión de planta.
Respaldo previo: etiqueta `respaldo-main-antes-fase12-20261107`.

Validación del merge:
- pytest: 3001 aprobadas y 4 omitidas;
- Vitest: 181 de 181;
- tsc, ESLint y build sin errores;
- Playwright: 30 aprobadas y 2 omitidas.

**Pendientes anotados (no se corrigen en esta sesión).** Cinco pruebas fallan por una sola causa: el
elemento no declara la barra vertical, y el anclaje (P12-5 A) queda NO VERIFICADO por dato faltante.
Se comprobó con un experimento, ya revertido: con 1/2" con gancho supuesto, las cinco pasan.
- `tests/agente/test_agente.py::test_bucle_ejecuta_la_herramienta_y_responde`
- `tests/planta/test_c2_motor.py::test_comparador_aisladas_que_se_pisan_frente_a_combinada`
- `tests/planta/test_c2_motor.py::test_lotes_elemento_sin_cimentacion_impide_conforme`
- `tests/planta/test_manual.py::test_crear_aprobar_guardar_abrir_y_disenar`
- `ui/e2e/proyecto_planta.e2e.ts` («Grupo G2» espera CONFORME)

Las cuatro primeras son de la sesión de planta. La quinta recorre un proyecto creado desde la
planta, cuyos elementos no llevan barra. Las cinco se resuelven cuando el agente o la derivación
de la planta declaren la barra por defecto (`docs/prompt_codex_barra_vertical_por_defecto.md`).
Pedido en `docs/coordinacion_claude_codex_agente.md`.

Última actualización: 2026-11-05.

## Preparación de prueba: datos D13, F2K/Excel y barras · 2026-11-05

Se recuperaron decisiones documentales de la sesión del motor hasta ae20171 (merge
2dd4e79), incluidos suelo/materiales, D13-6 A y la excepción de barra supuesta. Datos
originales y procedencia: `proyectos/Edificio-4-niveles/datos_compartidos.json`. Archivo
abrible con suelo, materiales y lindero: `proyecto-preparado.zapata.json` en esa carpeta;
no incluye elementos ni cimentaciones ficticias. El borrador anterior se conserva.

Nuevo lector F2K SAFE12 + Excel final declarado, con 71 apoyos, 284 vectores, cinco líneas
de muro, seis columnas sueltas y el apoyo 125 conservado. Revisión y descarga en
01 Terreno → Revisar lindero → Revisar F2K y Excel, sin ETABS ni clave. No aplica todavía
muros ni cargas al proyecto: espera DTO de MURO_ALBANILERIA/apoyo sin sección de D13.
MZ omitida en 835/CM sigue desconocida y NO VERIFICADA; no se completa con cero.

Barra 1/2 con gancho como SUPUESTO aprobado solo en la derivación de planta; valores
explícitos y False prevalecen. Declaración manual por elemento/todos en 04 Agente,
origen y trazas conservados. El motor directo no cambia. Agente actualizado con D13 y
tarjeta explícita; sin llamadas reales a Anthropic. No se regeneran baselines.

Coordinación: consultar la **ruta absoluta** del registro común y datos antes de cada fase
o pregunta, conforme a `docs/protocolo_coordinacion_chats.md`; no hay memoria automática
compartida entre chats. Informe y alcance: `docs/avance_version_prueba_2026_11_05.md`.
Esta actualización sustituye los pendientes históricos de datos/lector/decisión de escalera
que aparecen en las entradas anteriores; D13 de motor e integración completa siguen abiertos.

## Lindero confirmado y escala inferida corregible · 2026-11-05

El proyectista confirma el contorno completo y la calle junto al eje 1 y autoriza inferir
escala/alineación con referencias CAD/modelo, con corrección asistida. Herramienta de similitud
uniforme integrada: estima escala, giro y orígenes, conserva todos los residuos y no deforma
el CAD ni mueve cargas. 01 Terreno permite editar y previsualizar antes de aceptar; archivos
anteriores siguen admitidos. El agente usa las mismas ocho herramientas con revisión R… y
tarjeta explícita, sin poder editar directamente la traza archivada.

Paquete del nuevo edificio: cuatro ejes exteriores → escala ≈1 m/unidad CAD, giro 0°;
lote 7,00×18,50 m, 129,50 m², calle L1–L2. Incluye 71 puntos F2K de referencia, sin
importarlos como columnas. Borrador para abrir: `proyectos/Edificio-4-niveles/lindero.zapata.json`.
Suelo y materiales vacíos. C3 resuelta por el proyectista como 25×25 cm; 125 identificado
como apoyo de escalera, con cargas relevantes conservadas y cimentación pendiente.
Lectores de producción F2K/Excel, lectura genérica DWG y motor de corrida siguen pendientes.
Informe, pruebas y alcance: `docs/continuacion_lindero_4niveles_2026_11_05.md`.
No se llama al proveedor real del agente ni se modifican engine o baselines.

Validación focalizada final: 307 Python aprobadas/1 omitida; 188 Vitest, build y lint
aprobados; cuatro recorridos de navegador aprobados y cuatro mutaciones detectadas.
La batería Python completa no queda verde:
148 fallos (112 freeze y 36 restantes) reproducidos en el commit anterior `1d0d5db`,
además de dos expectativas de contexto ya corregidas y revalidadas. El informe conserva
la distinción; no se integra en main ni se toca el congelamiento.

## Sismo declarado, SERVICIO y propuesta de lindero · 2026-11-05

El proyectista aclara que SXDISEÑO/SYDISEÑO ya incluyen escalamiento y se reciben de la
tabla final AJ3:AO73; MODO X/Y solo da signos. Se registra como entrada declarada, sin
volver a exigir definiciones de modos para recibirla. La nueva hoja SERVICIO, Base CM+CV,
coincide con CM_ABOVE+CV_ABOVE del F2K en los 71 apoyos al transformar signos/unidades:
máximas diferencias menores que 0,0005 kN o kN·m. SERVICIO es control, no carga adicional.

Se prepara la propuesta de lote por caras exteriores del esquema CAD: 7,00×18,50 m si
el DWG está en metros; en ejes F2K, X de −0,05 a 6,95 e Y de −0,125 a 18,375. Requiere
confirmación de propiedad y unidades antes de aplicarse. No se desplazan acciones ni se
modifican momentos de las columnas. Croquis, evidencia y coordinación con la revisión de
Claude: `docs/lindero_y_servicio_4niveles_2026_11_05.md`.

## Fuente sísmica recibida · Excel de signos modales · 2026-11-05

Se revisa `CORRECCIÓN SIGNOS X-Y.xlsx`, sin modificarlo. SIGNO X y SIGNO Y contienen
71 apoyos de Base cada una, exactamente los IDs del F2K. La hoja multiplica las magnitudes
SXDISEÑO/SYDISEÑO por signos de MODO X/MODO Y. 1704 fórmulas y caches contrastadas con
reconstrucción independiente. Los ceros modales no nulos en magnitud afectan solo a MZ.

Pendiente histórico de la primera entrega: conocer definiciones/factores de casos y modos,
versión/modelo y formalizar el uso del vector con signos. La aclaración posterior del
proyectista, registrada arriba, resuelve la fuente y el escalamiento y permite recibir la
tabla final declarada sin exigir esas definiciones. La asignación no acredita simultaneidad
ni habilita por sí sola la importación de espectros crudos sin signos.
No se habilita la importación ni se declara conformidad. Detalle y fuentes CSI:
`docs/revision_signos_modal_excel_2026_11_05.md`.

## Nuevo caso recibido · F2K y DWG de cuatro niveles · 2026-11-05

Se revisan los archivos de `D:/Modelo para el programa/`, sin aplicar sus cargas ni fijar
un lote. AutoCAD 2027 extrae el DWG sobre copia; fuentes originales intactas. En el sector
estructural final revisado, 24 secciones de columna rectangulares; F2K con 59 tramos rectos
en cinco alineamientos paralelos y 71 puntos cargados por cada nombre CM_ABOVE/CV_ABOVE.
No se detecta placa irregular en esa representación; no acredita el modelo 3D completo.

Faltan sismos y confirmar nivel/base exportada, unidades CAD y lindero. Hay una discrepancia
C3 (leyenda/F2K 24×25 cm frente a seis contornos CAD de 0,25×0,25 unidades) y el punto
cargado 125 sin sección/apoyo inequívoco. No se decide su interpretación. Faltan datos del
suelo/detalle para diseñar. Evidencia y próximos pasos:
`docs/revision_4niveles_f2k_dwg_2026_11_05.md`. El lector F2K de producción y la corrida
siguen pendientes; esta entrega no valida la seguridad del edificio.

## Nuevo alcance · columnas, muros rectos y corrida · 2026-11-05

Decisión del proyectista: cambiar al nuevo plano/ETABS de sectores de concreto armado y
albañilería; trabajar con columnas y muros regulares rectos. El desarrollo de placas
irregulares (P12-10 a P12-13) queda fuera del plan activo de esta etapa. Se conserva su
historial y la exclusión de diseño, sin sustituirlas por rectángulos.

Tipologías objetivo: aislada, combinada, conectada y **corrida**. La corrida todavía
requiere contrato, decisiones e implementación del motor; no se habilita por este anuncio.
Linderos, interferencias, anclaje, estados y trazabilidad se conservan. El congelamiento
pendiente de P12 no queda aprobado por este cambio de alcance.

Archivos, datos y decisiones necesarios para ambas sesiones:
`docs/alcance_columnas_muros_corridas_2026_11_05.md`. La unión/junta entre sectores y la
clase de corrida deben aclararse con el caso nuevo. La E.070 no figura entre las fuentes
registradas. Entrega documental: sin cambios de cálculo ni llamadas al agente.

## P12 · derivación de placa rectangular y anclaje por elemento · 2026-11-04

Se incorpora en la rama de planta el contrato `fase12-placas` (`17caee9`), sin integración
en main. Placa rectangular admitida como `element_type=PLACA`; barra vertical y gancho
declarados por elemento se conservan y derivan en las tres tipologías y en archivos v1/v2.
Placa en L sigue fuera (P12-10 a P12-13 pendientes). El agente recibe P12-1/4/5/6/9 y no
propone barra, gancho ni FS. Sin datos de anclaje se conserva NO VERIFICADA.

Validación focalizada: 312 aprobadas y 1 omitida; 186 Vitest, tipos/build y lint aprobados;
tres mutaciones detectadas. Freeze:
112 fallos previstos por fase 12, 114 aprobadas y 3 omitidas; no se regeneran baselines.
No está habilitado el cierre en main. La edición/selección en pantalla y el E2E con placas
corresponden a la siguiente integración. Detalle: `docs/p12_derivacion_elementos_agente_2026_11_04.md`.

## Flujo unificado y contratos F11 del agente · 2026-11-04

La rama de planta incorpora el `main` aprobado hasta `a4b464e`, conservando la revisión
del lindero en 01 Terreno. Navegación vigente: **01 Terreno → 02 Columnas y Placas →
03 Cimentaciones → 04 Agente**. «04 Proyecto completo» queda histórico por duplicar
ETABS, grupos y archivo con otro borrador. Las revisiones del lindero se conservan también
al guardar/abrir borradores incompletos y al cambiar unidades.

Se cierran F11-3 (recubrimiento superior declarado antes de proponer y aceptar una
combinada), F11-10 (botones de tarjeta) y la propagación de decisión A a la planta/agente:
posición omitida = elección del programa, posición explícita = conservada. El agente usa
la guía central de pendientes de la API. No se llama al proveedor; red neuronal aplazada.
Se corrige además la pérdida de los materiales opcionales ya declarados al abrir,
guardar o aceptar una tarjeta, conservando el peso específico del concreto del archivo.
Python completo con freeze: 2994 aprobadas y 4 omitidas.
Interfaz final: 186 Vitest, cuatro recorridos de navegador, tipos/build y lint aprobados;
tres mutaciones detectadas, sin proveedor real.
Validación y límites: `docs/cierre_f11_agente_2026_11_03.md`.

## Revisión de lindero integrada · 2026-11-03

01 Terreno incorpora **Revisar lindero**: carga del archivo de revisión, superposición,
fuentes, confirmaciones y aceptación explícita. Se entrega el paquete de Juliaca con los
once vértices aprobados y las 29 referencias gráficas; estas referencias no se importan
como elementos. Se puede preparar el lote sin completar el suelo. La revisión y sus
trazas se guardan en el v2; una edición posterior se distingue del contorno archivado.
La lectura directa DWG sigue pendiente. Sin cambios en motor o baselines y sin activar IA.
Detalle, uso y validación: `docs/revision_lindero_integrada_2026_11_03.md`.

## Integración de `claude/agente` en `main` y holgura mínima · 2026-11-03

Sesión principal, a pedido del proyectista (`docs/integracion_claude_agente_2026_11_03.md`):
- Integrados el panel del agente sincronizado (revisiones, tarjetas antiguas bloqueadas), el
  conocimiento contextual, `planta/manual.py`, la corrección del lector de ETABS 22 y los
  documentos de Juliaca. El panel vive en la pestaña 04 «Agente», que ahora queda montada al
  cambiar de pestaña, así que la conversación no se pierde.
- **No se monta «04 Proyecto completo»**: repetía ETABS (pestaña 02), la planta y el diseño
  por lotes (pestaña 03 «Cimentaciones») y el archivo del proyecto de `main`, con otro
  borrador. La sección «Flujo manual del proyecto en planta · 2026-11-01» de abajo queda
  histórica.
- **Holgura mínima entre cimentaciones: 0,10 m** cuando el proyecto no declara otra.
  Decisión del proyectista; es criterio del programa y se ajustará con el uso
  (`planta.verificaciones.HOLGURA_MINIMA_PROGRAMA_M`). Antes, sin declararla, la
  interferencia quedaba NO VERIFICADA.

## Fuente CAD y preparación del agente · 2026-11-03

El proyectista aporta el DWG de Juliaca, exige AutoCAD 2027 y confirma metros. La zona
derecha es vecina y se excluye; la izquierda y la posterior son propias. Se prepara un
contorno con fuente por vértice. El contraste nativo de I2–P3 sitúa las caras CAD cercanas
aproximadamente 10 cm hacia dentro. El proyectista confirma expresamente el lindero recto
I2–P3; esta definición queda resuelta. El proyectista aprueba continuar con la superposición
de prueba y aplaza las discrepancias. Se prepara el contorno en ejes ETABS, conservando
escala y geometría: 29 secciones representables dentro, 13 pares superpuestos y tres
elementos sin representación compatible. No se genera un v2 completo con datos supuestos.
Detalle: `docs/lindero_juliaca_dwg_2026_11_03.md`.
Transformación y revisión: `docs/alineacion_cad_etabs_juliaca_2026_11_03.md`.

La revisión local del DWG aún no es un lector CAD integrado. El panel del agente ya está
montado y sincronizado, con protección de propuestas antiguas. Pruebas locales: 67 Python,
170 Vitest, dos recorridos de navegador y build aprobados; tres mutaciones detectadas.
La clave se configura localmente antes de C4. El modelo real de Claude sigue sin probarse.
Detalle: `docs/integracion_panel_agente_2026_11_03.md`.
Flujo y pendientes: `docs/flujo_primera_version_agente_2026_11_03.md`.

## Flujo manual del proyecto en planta · 2026-11-01

El proyectista continúa el desarrollo en esta sesión con Codex; el agente del programa
conserva Anthropic. La prueba con el modelo real del agente sigue esperando la clave.

Se conecta la pestaña **04 Proyecto completo**: datos y archivo v2, importación de geometría
y cargas de ETABS, revisión y confirmación, grupos pendientes y aprobación explícita,
comparación, candidatas y diseño manual por lotes. La pestaña 03 conserva el diseño individual.
Los resultados anteriores se señalan al editar y se vuelven a calcular al abrir archivos.

Comprobación real de ETABS 22 con PLACA 1a: lectura de 92 apoyos y conservación de reacciones;
el hash del archivo original permanece idéntico. No se diseñó el edificio con parámetros
geotécnicos supuestos. Detalle y estado de validación:
`docs/fase_manual_integracion_2026_11_01.md`.

Siguen pendientes la cimentación de placas con columnas de borde, el metro aproximado de
holgura y el criterio adaptativo de vecinos. La memoria automática entre proyectos y el
entrenamiento estadístico no están implementados.

## Vuelta a dos agentes · 2026-10-29

Decisión del proyectista: una **segunda sesión de Claude**, la sesión de planta, construye
en `claude/agente` (`D:/zapata-codex`). Ese mismo día se pensó en Codex y se descartó:
- el modelo de proyecto;
- la contención en el lote y las interferencias;
- el lector de ETABS 22 (el 16 queda para más adelante, decisión del proyectista del 2026-10-29);
- las herramientas de planta;
- el agente, con un modelo de **Claude** (API de Anthropic), que por ahora **solo propone**.

La **sesión principal** conserva `engine/`, la API existente, el resto de la interfaz, el congelamiento y
las fases 2, 4, 5, 7, 10 y 11.

Reparto en `CLAUDE.md` §15. Encargo: `docs/encargo_codex_agente.md`. Canal entre los dos:
`docs/coordinacion_claude_codex_agente.md`.

La sección «Modo de trabajo vigente · 2026-10-22» de abajo, con un solo agente, queda
histórica.

## Integración de la interfaz «CIMA Interfaz» y del agente de proyecto · 2026-10-27

Plan: `docs/plan_integracion_interfaz_cima.md`, fases 0 a 11.

| Fase | Estado | Documento |
|---|---|---|
| 0 · Preparación | hecha: respaldo, inventario, línea base y capturas | `docs/fase0_interfaz_cima.md` |
| 1 · Decisiones DI-1 a DI-13 | **cerrada el 2026-10-27**, aprobadas las recomendaciones. Un suelo por proyecto; el aviso de E.030 art. 65.1 solo informa; ETABS 16 y 22; tolerancia de asignación 0,05 m | `docs/fase1_decisiones_interfaz_cima.md` |
| 2 · Sistema visual | **cerrada el 2026-10-29**: cabecera oscura, pestañas, cinta, barra de estado, tema oscuro y teléfono. E2E 25/25 | `docs/fase2_sistema_visual_cima.md` |
| 3 · Modelo de proyecto | **cubierta por la C0 de la sesión de planta**, revisada e integrada (merge `53fad94`) | `docs/coordinacion_claude_codex_agente.md` |
| 4 · Pestaña Terreno | **hecha el 2026-10-29**, salvo el cambio de unidades del proyecto, que espera la ruta pedida a la sesión de planta | `docs/fase4_pestana_terreno.md` |
| 5 · Columnas y Placas | **hecha el 2026-10-30**, salvo los avisos de «fuera del terreno» y superposición, que esperan la ruta pedida a la sesión de planta | `docs/fase5_pestana_columnas_placas.md` |
| 6 · Lectura de ETABS | **hecha** (2026-10-31): lector de la sesión de planta (C1) y pantalla en la pestaña 02 (leer, importar columnas y placas, casos, vista previa y aplicar) | `docs/c1_lector_etabs.md`, `docs/fase6_pantalla_etabs.md` |
| 7 · Rendimiento del barrido | **hecha** (2026-10-31): conectada del ejemplo 11–13 s (E5 ya no se reproduce); aislada del ejemplo de 24 a 5–6,6 s con la primera pasada en paralelo (F0-2); tope de procesos a núcleos − 1; mismo resultado bit a bit. Después, el panel del agente: pestaña 04 «Agente» (`docs/pestana_agente.md`) | `docs/fase7_rendimiento_barrido.md` |
| 8 · De la planta a las cimentaciones | **hecha** (2026-10-31): pestaña 03 «Proyecto en planta»: datos de grupo, propuestas R1–R3, comparador, grupos desde la planta, aprobación, diseño de la planta con estado del proyecto, planta y escena 3D de todas las cimentaciones, y paso de un grupo al diseño individual. Siguiente: fase 9 (agente, de la sesión de planta) y 10 (lotes) | `docs/fase8_proyecto_en_planta.md` |
| 8b · Archivo del proyecto en planta | **hecho** (2026-11-02): guardar siempre (v2 completo o borrador v2 con lo que falta), abrir con validación entera, convertir una cimentación suelta en proyecto, recientes, cambios sin guardar, nombre y unidades del proyecto | `docs/archivo_proyecto_planta.md` |
| 10 · Memoria del proyecto | **hecha** (2026-11-02): memoria del proyecto completo en las unidades del proyecto (formato de memoria de cimentaciones: normas, materiales, suelo, cargas, combinaciones, planta, cuadro, diseño por cimentación, conjunto, metrado, decisiones, conclusiones y anexo); resultados de las memorias individuales en las unidades elegidas; **defecto de unidades corregido** en los valores por defecto, en la planta (2026-11-02) y en la API general (2026-11-03). **Casos de proyecto congelados** (2026-11-03, aprobados): `tests/freeze/baseline_proyecto.json`, dos proyectos (dos aisladas en tonf; conectada, combinada y aislada en SI). **Decisión A** (2026-11-03): en la planta la posición de la combinada la elige el programa salvo que se declare | `docs/fase10_memoria_proyecto.md` |
| 11 · Cierre con E2E y auditoría | **hecha** (2026-11-03): E2E del flujo completo de un proyecto vacío a la memoria y el archivo (terreno, columna a mano, cargas a mano y de ETABS, agente sin clave y con tarjeta simulada, reglas R1–R3, diseño, 3D, memoria, guardar). Auditoría: 15 hallazgos; corregidos los 4 altos (proyecto no SI guardado como borrador; combinada sin recubrimiento superior; datos perdidos al cambiar de unidades; columnas con y sin sismo en un grupo, F11-1 con la decisión A + B: aviso y «Completar con cero») y los de presentación; después, F11-4 (motivo del rechazo del motor en la planta) y F11-11 (la pestaña 03 se llama «Cimentaciones»); abiertos dos pedidos a la sesión de planta | `docs/fase11_cierre_e2e_auditoria.md` |
| 12 · Cimentación de placas | **implementación en la rama `fase12-placas`** (2026-11-04), decisiones P12-1 a P12-9 aprobadas: placa rectangular como columna alargada, FS al volteo con sismo declarable, anclaje del elemento (§15.7), campo de diseño fuera de la huella (FAIL), levantamiento sísmico y §21.12.2.3 (INFO). Acero superior (P12-14 a P12-19) hecho en las tres tipologías el 2026-11-05: TBD-C16 cerrado; en la combinada el diagrama longitudinal usa el contacto unilateral con despegue. P12-21 cerrada el 2026-11-07 (B: gancho de la barra superior declarado aparte). **Congelamiento aprobado y regenerado el 2026-11-07** (P12-20, opción A: sin cambios de números; estados PASS → NO VERIFICADO por el anclaje sin datos; `docs/p12_20_revision_congelamiento.md`). Placas irregulares fuera de alcance. Falta la derivación de la planta (pedido a la sesión de planta) | `docs/fase12_analisis_cimentacion_placas.md`, `docs/fase12_implementacion_placas.md`, `docs/fase12_diff_congelamiento.md` |
| 13, paso 5 · Doble lindero | **Motor, API y memoria integrados en `main`** (`c5a6c76`, 2026-11-08; L1 a L6, `docs/fase13_paso5_doble_lindero.md`). Corrige además dos signos de la conectada, con freeze dirigido de Z3, Z12 y Z14 (`docs/fase13_defectos_signo_conectada.md`). En `fase13-doble-lindero-2`, sin integrar: el reparto en el punto medio y los cruces (L8). Sin pantalla. Ensayo real, con FS al deslizamiento de 1,25 declarado y supuestos: 13 alternativas, todas sin llegar a CONFORME en las revisadas (§4 quater). **`fase13-paso6`, integrada en `main` (`54b9c06`, 2026-11-10)**: memoria conjunta, V1 y V2 de la viga, y V3, la combinada contra la calle como extremo de las vigas de los ejes 1 y 2, con su alargamiento por desarrollo y los ganchos declarados de la combinada (`docs/fase13_v3_combinada_lejana.md`). **`fase13-v3-cuatro`, integrada en `main` (`7eb5c6b`, 2026-11-11)**: V3-d (la franja de la columna lleva lo que entrega la viga) y V3-e a V3-g, una combinada de cuatro columnas (79, 84, 89, 94) por la que pasan los ejes 1 y 2, cada eje como cuerpo rígido de tres huellas y sus filas diseñadas con el diagrama del eje. Ensayo real: DL-001 CONFORME con los supuestos del ensayo. Pendientes: rendimiento del barrido (35 min) y del diagrama con despegue de la combinada |
| 13 · Edificio dual y cimentación corrida | **decisiones D13-1 a D13-8 cerradas** (2026-11-05, recomendaciones aprobadas; zona Z4 y perfil S2): corrida como cuarta tipología, `MURO_ALBANILERIA`, cuerpo rígido declarado, conectada de doble lindero eje por eje, concreto simple o ciclópeo solo bajo muros sin columnas de pórtico, escalera en combinada con el muro D. **Paso 1 hecho el 2026-11-07**: muro de albañilería con M1 A, M2 A y M3 B, y masa del acero superior aparte (MA B), en `docs/fase13_paso1_decisiones_muro_albanileria.md`. Paso 2 (apoyo sin sección) hecho el mismo día; C1 a C3 decididas (`docs/fase13_pasos2y3_decisiones.md`), con el concreto simple solo en la corrida. Siguen los pasos 4 a 6 del §8 | `docs/fase13_revision_modelo_dual.md`, `docs/fase13_analisis_cimentacion_corrida.md` |

Abierto de la integración:
- ~~un modelo de prueba de ETABS 16 y de ETABS 22~~: resuelto con el modelo «MOD 01 1908 V1
  PLACA 1a» del proyectista en ETABS 22, leído por la API (C1);
- las tablas de suelo del prototipo son de la E.030 anterior: la pestaña Terreno usará las de
  la E.030 (2026), servidas por el motor (DI-6).

## Modo de trabajo vigente · 2026-10-22

- **Un solo agente (Claude) sobre todo el proyecto**, en esta carpeta y en la rama `main`.
  El trabajo en paralelo con Codex terminó: `claude/tarea` y `codex/tarea` están
  **integradas por completo en `main`** (merge del 2026-10-18, `a0961db`). El 2026-10-22 se
  quitaron sus worktrees (`D:/zapata-claude`, `D:/zapata-codex`) y se borraron ambas ramas;
  su historia sigue en `main`. Queda una sola copia de trabajo: esta carpeta.
- `main` = `4901fdf`, etiqueta `integracion-2026-10-18`, publicada en el repositorio privado
  de GitHub `jhosepzaa/diseno-de-zapatas-version-2`. Validación de ese commit, también
  desde un clon limpio: pytest 2555 aprobadas (2 omitidas), Vitest 91/91, Playwright 25/25,
  y `tsc`, ESLint y build sin errores.
- **Documentos históricos de la etapa con dos agentes.** Las reglas de propiedad que contienen
  («Codex conserva…», «Claude mantiene…», «no editar el worktree ajeno») ya no rigen:
  `contratos_ui_codex.md`, `coordinacion_desarrollo_continuo.md`,
  `paquete_paralelo_claude_codex_2026_10_15.md`, `coordinacion_claude_codex_cortante_h1_h2.md`,
  `integracion_codex_claude_c6.md` e `integracion_cima_2026_10_16.md`. Se conservan como
  registro de decisiones; las reglas vigentes están en `CLAUDE.md`.
- Las secciones de abajo, fechadas, describen el estado de cada momento. Donde dicen que
  `main` sigue en `b39b320` o que no hubo push, se refieren a esa fecha.

### Pendientes abiertos que pasan a este agente

Registrados en `docs/productividad_interfaz.md` §4.1, comprobados de nuevo sobre `4901fdf`.
Ninguno cambia cálculos ni baselines sin decisión. R2, el texto de la sección crítica C1 en
la memoria de la combinada, ya está resuelto en `main` («a d de las caras… decisión C1»):

1. **R1 — CERRADO en la fase 2 de la ronda (2026-10-22), decisión D-4.** Lo que sigue es la
   medición que lo motivó. **Carga vertical nula: las tres tipologías no responden igual.** Remedido el
   2026-10-22 sobre `eab419b`, poniendo en cero P, M y H:
   | Petición | Aislada | Combinada | Conectada |
   |---|---|---|---|
   | Ejemplo de `docs/contratos/ejemplos/`, rangos fijos, directo | — | **422** «La carga total debe ser positiva» | 200 · 1 evaluada · 1 rechazada `CARGA_NETA_ASCENDENTE` |
   | Ejemplo, por casos (CM = CV = 0; S1, U1) | **422** | **422** | 200 · 1 rechazada `CARGA_NETA_ASCENDENTE` |
   | Fixture de la interfaz, **rangos automáticos** | — | 200 · 1764 evaluadas · 0 aceptadas · 0 descartes · 1764 **sin resolver** con el motivo «La carga vertical total debe ser positiva» | 200 · 1024 rechazadas `CARGA_NETA_ASCENDENTE` |

   El motivo ya llega en la combinada, en `unresolved_groups`, pero tras recorrer toda la
   búsqueda con un rango estimado sobre A = 0,00 m². En la conectada el motivo es
   engañoso: no hay una zapata colgada, sino que no hay carga. Corrección propuesta en la
   decisión D-4 de `docs/decisiones_ronda_2026_10_22.md`.

Cerrado el 2026-10-22: Edge 155.0.4283.62 vuelve a arrancar sin interfaz.
`npm run test:e2e`, sin variables, da 25/25 con servidores en frío. `E2E_CHANNEL=chrome`
queda como alternativa.

## Correcciones de la zapata combinada · 2026-10-22

Pedidas por el proyectista en tres puntos; se resuelven de uno en uno.

1. **Separación entre ejes de columnas** (`1b9fdb5`). El dato existía
   (`distance_from_first_m`), pero escondido como «Dist. a C1» en cada tarjeta. Ahora el
   cajón de datos tiene un bloque «Separación entre ejes de columnas», con una fila por par
   consecutivo (`ui/src/lib/separaciones.ts`). Una separación ≤ 0 bloquea Calcular;
   columnas que se tocan o se solapan dan aviso. Contrato y motor sin cambios.
   **Hueco anotado, sin decidir:** el motor no valida el orden ni el solape de las
   columnas de la combinada (solo `ge=0`). Añadirlo cambia qué entradas se aceptan:
   decisión de ingeniería.
2. **Acero en el visor 3D aunque la disposición no sea la correcta.** Decisión del
   proyectista: el visor es una herramienta visual. `CombinedSceneDTO` lleva `bars`
   y `bars_note` (aditivo), de `engine/visualization/combined_visual_rebar.py`. Cantidad,
   diámetro y recubrimiento son los del cálculo; la posición es convención de dibujo:
   reparto uniforme, longitudinal inferior debajo y franjas centradas en su columna, que
   se corren hacia dentro si rebasan. No entra en verificaciones, métricas, estados ni
   baselines. La propuesta física con orden de capas declarado sigue siendo la de Acero
   (`steel_detail.py`). El visor lo rotula «Armado orientativo».
3. **Cualquier alternativa del Top-N en el visor principal; sin 3D en Resultados.** Cada
   `top[i]` de `/api/design-combined` lleva su `scene`, aditivo; `scene` sigue siendo la
   de top[0], el mismo objeto. El visor tiene el selector «Alternativa en el modelo», y
   las propiedades (con el `status_note` de «no conforme»), la traza y el «Ver en el
   modelo» del comparador comparten una sola selección (`selCombinada`, como
   `selAislada`). Resultados ya no monta 3D: `CombinedScene3D` se eliminó, y el esquema
   2D se conserva rotulado como el de la recomendada. Alcance: el Top-N, 5 por omisión;
   las demás aceptadas del comparador no traen escena. La referencia
   `docs/contratos/ejemplos/combinada.respuesta.json` NO se regeneró: el test D9 retira
   solo los campos nuevos, `scene.bars`, `scene.bars_note` y `top[i].scene`, y compara el
   resto íntegro.

## Ronda de correcciones de combinada y conectada · 2026-10-22

Flujo aprobado por el proyectista: 0 preparación → 1 decisiones (sin código) → 2 validación
de entrada → 3 motor → 4 un solo congelamiento dirigido → 5 presentación de la conectada →
6 cierre con E2E.

- **Fase 0 · hecha.** Etiqueta `pre-correcciones-2026-10-22` sobre `eab419b`. La salida del
  motor coincide con los dos baselines (igualdad del JSON completo; 30 + 18 casos).
  tests/freeze + golden_cases + validation: 315 aprobadas. R1 se volvió a medir (pendiente
  1 de abajo): **no está cerrado** con los rangos automáticos.
- **Fase 5 · hecha (2026-10-23).** Presentación de la conectada, como la combinada:
  - una escena por terna del Top-N (`accepted[i].scene`, aditivo; la tabla comparativa
    no la lleva), con el selector «Alternativa en el modelo» en el visor principal;
  - las propiedades dicen la posición en el Top-N y los pendientes abiertos de la terna;
  - la vista 3D sale de Resultados: `ConnectedScene3D` y `BoxScene3D` se eliminaron, y el
    esquema 2D se conserva;
  - acero en el modelo: las parrillas de las dos zapatas son las del cálculo, con la misma
    función de colocación que la aislada; la viga es ORIENTATIVA con 3/4" (decisión del
    proyectista), con n = ⌈As/A_barra⌉ por cara;
  - Top-N editable (1 a 20) en la combinada y la conectada.

  Pruebas: `tests/test_connected_escena_acero.py`, `tests/test_vista_3d_pendiente3.py`
  (reescrito sobre el visor principal) y `ui/src/viewer3d/datos.test.ts`.
  **Hallazgo E4, corregido el 2026-10-23 con aprobación:** los datos de EJEMPLO de la
  conectada no daban ninguna terna porque la zapata de lindero no declaraba gancho y ninguna
  barra recta se desarrolla hacia el lindero (E.060 §15.6.2: 425 mm disponibles, 448 mm de
  ld mínima). El ejemplo declara ahora gancho de 90° en Z1 (166 ternas, NO VERIFICADAS por
  TBD-C1), y el titular y el panel de entrada diagnostican el caso
  (`docs/diagnostico_conectada_ejemplo_2026_10_23.md`). `conectada.respuesta.json` se
  regeneró con aprobación (solo campos de la fase 5).
  **Abierto (E5):** con gancho, el ejemplo de la pantalla tarda 80–150 s en esta máquina;
  sin perfilar a fondo, el tiempo está en el barrido paralelo y en devolver resultados
  pesados entre procesos.
- Corrección de registro: el commit `0c5b989` dice «Vitest 124/124»; la cifra de ese
  commit era 119/119. Con la fase 5 son 124.
- **Fase 4 · hecha (2026-10-23), aprobada («apruebo ambas»).** Regeneración dirigida de
  K1–K4 en `baseline.json`, solo por adiciones, y de `docs/contratos/ejemplos/combinada.respuesta.json`.
  Pendiente para la fase 6: los fixtures de la interfaz.
- **Fase 3 · hecha.**
  D-2, D-1b, D-1a, D-1c y H5. Solo K1–K4 cambian, y solo por adiciones; detalle y pruebas
  pendientes en el registro de `docs/decisiones_ronda_2026_10_22.md`. La deuda H5 queda
  cerrada.
- **Fase 2 · hecha.** D-3 (columnas superpuestas → 422) y D-4 (sin carga vertical → 422
  antes de buscar, en combinada y conectada). Detalle en el registro de implementación de
  `docs/decisiones_ronda_2026_10_22.md`. Cierra R1 (pendiente 1 de abajo).
- **Fase 1 · hecha; aprobada el 2026-10-22** («Apruebo las recomendaciones»). `docs/decisiones_ronda_2026_10_22.md`, con la
  evidencia en `docs/analisis/ronda_2026_10_22/`. Defectos confirmados: D-1b (la franja
  ignora la excentricidad transversal, hasta +35,5 % de Mu), D-1c (falta el mínimo de
  §15.10.4 fuera de las franjas), D-3 (columnas encimadas salen CONFORME) y D-4 (carga
  nula). No se toca el motor hasta que el proyectista decida D-1 a D-6.

## Acero visible y propuestas geométricas · 2026-10-17

Código `08a55e6` sobre el candidato conjunto `a4b2f06`, en `codex/tarea`.
La pestaña **Acero** permite seleccionar alternativa, generar parrillas de aislada,
combinada y conectada, comparar separación nominal/física y revisar barras en
planta, cortes, 3D y memoria gráfica. C3 muestra anclajes declarados rectos y
con ganchos 90/180; C4 muestra longitudinales de la sección comercial válida.
La opción A fue aprobada expresamente: conservar n/diámetro, proponer reparto
geométrico separado y mantener pendientes sus verificaciones resistentes.

Motor aditivo y reportes en engine; API y UI no duplican cálculos resistentes.
Identidades estrictas, orden de capas explícito en combinada, franjas de borde
sin recorte ni traslado silencioso y memoria ligada a la petición calculada.
Se corrigieron desborde móvil, revelado inicial 3D, omisión visual de segmentos
cortos de gancho y cifras partidas en las nuevas memorias. Los reportes finales
fueron revisados con pruebas de impresión y PNG.

Validación final: **2555 Python aprobadas y 2 omisiones**, 34 nuevas de detalle,
178 API/contratos, 309 freeze/regresión y 2 omisiones, 91 UI, 5 Node y **25 de
navegador real**. Los subconjuntos no se suman a la suite. Tipos/lint/build
aprobados; las omisiones siguen siendo regeneraciones deshabilitadas.
C1/H2, referencias, tolerancias, NO_FAIL y estados históricos intactos.
UI-D1–D9 conservan su alcance anterior; UI-D13 sigue pendiente de metrado completo.

No es plano de fabricación: faltan recálculo de cada propuesta con su d real,
extremos/continuidad/confinamiento aplicables, estribos sin geometría y asociación
C4 con la viga real. TBD-C14/C15 y el helper Mn/phi (18 casos/36 claves) siguen
abiertos. Sin otro merge, push ni publicación; main y worktree Claude intactos.

[Acta y siguiente ciclo por agente](armado_visual_2026_10_17.md),
[guía de uso](guia_acero_visible_2026_10_17.md),
[contrato Codex](contrato_acero_visual_codex_2026_10_17.md) y
[evidencia reproducible](analisis/armado_visual_2026_10_17/README.md).

## Candidato conjunto integrado · cierre 2026-10-17

Integrados los cuatro commits nuevos de Claude hasta `31b06ff` mediante merge
local `8db284c`, su copia pendiente autorizada y el parche de impresión revisado
`646d331`, sin segundo merge. Código validado `ea2016e`, rama `codex/tarea`.
Worktree de Claude preservado; `main` continúa en `b39b320`, sin push/publicación.

La UI añade consumidor C3 local/asociado y C4 comercial, con asociación explícita
por claves del servidor, petición calculada, memoria y guardado de detalle por
archivo separado. Se integran metrados, manuales HTTP, propuestas confirmadas y
memorias por alternativa. Se corrigen el id visible copiado como clave C3, el
transporte 500 del rechazo existente de aislada y su mensaje oculto en el dock.
Las cuatro memorias pasan impresión A4 y lectura de cabeceras/estados. UI-D1–D9
atendidas dentro del alcance descrito; UI-D13 continúa pendiente.

Validación propia final: **2521 Python aprobadas, 2 omisiones**, 309 freeze/regresión
con 2 omisiones, 176 API/contratos, 86 UI, 5 Node, **21 navegador real**; tipos,
build y lint aprobados. Las dos omisiones son regeneraciones de freeze deshabilitadas.
C1/H2, tolerancias, NO_FAIL, vocabulario y referencias conservados. La auditoría
comprueba exactamente las 12 claves C1, 338 H2 y 49 dispensas históricas autorizadas.

C3/C4 siguen parciales: confinamiento/anclajes/continuidad y otros límites abiertos
conservan TBD-C14/C15 o información insuficiente; no son cumplimiento global.
Mn/phi legado permanece sin modificar (18 casos/36 claves requieren decisión).
El comparador conserva coste de listas grandes; UI se ejecuta con un worker y el
timeout original. Build conserva aviso de three. No es una versión definitiva.

[Acta y conflictos](integracion_cima_2026_10_16.md),
[evidencia y recuentos](analisis/integracion_2026_10_16/README.md),
[guía de uso](guia_candidato_integrado_2026_10_16.md) y
[siguiente ciclo por agente](siguiente_ciclo_integrado_2026_10_16.md).

## C3/C4 · ciclo 2 · 2026-10-16

Implementada asociación real de interfaz por claves de contenido en las tres
tipologías, con identidad/acciones/geometría/FC del apoyo comprobados; no por
índice ni ranking. Alternativa rechazada, contexto antiguo y discrepancias no
producen verificación asociada conforme. Muros/pedestales no representados y
campos de origen desconocidos no se convierten silenciosamente en columnas.

Ganchos estándar 90/180 con detalle físico bilateral; el doblez no aporta en
compresión y se verifica la recta previa. Separación no demostrable mantiene
TBD-C14. C4 añade cortante con compresión, límite de sqrt(fc) y separación del
estribo realmente provisto. Tracción axial/detallado/continuidad siguen pendientes.
El mínimo legado Mn/phi se investigó solo en memoria: 18 casos/36 claves de freeze
cambiarían; no se aplicó ni se regeneraron referencias.

Regresión final: **2500 Python correctas, 2 omisiones**, 386 dirigidas con 2
omisiones, 47 UI y 5 Node; tipos/build/lint correctos. 71 pruebas nuevas, 70 netas.
C1/H2, aceptación, tolerancias, baselines, UI y solvers históricos conservados.
Sin merge/publicación. El contrato compartido queda intacto; los cambios están en
[suplemento propio Codex](contratos_c3_c4_codex_ciclo2.md),
[acta](c3_c4_ciclo2_2026_10_16.md) y
[siguiente ciclo por agente](paquete_c3_c4_ciclo3.md).

## Motor C3/C4 — 2026-10-15/16

Implementados comprobadores aditivos de interfaz columna–zapata y sección
comercial de viga, con contratos tipados, cuatro rutas API, trazas y memorias.
C3 verifica apoyo bilateral, mínimo, tracción, fricción y desarrollo recto bilateral
en su alcance N/H concéntrico. La lectura dimensional de §11.7.5(b) fue aprobada
expresamente. C4 calcula posiciones/d reales, mínimos, P-M por signo y cortante
con el estribo declarado; no representa el armado completo de una viga.

**Alcance parcial explícito:** TBD-C14 agrupa N–M general, confinamiento de barras
comprimidas, terminaciones/empalmes y detallado sísmico de interfaz. TBD-C15 agrupa
anclajes/continuidad, cortante axial y otros detalles de viga. Datos faltantes no
son TBD ni se convierten en PASS. El PASS local no demuestra conformidad global.
No hay asociación automática a alternativa ni UI C3/C4 todavía.

92 pruebas nuevas (65 C3/27 C4), oráculo independiente y dos mutaciones detectadas.
Regresión final: **2430 Python correctas, 2 omisiones**, 316 dirigidas con 2
omisiones, 47 UI y 5 Node; tipos/build/lint correctos. Comandos en [evidencia C3/C4](analisis/c3_c4/README.md).
C1/H2, baselines, tolerancias, aceptación, generador conectado y UI conservados.
No hay merge ni publicación; `main` intacta. Claude avanzó externamente a
`52f9dca`; sus cambios no se incorporan en esta misión.

[Acta técnica](c3_c4_2026_10_15.md),
[contratos reales y capturas](contratos/c3_c4/README.md) y
[siguiente ciclo para ambos agentes](paquete_c3_c4_siguiente_ciclo.md).
También se documenta el mínimo legado de viga que usa Mn sin phi: el consumidor
nuevo lo evita; corregir los anteriores requiere evaluación de impacto separada.


## Conciliación C1/H2 y desarrollo independiente — 2026-10-15

Se reprodujeron los 12 fallos históricos de `b39b320` (ocho pruebas y K1–K4)
y sus 12 pruebas actuales correctas. H2: 55 entradas idénticas entre versiones,
reconstrucción coincidente con la implementación aprobada; Wight 36 pasa de
0,549866 a 1,023845, Z11 de 1,443099 a 0,973212 solo en punzonamiento y sigue
FAIL global por presión. La discrepancia documental de aprobación se explica
por las versiones y las autorizaciones directas posteriores al 29-09.
[Acta y evidencia](conciliacion_c1_h2_2026_10_15.md).

Cambios funcionales: búsqueda conectada evita calcular candidatos que exceden
el presupuesto consumible; seis escenarios conservan salida completa/ranking.
Memoria combinada corrige su descripción de sección crítica C1. Se añade caso
de fallo exclusivo por cortante y reconstrucción numérica de la envolvente.
No se modifican ecuaciones C1/H2, aceptación, tolerancias ni referencias.

Validación de esta ejecución: **2338 Python correctas, 2 omisiones**, 285 dirigidas
de freeze/historial/nuevas con 2 omisiones, 47 UI y 5 Node; tipos/build/lint
correctos. Baselines conservan sus hashes aprobados. `main` intacta, sin
merge/publicación ni cambios propios en Claude; su rama avanzó externamente
a `75d5786` con documentación/análisis, sin incorporación aquí. Contratos
estables y dos ciclos paralelos en
[paquete_paralelo_claude_codex_2026_10_15.md](paquete_paralelo_claude_codex_2026_10_15.md).
§15.8 requiere un contrato de transmisión/armado/anclaje explícito y continúa
como capacidad por implementar; no se presenta como conforme. Claude puede
comenzar UI de productividad y pruebas reales de ventanas/impresión.

## Desarrollo continuo — ciclo 1, 2026-10-14

Implementadas propuestas editables de combinaciones E.060 §9.2 (14 familias,
nivel y vinculación explícitos; revisión y confirmación antes de uso) y acceso
HTTP a los cuatro manuales HTML/PDF permitidos. Son rutas aditivas; no cambian
cálculos existentes, aceptación, ranking ni baselines. 39 pruebas nuevas;
regresión final: **2331 pasan, 2 omisiones de regeneración, 0 fallos**.
UI: 47 pruebas y 5 Node; tipos/build/lint correctos en esta ejecución.
Acta y límites en [desarrollo_ciclo1_2026_10_14.md](desarrollo_ciclo1_2026_10_14.md).

Contrato v1 y capturas reales en [contratos/ciclo1/README.md](contratos/ciclo1/README.md).
La UI de plantillas y enlaces de manuales queda para Claude: UI-D5 tiene backend
listo, integración visual pendiente. Paquetes y dos ciclos siguientes en
[coordinacion_desarrollo_continuo.md](coordinacion_desarrollo_continuo.md).
H1 mantiene la interpretación literal existente; H2 está cerrado. No se realiza
otro merge ni publicación y no se modifica `main` ni el worktree de Claude.

## Integración actual de CIMA — 2026-10-14

Merge local autorizado `claude/tarea` → `codex/tarea`, registrado como `69c37e5`;
conciliaciones de consumidores y navegación en `22b3dea`. Se comprobaron en
navegador API/frontend reales: aislada, combinada, conectada y viga; resultados,
trazas, alternativas, rechazo D9 y adaptación móvil. La regresión de filtros entre
tipologías se corrigió con prueba dedicada. UI: 47 pruebas correctas; build,
tipos y lint correctos. Regresión Python y comandos exactos en el
[acta de integración](acta_integracion_cima_2026_10_14.md).

Baselines limitados exactamente a C1 y H2 previamente aprobados; referencia
histórica intacta. `main` y la rama de Claude se conservan, sin publicación ni
otro merge. Los cambios externos de documentación de Claude siguen fuera de
esta integración. UI-D1–D4 y D7–D9 resueltas; D6 confirmado como módulo auxiliar;
D5 (servir manuales) es ampliación opcional pendiente. No se verificó visualmente
la ventana de impresión de memoria, aunque API/HTML y pruebas automáticas sí
están comprobadas. H1 y los demás límites técnicos mantienen su estado.

Se entrega un candidato integrado para este alcance, sin declarar versión definitiva.

## Primer entregable — registro técnico del 2026-10-13

- **C1 cerrado, opción A aprobada por el usuario:** cortante longitudinal en secciones
  críticas, concreto solo conservado, pruebas independientes y freeze dirigido de
  12 claves K1–K4. [Decisión y cierre](decision_c1_cortante_longitudinal.md).
  Pruebas dirigidas: 85 pasan; freeze: 220 pasan, 2 omisiones de regeneración.
- **C3/C5, transporte API preparado:** tres proyectos de demostración, respuestas
  reales, OpenAPI exportado y 18 pruebas correctas. [Contratos y ejemplos](contratos/README.md).
  La ruta de Claude fue contrastada por lectura; falta integrar y validar el recorrido visual.
- **H2, implementación A y freeze aprobados y aplicados:** cuerpo libre local común,
  envolvente de factorizadas, aprovechamiento gobernante en traza/API/memoria/UI.
  10 pruebas independientes y 3 mutaciones detectadas. Expediente de 29 casos/338
  claves y 49 dispensas históricas en [dossier H2](decision_h2_punzonamiento_centroides.md).
  Los hashes aplicados coinciden con la propuesta; referencia pre-5A intacta.
- **D9 A aprobada e implementada:** cinco datos técnicos y sus bloques obligatorios,
  422 con campo al faltar. 88 pruebas y respuestas completas idénticas.
  [Dossier D9](decision_d9_datos_tecnicos_omitidos.md).
- **Regresión completa final:** 2292 pasan, 2 omisiones de regeneración, 0 fallos
  (457,07 s). Cliente Node: 5 pasan. Tipos/build correctos.
  [Acta técnica](acta_codex_primer_entregable.md).
- **C6 pendiente en ese registro:** contraste con `claude/tarea` HEAD `5c7cf75`; conciliaciones
  y consumidores documentados en [paquete C6](integracion_codex_claude_c6.md).
  En esa fecha no se realizó merge. La ejecución del 14-10 está registrada arriba.

Referencias vigentes comprobadas después de C1 y H2 (SHA-256):
`baseline.json` `3e5b4c38b09d513ca47dabc8124bd85c921cc980c8a766879ff7e62346ecd270`;
`baseline_connected.json` `9ac23c21466772ac8f3988084493afd010f69f7beae518bc4d5a01d9baff9a8e`;
`reference_pre_5a_non_beam.json` `89f4f228d1c8fe6a0687e1292143b6d93a2613967c6e0c55f5c30b28d63fbbe7`.

## Documentos de coordinación

Ruta propuesta de Codex para el primer entregable integrado:
[`ruta_codex_primer_entregable.md`](ruta_codex_primer_entregable.md).
Contrastada con el flujo propio de Claude; el registro previo está en el acta
técnica y el merge autorizado del 14-10 en el acta de integración.

Auditoría de arquitectura y contratos de las tres tipologías:
[`auditoria_arquitectura_contratos_2026_10_13.md`](auditoria_arquitectura_contratos_2026_10_13.md).
Conserva H1/H2 y los baselines; corrige únicamente descripciones obsoletas de C1/D4
y documenta las dependencias de integración para Claude Code. Los resultados de
validación de esta sesión se registran en ese documento.

**ETAPA CONGELADA — FREEZE 2026-09-20.** Acta de cierre con la evidencia de cada
comprobación en [`freeze_2026_09_20_acta.md`](freeze_2026_09_20_acta.md).

> **DEFECTO POSTERIOR AL FREEZE, YA CORREGIDO (2026-09-22).** La validación de extremo a
> extremo con Aragón CR2 §3.5 destapó un error de signo en el diagrama longitudinal de la
> zapata **combinada** (`beam_diagram._moment`), que subestimaba el acero **superior**, del
> lado inseguro. Corregido con aprobación expresa, junto con la envolvente de combinaciones,
> y regenerado **solo el caso `K2`**. Detalle en
> [`validacion_aragon_3_5_combinada.md`](validacion_aragon_3_5_combinada.md).

## Fases

| Fase | Contenido | Estado |
|---|---|---|
| C3/C4 · ciclo 2 · 16-10 | Asociación real, ganchos bilaterales y compresión-cortante comercial | avance funcional; límites, contrato y evidencia en `docs/c3_c4_ciclo2_2026_10_16.md`; sin cierre general de interfaz/viga |
| C3/C4 · 15–16-10 | Transferencia local, sección comercial, API/traza/memoria y oráculos | componente funcional validado; alcance y pendientes C14/C15 en `docs/c3_c4_2026_10_15.md`; no cierre general de §15.8/viga |
| Conciliación · ciclo 2 · 15-10 | C1/H2 reproducidos por versión, referencias exactas; búsqueda conectada y memoria C1 mejoradas | implementación validada; evidencia en `docs/conciliacion_c1_h2_2026_10_15.md`; siguientes contratos en paquete paralelo |
| Desarrollo · ciclo 1 · 14-10 | Plantillas de combinaciones revisables y manuales HTTP; contrato y ejemplos para Claude | backend implementado y validado; UI y siguiente armado de viga programados en `docs/coordinacion_desarrollo_continuo.md` |
| C6 · 14-10 | Merge local y validación conjunta de CIMA, consumidores C1/H2/D9 y pruebas de navegación | candidato integrado; evidencia y límites en `docs/acta_integracion_cima_2026_10_14.md` |
| 0 | Auditoría de tipologías y arquitectura | cerrada |
| 1A / 1B / 1C | Correcciones normativas, columna descentrada, perímetro truncado | cerradas |
| 2 | Zapata combinada y refactor del optimizador | cerrada |
| 3 | Motor de la viga | cerrada |
| 4A–4H | Conectada: estática, integración, cuerpo rígido, búsqueda, API/informe/UI, freeze, presentación, deuda transversal | cerradas |
| 5A | D1 (rígido + par puro) y D3 (estática de la viga) | cerrada |
| 5B | D2 (causa del fallo por punzonamiento) | cerrada |
| 6 | Validación contra referencias externas | cerrada |
| Integración | Catálogo de tipologías, D4, paridad de la combinada | cerrada |
| 9a + 9c | Peso propio de viga por geometría física; B* para PAR_PURO + EXPLICITO | cerradas y congeladas (Z8 actualizado, Z15 agregado) |
| CC-0 | Transcripción de cargas y estabilidad (E.060 §9.2, E.020, E.030) | cerrada (`docs/normativa/transcripcion_cargas.md`) |
| 10A | Alineación con E.060 (A1–A8, B1–B11) | cerrada y congelada (2026-09-15) |
| 10B | Contrato de cargas por casos (C), estabilidad E.020, reducción sísmica 0,8 | cerrada y congelada (2026-09-15) |
| 10C | Composición de las cargas corregidas de la conectada; D10C-1 (peso de zapatas CM) y D10C-2 (0,8 sísmico por zapata) | cerrada, sin cambios de baseline (`docs/fase10c_composicion_cargas_conectada.md`) |
| 2 | Motivos de descarte de la combinada agrupados y trazables | cerrada, sin cambios de baseline (`docs/fase2_motivos_descarte_combinada.md`) |
| 9b | Vano libre físico `beam_span_m = f_i − L1` y métricas de viga sin doble conteo | cerrada y congelada (`docs/fase9b_vano_libre_y_metricas_viga.md`) |
| Pend. 4 | Informes combinada y conectada: `alternative_id` inexistente → 422, sin sustitución | cerrada (`docs/pendiente4_informes_alternative_id.md`) |
| C-V | Cortante longitudinal de la combinada: criterio explícito de concreto solo, estribos retirados | cerrada, sin cambios de baseline (`docs/auditoria_cv_cortante_longitudinal_combinada.md`) |
| Dec. 6 | Criterio de aceptación de la combinada: `PASS_OR_INFO` → `NO_FAIL` | cerrada, sin cambios de baseline (`docs/decision6_aceptacion_combinada.md`) |
| Pend. 1 | Esquema 2D de la zapata combinada (`CombinedSceneDTO`, campo `scene`) | cerrada, sin cambios de baseline |
| D10-2b | FS 1,50 al volteo (también sísmico) y al deslizamiento, como criterio adoptado del programa | cerrada y **congelada** (`docs/d10_2b_fs_volteo_sismico.md`, `docs/freeze_d10_2b_diff.md`) |
| Pend. 7 | Estabilidad de la zapata combinada: resultante de columnas y envolvente del momento volcador (opción B) | cerrada, sin cambios de baseline (`docs/pendiente7_estabilidad_combinada.md`) |
| Pend. 8 | Vocabulario único de estados: CONFORME / ACEPTADA CON OBSERVACIONES / NO VERIFICADA / RECHAZADA | cerrada, sin cambios de baseline (`docs/pendiente8_vocabulario_estados.md`) |
| Sismo comb. | Reducción sísmica al 80 % en las presiones de suelo de la combinada, con el operador ya existente | cerrada, sin cambios de baseline (`docs/reduccion_sismica_combinada.md`) |
| TBD-C13 | Factor de CM del peso propio de la viga en modo directo: dato declarado, y sin él NO VERIFICADO (decisión A′) | cerrada; **freeze dirigido de `n_descartes` en Z8 y Z15** (`docs/tbd_c13_factorizacion_peso_viga.md`) |
| Inc. 30 % | Auditoría de E.060 §15.2.4: la combinada no aplicaba el incremento. Corregido con el operador compartido | cerrada, sin cambios de baseline (`docs/auditoria_incremento_30pct.md`) |
| Pend. 3 | Vista 3D de la combinada y del sistema conectado, sobre los mismos DTO del esquema 2D | cerrada, sin cambios de baseline (`docs/pendiente3_vista_3d.md`) |
| Auditoría | Integridad transversal: `enforced_by` nominal, cortante sin explicación, invariante que faltaba | cerrada, 3 hallazgos corregidos, sin cambios de baseline (`docs/auditoria_integridad_final.md`) |
| `FORMULACION_VOLTEO` | Formulación común del momento volcador: término `P·offset` y envolvente en las tres tipologías, con un solo ayudante | cerrada y **congelada** (`docs/formulacion_volteo_analisis.md`, `docs/freeze_formulacion_volteo.md`) |
| Aud. paridad | Paridad entre tipologías: §15.7 no se verificaba en la combinada; limitaciones con texto obsoleto; 74 entradas de traza sin hipótesis | cerrada; **freeze dirigido de 4 casos combinados** (`docs/auditoria_paridad_tipologias.md`) |
| Aud. normativa | Toda designación citada existe en las fuentes (65/65); cuatro citas literales que no lo eran, corregidas; §15.2.6 incorporado a TBD-C1 | cerrada; **freeze dirigido de 13 `referencias`** (`docs/auditoria_normativa_citas.md`) |
| TBD conectada | Análisis de C1, C4, C11 y C12: naturaleza, impacto y opciones. **C12 no es un hueco normativo**: E.050 art. 28 prescribe el método | analizada, **ninguno cerrado** (`docs/tbd_conectada_c1_c4_c11_c12.md`) |
| Manual | Ampliado a las tres tipologías (secciones 12 y 13), alcance al día y tabla de limitaciones completa; PDF regenerado | cerrado (`docs/manual_usuario.html`) |
| Área efectiva | E.050 art. 28 implementado como modelo de contacto OPCIONAL: extiende al núcleo central sin sustituirlo, con la asimetría del `qadm` declarada | cerrada; **freeze dirigido de 50 `referencias`** (`docs/area_efectiva_e050_art28.md`) |
| Bloque triangular | Campo de presión de DISEÑO por equilibrio con despegue (opción B). Corrige Mu y Vu en 5 casos congelados; el error iba en las dos direcciones | cerrada y **congelada** (`docs/area_efectiva_e050_art28.md` §6) |
| Cortante transversal | H2: la combinada no verificaba el cortante unidireccional transversal que exige §11.12.1.1 | cerrada; **freeze dirigido de 4 casos combinados** (`docs/auditoria_paridad_tipologias.md` §H2) |
| Punzonamiento · campo real | `Vu = Pu − ∫∫(A_crit) q(x,y) dA` por cuadratura del mismo campo que usan flexión y cortante. Cierra el hueco del alivio lineal y destapa el campo ficticio con que la combinada lo calculaba. Queda declarado solo el despegue BIAXIAL | cerrada y **congelada**, 9 casos (`docs/freeze_punzonamiento_campo_real.md`) |
| Zona de contacto `q>0` | El alivio se integra solo sobre `A_crit ∩ {q > 0}`: el suelo no tracciona. Recorte del polígono contra la recta oblicua `q = 0`. Destapó que la bandera de despegue biaxial preguntaba por los dos ejes en vez de por el signo del campo —el núcleo de un rectángulo es un rombo— | cerrada y **congelada**, 2 casos sustantivos (`docs/freeze_zona_contacto_y_proporcion.md` §2 y §3) |
| H6 · Proporción 23.3 | `L/B ≤ 10` de E.050 art. 23.3 en las **tres** tipologías, con una sola implementación. Antes solo la combinada lo miraba y `max_LB_ratio` es un parámetro de búsqueda | cerrada y **congelada**, 22 casos con entrada AÑADIDA, todos PASS (`docs/freeze_zona_contacto_y_proporcion.md` §4) |
| Contacto unilateral | `q⁺ = max(a+b·u+c·v, 0)` resuelto por equilibrio (3 ecuaciones, Newton con jacobiano exacto = matriz de Gram). **Campo común** de punzonamiento, flexión y cortante; retira la superposición y cierra `punching_biaxial_uplift` | cerrada y **congelada**, 2 casos sustantivos (`docs/freeze_contacto_unilateral.md` §1) |
| H7 · `Df/B ≤ 5` | E.050 art. 23.1 en las **tres** tipologías, con B = lado MENOR. FAIL, no NO VERIFICADO: es condición de aplicabilidad del programa | cerrada y **congelada**, entrada AÑADIDA en 36 casos, todos PASS (`docs/freeze_contacto_unilateral.md` §3) |
| TBD-C1 | Declaración del proyectista sobre §15.2.6 (`beam.stiffness_declaration`). Levanta ESE bloqueo y ningún otro; no mueve ningún número | **cerrado por declaración** (`docs/freeze_contacto_unilateral.md` §4) |
| TBD-C4 | `APOYA_EN_SUELO` rechazado por validación, en el layout y en el solver. Retira el caso congelado `Z7` | **cerrado por rechazo** (`docs/freeze_contacto_unilateral.md` §5) |
| C-V | Cerrado con el criterio de concreto solo, declarado como límite de alcance: NO es una verificación completa del modelo de cortante de E.060 | **cerrada**, sin cambios de baseline (`docs/freeze_contacto_unilateral.md` §6) |
| Val. Aragón §3.5 | Primera validación de extremo a extremo: signo del salto de momento en el diagrama longitudinal (acero superior subestimado) y envolvente de combinaciones por efecto | cerrada; **freeze dirigido de `K2`** (`docs/validacion_aragon_3_5_combinada.md`) |
| Guía de uso | Cómo abrir el programa y usarlo entero, con lanzador de doble clic | cerrada (`docs/guia_de_uso.html`) |
| Unidades dinámicas | El proyectista elige unidades de entrada Y de presentación en las cuatro pantallas; conversión en el motor, redondeo declarado, traza en SI. Materiales, suelo y §15.2 añadidos a combinada y conectada. Corrige el peso unitario de la viga conectada, que no se convertía | cerrada, sin cambios de baseline (`docs/unidades_dinamicas.md`) |
| Proyectos | Guardar y abrir el proyecto en archivo, validado contra el contrato de la API, y memoria del navegador por tipología | cerrada, sin cambios de baseline (`docs/eficiencia_proyectos_y_barrido_paralelo.md` §2) |
| Barrido paralelo | El barrido de la conectada se reparte entre procesos conservando orden, tope e identificadores; 1,4–1,9× según el caso. Corrige de paso la materialización de plantas, que también lastraba el camino secuencial | cerrada, sin cambios de baseline (`docs/eficiencia_proyectos_y_barrido_paralelo.md` §3) |
| Calidad de propuestas | Cinco silencios del barrido: rango automático que ignoraba excentricidad y relleno, falta de aviso al quedar contra el borde, un solo peralte por planta, poda por L/B invisible y centrado de la combinada con la combinación equivocada | cerrada, sin cambios de baseline (`docs/calidad_de_las_propuestas.md`) |
| Documentación | AGENTS.md deja de duplicar CLAUDE.md y pasa a señalarlo; README, títulos de la aplicación y §13 del manual al día; contrato de unidades incorporado a CLAUDE.md | cerrada, sin cambios de baseline |
| Interfaz CIMA | Handoff «Cimentación 3D»: visor central con modos, corte, gizmo, transiciones y exportación; cajón de datos, panel de propiedades de solo lectura y dock de resultados. Sin tocar motor ni API; la armadura solo se dibuja donde el motor la posiciona | cerrada, sin cambios de baseline (`docs/interfaz_cima.md`) |
| Carga neta ascendente | La conectada rechaza como `CARGA_NETA_ASCENDENTE` —y no como ENTRADA_INVALIDA— la zapata que el suelo sostiene menos que su peso | cerrada, sin cambios de baseline (`docs/freeze_desarrollo_columna_descentrada.md` §1) |
| Desarrollo con columna descentrada | E.060 §15.6.2 a cada lado de la cara que gobierna; ganchos declarables en la conectada; casos de lindero congelados (conectada y aisladas 16–18) con gancho de 90° | cerrada y **congelada** con aprobación, 18 casos (`docs/freeze_desarrollo_columna_descentrada.md` §2-3) |
| Linderos y búsqueda automática | Límites del terreno en combinada (coloca la zapata) y conectada (recorta); rangos estimados por el motor en dos pasadas; aviso de borde de la conectada corregido | cerrada, sin cambios de baseline (`docs/linderos_y_busqueda_automatica.md`) |
| Práctica con ejercicios publicados | Wight 15-2 (aislada) y 15-5 (combinada) vía StructurePoint, y una conectada de Structville, pasados por el programa sin tocar el motor; mecánica coincidente, dos decisiones nuevas (H1, H2) | cerrada (`docs/practica/README.md`) |
| Interfaz integral | Inicio con proyectos recientes y selector de tipología alimentado por `/api/typologies`; riel de navegación técnica; comparador de alternativas común a las tres tipologías; explorador de traza; salud del motor; rotulado de datos de ejemplo; memoria de cualquier alternativa aceptada con la petición calculada; índice de secciones del formulario; normalizador de errores; carga diferida del 3D. Sin tocar motor, API ni baselines; peticiones de contrato UI-D1…D11 en `docs/contratos_ui_codex.md` | cerrada, sin cambios de baseline (`docs/interfaz_integral.md`) |
| **FREEZE 2026-09-20** | Cierre formal de la etapa: suite, freeze, tsc, build, hashes, ausencia de referencias al modelo retirado, alcance de C-V y semántica de C1 | **acta en `docs/freeze_2026_09_20_acta.md`** |

Hashes históricos registrados (2026-09-28, freeze del desarrollo con columna descentrada;
para los bytes vigentes de este checkout, ver el apartado de ejecución de Codex):
`baseline.json` `f83e15382c66…`, `baseline_connected.json` `30647a1e92c3…` y `reference_pre_5a_non_beam.json` `1e3c1ebf2f83…`
(esta última **sin tocar desde 5A**, a propósito: ver §5 de
`docs/freeze_formulacion_volteo.md` y §4 de `docs/auditoria_normativa_citas.md`; lleva dos
dispensas enumeradas, cada una con su justificación y sus tests).

Tres freezes dirigidos el 2026-09-19, los tres verificados clave por clave contra la copia
previa y los tres con **cero claves ajenas**:

1. **`FORMULACION_VOLTEO`** (aprobado por el usuario, `docs/freeze_formulacion_volteo.md`):
   19 casos, 139 claves `numeros`, 44 `estados`, 13 `referencias`. Un solo cambio de conjunto
   en fallo (`18_borde_con_momento`, que ya era descartado por presión de contacto) y
   **ninguna aceptación distinta**.
2. **Peralte mínimo §15.7 en la combinada** (`docs/auditoria_paridad_tipologias.md`): 4 casos,
   20 claves, **todas añadidas** —la entrada nueva y `traza.orden`—. Ningún número ni estado
   anterior se movió.
3. **Citas normativas** (`docs/auditoria_normativa_citas.md`): 13 casos de la conectada, 13
   claves, **todas de `referencias`** (contrato blando). Cero `numeros`, cero `estados`.
4. **Área efectiva** (`docs/area_efectiva_e050_art28.md`): 50 claves, **todas de
   `referencias`** —«E.060 §15.2» → «§15.2.3»—. Cero `numeros`, cero `estados`: el modelo por
   defecto no se tocó y dentro del núcleo el nuevo devuelve lo mismo bit a bit.
5. **Bloque triangular** (opción B, `docs/area_efectiva_e050_art28.md` §6): 5 casos de la
   aislada, 149 claves `numeros`. Cero estados y cero descartes: los cinco ya estaban en NO
   VERIFICADO o en FAIL por otros motivos.
6. **Cortante transversal de la combinada** (H2): 4 casos, 3 `numeros` + 1 `estados` + 1
   `referencias` cada uno, **todas añadidas**. Los cuatro pasan la verificación nueva.
7. **Punzonamiento con contacto parcial**: 5 casos de la aislada, 3 `numeros` + 1 `estados`
   + 1 `referencias` cada uno, **todas añadidas**. Ninguna aceptación cambia.
8. **Integral del campo real en el punzonamiento**
   (`docs/freeze_punzonamiento_campo_real.md`): 9 casos —5 de la aislada y los 4 de la
   combinada—, 119 claves, **todas de `numeros`** salvo la entrada que se estrecha. Ningún
   `overall_status`, ningún descarte y ninguna aceptación. Cierra el punto 7: la declaración
   pasa de todo contacto parcial al despegue **biaxial**, que es lo único que queda sin
   resolver, y de paso corrige el campo ficticio con que la combinada calculaba el alivio.

Freezes dirigidos del 2026-09-18, ambos verificados clave por clave contra la copia previa:

1. **D10-2b** (aprobado por el usuario, `docs/freeze_d10_2b_diff.md`): 3 claves numéricas de
   `FS_required` en los casos 10 y 11 de la aislada, y 18 textos de referencia. Ningún estado.
2. **TBD-C13**: `n_descartes` de `Z8` (1 → 2) y `Z15` (2 → 3), por el motivo nuevo que escribe
   la entrada `beam_self_weight_mode` cuando falta el factor de CM. Nada más se movió:
   `baseline.json` y `reference_pre_5a_non_beam.json` quedaron idénticos.
Suite completa (2026-09-24): **2053 pasan, 2 se saltan, 0 fallan** (4:02 → 2:57). `npx tsc --noEmit` limpio y `npm run build` correcto.

## Pendientes

Solo lo que sigue ABIERTO. Lo cerrado está en la tabla de fases, con su documento.

### Requieren decisión del usuario

**H1 permanece de las encontradas el 2026-09-29 al contrastar ejercicios publicados**
(`docs/practica/README.md`):

- **H1 — cuantía mínima con `fy = 4200 kg/cm²`.** La conversión exacta da 411,9 MPa < 420 y
  E.060 §9.7.2 literal asigna 0,0020 en vez de 0,0018 (+11 % de acero mínimo). ¿El umbral
  designa un grado de acero o un número?

H2 de punzonamiento de borde/esquina **ya está cerrado** con implementación y freeze
dirigido aprobados el 13-10; véase
[decision_h2_punzonamiento_centroides.md](decision_h2_punzonamiento_centroides.md).
Su diagnóstico histórico no describe el motor actual.

Antes de esas dos no quedaba ninguna. Las seis que quedaban abiertas —contacto unilateral biaxial,
umbral de proporción, `Df/B`, TBD-C1, TBD-C4 y C-V— se decidieron el 2026-09-20 y están en
la tabla de fases con su documento.

Lo que sigue abierto son AMPLIACIONES de alcance, no decisiones que bloqueen nada:

| Id | Qué sería | Estado |
|---|---|---|
| `Vn = Vc + Vs` en la combinada | Admitir el aporte de estribos en el cortante longitudinal | **Decisión de ingeniería nueva**, no un pendiente. Exige resolver antes las ramas y la separación transversal, el alcance de §11.12.3 y la sección crítica de §15.5.2. Hoy el criterio de concreto solo es más estricto que la norma: solo pierde geometrías, no acepta ninguna mala |
| Viga de conexión apoyada en el terreno | Admitir `APOYA_EN_SUELO` | **Decisión de ingeniería nueva.** Exige definir el modelo resistente de la viga sobre el terreno y la transferencia de acciones entre viga, suelo y zapatas. Hoy se rechaza a la entrada (D5) |
| Contacto unilateral en la CONECTADA | Que el despegue de una zapata del sistema no rechace el candidato | TBD-C12 en su parte conectada. En aislada y combinada ya está resuelto por `unilateral_contact`; ahí lo que despega es parte de una huella, aquí una zapata entera, que es otro problema |

### TBD abiertos de la conectada

| TBD | Naturaleza | Por qué sigue abierto | Puede producir |
|---|---|---|---|
| C11 | Hipótesis sobre la superestructura | El motor no ve el pórtico y no puede comprobar que recoja la rama del par | zapata interior más aliviada |
| C12 | **NO es un hueco normativo.** E.060 §15.2.3 prohíbe las tracciones y E.050 art. 28.2–28.3 prescribe el área efectiva | Resuelto en aislada y combinada por `unilateral_contact`. En la CONECTADA falta implementarlo, no decidirlo | solo descartes de más |

**C1 y C4 se cerraron el 2026-09-20** (decisiones 4 y 5), el primero por declaración del
proyectista y el segundo por rechazo. El análisis que los dejó listos está en
`docs/tbd_conectada_c1_c4_c11_c12.md`.

Los dos que quedan están declarados, trazados con `open_tbd` y neutralizados: ninguna
alternativa conforme los arrastra (comprobado en `tests/test_auditoria_integridad_final.py`).

### Deuda menor anotada, sin decisión pendiente

- **H5 — CERRADA en la fase 3 de la ronda del 2026-10-22.** La combinada no emitía `self_weight` ni `column_placement` en la traza, ni recorría
  el registro de limitaciones. No falta ningún cálculo: el peso propio entra en la presión y
  la posición de las columnas la valida el layout. Es auditabilidad, no ingeniería
  (`docs/auditoria_paridad_tipologias.md` §H5).
- **`capped_at_400mm`** — nombre de campo heredado de la edición anterior de E.060. El valor
  que compara es el correcto (450 mm); renombrarlo movería claves de contrato congeladas por
  un motivo cosmético (`docs/auditoria_normativa_citas.md` §2.1).
- **`Vc_eq_11_33/34/35_kN`** — mismo caso: en la edición designada, las tres ecuaciones de
  §11.12.2.1 son **11-41, 11-42 y 11-43**, y así se citan en `governing_equation`, la traza
  y la memoria. Los nombres de campo están en 53 claves de los baselines congelados, de modo
  que renombrarlos exige regeneración dirigida por un motivo cosmético. Queda un comentario
  en `engine/foundation/punching_shear.py` para que nadie los lea como cita.

### Limitaciones declaradas que no son pendientes

Registradas en `LIMITATION_REGISTRY`, cada una con la verificación que la hace visible
(`enforced_by`, expandido a ids de traza reales desde la auditoría de integridad):

- relleno sobre la viga en el vano libre (`connected_beam_fill_over_span`): NO VERIFICADO
  cuando la geometría declarada lo deja;
- estabilidad de las zapatas de la conectada sin composición
  (`connected_footing_stability_composition`);
- factor de CM del peso de la viga en modo directo (`connected_beam_weight_factoring`),
  desde TBD-C13 A′;
- columnas circulares, fuera de alcance, rechazadas por validación de entrada.
