# Fase 1 · Decisiones del proyectista para la interfaz CIMA y el agente · 2026-10-27

Plan: `docs/plan_integracion_interfaz_cima.md` §5, fase 1. Inventario y huecos de partida:
`docs/fase0_interfaz_cima.md`.

Tipo de tarea: **análisis** (CLAUDE.md §17). Este documento no cambia código. Cada decisión
lleva:
- la pregunta;
- la evidencia;
- las alternativas razonables;
- una recomendación;
- lo que afecta.

**Nada de esto se implementa hasta que el proyectista lo apruebe.**

Ninguna de las recomendaciones mueve un número ni un baseline existente:
- las que añaden ingeniería son verificaciones **nuevas**, de casos nuevos (DI-5, DI-11);
- las demás son de interfaz, de contrato aditivo o de lectura de datos.

## Resumen de recomendaciones

| DI | Tema | Recomendación | ¿Toca el motor? |
|---|---|---|---|
| 1 | Modelo de proyecto | Archivo v2 = terreno + elementos + grupos. Cada grupo guarda la petición de su tipología, la de hoy. Un archivo v1 se abre como proyecto de un grupo | No (contrato aditivo en la API) |
| 2 | Flujos actuales | Se conservan como **«Diseño individual»**. La viga pasa a ser parte del grupo conectado | No |
| 3 | Placas | En esta etapa **se dibujan y se leen sus cargas, pero no se diseñan**: «fuera de alcance» | No |
| 4 | Agrupación | Tres reglas declaradas que **solo proponen candidatos**. Decide el comparador del motor y aprueba el proyectista | Herramienta nueva, sin ingeniería nueva |
| 5 | Polígono → linderos | Distancias por rayos para acotar la búsqueda, más una verificación exacta de **huella dentro del polígono** | Sí: verificación geométrica nueva |
| 6 | Suelo y zona | Tablas de **E.030 (2026)**, no las del prototipo, servidas por el motor. Zona y perfil entran por el art. 65.1. qa nunca sale del tipo de suelo | Tabla de referencia; sin cambio de cálculo |
| 7 | Vía de lectura de ETABS | Primero **tablas exportadas**, después la API COM | No |
| 8 | Predimensionamiento | Se quita «zapata requerida» (1,08). El área tributaria solo como geometría informativa | No |
| 9 | Casos y sismo de ETABS | Correspondencia declarada por el proyectista. Espectro = ±S en resistencia, con la no simultaneidad declarada en la traza | No (se usa el modo por tipo, que ya existe) |
| 10 | Signos y ejes de ETABS | Conversión derivada y **confirmada con un modelo de prueba** antes de usarse. Tolerancia de asignación declarada | No |
| 11 | Interacción entre cimentaciones | Superposición de huellas de grupos distintos = **RECHAZADA**. Holgura mínima, dato del proyectista | Sí: verificación nueva de nivel proyecto |
| 12 | Agente | Lee, prueba y explica sin preguntar. Todo lo que cambia el proyecto pasa por una tarjeta. Clave fuera del proyecto. Opt-in | No |
| 13 | Huecos de la fase 0 | Cada dato obligatorio tiene sitio: encabezado, Terreno o panel del grupo | No |

---

## DI-1 · Modelo de proyecto

**Pregunta.** ¿Cómo es un proyecto en planta y cómo conviven con él los archivos actuales?

**Evidencia.**
- Hoy un archivo `*.zapata.json` guarda **una** petición de una tipología, con estas claves:
  - `tipologia`;
  - `peticion`;
  - las reglas de memoria de `ui/src/lib/project.ts`.
- El diseño trabaja con un terreno y muchos elementos.
- Las peticiones por tipología (`DesignRequest`, `CombinedDesignRequest`,
  `ConnectedDesignRequest`) ya contienen todo lo que el motor necesita, y sus contratos están
  congelados (CLAUDE.md §2, §11).

**Alternativas.**
- **A. Proyecto v2 que envuelve las peticiones actuales:**
  - `terreno`: polígono, suelo, zona, qa, γ, Df y los datos de suelo de hoy;
  - `elementos`: tipo, sección, X, Y, θ, cargas por tipo y origen;
  - `grupos`: miembros, tipología, origen de la propuesta, estado de aprobación y la
    **petición de su tipología**, construida desde el terreno y los elementos.

  El motor no cambia: cada grupo se diseña con su endpoint de hoy.
- **B. Esquema de proyecto nuevo con su propio motor de planta.** Rehace contratos ya
  congelados. Mucho más riesgo y ningún beneficio de ingeniería.

**Recomendación: A.**
- Un archivo v1 se abre como proyecto de **un grupo**, con su columna o columnas como
  elementos, y se migra sin pérdida (prueba de ida y vuelta).
- **Suelo y materiales, a nivel de proyecto**, con un solo juego en esta versión.

  Sub-decisión, que no se resuelve ahora: un EMS con zonas de distinta qa exigiría datos de
  suelo por grupo. Si el proyectista lo ve probable, el esquema reserva un campo opcional
  `suelo_propio` por grupo.

**Afecta:** API (esquema nuevo, aditivo), `project.ts`, `unit_fields.py` (cada campo nuevo
clasificado). Ningún resultado.

## DI-2 · Flujos actuales por tipología y herramienta de viga

**Pregunta.** ¿Se conservan las pantallas actuales de aislada, combinada, conectada y viga?

**Evidencia.**
- Hoy son el único camino hasta el motor.
- La E2E (25 pruebas) y los proyectos de Aragón se apoyan en ellas.
- La viga se verifica aparte: su sección es dato del usuario (CLAUDE.md §13).

**Alternativas.**
- **A.** Conservarlas como **modo «Diseño individual»**, accesible desde Inicio, con la piel
  nueva (fase 2).
- **B.** Retirarlas cuando exista la planta.

**Recomendación: A.**
- Son la herramienta de verificación de un caso suelto y el respaldo si la planta falla.
- La **herramienta de viga** se conserva y, además, se ofrece dentro del grupo conectado,
  alimentada con los esfuerzos que el motor ya entrega (Mu⁻, Mu⁺, Vu), sin recalcularlos en
  la interfaz.

**Afecta:** solo la interfaz.

## DI-3 · Placas y placas en L (P6)

**Pregunta.** ¿Qué cimentación llevan?

**Evidencia.**
- El motor no tiene cimentación de muro ni corrida.
- E.050 art. 23.3 clasifica por la proporción en planta: con `L/B > 10` el elemento es
  cimentación continua, otra tipología. El motor lo rechaza por alcance (H6,
  `check_shape_ratio`).
- Una placa de 3,00 × 0,25 m tendría una zapata alargada en la que la columna ocupa casi
  todo el largo.
- El punzonamiento del motor usa `beta_col` (`e060_concrete.py:105`): «relación lado largo /
  lado corto de la SECCIÓN DE LA COLUMNA». La fórmula admite el rectángulo alargado, pero
  **nadie ha auditado** el motor con columnas de proporción 10 o 12, ni la sección crítica
  de una placa en L, que no es rectangular.

**Alternativas.**
- **A.** Dibujarlas, leer sus cargas de ETABS (sumadas al centro de la placa) y marcarlas
  **«fuera de alcance»**. No se diseñan.
- **B.** La placa **rectangular** como columna alargada, en aislada o combinada, con los
  límites que ya hay (H6). La placa en L, fuera de alcance. Exige antes una auditoría del
  punzonamiento y la flexión con columnas muy alargadas.
- **C.** Tipología nueva de cimentación corrida. Es una fase de motor completa (plan §6).

**Recomendación: A ahora, y B como fase posterior**, con su auditoría y su decisión. El
agente lo dice como límite y no diseña un sustituto (plan §3).

**Afecta:** interfaz y lector de ETABS. Ningún resultado.

## DI-4 · De los elementos a las cimentaciones: reglas de agrupación

**Pregunta.** ¿Qué reglas generan las candidatas a combinada o conectada?

**Evidencia.**
- La regla de aceptación es `NO_FAIL`, igual en las tres tipologías (CLAUDE.md §5). El motor
  ya compara alternativas por estado, volumen y acero (`ordering.py`).
- La conectada modela un lindero en el inicio (`EdgeAnchor`) y sus zapatas centradas en la
  dirección transversal (CLAUDE.md §13). Una **columna de esquina**, con dos linderos, no
  tiene modelo.

**Alternativas.**
- **A. Reglas que solo PROPONEN candidatas.** El comparador del motor diseña cada candidata
  y el proyectista aprueba:
  - **R1 · vecindad:** la aislada que el motor diseña para cada elemento solo se superpone a
    la de un vecino, o queda a menos de la holgura declarada (DI-11) → candidata
    **combinada** con ese vecino.
  - **R2 · lindero:** la aislada de un elemento no cabe dentro del lote (DI-5) por un solo
    lado → candidatas **conectada** con el elemento interior más cercano en la dirección
    perpendicular al lindero, y **combinada** con ese mismo elemento.
  - **R3 · esquina:** no cabe por dos lados → se marca **fuera de alcance** para la
    conectada y se propone solo la combinada, si hay vecino.

  Los umbrales (holgura y distancia de búsqueda del vecino) los declara el proyectista; no
  tienen valor normativo.
- **B. Reglas por distancia fija** entre columnas, sin diseñar la aislada primero. Más
  rápido, pero decide con un número que no sale del motor.
- **C. Que el agente agrupe a criterio.** Viola el plan §3 («comparar con el motor, no
  opinar»).

**Recomendación: A.**
- Cada candidata guarda la regla que la originó.
- Diseñar todas las aisladas primero depende de la fase 7: hoy una aislada tarda de 16 a
  61 s (F0-2).

**Afecta:** herramienta nueva (fase 8). No hay ingeniería nueva: cada candidata se diseña con
su tipología de hoy.

## DI-5 · Polígono del lote → linderos (P7)

**Pregunta.** ¿Cómo se convierte un polígono, con lados inclinados, en las restricciones que
el motor entiende?

**Evidencia.**
- El motor recorta con **distancias alineadas a los ejes** (`site_limits`, más
  `EdgeAnchor` en la conectada).
- Con un lado inclinado, la distancia medida desde el eje de la columna no basta: una
  esquina de la huella puede salirse del lote aunque el rayo central quede dentro.

**Alternativas.**
- **A. Rayos desde la columna**, en ±X y ±Y del eje del grupo, hasta el polígono. Inseguro
  con lados inclinados por lo dicho.
- **B. Rectángulo inscrito** alineado a los ejes alrededor de la columna. Seguro, pero
  descarta huellas válidas junto a un lado inclinado.
- **C. Rayos para ACOTAR la búsqueda + verificación exacta de contención** de la huella
  (rectángulo de cada zapata, y de la viga en la conectada) dentro del polígono, en cada
  candidata. Fuera del polígono → RECHAZADA (`GEOMETRIA_IMPOSIBLE` en la conectada, la misma
  categoría que ya existe), con la traza del vértice que sale.

**Recomendación: C.**
- Es la única exacta.
- Es **verificación nueva**, solo activa cuando el proyecto tiene polígono: los casos
  congelados no tienen polígono y no se mueven.
- Si el grupo está girado θ, el polígono se lleva a los ejes locales del grupo antes de medir.

**Afecta:** motor (verificación geométrica nueva con su traza, pruebas y reconstrucción a
mano), API y la escena 3D. Casos congelados: ninguno.

## DI-6 · Suelo y zona sísmica (P1, P2)

**Pregunta.** ¿Qué parámetros de E.030 se muestran y dónde entran en el cálculo?

**Evidencia: las tablas del prototipo son de la E.030 anterior, no de la vigente.** Lo
contrasté con `docs/normativa/fuentes/E.030 Diseño sismorresistente (2026).pdf`, págs. 9 y
13, con dos extractores independientes: el texto del repositorio y `pdftotext -layout`.

| Tabla de E.030 (2026) | Norma | Prototipo |
|---|---|---|
| Tabla Nº 1, factor Z | Z4 0,45 · Z3 0,35 · Z2 0,25 · Z1 0,10 | Coincide |
| Tabla N° 3, perfiles (Vs) | S0 ≥ 800 · S1 550–800 · S2 350–550 · S3 200–350 · **S4 < 200** m/s | Rangos distintos (S0 > 1500, S3 < 180) y sin S4 |
| Tabla N° 4, factor S, Z4 | 0,80 · 1,00 · **1,00–1,10** · **1,10–1,20** · S4 «Requiere un análisis de respuesta de sitio» | 0,8 · 1,0 · 1,05 · 1,10 |
| Tabla N° 4, Z3 | 0,80 · 1,00 · 1,00–1,15 · 1,15–1,20 · 1,30 | 0,8 · 1,0 · 1,15 · 1,20 |
| Tabla N° 4, Z2 | 0,80 · 1,00 · **1,00–1,30** · **1,30–1,40** · 1,70 | 0,8 · 1,0 · 1,20 · 1,40 |
| Tabla N° 4, Z1 | 0,80 · 1,00 · **1,00–1,30** · **1,30–1,60** · 2,40 | 0,8 · 1,0 · 1,60 · 2,00 |
| Tabla N° 5, TP / TL | S0 0,3/3,0 · S1 0,4/2,5 · S2 **0,4–0,6**/2,5–2,0 · S3 **0,6–0,9**/2,0–1,6 · S4 1,2/1,6 | S2 0,6/2,0 · S3 **1,0**/1,6 |

En S2 y S3 la norma da **intervalos**. La nota (*) de las tablas 4 y 5 los resuelve así:
- con Vs̄30, interpolando linealmente;
- sin Vs, con el mayor valor del intervalo para S, y con TP = 0,6 s, TL = 2,0 s (S2) o
  TP = 0,9 s, TL = 1,60 s (S3).

El prototipo además fija qa por tipo de suelo (P1), algo que ninguna tabla dice.

**Dónde entran en el cálculo de la cimentación:**
- Las fuerzas sísmicas vienen del análisis de la estructura (ETABS), donde ya intervienen
  Z, S, TP y TL. **La cimentación no los vuelve a usar.**
- Zona y perfil sí entran por **E.030 art. 65.1**:

  > «Para zapatas aisladas con o sin pilotes en suelos tipo S3 y S4, para las Zonas 3 y 4, y en general para suelos con una presión admisible menor que 0,10 MPa, se provee elementos de conexión en ambas direcciones»

  La herramienta de viga ya lo usa (`connecting_beam.py:278`). En una planta completa es un
  requisito de **proyecto**, no de una zapata.

**Alternativas.**
- **A.** Zona y perfil como datos del proyecto. S, TP y TL de la E.030 (2026), servidos por
  `/api/reference` con tabla y nota citadas, y mostrados **solo como información** (con Vs̄30
  opcional para interpolar). qa, dato obligatorio sin valor por defecto. El art. 65.1 se
  evalúa a nivel de proyecto: con S3/S4 en Z3/Z4 o qa < 0,10 MPa, el proyecto avisa que hacen
  falta elementos de conexión en las dos direcciones entre las aisladas.
- **B.** Igual, pero sin mostrar S, TP ni TL, porque la cimentación no los usa.
- **C.** Copiar la tabla del prototipo. **Descartada:** no es la norma vigente.

**Recomendación: A.**
- El aviso del art. 65.1 es un **aviso**, no un diseño: diseñar esos elementos de conexión
  es otra cosa, y queda fuera de esta fase.
- **Sub-decisión pendiente:** el aviso, ¿bloquea el estado del proyecto (NO VERIFICADO
  mientras falten los elementos de conexión) o solo informa?

**Afecta:** referencia del motor y pestaña Terreno. Ningún resultado de zapata.

## DI-7 · ETABS: vía de lectura

**Pregunta.** ¿API COM, tablas exportadas o ambas? ¿Qué versiones?

**Evidencia.**
- La API COM exige ETABS instalado con licencia y el modelo abierto en la misma máquina,
  además de una librería COM en Python.
- Las tablas exportadas (Joint Reactions y Point Object Connectivity, en Excel o CSV) solo
  necesitan los archivos, y sirven para las pruebas automáticas sin licencia.
- La fase 6 necesita un modelo o tablas reales del proyectista.

**Alternativas.**
- **A.** Primero tablas exportadas, después COM.
- **B.** Solo COM.
- **C.** Las dos a la vez.

**Recomendación: A.**
- Las dos vías producen el mismo objeto intermedio («reacciones por apoyo y por caso») y
  comparten la conversión de DI-10, de modo que COM se añade sin rehacer nada.
- **Pregunta abierta para el proyectista:** ¿qué versión de ETABS usa, y puede compartir un
  modelo de prueba pequeño y sus tablas exportadas?

**Afecta:** herramienta nueva (fase 6).

## DI-8 · Predimensionamiento (P4) y área tributaria

**Pregunta.** ¿Se muestran? ¿Con qué criterio?

**Evidencia.**
- El prototipo calcula `Ps·1,08/qa` en la página. El 1,08 no sale de ninguna fuente, y es
  cálculo en la interfaz (CLAUDE.md §2).
- El motor ya estima sus rangos con una heurística declarada (`auto_search.py`,
  `search_note`).
- El área tributaria del prototipo **produce cargas** (× 5 pisos × 7,2 kN/m²): inventadas.

**Alternativas.**
- **A.** Quitar «zapata requerida». El área tributaria solo como **geometría informativa**,
  rotulada «no produce cargas»; sirve para revisar a ojo si las cargas de ETABS son
  razonables.
- **B.** Quitar las dos.
- **C.** Que el motor entregue un predimensionamiento con criterio declarado.

**Recomendación: A.** La alternativa C duplica lo que la búsqueda ya hace con mejor criterio.

**Afecta:** solo la interfaz.

## DI-9 · ETABS: correspondencia de casos y sismo

**Pregunta.** ¿Cómo pasan los patrones y casos de ETABS a CM, CV, SX y SY?

**Evidencia.**
- El modo por tipo (`combination_set = "E060_E030"`) pide CM, CV y un sismo por dirección a
  nivel de RESISTENCIA, y forma las 18 combinaciones (CLAUDE.md §9).
- Un caso de espectro de respuesta da **envolventes sin signo**: P, Mx y My máximos que no
  son simultáneos.
- Leer las combinaciones ya formadas de ETABS sería el modo directo, que no conoce la
  composición. Por eso la estabilidad queda NO VERIFICADA (E.020 art. 20.1, CLAUDE.md §13).

**Alternativas.**
- **A. Correspondencia declarada por el proyectista** en una tabla (patrón o caso de ETABS
  → CM, CV, SX o SY; por ejemplo Dead y SDL → CM, Live → CV), y el sismo de espectro como
  **±S** con sus componentes tomadas juntas. Es la lectura conservadora, pero **no
  simultánea**, y se declara como hipótesis en la traza y en la memoria.
- **B. Combinaciones de ETABS en modo directo.** Pierde la composición y la reducción al
  80 % del sismo para el suelo.
- **C. Casos modales con signo, o sismo estático.** Más fiel, pero bastante más complejo, y
  depende de lo que el proyectista modele.

**Recomendación: A.** El escalamiento del cortante dinámico que exige E.030 se hace en ETABS:
el programa toma lo que ETABS entrega y **lo dice**, no lo verifica. En la fase 9 el agente
puede proponer la tabla de correspondencia, pero solo el proyectista la confirma.

**Afecta:** lector (fase 6) y memoria. El motor no cambia: recibe casos como hoy.

## DI-10 · ETABS: signos, ejes y unidades

**Pregunta.** ¿Cómo pasan las reacciones de ETABS a la convención del motor?

**Evidencia.**
- El motor usa **E.050 art. 28.1, `ex = Mx/Q`**: `Mx` es el momento que **desplaza la
  resultante a lo largo de X** (`docs/convenciones_ejes.md`), no «el momento alrededor del
  eje X». Confundirlo ya produjo un defecto real (mismo documento, «El motor usaba el rótulo
  opuesto»).
- ETABS entrega las reacciones del apoyo sobre la estructura (F1, F2, F3, M1, M2, M3) en ejes
  globales. La carga sobre la zapata es la reacción con el signo cambiado. Por eso nuestro
  `Mx` corresponde al momento de ETABS alrededor del eje **Y** global, y `My` al de **X**.
  **El signo de cada término no lo afirmo:** se deriva y se confirma.

**Alternativas.**
- **A.** Derivar la conversión, escribirla una sola vez y **confirmarla con un modelo de
  prueba de respuesta conocida** antes de habilitar la lectura. Por ejemplo, una columna con
  una carga excéntrica conocida, cuya excentricidad tiene que salir con el signo y el eje
  correctos. Se prueba con reconstrucción a mano y con mutación.
- **B.** Que el proyectista elija los signos en pantalla. Traslada el riesgo del defecto al
  usuario.

**Recomendación: A.**
- **Unidades:** se leen del modelo (o de la cabecera de la tabla) y se pasan por
  `unit_registry`, sin factores nuevos (§9 bis).
- **Asignación de apoyos a elementos por coordenadas:** con una tolerancia declarada y
  editable. Propuesta: 0,05 m, igual al SNAP del editor; es un criterio del programa, no de
  la norma.
- Lo que no casa se informa («apoyo sin elemento», «elemento sin apoyo») y nunca se asigna
  al más cercano en silencio.
- Un grupo girado θ: los momentos se proyectan a los ejes del grupo, con la misma prueba.

**Afecta:** lector (fase 6). Ningún resultado existente.

## DI-11 · Interacción entre cimentaciones

**Pregunta.** ¿Qué se verifica entre zapatas de grupos distintos?

**Evidencia.**
- Hoy nada: cada grupo se diseña solo.
- En una planta, dos aisladas pueden superponerse.
- No tengo ningún artículo de E.050 que fije una holgura mínima entre zapatas vecinas, ni la
  interacción de sus bulbos de presión. Si existe, hace falta el texto (CLAUDE.md §8).

**Alternativas.**
- **A.** Superposición de huellas en planta entre grupos distintos → **RECHAZADA**: es una
  imposibilidad geométrica, no un criterio. Holgura mínima → **dato del proyectista** sin
  valor por defecto; por debajo de ella, ACEPTADA CON OBSERVACIONES y una candidata de
  agrupación (DI-4, R1). Interacción de bulbos y zapatas a distinto nivel → **limitación
  declarada** («no modelado»).
- **B.** Solo avisar de la superposición, sin rechazar.
- **C.** Fijar una holgura por defecto. **Descartada:** sería un parámetro inventado.

**Recomendación: A.**
- Es la primera verificación **de proyecto** del motor: tiene su traza (scope «proyecto»),
  se reconstruye a mano y se prueba.
- La superposición la resuelve el proyectista, o una agrupación nueva; el programa no
  reacomoda zapatas en silencio.

**Afecta:** motor (verificación nueva) y estado del proyecto. Casos congelados: ninguno.

## DI-12 · Agente: permisos, datos y clave

**Pregunta.** ¿Qué puede hacer solo, qué exige aprobación, qué datos salen y dónde está la
clave?

**Evidencia.**
- Plan §3: el agente propone y el proyectista decide; ninguna herramienta del agente escribe
  números de ingeniería.
- Los datos del proyecto que consulta se envían a la API de Anthropic.

**Recomendación** (una sola alternativa razonable, con estos tres niveles):

| Nivel | Qué |
|---|---|
| **Sin preguntar** | Leer el proyecto, las trazas y los pendientes. Ejecutar el motor sobre alternativas **de prueba**, sin guardarlas en el proyecto. Comparar y explicar |
| **Con tarjeta Aceptar / Rechazar** | Aplicar cargas leídas de ETABS. Confirmar la correspondencia de casos. Crear o deshacer un grupo. Elegir la alternativa de un grupo. Cambiar cualquier dato de entrada |
| **Nunca** | Escribir un valor de ingeniería (qa, μ, FS, rigidez de la viga, ganchos, holguras). Responder una declaración obligatoria sin valor por defecto (CLAUDE.md §13). Presentar NO VERIFICADO como conforme |

- **Datos:** el agente es **opcional y se activa a propósito**. Al activarlo la pantalla dice
  qué sale de la máquina: geometría, cargas y resultados del proyecto.
- **Clave:** en una variable de entorno del servidor local, o en el almacén de credenciales
  de Windows. Nunca en el archivo de proyecto, ni en el navegador, ni en git. El proyectista
  la introduce él mismo.
- **Registro:** cada propuesta, su justificación y la respuesta quedan en la traza del
  proyecto y en la memoria.

**Afecta:** fase 9.

## DI-13 · Huecos de la fase 0: dónde vive cada dato obligatorio

`docs/fase0_interfaz_cima.md` §2.3 enumera los datos que el diseño no ubica. Propuesta:

| Dato | Lugar en el diseño nuevo |
|---|---|
| Unidades | Selector en el encabezado, para todo el proyecto. Se conserva la elección (P8) |
| Materiales: f'c, fy, barra, γc | Panel «Proyecto» desde el encabezado; uno por proyecto (DI-1) |
| μ, cohesión, FS, base de presión, área efectiva, +30 %, roca | Pestaña **Terreno**, debajo de qa, γ y Df |
| Declaraciones de la conectada; viga (b, h, d, z_b) y ganchos | **Panel del grupo**: cada grupo conectado tiene las suyas, sin valor por defecto |
| Exposición y recubrimiento superior de la combinada | Panel del grupo |
| Rangos de búsqueda y Top-N | Panel del grupo, plegado («automático» por defecto) |
| Guardar, abrir y recientes | Encabezado e Inicio |
| Resultados, alternativas, metrados, traza, C3/C4, acero, memoria y pendientes NO VERIFICADO | Pestaña **03**, en el dock, para el grupo seleccionado |

---

## Lo que se pidió al proyectista

1. Aprobar o cambiar cada recomendación, DI-1 a DI-13.
2. Responder las sub-decisiones abiertas:
   - **DI-1:** ¿un solo suelo por proyecto, o reservar suelo por grupo?
   - **DI-6:** el aviso de E.030 art. 65.1, ¿bloquea el estado del proyecto o solo informa?
   - **DI-7:** ¿qué versión de ETABS usa? ¿Puede compartir un modelo de prueba y sus tablas
     exportadas?
   - **DI-10:** ¿la tolerancia de asignación de 0,05 m le parece bien?

## Decisiones del proyectista · 2026-10-27

El proyectista respondió las sub-decisiones sin objetar ninguna recomendación. Las
recomendaciones DI-1 a DI-13 quedan **aprobadas tal como están escritas**, con estas
respuestas:

| DI | Decisión |
|---|---|
| DI-1 | **Un solo suelo por proyecto.** No se reserva `suelo_propio` por grupo. Un EMS con zonas de distinta qa queda fuera de esta versión: sería una decisión nueva |
| DI-6 | **El aviso de E.030 art. 65.1 solo informa.** No cambia el estado del proyecto ni el de ningún grupo |
| DI-7 | **ETABS 16 y ETABS 22.** Las tablas exportadas siguen siendo la primera vía. La lectura directa tendrá que cubrir las dos versiones; su librería de enlace y el formato de las tablas se confirman con archivos reales de cada versión, no se suponen |
| DI-10 | **Tolerancia de asignación: 0,05 m**, editable y declarada como criterio del programa |

Ajustes del 2026-10-29:
- **DI-12:** el agente **propone por ahora**. Que más adelante aplique cambios por sí mismo,
  cuando el programa esté más desarrollado, será una decisión nueva.
- **DI-12:** el agente usa **un modelo de Claude** (API de Anthropic), y su clave va en la
  variable de entorno `ANTHROPIC_API_KEY` del servidor local. Ese mismo día se había elegido
  OpenAI, y se volvió a Claude.
- **Reparto:** una segunda sesión de Claude, la sesión de planta, construye el modelo de proyecto (DI-1), la contención en el lote (DI-5),
  las interferencias (DI-11), el lector de ETABS (DI-7, DI-9, DI-10), las herramientas de
  planta (DI-4) y el agente (DI-12). Ver `docs/encargo_codex_agente.md`.

Sigue abierto, y no bloquea las fases 2 a 5: **un modelo de prueba pequeño de ETABS y sus
tablas exportadas, de cada versión**. Hace falta antes de empezar la fase 6.

**Fase 1 cerrada.** La siguiente es la fase 2: el sistema visual, sin cambios de
comportamiento.
