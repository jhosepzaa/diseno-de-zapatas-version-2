# Plan de integración · interfaz «CIMA Interfaz» y agente de proyecto · 2026-10-26

Fuentes:
- diseño del proyectista en Claude Design, exportado a `docs/diseno/cima_interfaz/`:
  `CIMA Interfaz.dc.html` (prototipo), `uploads/` (bocetos de Goodnotes) y
  `Cimentacion 3D.html` (el visor 3D ya integrado);
- propuesta del proyectista (2026-10-26): un **agente de IA** que extraiga los datos de
  ETABS, proponga cuándo unir columnas en una combinada o cuándo hacer una conectada, y
  lleve el programa a diseñar **toda la planta de cimentaciones**.

Tipo de tarea: **análisis y plan** (CLAUDE.md §17). Este documento no cambia código.

**Objetivo final:** el proyectista dibuja o importa su planta. El programa, con ayuda del
agente, propone y diseña todas las cimentaciones y entrega la memoria completa. Ningún número
deja de salir del motor, y ninguna decisión de ingeniería se toma sin la aprobación del
proyectista.

## 1. Qué trae el diseño

El diseño cambia el programa de «una cimentación por vez» a un **proyecto en planta**, en
tres pestañas:

| Pestaña | Herramientas |
|---|---|
| **01 Terreno** | Tipo de suelo (S0–S3) y zona sísmica (Z1–Z4) en mosaicos; matriz del factor de suelo S; qa, γ y Df; límite del lote como **polígono** (rectángulo, en L, trapecio), con vértices editables en la planta y en tabla, área y perímetro |
| **02 Columnas y Placas** | Insertar **columna, placa y placa en L** en la planta; seleccionar, mover, rotar 90°, duplicar y eliminar; sección por defecto; ejes automáticos (1, 2… / A, B…); cotas; área tributaria; por elemento: sección, ubicación (X, Y, θ), cargas CM/CV/SX/SY (P, Mx, My), combinaciones E.060 y lista de elementos con avisos («sin cargas», «fuera del terreno»); **Extraer cargas de ETABS** |
| **03 Cimentación 3D** (desde el 2026-11-03, «Cimentaciones», F11-11) | El visor actual |

Herramientas generales:
- deshacer y rehacer (80 pasos);
- SNAP de 0,05 m, zoom con la rueda, ajustar vista (F), norte y escala gráfica;
- coordenadas del cursor;
- atajos: V, C, P, L, R, Ctrl+D, Supr y Esc;
- avisos en la barra inferior.

Lenguaje visual:
- IBM Plex Sans y Mono;
- encabezado oscuro, pestañas numeradas y cinta de herramientas por pestaña;
- panel «Contenido seleccionado» a la izquierda y planta a la derecha.

## 2. Lo que el prototipo calcula y el programa NO puede copiar

El prototipo es una maqueta: varios números los inventa la propia página. Integrarlos tal
cual violaría CLAUDE.md §1, §2 y §8. Cada uno se resuelve en la fase de decisiones.

| # | En el prototipo | Problema | Cómo se integra |
|---|---|---|---|
| P1 | Al elegir el tipo de suelo, **qa se fija sola** (S0 = 600, S1 = 400, S2 = 200, S3 = 100 kPa) | Inventa un parámetro geotécnico. qa es dato del EMS | qa queda como dato obligatorio sin valor por defecto. El tipo de suelo no lo toca |
| P2 | Tabla de S, Tp y TL por zona y suelo, y rangos de Vs | Son valores de E.030 escritos de memoria en la maqueta | Se toman de E.030 (2026) de `docs/normativa/fuentes/`, con artículo y tabla citados, servidos por el motor (`/api/reference`). Antes se contrastan uno por uno |
| P3 | Combinaciones U1–U9 calculadas en la página | La interfaz no calcula (§2). Además faltan las de servicio y U3 | Las forma el motor (`standard_combination_set`, ya existe): servicio y factorizadas, 18 con SX y SY |
| P4 | «Zapata requerida» = Ps·1,08/qa | Factor 1,08 inventado; es predimensionamiento hecho en la interfaz | Se quita, o lo entrega el motor con su criterio declarado. Decisión |
| P5 | «Extraer de ETABS» simulado: área tributaria × 5 pisos × 7,2 kN/m² | Cargas inventadas | Lectura real de ETABS (fase 6). El área tributaria no produce cargas |
| P6 | Placas y placas en L con cimentación | El motor no tiene cimentación de muro, y una placa larga es cimentación corrida según E.050 art. 23.3 | Decisión: dibujarlas sin diseñarlas, tratarlas como columna alargada con sus límites, o abrir una tipología nueva |
| P7 | Polígono del lote | El motor recorta con distancias a linderos alineadas a los ejes (`site_limits`); un lindero inclinado (trapecio) no tiene equivalente | Decisión: cómo se convierte el polígono en linderos por zapata |
| P8 | Unidades fijas «SI · m · kN · kPa» | Hoy el proyectista elige unidades | Se conserva la elección de unidades |

## 3. El agente de proyecto: principios

**El agente no calcula ni decide la ingeniería.** Conduce el programa:
- lee ETABS;
- propone agrupaciones y alternativas;
- ejecuta el motor;
- compara resultados y explica.

Cada número sale del motor determinista, y cada decisión que cambia el diseño se consulta al
proyectista. Es CLAUDE.md §2 y §3 aplicado al agente.

| Principio | En la práctica |
|---|---|
| **Herramientas primero, agente después** | Todo lo que el agente usa existe antes como función fija y probada (fases 3 a 8). El programa funciona completo **sin IA**; el agente se apoya encima y solo es tan bueno como sus herramientas |
| **El agente propone, el proyectista decide** | Toda propuesta llega como tarjeta con Aceptar y Rechazar. Nada se aplica en silencio: ni la correspondencia de casos de ETABS, ni una agrupación, ni una alternativa |
| **Comparar con el motor, no opinar** | Para decidir entre aisladas, combinada o conectada, el programa **prueba las alternativas** y el motor entrega volumen, acero, estado y motivo de rechazo. El agente elige qué alternativas vale la pena probar, lee los resultados y recomienda con esa evidencia |
| **Sin datos inventados** | μ, qa, la rigidez de la viga (§15.2.6), los ganchos y la correspondencia de casos siguen siendo datos del proyectista. El agente puede preguntarlos y señalar dónde faltan, nunca suponerlos. Un NO VERIFICADO no desaparece por usar IA |
| **Trazable** | Cada propuesta del agente, su justificación y la respuesta del proyectista quedan en la traza y en la memoria («propuesto por el agente, aprobado por el proyectista el …») |
| **Fuera de alcance se dice** | Si la planta pide algo que el motor no modela, como una losa o una cimentación de placa, el agente lo dice y no diseña un sustituto |

Tecnología: el 2026-10-29 se cambió a OpenAI con Codex como constructor, y ese mismo día se
volvió a Claude.
- **Un modelo de Claude** (API de Anthropic), con *tool use*. Las herramientas son las funciones de
  `planta/`, `etabs/` y de la API, con esquemas estrictos. El bucle lo dirige el servidor
  Python local.
- El modelo concreto es configuración, no código, y lo elige el proyectista.
  Por defecto, Claude Opus 5.5 (`claude-opus-5-5`).
- Lo construye **la sesión de planta**, una segunda sesión de Claude:
  `docs/encargo_codex_agente.md`.
- Requiere una clave de API de Anthropic, conexión a internet y la librería `anthropic`.
- Los datos del proyecto que el agente consulta se envían a la API de Anthropic.

## 4. Limitaciones conocidas

El agente no las elimina.

| Limitación | Consecuencia | Qué haría falta |
|---|---|---|
| El agente **solo elige dentro de lo que el motor implementa** | No supera los límites de ingeniería del programa; los hace visibles | Ampliar el motor, cada ampliación con su decisión y sus pruebas (§6) |
| Tipologías no modeladas: cimentación de placa o corrida, losa de cimentación, pilotes, zapatas a distinto nivel | Esos elementos quedan fuera de alcance; si las zapatas de una zona se superponen tanto que pide losa, se dice | Una fase de motor por tipología, si se decide abrirla |
| Sismo de espectro: ETABS da **envolventes sin signo**, y P y M máximos no son simultáneos | Combinarlos es conservador pero no simultáneo | Declararlo en la traza; opcionalmente leer las combinaciones de ETABS o los casos modales con signo (decisión DI-9) |
| Respuestas del agente no deterministas | Dos consultas iguales pueden dar propuestas distintas | Toda propuesta se registra y se aprueba. El motor sí es determinista |
| ETABS: licencia activa y modelo abierto en la misma máquina; cambios de API entre versiones; modelos con varios niveles de base, resortes o pilotes | La lectura directa puede no aplicar a todos los modelos | Lectura por API y, como alternativa, por tablas exportadas; versiones soportadas declaradas |
| Sin internet o sin clave de API | No hay agente | El programa sigue completo en modo manual |
| Costo de uso del modelo de Claude por la API, que se paga aparte del plan | **Sin medir** | Medirlo con un proyecto real antes de afirmar cifras |
| Velocidad: una conectada tarda 80–150 s (hallazgo E5) | Una planta con muchos grupos sería impracticable | Resolver E5 **antes** del diseño por lotes (fase 7) |
| Privacidad | Los datos del proyecto salen de la máquina al usar el agente | Avisarlo en pantalla; el agente es opcional |

## 5. Flujo de trabajo por fases

El orden sigue la regla de no retroceder: primero las decisiones y los contratos comunes,
después la piel, después las herramientas fijas, después el agente, y al final el
congelamiento y la E2E. Cada fase termina en un commit local; el push solo cuando el
proyectista lo pide.

### Fase 0 · Preparación (sin cambios de comportamiento)

- Etiqueta de respaldo sobre `main` antes de empezar.
- Diseño de referencia en el repositorio (`docs/diseno/cima_interfaz/`, ya hecho).
- Inventario de la interfaz actual frente al diseño: qué pantalla se sustituye, cuál se
  conserva y cuál es nueva.
- Línea base de pruebas: pytest, Vitest, build y E2E en verde; capturas de las pantallas
  actuales para comparar.

### Fase 1 · Decisiones del proyectista (sin código)

Un documento con evidencia y alternativas para cada una, como en la ronda del 2026-10-22:

| Decisión | Pregunta |
|---|---|
| **DI-1** Modelo de proyecto | Un proyecto = terreno + suelo + zona + elementos con cargas + grupos de cimentación. ¿Cómo convive con los proyectos actuales por tipología? Formato de archivo v2 con migración de los v1 |
| **DI-2** Flujos actuales | ¿Se conservan el diseño individual por tipología y la herramienta de viga como «modo avanzado» o se retiran? |
| **DI-3** Placas (P6) | ¿Qué cimentación llevan las placas y las placas en L? |
| **DI-4** De elementos a cimentaciones | Reglas declaradas para generar candidatos de agrupación: huellas aisladas que se superponen o quedan a menos de cierta holgura → candidata combinada; columna en lindero cuya aislada excéntrica no cumple → candidata conectada; con qué pareja. El proyectista aprueba las reglas; el agente solo las aplica y explica |
| **DI-5** Polígono → linderos (P7) | Regla para convertir el lote en distancias de lindero por zapata, incluidos los lados inclinados |
| **DI-6** Suelo y zona (P1, P2) | Qué parámetros de E.030 se muestran y dónde entran en el cálculo: hoy Z y el perfil solo los usa la viga |
| **DI-7** ETABS: vía de lectura | API COM de ETABS 22 (directa), tablas exportadas (CSV o Excel) o ambas; versiones soportadas |
| **DI-8** Predimensionamiento (P4) y área tributaria | ¿Se muestran? Si sí, ¿con qué criterio y desde el motor? |
| **DI-9** ETABS: casos y sismo | Correspondencia de patrones y casos (Dead, SDL, Live, sismos) con CM/CV/SX/SY; nivel del sismo (resistencia); tratamiento de las envolventes sin signo y de la no simultaneidad de P y M |
| **DI-10** ETABS: signos, ejes y unidades | Conversión de los ejes globales y de los momentos de reacción de ETABS a la convención Mx/My de E.050 art. 28.1 (ya dio defectos); unidades del modelo; tolerancia para asignar los apoyos a los elementos por coordenadas |
| **DI-11** Interacción entre cimentaciones | Qué se verifica entre zapatas de grupos distintos: superposición de huellas, holgura mínima, otras. Hoy no existe ninguna verificación así |
| **DI-12** Agente | Qué puede hacer sin preguntar (leer, probar alternativas, explicar) y qué exige aprobación (aplicar cargas, aceptar agrupaciones, elegir alternativas); qué datos salen a la API; dónde se guarda la clave |

### Fase 2 · Sistema visual (solo apariencia)

- Tokens de color, tipografía IBM Plex servida localmente (el programa debe funcionar sin
  internet) y estructura de pantalla: encabezado, pestañas, cinta, panel izquierdo, área
  principal y barra de estado.
- Se aplica a las pantallas actuales **sin cambiar comportamiento**. Las pruebas Vitest y
  E2E deben seguir pasando; solo se actualizan selectores visuales.
- Modo oscuro y ancho de móvil verificados.

### Fase 3 · Modelo de proyecto y persistencia (contrato común)

- Esquema `ProjectModel` en la API: terreno (polígono, suelo, zona, qa, γ, Df), elementos
  (tipo, sección, X, Y, θ, cargas por tipo, origen de las cargas: manual o ETABS) y grupos
  de cimentación (miembros, tipología, quién lo propuso, aprobado o no).
- Validaciones con 422: polígono simple con 3 vértices o más y sin autointersección,
  elementos dentro del lote y sin superposición.
- Archivo de proyecto v2, migración de los v1 y memoria del navegador (las reglas de
  `project.ts`).
- Mapa de unidades: cada campo nuevo clasificado en `api/unit_fields.py`, o rompe
  `test_api_unit_fields.py`.

### Fase 4 · Pestaña Terreno

- Mosaicos de suelo y zona con la tabla verificada de E.030 que sirve el motor (DI-6).
- Editor del polígono: preajustes, arrastre de vértices, «+» para añadir, doble clic para
  eliminar, tabla de vértices, SNAP, deshacer y rehacer, área y perímetro.
- qa, γ y Df como datos del EMS, sin valores por defecto que parezcan del suelo.

### Fase 5 · Pestaña Columnas y Placas

- Editor de planta: insertar, seleccionar, mover, rotar, duplicar, eliminar, atajos, ejes
  automáticos, cotas e interruptores de capas.
- Panel del elemento: sección, ubicación y cargas CM/CV/SX/SY. Las combinaciones las forma
  el motor.
- Lista de elementos y avisos «sin cargas» y «fuera del terreno».
- Pruebas: geometría de los polígonos de elemento y atajos.

### Fase 6 · Lectura de ETABS (herramienta fija, sin IA)

- **Lector** según DI-7. Por la API COM de ETABS 22: reacciones en la base por patrón y caso,
  coordenadas de los apoyos y unidades del modelo. Por tablas exportadas: el mismo resultado
  a partir de archivos, para cuando no hay licencia a mano.
- **Conversión** de signos, ejes y unidades según DI-10, con reconstrucción a mano y
  mutación en las pruebas.
- **Placas:** suma de las reacciones de todos sus apoyos de base respecto al centro de la
  placa (fuerzas y momentos), según DI-3.
- **Asignación por coordenadas** con tolerancia, informe de apoyos sin pareja y de
  elementos sin apoyo, y vista previa con «nuevo» o «actualiza» antes de aplicar.
- La **correspondencia de casos** se declara en pantalla según DI-9. En la fase 9 el agente
  podrá proponerla, pero el proyectista la confirma.
- Necesita un **modelo o una tabla real de ETABS del proyectista** para las pruebas.

### Fase 7 · Rendimiento del barrido (prerrequisito, hallazgo E5)

- Perfilar y reducir el tiempo de la búsqueda conectada (hoy 80–150 s con el ejemplo) y de
  la combinada con 18 combinaciones: lo que devuelven los procesos, el refinado y la caché.
- Incluir la aislada (hallazgo F0-2 de `docs/fase0_interfaz_cima.md`): la misma petición tarda
  16 s por curl directo y 61 s dentro de la interfaz, y una vez no respondió en 180 s, con los
  procesos del barrido conectado ya levantados.
- Regla: **ningún número cambia**. Los congelamientos lo comprueban y, si alguno se moviera,
  se detiene y se consulta.

### Fase 8 · De la planta a las cimentaciones (herramientas fijas, sin IA)

- **Generador de candidatos** de agrupación con las reglas aprobadas en DI-4. Cada
  candidato lleva la regla que lo originó.
- **Comparador de alternativas:** para un conjunto de elementos, el motor diseña cada
  alternativa (aisladas, combinada, conectada con la pareja que corresponda) y entrega una
  tabla con estado, volumen, acero y motivo de rechazo. Se usan las tipologías existentes,
  sin ingeniería nueva salvo lo que decida DI-3.
- **Linderos** desde el polígono (DI-5).
- **Diseño por lotes de la planta completa**, sobre lo agrupado y aprobado.
- **Verificación de interacción entre cimentaciones** de grupos distintos según DI-11:
  verificación nueva en el motor, con su traza.
- Resultados por elemento y por grupo, y estado del proyecto con el vocabulario único:
  CONFORME, NO VERIFICADA, RECHAZADA.
- La pestaña 03 muestra todas las cimentaciones del proyecto en una sola escena.

### Fase 9 · Agente de proyecto

- **Herramientas del agente**, cada una envuelve una función de las fases 3 a 8:
  - leer el proyecto;
  - leer ETABS y proponer la correspondencia de casos;
  - listar candidatos de agrupación;
  - probar y comparar alternativas;
  - diseñar la planta;
  - leer las trazas y los pendientes NO VERIFICADO;
  - explicar un rechazo.
  El agente no tiene ninguna herramienta que escriba números de ingeniería.
- **Instrucciones del agente:** las reglas de CLAUDE.md que le aplican:
  - no inventar parámetros;
  - no presentar NO VERIFICADO como conforme;
  - decir «fuera de alcance»;
  - citar solo fuentes verificadas.
- **Puertas de aprobación** según DI-12: tarjetas de propuesta con Aceptar y Rechazar, y
  nada se aplica sin ellas.
- **Interfaz:** panel de conversación, tarjetas de propuesta e indicador de qué hace el
  agente en cada paso.
- **Registro** de las propuestas del agente y las respuestas del proyectista en la traza.
- **Funcionamiento sin agente:** sin clave o sin conexión, el programa sigue completo en
  modo manual.
- **Evaluación del agente:** plantas de prueba con respuesta conocida (Aragón y proyectos
  ya resueltos por el proyectista) para medir si sus propuestas son razonables. También se
  mide el costo real por planta.

### Fase 10 · Memoria del proyecto y congelamiento

- Memoria de cálculo del proyecto completo: una sección por grupo con su envolvente, la
  procedencia de las cargas (manual o ETABS, con la correspondencia de casos) y las
  decisiones aprobadas, incluidas las propuestas del agente.
- Casos de proyecto nuevos en congelamiento, sin tocar los existentes. Si un número
  existente cambiara, se detiene y se consulta (§11).

### Fase 11 · Cierre con E2E y auditoría

- E2E del flujo completo, con capturas:
  1. terreno;
  2. elementos;
  3. cargas, a mano y desde ETABS;
  4. agrupaciones con y sin el agente;
  5. diseño de la planta;
  6. 3D;
  7. memoria.
- Auditoría con hallazgos y severidad, y resumen final.

## 6. Para superar las limitaciones del motor (después de la fase 11)

El agente hace visibles los límites; superarlos es trabajo del motor. Cada ampliación es una
fase propia con análisis normativo, decisión, pruebas y congelamiento:
- cimentación de placas y cimentación corrida (E.050 art. 23.3);
- losa de cimentación, para cuando las zapatas de una zona se superponen;
- pendientes B3–B9 de `docs/analisis_no_verificado_2026_10_24.md`: viga sísmica §21.4 y
  §21.5, C3/C4 (TBD-C14 y TBD-C15) y los demás;
- zapatas a distinto nivel e interacción geotécnica entre zapatas vecinas.

El agente puede ayudar a priorizarlas, porque registra qué limitación impidió diseñar cada
elemento en los proyectos reales.

## 7. Lo que NO cambia en ninguna fase

- La ingeniería vive en el motor; la interfaz y el agente no calculan ni recalculan.
- Ningún parámetro geotécnico o normativo con valor por defecto inventado, tampoco
  propuesto por el agente.
- Los baselines solo se regeneran con aprobación y de forma dirigida.
- NO VERIFICADO nunca se presenta como conforme. El panel de pendientes de la ronda
  anterior se conserva en el diseño nuevo y el agente lo usa para explicar qué falta.
