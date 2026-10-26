# Plan de integración · interfaz «CIMA Interfaz» · 2026-10-26

Fuente: diseño del proyectista en Claude Design, exportado a `docs/diseno/cima_interfaz/`:
- `CIMA Interfaz.dc.html`: prototipo;
- `uploads/`: bocetos de Goodnotes;
- `Cimentacion 3D.html`: el visor 3D ya integrado.

Tipo de tarea: **análisis y plan** (CLAUDE.md §17). Este documento no cambia código.

## 1. Qué trae el diseño

El diseño cambia el programa de «una cimentación por vez» a un **proyecto en planta**, en
tres pestañas:

| Pestaña | Herramientas |
|---|---|
| **01 Terreno** | Tipo de suelo (S0–S3) y zona sísmica (Z1–Z4) en mosaicos; matriz del factor de suelo S; qa, γ y Df; límite del lote como **polígono** (rectángulo, en L, trapecio), con vértices editables en la planta y en tabla, área y perímetro |
| **02 Columnas y Placas** | Insertar **columna, placa y placa en L** en la planta; seleccionar, mover, rotar 90°, duplicar y eliminar; sección por defecto; ejes automáticos (1, 2… / A, B…); cotas; área tributaria; por elemento: sección, ubicación (X, Y, θ), cargas CM/CV/SX/SY (P, Mx, My), combinaciones E.060 y lista de elementos con avisos («sin cargas», «fuera del terreno»); **Extraer cargas de ETABS** |
| **03 Cimentación 3D** | El visor actual |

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
| P5 | «Extraer de ETABS» simulado: área tributaria × 5 pisos × 7,2 kN/m² | Cargas inventadas | Importación real (fase 6). El área tributaria no produce cargas |
| P6 | Placas y placas en L con cimentación | El motor no tiene cimentación de muro, y una placa larga es cimentación corrida según E.050 art. 23.3 | Decisión: dibujarlas sin diseñarlas, tratarlas como columna alargada con sus límites, o abrir una tipología nueva |
| P7 | Polígono del lote | El motor recorta con distancias a linderos alineadas a los ejes (`site_limits`); un lindero inclinado (trapecio) no tiene equivalente | Decisión: cómo se convierte el polígono en linderos por zapata |
| P8 | Unidades fijas «SI · m · kN · kPa» | Hoy el proyectista elige unidades | Se conserva la elección de unidades |

## 3. Flujo de trabajo por fases

El orden sigue la regla de no retroceder: primero las decisiones y los contratos comunes,
después la piel, después las herramientas nuevas y al final el congelamiento y la E2E. Cada
fase termina en un commit local; el push solo cuando el proyectista lo pide.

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
| **DI-1** Modelo de proyecto | Un proyecto = terreno + suelo + zona + elementos con cargas. ¿Cómo convive con los proyectos actuales por tipología? Formato de archivo v2 con migración de los v1 |
| **DI-2** Flujos actuales | ¿Se conservan el diseño individual por tipología y la herramienta de viga como «modo directo/avanzado» o se retiran? |
| **DI-3** Placas (P6) | ¿Qué cimentación llevan las placas y las placas en L? |
| **DI-4** De elementos a cimentaciones | ¿Quién decide qué columnas van en aislada, combinada o conectada? Recomendado: el proyectista agrupa y el programa solo sugiere, con criterio declarado (huellas que se solapan, columna en lindero) |
| **DI-5** Polígono → linderos (P7) | Regla para convertir el lote en distancias de lindero por zapata, incluidos los lados inclinados |
| **DI-6** Suelo y zona (P1, P2) | Qué parámetros de E.030 se muestran y dónde entran en el cálculo: hoy Z y el perfil solo los usa la viga |
| **DI-7** ETABS | Importar tablas exportadas (CSV o Excel de reacciones) o conexión directa a ETABS 22 (API COM). Además: correspondencia de casos, convención de signos y ejes (Mx/My según E.050 art. 28.1, un punto que ya dio defectos) y tolerancia para asignar por coordenadas |
| **DI-8** Predimensionamiento (P4) y área tributaria | ¿Se muestran? Si sí, ¿con qué criterio y desde el motor? |

### Fase 2 · Sistema visual (solo apariencia)

- Tokens de color, tipografía IBM Plex servida localmente (el programa debe funcionar sin
  internet) y estructura de pantalla: encabezado, pestañas, cinta, panel izquierdo, área
  principal y barra de estado.
- Se aplica a las pantallas actuales **sin cambiar comportamiento**. Las pruebas Vitest y
  E2E deben seguir pasando; solo se actualizan selectores visuales.
- Modo oscuro y ancho de móvil verificados.

### Fase 3 · Modelo de proyecto y persistencia (contrato común)

- Esquema `ProjectModel` en la API: terreno (polígono, suelo, zona, qa, γ, Df), elementos
  (tipo, sección, X, Y, θ, cargas por tipo) y grupos de cimentación.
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

### Fase 6 · Importación de cargas de ETABS

Según DI-7; se recomienda empezar por la importación de tablas exportadas:
- lectura de la tabla, correspondencia de casos declarada por el proyectista y asignación
  por coordenadas con tolerancia;
- informe de los apoyos sin pareja;
- vista previa con «nuevo» o «actualiza» y confirmación antes de aplicar.

Necesita una **tabla real exportada de su modelo de ETABS** para las pruebas, más una
reconstrucción a mano de signos y ejes.

### Fase 7 · De la planta a las cimentaciones

- Agrupación (DI-4) y linderos desde el polígono (DI-5).
- El motor diseña cada grupo con la tipología existente; nada nuevo en la ingeniería
  salvo lo que decida DI-3.
- Resultados por elemento y por grupo, y estado del proyecto. Se mantiene el vocabulario
  único: CONFORME, NO VERIFICADA, RECHAZADA.
- La pestaña 03 muestra todas las cimentaciones del proyecto en una sola escena.

### Fase 8 · Memoria del proyecto y congelamiento

- Memoria de cálculo del proyecto completo: una sección por grupo y la envolvente de cada
  uno.
- Casos de proyecto nuevos en congelamiento, sin tocar los existentes. Si un número
  existente cambiara, se detiene y se consulta (§11).

### Fase 9 · Cierre con E2E y auditoría

- E2E del flujo completo: terreno → elementos → cargas (manual y ETABS) → cimentaciones →
  3D → memoria, con capturas.
- Auditoría con hallazgos y severidad, y resumen final.

## 4. Lo que NO cambia en ninguna fase

- La ingeniería vive en el motor; la interfaz no calcula ni recalcula.
- Ningún parámetro geotécnico o normativo con valor por defecto inventado.
- Los baselines solo se regeneran con aprobación y de forma dirigida.
- NO VERIFICADO nunca se presenta como conforme. El panel de pendientes de la ronda
  anterior se conserva en el diseño nuevo.
