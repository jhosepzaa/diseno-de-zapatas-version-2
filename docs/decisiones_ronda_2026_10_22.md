# Decisiones de la ronda de correcciones · combinada y conectada · 2026-10-22

> **APROBADO por el proyectista el 2026-10-22: «Apruebo las recomendaciones».** Rigen las
> opciones marcadas como recomendadas: D-1a A1, D-1b B1, D-1c C1, D-2 a, D-3 y D-4 en sus
> recomendadas, D-5 A (aplazar) y D-6 (fuera de la ronda).

Fase 1 del flujo acordado con el proyectista: **análisis, sin código del motor.** Cada decisión
trae la evidencia, el texto normativo literal, las alternativas, la recomendación y su impacto
sobre los casos congelados. Nada de esto está implementado: se implementa después de su
aprobación (fase 2 y 3) y los baselines se tocan una sola vez (fase 4).

- Línea base: `eab419b`, etiqueta `pre-correcciones-2026-10-22`. La salida del motor coincide
  con `baseline.json` (30 casos) y `baseline_connected.json` (18 casos), igualdad del JSON
  completo.
- Evidencia reproducible en `docs/analisis/ronda_2026_10_22/`: cada script deja su salida en
  un `.salida.txt` junto a él. Los números de este documento salen de ahí.
- Citas confirmadas en el PDF designado, `e.060-concreto-armado-sencico.pdf`, además del
  extracto `texto/`: §9.7.2 (página 61 del PDF), §10.5.4 (65), §15.4.1 (125), §15.4.4.2 (126) y
  §15.10 (128).

## Resumen

| Id | Asunto | ¿Error real? | Recomendación | Casos congelados que mueve |
|---|---|---|---|---|
| D-1a | Ancho de la franja transversal (combinada) | No: el ancho no cambia `Mu` | Mantener `c + d`, adoptado como criterio del programa | Ninguno |
| D-1b | La franja ignora la excentricidad transversal | **Sí**: hasta +35,5 % de `Mu` sin detectar | Envolvente de todas las factorizadas con la excentricidad de la columna | Ninguno (K1–K4 no la tienen) |
| D-1c | Acero transversal fuera de las franjas | **Sí**: §15.10.4 lo exige y no se diseña | Mínimo de §9.7 en la longitud fuera de franjas | K1–K4 (acero +27,6 % a +64,2 %) |
| D-2 | H1: fy = 4200 kgf/cm² recibe 0,0020 | No (va del lado seguro) | Dejar literal y avisar en la traza | Ninguno |
| D-3 | Columnas encimadas o coincidentes (combinada) | **Sí**: el solape sale CONFORME | 422 si las huellas de dos columnas se superponen | Ninguno |
| D-4 | R1: carga vertical nula | **Sí**: inconsistente y, en la conectada, con un motivo erróneo | 422 si no hay ninguna carga vertical | Ninguno |
| D-5 | TBD-C12: despegue en la conectada | No (solo descartes de más) | Aplazar a una fase propia | Ninguno ahora (Z9 y ZB3 si se aborda) |
| D-6 | Ampliaciones fuera de esta ronda | — | Confirmar que quedan fuera | — |

---

## D-1 · Franjas transversales de la zapata combinada

### Qué hace hoy el motor

`engine/foundation/combined_solver.py`, bloque “Franjas transversales”. Para cada columna:

```text
combinación = la FACTORIZADA de mayor P de esa columna (una sola)
b_franja    = b_col + 2·0,5·d          (≡ c + d; TRANSVERSE_STRIP_EXTENSION_FACTOR = 0,5)
voladizo    = el mayor de los dos lados, medidos con el desplazamiento transversal de la columna
q_franja    = P / (b_franja · W)        (uniforme)
Mu          = q_franja · b_franja · voladizo² / 2   =   P · voladizo² / (2·W)
As          = design_flexure(Mu, b_franja, h, d)    con As_min = ρ(§9.7)·b_franja·h
```

Fuera de las franjas no se diseña acero transversal, y tampoco se declara como limitación.

### Lo que dice la norma

- **§15.10.1** — «Las zapatas que soporten más de una columna, pedestal o muro (zapatas
  combinadas y losas de cimentación) deben diseñarse para resistir las cargas amplificadas y
  las reacciones inducidas, de acuerdo con los requisitos de diseño apropiados de esta Norma.»
- **§15.10.4** — «El refuerzo mínimo en losas de cimentación no preesforzadas y zapatas
  combinadas debe cumplir con lo establecido en 10.5.4.»
- **§10.5.4** — «Para losas estructurales y zapatas de espesor uniforme, el acero mínimo en la
  dirección de la luz debe ser el requerido por 9.7 (Refuerzo por Cambios Volumétricos).» Y
  sobre la separación: «El espaciamiento máximo del refuerzo no debe exceder tres veces el
  espesor ni de 400 mm.»
- **§15.4.1** — «El momento flector en cualquier sección de una zapata corrida, zapata aislada
  o cabezal de pilote debe determinarse pasando un plano vertical a través de la zapata y
  calculando el momento de las fuerzas que actúan sobre el área total de la zapata que quede a
  un lado de dicho plano vertical.» Nombra la corrida, la aislada y el cabezal, **no la
  combinada**.
- **§15.4.4.2** — reparte el refuerzo de la dirección corta en una «franja (centrada con
  respecto al eje de la columna o pedestal) cuyo ancho sea igual a la longitud del lado corto
  de la zapata». Habla de una columna: es el caso de la zapata rectangular con una sola columna.

**Requisito normativo:** el mínimo de §15.10.4 → §10.5.4 → §9.7 en las zapatas combinadas, y
el diseño para las cargas amplificadas «de acuerdo con los requisitos de diseño apropiados».
**La norma no fija el ancho de franja de una zapata de varias columnas**: ese ancho es
siempre una hipótesis de modelación.

### D-1a · Ancho de franja

**Hallazgo del análisis.** Como la franja recibe toda la carga de su columna,
`Mu = P·c²/(2W)` **no depende del ancho**. El ancho solo cambia el acero mínimo (ρ·b·h) y lo
concentrado que queda el acero bajo la columna. Comprobado numéricamente en K1–K4: el mismo
`Mu` con `c + d` y con `c + 2d`.

**Hallazgo del análisis (2).** En K1, K3 y K4, “franjas actuales + mínimo fuera de franjas
(D-1c)” y “una sola banda en toda la longitud” dan **la misma masa transversal**: 312,0 /
439,6 / 312,0 kg. Gobierna el mínimo en toda la longitud. Solo difieren cuando una columna
exige más que el mínimo (K2: 391,8 kg con franjas + D-1c frente a 297,1 kg con banda única, que
quita acero bajo la columna pesada).

| Opción | Qué es | Impacto |
|---|---|---|
| **A1 (recomendada)** | Mantener `c + d` y declararlo **criterio del programa adoptado por el proyectista**. La nota deja de presentar a Aragón como fuente del criterio (CLAUDE.md §1) | Sin cambio numérico |
| A2 | `c + 2d` | Sube As donde gobierna el mínimo: K1, K3, K4 y C1 de K2 (p. ej. K1: 17,52 → 27,85 cm² por franja) |
| A3 | Una sola banda en toda la longitud (lectura de §15.4.1 extendida a la combinada) | Igual que A1 + D-1c en K1, K3 y K4; menos acero bajo la columna pesada en K2 |

**Por qué A1.** Con D-1c el mínimo queda garantizado en toda la longitud, y la franja concentra
el acero donde la carga lo pide. A3 lo diluye bajo las columnas pesadas. A2 añade acero sin
un respaldo normativo que A1 no tenga.

**Precisión posterior (OV-1, 2026-10-29).** «c» es el lado de la columna PARALELO al eje
longitudinal: la franja transversal tiene su ancho en esa dirección, que es la misma en que D-1c
mide la longitud cubierta por las franjas. El código usaba el lado transversal, y con columnas
rectangulares la franja salía de otro ancho. Lo corrigió la aprobación del proyectista
(`docs/contraste_oviedo_combinada_ej02.md`). K1–K4 son de columnas cuadradas y no cambian.

### D-1b · Excentricidad transversal en la franja · **defecto**

**El problema.** La franja toma una sola combinación (la de mayor P) y reparte su carga
uniformemente. No incluye el momento transversal de la columna (`My` cuando la longitudinal es
X) ni la excentricidad que produce su desplazamiento transversal. Su propia carga no queda en
equilibrio. Mientras tanto, el cortante transversal (H2) sí integra la presión con
excentricidad, en todas las combinaciones factorizadas.

**Evidencia** (`d1_franjas_transversales.salida.txt`):

| Caso | Motor (Mu de la franja de C2) | Con equilibrio | Diferencia | Estado que da el motor |
|---|---|---|---|---|
| K2 con `My(C2) = Pu·W/12` (e = 0,317 m, dentro del núcleo) | 1083,3 kN·m | **1468,1 kN·m** | **+35,5 %** (inseguro) | PASS |
| K2 con las columnas corridas 0,30 m, sin momento | 1513,0 kN·m | 1041,5 kN·m | −31,2 % (conservador) | PASS |

El error tiene los dos signos. Con momento transversal va del lado **inseguro** y nada lo
detecta.

| Opción | Qué es | Impacto |
|---|---|---|
| **B1 (recomendada)** | Envolvente de **todas** las combinaciones factorizadas. Para cada una, la carga de la columna con su excentricidad `e = (M_transversal + P·desplazamiento)/P`, integrada con `moment_at_critical_section`, la fuente única que ya usan la aislada (contacto total, despegue y biaxial). Con e = 0 reproduce exactamente la fórmula actual | Ninguno en K1–K4, Aragón §3.5 ni los ejemplos (sin momento ni desplazamiento transversal). Cambia todo caso que los tenga, en los dos sentidos |
| B2 | Presión de la RESULTANTE de todas las columnas sobre la franja, como H2 | Cambia K1–K4: deja de usar la carga propia de cada columna |
| B3 | No corregir: NO VERIFICADO cuando haya momento o desplazamiento transversal | Seguro pero restrictivo; deja la mitad conservadora sin aprovechar |

**Hipótesis que se mantiene en B1:** toda la carga de la columna se reparte en su franja. Es
la misma de hoy, ahora con la carga en equilibrio.

### D-1c · Acero transversal fuera de las franjas · **hueco normativo del motor**

§15.10.4 exige el mínimo de §10.5.4 en las zapatas combinadas, y §10.5.4 lo pide «en la
dirección de la luz». En la dirección transversal la zapata trabaja a flexión (voladizos), así
que esa dirección tiene luz. El motor no pone ningún acero transversal fuera de las franjas.

| Opción | Qué es | Impacto |
|---|---|---|
| **C1 (recomendada)** | Grupo nuevo “transversal fuera de franjas”: `As = ρ(§9.7)·L_fuera·h` en la cara inferior, con la separación máxima de §10.5.4 (3h y 400 mm), entrada de traza propia y la masa sumada a las métricas. `L_fuera` es la longitud que no cubre la unión de las franjas | K1–K4: campos nuevos y +27,6 % a +64,2 % de masa de acero. Puede reordenar el ranking de los barridos, así que hay que medir el impacto en las respuestas de ejemplo (fase 3) |
| C2 | Solo declararlo como limitación | Dejaría toda combinada NO VERIFICADA |
| C3 | Calcularlo como cantidad de obra sin verificación | No satisface el «debe cumplir» de §15.10.4 |

**Interpretación declarada en C1:** la «dirección de la luz» de §10.5.4 incluye la transversal
de la combinada porque ahí hay flexión. La cuantía se toma sobre la sección bruta `L_fuera·h`,
igual que el mínimo de la franja actual.

**Nota de trazabilidad.** El `code_reference` del mínimo en `flexure.py` dice “vía §10.6”. Para
la combinada el camino directo es §15.10.4 → §10.5.4 → §9.7, y conviene citarlo así.

---

## D-2 · H1: cuantía mínima con fy = 4200 kgf/cm²

**El hecho** (`docs/practica/README.md` §H1). §9.7.2 asigna «Barras corrugadas con fy < 420
MPa 0,0020» y 0,0018 a fy ≥ 420 MPa. Con la conversión exacta del programa (CLAUDE.md §9 bis),
4200 kgf/cm² = 411,9 MPa < 420, y el motor (`e060_concrete.py`, `rho_min_temperature`) aplica
0,0020. Medido en E1: +11 % de acero mínimo. Lo mismo ocurre con 60 ksi (413,7 MPa).

| Opción | Qué es | Impacto |
|---|---|---|
| **a (recomendada)** | Dejar el umbral literal y **avisar** en la traza y en la interfaz cuando fy quede a menos del 3 % por debajo de 420 MPa | Ninguno: todos los casos congelados y ejemplos usan 420 MPa |
| b | Declarar el grado del acero como dato del proyecto (p. ej. “grado 60”), que decide la cuantía | Campo nuevo; sin cambio en congelados |
| c | Tolerancia de conversión en el umbral | Necesita una justificación escrita que la norma no da |

**Por qué a.** Va del lado seguro y no cambia ninguna lectura de la norma. Si el proyectista
quiere el ahorro del 11 %, **b** es la vía limpia: una declaración explícita, no una tolerancia.

---

## D-3 · Columnas de la combinada encimadas o coincidentes · **defecto**

**Evidencia** (`d3_d4_entradas.salida.txt`, rangos automáticos, columnas de 0,50 m):

| Entrada | Respuesta |
|---|---|
| Ordenadas 0 / 5 / 8 m | 200 · 63 aceptadas |
| **Desordenadas** 0 / 5 / 2 m | 200 · 48 aceptadas. **El mismo conjunto** que 0 / 2 / 5: el orden **no** afecta el cálculo |
| **Encimadas** 0 / 5 / 5,3 m (ejes a 0,30 m, lados 0,50 m) | 200 · **89 aceptadas en PASS**: dos columnas que se solapan salen como diseño conforme |
| **Coincidentes** 0 / 5 / 5 m | 200 · **0 evaluadas**, sin ningún motivo |

| Opción | Qué es |
|---|---|
| **Recomendada** | 422 explicado cuando las HUELLAS de dos columnas se superponen con área positiva. Es un rectángulo contra otro, contando también el desplazamiento transversal: dos columnas en el mismo eje longitudinal pero separadas en sentido transversal son físicamente posibles. Tocarse (caras en contacto) se admite. El orden no se valida, porque no afecta el cálculo |
| Alternativa | Solo aviso. Se descarta porque deja la salida CONFORME de una geometría imposible |

Impacto: ninguno en congelados ni ejemplos. Cambia de 200 a 422 la respuesta a entradas
imposibles.

---

## D-4 · R1: carga vertical nula · **defecto**

**Evidencia** (`d3_d4_entradas.salida.txt`, P, M y H en cero):

| Camino | Aislada | Combinada | Conectada |
|---|---|---|---|
| Ejemplo, directo | 422 | 422 | 200 · rechazo `CARGA_NETA_ASCENDENTE` |
| Ejemplo, por casos | 422 | 422 | 200 · rechazo `CARGA_NETA_ASCENDENTE` |
| Fixture de la interfaz, **rangos automáticos** | — | **200 · 1764 evaluadas · 0 aceptadas · 0 descartes**; el motivo solo aparece en `unresolved_groups` | 200 · 1024 rechazos `CARGA_NETA_ASCENDENTE` |

Corrige mi lista anterior, que daba R1 por cerrado en la combinada: lo está con rangos fijos,
**no con los automáticos** que usa la interfaz por omisión. En la conectada el motivo es
engañoso: no hay una zapata que cuelgue de la viga, sino que no hay carga.

| Opción | Qué es |
|---|---|
| **Recomendada** | 422 antes de buscar, en combinada y conectada, cuando **ninguna** combinación declara carga vertical: todas las P de todas las columnas son nulas. Mismo mensaje que la aislada |
| Alternativa | 422 si **alguna** combinación tiene ΣP ≤ 0. **No se recomienda:** cambiaría el tratamiento de combinaciones con levantamiento (sismo), que hoy resuelve la lógica por candidato. Eso es una decisión de ingeniería aparte |

Impacto: ninguno en congelados ni ejemplos.

---

## D-5 · TBD-C12: despegue en la conectada

**Corrección de mi lista anterior.** Decía “falta implementarlo, no decidirlo”.
`docs/tbd_conectada_c1_c4_c11_c12.md` precisa que el `DESPEGUE` de la conectada es la presión
bajo el **cuerpo rígido** formado por las dos zapatas y la viga, y que el área efectiva del art. 28.3 de E.050 es rectangular: «Su forma es rectangular, aún
en el caso de cimentaciones circulares.» Resolverlo exige una **decisión de modelación propia**.

Hoy: solo modelo `CUERPO_RIGIDO`. El campo lineal sobre las dos huellas da σ_min < 0, se
rechaza la terna y la búsqueda sigue (`connected_solver.py`). Solo produce descartes de más,
nunca un falso PASS.

| Opción | Qué es | Impacto |
|---|---|---|
| **A (recomendada para esta ronda)** | Mantener el rechazo y abordar C12 en una fase propia | Ninguno |
| B | Campo solo de compresión sobre el área de apoyo de las dos huellas, resuelto por equilibrio como en la decisión 1 | Cambia Z9 y ZB3 (2 de 18). Antes hay que decidir cómo salen las cargas corregidas de cada zapata y qué presión usa su diseño |

---

## D-6 · Fuera de esta ronda (confirmar)

Ampliaciones de alcance, no errores, y cada una exige su propia decisión de ingeniería:
- `Vn = Vc + Vs` en el cortante longitudinal de la combinada;
- viga apoyada en el terreno (`APOYA_EN_SUELO`);
- zapata que cuelga de la viga (`CARGA_NETA_ASCENDENTE`);
- linderos laterales con la zapata de la conectada desplazada;
- TBD-C11 (`PAR_PURO_EN_ZAPATA`).

Siguen en la ronda sin decisión previa, por ser mecánicos o de presentación: la traza de la
combinada (H5, fase 3); la conectada en el visor con selector y acero de las zapatas (fase 5);
el Top-N editable (fase 5). En la fase 5 hay una consulta menor: el diámetro supuesto para
dibujar la viga de forma orientativa.

---

## Registro de implementación

### Fase 2 · D-3 y D-4 · 2026-10-22

- **D-4**, `engine/domain/loads.py::require_vertical_load`: una sola función, llamada al
  ENTRAR a `generate_combined_alternatives` y a `generate_connected_alternatives`, de modo que
  se aplica con rangos fijos y automáticos antes de evaluar nada. El mensaje empieza como el de
  la aislada: «La carga vertical total debe ser positiva (compresión)». Alcance exacto el
  aprobado: solo la ausencia total de carga.
- **D-3**, `engine/domain/combined_layout.py::footprints_overlap`: un solo predicado, sobre
  rectángulos con su desplazamiento transversal; tocarse se admite (tolerancia 1e-9 m). Lo usan:
  - el validador de `CombinedFootingLayout`, que antes solo rechazaba la coincidencia exacta
    (conserva su mensaje «misma posición»);
  - `combined_generator.check_column_footprints`, ANTES del barrido. Dentro del barrido
    `build_layout` omitía el error en silencio en cada geometría, y por eso las columnas
    coincidentes daban 0 evaluadas sin motivo.
- **Interfaz**, `ui/src/lib/separaciones.ts`: refleja la regla del motor, que es la que manda.
  Superposición → error (bloquea Calcular). Contacto → aviso. Una columna antes que la anterior
  pasa de error a aviso, porque el orden no cambia el cálculo.
- **Pruebas**: `tests/test_validacion_entradas_d3_d4.py`, con 30 casos: geometría
  reconstruida a mano, alcance de D-4 y las tres tipologías por los tres caminos de entrada.
  Interfaz: `separaciones.test.ts`. Mutaciones deliberadas, todas detectadas y revertidas: el
  contacto contado como superposición (3 fallos), quitar la comprobación previa al barrido
  (3 fallos), exigir carga en todas las combinaciones (1 fallo).
- **Prueba anterior actualizada**: `tests/test_api_generation_domain_errors.py` (de la etapa
  R1) fijaba para la conectada con carga nula un 200 con todo rechazado, el comportamiento que
  D-4 cambia. Ahora exige 422 con «positiva» en diseño y en memoria, y nunca un 500. Es la
  única prueba existente que cambió.
- **Validación**: pytest 2598 aprobadas (2 omitidas), Vitest 114/114, tsc, ESLint y build sin
  errores. La salida del motor para los 48 casos congelados es idéntica byte a byte a la línea
  base de la fase 0. Las E2E se corren en la fase 6, como fija el plan.
- **Sin cambios de resultado** para entradas válidas: los casos congelados siguen idénticos, y
  la evidencia de `d3_d4_entradas.py` da las mismas aceptadas en las peticiones válidas.

### Fase 3 · motor · 2026-10-22

Orden aplicado: D-2 → D-1b → D-1a → D-1c → H5. Tras cada paso, salida del motor de los 48
casos congelados comparada con la línea base: D-2, D-1b y D-1a la dejan **idéntica byte a
byte**; D-1c y H5 solo AÑADEN en K1–K4.

- **D-2.** `E060ConcreteCode.rho_min_threshold_note`, con `RHO_MIN_FY_THRESHOLD_MPA = 420` y
  la banda `FY_THRESHOLD_NOTICE_BAND = 0,03` declaradas en un solo sitio. Una entrada de traza
  `rho_min_fy_threshold`, INFO, de `flexure.fy_threshold_trace_entry`, en la aislada, cada
  zapata de la conectada y la combinada, solo con fy ∈ [407,4; 420) MPa. La cuantía no cambia.
  Pruebas: `tests/test_d2_aviso_fy_cuantia_minima.py`, 14 casos, con los bordes de la banda.
- **D-1b.** `combined_solver._transverse_strip_moment`: envolvente de todas las factorizadas y
  de los dos voladizos, con e = (M_transversal + P·desplazamiento)/P y
  `moment_at_critical_section`. Con e = 0 se escribe la forma cerrada de siempre, que es la
  misma solución: K1–K4 no se mueven ni un bit. **Decisión de implementación tomada según
  CLAUDE.md §18:** si en una combinación |e| ≥ W/2, ningún campo de compresiones equilibra la
  carga de la franja; la franja queda NO VERIFICADA, con su motivo en la traza, y no se
  inventa un momento. Pruebas: `tests/test_d1b_franja_excentricidad_transversal.py`, con el
  trapecio reconstruido a mano; K2 con My da 1468,1 kN·m, antes 1083,3. Mutaciones
  detectadas: ignorar My (3 fallos) y no marcar NO VERIFICADO (1).
- **D-1a.** `TRANSVERSE_STRIP_NOTE` y la memoria: «CRITERIO DE MODELACIÓN del programa,
  adoptado por el proyectista». Se cita §15.10.1 literal y se aclara que el momento no
  depende del ancho. Aragón queda como benchmark, no como fuente.
- **D-1c.** `TransverseOutsideStrips` en `CombinedFootingResult` y
  `combined_solver._transverse_outside_strips`: As = ρ·L_fuera·h, con L_fuera = L − |unión de
  las franjas recortadas a la zapata|; separación de §10.5.4; desarrollo de §9.7.6 con
  `development_length_available` sin cara gobernante, en la columna más restrictiva. Tiene
  entrada de traza propia, categoría de descarte `ACERO_MINIMO_TRANSVERSAL` y su masa en las
  métricas. Aditivo en la API (`transverse_outside_strips`), en la memoria (fila y nota), en la
  vista de resultados y en el visor 3D orientativo. Pruebas:
  `tests/test_d1c_acero_minimo_fuera_de_franjas.py`, 7 casos, con K1 y K2 a mano. Mutaciones
  detectadas: sin unión (1 fallo) y sin recorte (1).
- **H5.** La combinada emite `self_weight` (el mismo `compute_self_weight` del cálculo),
  `column_placement_<columna>` y el recorrido del registro de limitaciones, una sola vez por
  limitación. Pruebas: `tests/test_h5_traza_combinada.py`. La deuda H5 queda cerrada.

**Impacto medido** (`docs/analisis/ronda_2026_10_22/`):

- Casos congelados (`diff_fase3.salida.txt`): cambian **solo K1–K4**, y solo por ADICIONES: el
  grupo `transverse_outside_strips`, 14 claves numéricas y 2 de estado, PASS, y 4 o 5
  entradas de traza PASS. El único «cambio» es el orden de la traza, por las entradas que se
  intercalan. **Ningún número ni estado existente cambia.** La conectada (18 casos) y el
  resto de `baseline.json` quedan idénticos.
- Respuestas de la API: en la de ejemplo de la combinada, la masa de acero pasa de 859,1 a
  1111,7 kg (+29,4 %), con la misma recomendada y el mismo estado. En búsquedas con muchas
  alternativas (`ranking_fase3.salida.txt`, código anterior en un worktree de la etiqueta):
  las mismas geometrías aceptadas, los mismos estados y la misma recomendada; acero de
  +16 % a +25 %; el Top-5 se reordena del puesto 3 al 5. D-1c sí descarta en el barrido de
  `test_combined_discards_phase2`, con voladizos cortos.
- Aislada y conectada: sin cambios. D-2 solo actúa con fy en la banda.

**Pruebas que quedan en rojo hasta la fase 4**, por referencias congeladas que no se tocan sin
aprobación (CLAUDE.md §11): 12 de `tests/freeze`, de K1–K4 (números, estados y referencias), y
`test_d9…[combinada]`, contra `docs/contratos/ejemplos/combinada.respuesta.json`. Todo lo
demás pasa: 2615 de pytest, Vitest 114/114, tsc, ESLint y build.

### Fase 4 · congelamiento dirigido · 2026-10-23

**Aprobación del proyectista: «apruebo ambas»**, (1) regenerar K1–K4 en `baseline.json` y
(2) actualizar `docs/contratos/ejemplos/combinada.respuesta.json`.

- **Cómo:** `docs/analisis/ronda_2026_10_22/freeze_fase4_dirigido.py`, no `FREEZE_REGEN`.
  Sustituye solo las cuatro entradas aprobadas y aborta si cambia cualquier otro caso o la
  conectada. Escribe con el `dumps` del congelamiento y finales LF: `FREEZE_REGEN` usa
  `write_text`, que en Windows pasaría el archivo a CRLF entero.
- **Qué cambió en `baseline.json`:** K1, K2, K3 y K4, solo por ADICIONES. Por cada caso entra
  el grupo `transverse_outside_strips` (D-1c) y las entradas de traza `self_weight`,
  `column_placement_*` (H5) y `transverse_outside_strips`, todas PASS, y crece `traza.orden`.
  Comprobado contra el `HEAD` anterior: ninguna clave existente se pierde ni cambia de valor.
  Los otros 26 casos quedan idénticos. `baseline_connected.json` no se tocó.
- **Por qué es intencional:** D-1c añade el mínimo de §15.10.4 que la norma exige y el motor no
  ponía; H5 añade a la traza lo que la aislada ya emitía. D-1b y D-1a no mueven K1–K4, que no
  tienen excentricidad transversal.
- **Invariantes que se mantienen:** estados de K1–K4 (PASS), sus números anteriores, todo
  número de la aislada, la viga y la conectada, y las 30 + 18 claves de caso.
- **Referencia de la API:** `combinada.respuesta.json` regenerada con la respuesta actual, en
  el formato de siempre (UTF-8, sangría 2, CRLF). Cambia `steel_mass_kg` (859,1 → 1111,7 kg),
  se añaden los campos aditivos `scene.bars`, `scene.bars_note`, `top[i].scene` y
  `top[i].transverse_outside_strips`, y la traza crece de 15 a 19 entradas. Estado y
  recomendada iguales.
- **Consecuencia en las pruebas:** `test_d9…` fija el hash de `baseline.json`, que se actualiza
  al nuevo valor (`a4269e94…`, antes `3e5b4c38…`). Se retiran las exclusiones temporales de la
  combinada, porque la referencia ya contiene esos campos y vuelve a compararse íntegra.
- **Pendiente para la fase 6:** volver a capturar las respuestas de prueba de la interfaz
  (`ui/src/test/fixtures/`), que son otra referencia y no se tocan aquí.

## Orden de implementación tras la aprobación

1. Fase 2 · D-4 y D-3 (validación de entrada), con pruebas de regresión.
2. Fase 3 · D-2 (aviso) → D-1b → D-1a (texto del criterio) → D-1c → H5. D-1c va al final de
   las franjas porque su `L_fuera` depende del ancho decidido en D-1a. Cada paso lleva diff
   por caso contra la línea base, reconstrucción independiente a mano y mutación deliberada.
3. Fase 4 · un solo congelamiento dirigido con los casos que usted apruebe.
