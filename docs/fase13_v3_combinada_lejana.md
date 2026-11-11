# Fase 13 · V3 · Combinada en el extremo de las vigas de los ejes 1 y 2 (análisis, 2026-11-10)

Tipo de tarea: **análisis** (CLAUDE.md §17), con las decisiones cerradas y la implementación en §6 a §8. El análisis se
conserva tal como se presentó. La decisión V3 del proyectista
(2026-11-09) ya fija el qué: 79+89 y 84+94 pasan a ser zapatas combinadas a lo largo de Y, con la calle como
lindero, y son el extremo de las vigas de los ejes 1 y 2. Falta decidir cómo se modela.

## 1. Problema

Las columnas 79 y 84 tienen la cara al ras de la calle (y = −0,125 m). Como zapata aislada:
- **concéntrica**, invade la calle;
- **anclada a la calle**, con unos 190 kN el núcleo central solo se cumple con un ancho de unos 0,4 m o menos.

Con 1,00 m de lado sale e = 0,30 m frente a un límite de 0,17 m. Con 0,60 × 2,50 m, e = 0,14 m frente a 0,10 m.

## 2. Órdenes de magnitud (datos del proyecto importado, en servicio)

| Pareja | P (CM + CV) | Resultante | Largo que la centra desde la calle | Ancho por presión (qa neta ≈ 211 kPa) |
|---|---|---|---|---|
| 79 + 89 | 191 + 203 = 394 kN | y = 2,27 m | 4,79 m (hasta y = 4,66; cara de 89 en 4,525) | ≈ 0,39 m |
| 84 + 94 | 191 + 204 = 394 kN | y = 2,27 m | 4,80 m | ≈ 0,39 m |

Con 4,8 m de largo, E.050 art. 23.3 (L/B ≤ 10) pide **B ≥ 0,48 m**, más que la presión. Las dos combinadas no se
tocan (x = 2,80 y 4,10, con unos 0,6 m de ancho cada una) ni alcanzan la escalera ni los muros B y D (y ≥ 5,65).

## 3. Modelo propuesto

La combinada es una **«línea interior»** del mismo sistema, como las corridas pero centrada en X, sin lindero en esa
dirección. Las vigas de los ejes 1 y 2 de un mismo lado terminan en ella:

- **Tramos.** La combinada se parte entre sus dos vigas por el punto medio (y ≈ 2,2 m), igual que una corrida
  (`tributary_tramos`).
- **Estática de cada viga.** Es la misma conectada `CUERPO_RIGIDO` (L1 A): la recta de presión sobre el tramo de la
  corrida A y el tramo de la combinada. La combinada no lleva `anchor` en X: es la interior concéntrica de siempre.
- **Carga de cada eje (L6 A).** Es la reacción de la combinada sobre su tramo, por su contacto a lo largo, menos el
  peso del tramo; el momento sobre su eje es el de sus cargas.
- **Lo que vuelve.** La combinada recibe de cada viga una carga sin sección (`beam_connection`), como las corridas, y
  se verifica con `solve_combined_footing` sin `strip=`, con la calle como lindero del inicio (`site_limits`).
- **Búsqueda.** Su posición y su largo los fija el centrado de la resultante contra la calle (la ayuda de
  predimensionamiento de la combinada, sin cambios). Su ancho y su peralte se buscan como hoy se busca la zapata lejana:
  la de menor volumen que no despega ni falla, guardada por la geometría de la corrida.

**Invariantes:**
- sin las vigas, la combinada es la misma que da hoy la combinada con esos linderos;
- la carga total se conserva;
- cada eje equilibra su recta;
- los congelamientos no cambian, porque es un camino nuevo.

## 4. Decisiones

**V3-a · Modelo de la combinada en el sistema.**
- **A (recomendada).** Línea interior, tal como se describe en §3. Reutiliza lo ya probado de las corridas: tramos,
  la reacción de L6 A, las cargas sin sección y la torsión de L3 A, que aquí también aplica entre las dos vigas.
- **B.** Un apoyo puntual en el extremo de cada viga, con la combinada verificada aparte con las reacciones de las
  vigas. Es más simple, pero la recta de cada eje no vería la huella de la combinada, y las dos vigas dejarían de
  compartir el mismo cuerpo.

**V3-b · Qué se busca.**
- **A (recomendada).** Ancho y peralte, con el largo y la posición del centrado contra la calle.
- **B.** También el largo, en un rango. Más sistemas evaluados y la misma solución práctica.

## 5. Impacto

- **Motor:** el sistema admite combinadas como extremo, además de corridas y zapatas concéntricas aisladas.
- **API:** `beams[].far_combined` (o una lista de combinadas lejanas), cambio aditivo.
- **Planta:** agrupar 79+89 y 84+94 como miembros del sistema doble, en lugar de dos zapatas lejanas aisladas, y
  revisar su contención con la calle.
- **Memoria y pantalla:** la combinada aparece como una pieza más del sistema.

## 6. Decisiones del proyectista

| Decisión | Elegida | Fecha |
|---|---|---|
| V3-a · Modelo | **A**: línea interior del sistema | 2026-11-10 |
| V3-b · Qué se busca | **A**: ancho y peralte; largo y posición del centrado | 2026-11-10 |
| V3-c · Desarrollo en el extremo lejano | **A**: alargar lo necesario, por el extremo lejano | 2026-11-10 |
| V3-d · Franja transversal donde llega una viga | **A**: sumar a la columna | 2026-11-10 |

### V3-c, el problema que apareció al implementar

Con los ganchos declarados, ninguna de las 65 geometrías de la combinada de prueba (Z1 + Z2, 190 y 200 kN, a 4,40 m)
pasaba. En 22 de ellas (B ≥ 1,10 m) el único motivo era el mismo: la cara inferior longitudinal no desarrolla más allá
de la última columna.

- El centrado termina la zapata en 4,763 m, y la última columna está en 4,525 m.
- Desde la sección de Mu⁺ quedan 16,3 cm, y con gancho de 90° se exigen 20,9 cm (3/8") o 27,9 cm (1/2").
- La demanda es pequeña (Mu⁺ = 3,24 kN·m, gobierna el acero mínimo), pero la regla vigente exige la ld completa a fy.

**E.060 §12.2.5 no lo resuelve.** Permite reducir por As_req/As_prov «excepto en los casos en los cuales se requiere
específicamente el anclaje para desarrollar fy o cuando se trate de elementos con responsabilidad sísmica». No se propuso.

Opciones presentadas:
- **A, elegida:** alargar lo necesario;
- **B:** buscar el largo en un rango;
- **C:** mantener el centrado y dejar el desarrollo NO VERIFICADO o declarable, como L5.

### V3-d, el problema del ensayo con los datos reales

Con las líneas A y E del proyecto importado, y 79+89 y 84+94 como combinadas, el sistema encontró 4 alternativas.
Las dos combinadas salían NO VERIFICADAS por la franja transversal del nudo de cada viga. Para la combinación
U2 −SY de una geometría de C79_89:

| | P (kN) | Mx (kN·m) | e = Mx/P |
|---|---|---|---|
| Nudo «viga 1a» solo | 8,91 | −48,87 | −5,5 m, fuera de cualquier franja |
| Columna 79 sola | 254,44 | 2,79 | +0,01 m |
| Columna 79 + nudo (carga corregida del eje) | 263,35 | −46,08 | −0,175 m, dentro de una franja de 1,20 m |

El nudo no es una carga física: es la diferencia entre la carga corregida del eje y la de la columna. Su P cambia de
signo entre combinaciones (−6 a +9 kN).

Opciones presentadas:
- **A, elegida:** sumar a la columna;
- **B:** nudo sin franja; la flexión transversal no vería el momento de la viga, del lado inseguro;
- **C:** dejar NO VERIFICADO.

Implementación (`combined_solver`):
- `_nudos_de_viga_por_columna` busca los nudos `beam_connection` situados exactamente sobre una columna;
- `_con_nudos` suma sus factorizadas, combinación por combinación;
- la franja de la columna usa esa suma, con la hipótesis `BEAM_NODE_STRIP_NOTE`;
- el nudo deja una entrada INFO con su mismo id, que remite a la franja de la columna;
- un nudo sin columna debajo conserva su franja.

Solo afecta a combinadas con vigas de conexión (doble lindero): nada congelado cambia. Prueba de equivalencia: la
franja con el nudo es idéntica a la de una combinada sin nudo con la suma escrita a mano. Una mutación que
anula la suma la detecta.

## 7. Implementación

- **Ganchos de la combinada** (`solve_combined_footing(..., bottom_hooks=(longitudinal, transversal))`).
  - Declarados, nunca supuestos; sin declarar, barra recta, como antes. Es la regla de la aislada y la conectada
    (`hook_type_x/_y`), que la combinada no tenía.
  - El longitudinal va a la cara inferior. El transversal va a las franjas y al mínimo fuera de ellas (D-1c).
  - Ningún caso congelado declara ganchos en la combinada, de modo que nada congelado cambia.
- **Opciones** (`far_line_options`, `FarLineSpec`): posición y largo de partida, por el centrado, extendido como mínimo
  hasta la cara de la última columna. Ancho y peralte, en sus rangos y ordenados por volumen.
- **Sistema** (`solve_double_edge(..., far_lines=)`): la primera opción viable del orden.
  - Para cada opción, si el ÚNICO descarte de la combinada es el desarrollo de la cara inferior longitudinal y el lado
    corto de la barra es el extremo lejano, se alarga por ese extremo (`far_end_extension_m`, `extended_far_end`).
  - El alargamiento es `⌈(ld − ld_disp)/paso⌉·paso`, con `FAR_LINE_LENGTH_STEP_M = 0,05 m`, un supuesto constructivo.
  - Después se vuelve a resolver el eje completo (tramos, vigas, nodos y combinada), hasta cuatro veces.
  - Las columnas no se mueven en planta. Si el lado corto es el del lindero, no se alarga y la opción se descarta.
  - La traza de la combinada lleva `far_line_length`, en INFO, con el largo de partida, el alargamiento y el paso.
- **API**: `far_lines[]` en la petición (con `hook_type_longitudinal`/`_transverse`), `beams[].far_line` y
  `far_column`, y en la salida `far_lines[]` con largo, ancho, peralte, estado y `start_to_first_column_m`
  (la posición: del lindero al eje de la primera columna). Las no conformes de la combinada entran con el ámbito
  `combinada_<nombre>`.
- **Memoria del sistema**: tabla de combinadas interiores y la memoria completa de cada una. **Memoria del proyecto**:
  una fila por combinada en el cuadro de piezas. **Pantalla**: tabla «Combinadas en el extremo de las vigas».

Limitación declarada: las opciones se recorren en el orden de volumen de partida. Con el alargamiento, la elegida puede
no ser la de menor volumen FINAL. El alargamiento es de pocos centímetros (5 cm en la prueba) frente a pasos de
ancho de 10 cm.

## 8. Pruebas

- `tests/test_fase13_doble_lindero_sistema.py`:
  - centrado contra el lindero y orden por volumen;
  - el sistema con la combinada: la viga entrega a las dos líneas, torsión, alargamiento en múltiplos del paso y
    entrada de traza;
  - sin gancho, ninguna desarrolla;
  - centrada no desarrolla y alargada sí. El alargamiento se reconstruye a mano y las columnas conservan su posición
    desde el lindero;
  - con otro descarte no se alarga;
  - la API y la memoria con la combinada.
- `tests/test_memoria_doble_lindero.py`: la fila de la combinada en el cuadro de piezas.
- `ui/e2e/doble_lindero.e2e.ts`: la tabla de la combinada en pantalla (fixture `doble_lindero_combinada.json`).
- Mutación: con `floor` en lugar de `ceil` en el alargamiento fallan dos pruebas. Revertida.


## 9. Combinada de cuatro columnas (V3-e a V3-g, 2026-11-10)

### Problema (ensayo con los datos reales, tras V3-d)

Las 4 alternativas salieron CONFORME. Las dos combinadas, C79_89 de 1,60 m y C84_94 de 1,40 m de ancho, tienen sus
ejes en x = 2,80 y 4,10 (a 1,30 m), de modo que **se solapan 0,20 m**. El motor no compara combinadas lejanas entre
sí. Con anchos de 0,40 a 0,80 m, la recta del eje de la viga 1a despega con sismo +SY (σ_min de −3 a −9 kPa), y
con la holgura mínima de 0,10 m a cada una le tocarían unos 0,60 m: separadas, no hay solución.

### Decisiones

| Decisión | Elegida |
|---|---|
| V3-e · Cómo resolver el solape | **A**: una combinada de cuatro columnas (79, 84, 89, 94), a lo largo de Y, con las dos filas a ±0,65 m de su eje, que recibe las cuatro vigas |
| V3-f · Estática de los ejes 1 y 2 (corrida A → viga → combinada → viga → corrida E) | **A**: un cuerpo rígido por eje, con una recta de presión a lo largo de X sobre las tres huellas (tramo de A, tramo de la combinada con 79 y 84 en su posición real, tramo de E) y dos vanos de viga. Es L1 A extendido; sigue siendo isostático |
| V3-g · Diseño de la combinada en X (la dirección de las vigas) | **A**: en cada fila, la flexión positiva y negativa y el cortante en X salen del diagrama del cuerpo rígido de su eje, con el ancho del tramo de la combinada, secciones críticas en las caras (§15.4.2) y a d (§15.5.2). Sustituye las franjas en voladizo de esas columnas. La dirección Y, el punzonamiento y la presión siguen como en la combinada |

Motivos de V3-g: con dos columnas en la misma y, la franja en voladizo de la 79 trataría como voladizo los 1,95 m
hasta el borde opuesto, pasando por encima de la 84, y no vería el momento negativo entre las dos.

Limitaciones que se aceptan con estas decisiones (hipótesis de modelación, como L6 A):
- la presión propia de la combinada es un plano, y las rectas de los dos ejes tienen pendientes distintas en X;
- el peso propio EXPLÍCITO de la viga no se admite en un eje de tres huellas (se rechaza): solo DESPRECIADO o EN
  CARGAS DE COLUMNA, hasta que se implemente.

### Implementación (2026-11-10)

- **Cuerpo rígido de N huellas** (`engine/analysis/rigid_axis.py`): la recta `p(s) = P/A + (M_o − P·x_c)/I·(s − x_c)`
  sobre todas las huellas del eje, las cargas corregidas de cada huella y el diagrama `V(s)`, `M(s)` con integrales
  exactas. La `s` es la coordenada de la planta: no hay cambio de signo por lindero.
- **Eje de tres huellas** (`engine/foundation/via_axis.py`, `solve_via_tie`):
  - cada línea aporta su tramo tributario, con la reacción de L6 A;
  - cada elemento del tramo va en su posición real a lo largo del eje, y la diferencia de L6 A, en el eje de su línea;
  - el peso de cada huella lleva f_CM en las factorizadas por casos (D10C-1) y 1,0 en lo demás;
  - la composición por casos se conserva por superposición, con la respuesta a cargas unitarias (la recta es lineal);
  - con despegue en cualquier combinación, el eje se rechaza, como la conectada;
  - los dos vanos de la viga se diseñan con `design_connecting_beam` y aparecen en el resultado como «eje/línea».
- **Fila de la combinada** (`combined_solver`, `axis_rows`): flexión inferior y superior y cortante con el diagrama
  del eje y el ancho del tramo. Las columnas de la fila y los nudos de sus vigas dejan una entrada INFO en su franja.
  El acero mínimo fuera de las franjas no cuenta el tramo de las filas. Sin `axis_rows`, la combinada no cambia.
- **API**: `beams[].via_line`, `via_columns` y `via_distance_m`, aditivos y clasificados en las unidades.

Defecto propio encontrado y corregido durante la implementación: la carga de la segunda columna de la fila entraba
como un par en la primera. La recta y las cargas corregidas eran las mismas, pero el diagrama dentro de la combinada
salía falso (247 kN·m justo después de la primera columna, frente a −74 kN·m reales en el caso de prueba). Hay una
prueba que distingue los dos diagramas y otra que demuestra que la recta no cambia.

### Pruebas

- `tests/test_rigid_axis.py`: la recta a mano con dos y con tres huellas; con dos huellas, las mismas cargas y
  momentos corregidos que `distribute_couple` de la conectada rígida, con momentos de los dos signos; el diagrama
  cierra en cero y la carga se conserva; huellas solapadas y cargas huérfanas se rechazan.
- `tests/test_fase13_doble_lindero_sistema.py`: las huellas del eje donde las pone la planta; conservación de la
  carga; el sistema con la combinada de cuatro y sus filas; momento negativo entre las dos columnas de la fila;
  las cargas en su sitio; la API con los ejes que pasan por la combinada.

### Ensayo con los datos reales (líneas A y E, supuestos del ensayo)

1015 sistemas evaluados, 12 aceptados. El de menor volumen, DL-001, CONFORME: corridas de 1,40 y 1,20 m de ancho y
0,90 y 0,80 m de peralte; combinada C4 de 4,85 × 1,80 × 0,60 m, al ras de la calle; 51,9 m³; las ocho vigas,
CONFORME. Condicionado a los supuestos: viga 0,35 × 0,70 m, rigidez y anclajes declarados, FS al deslizamiento
de 1,25, ganchos de 90° y L9 declarado.

Tiempo: 2 h 41 min en la primera corrida. Por cada sistema se prueban las 35 geometrías de la combinada con sus dos
ejes. Tras guardar lo que no depende de la combinada y usar la respuesta unitaria en la composición, 35 min, con
resultados idénticos. Sigue siendo lento: queda como pendiente de rendimiento, no de ingeniería.
