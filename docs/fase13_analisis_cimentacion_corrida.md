# Fase 13 · Análisis de la cimentación corrida y del edificio dual

Fecha: 2026-11-05. Sesión principal. Tipo de tarea: **análisis** (CLAUDE.md §17): problema,
modelo, ecuaciones, invariantes, alternativas y recomendación.

> **Decisiones CERRADAS el 2026-11-05.** El proyectista aprobó las recomendaciones de D13-1 a
> D13-8 y declaró zona sísmica Z4 y perfil S2. Registro en §9.

Material de partida:
- `docs/fase13_revision_modelo_dual.md`: el F2K, el plano, el Excel de sismo y los datos.
- Fuentes normativas: E.050, E.060 (propuesta 2019), E.070 (propuesta 2019, entregada hoy) y
  E.030 (2026), en `docs/normativa/fuentes/`.
- Script de cargas: `docs/datos/fase13_cargas_por_muro.py`. Lee el F2K y el Excel; los valores
  de §2 salen de él.

Alcance fijado por el proyectista el 2026-11-05:
- columnas y muros rectos en una dirección;
- placas en L, T o irregulares, fuera de alcance;
- tipologías: aislada, combinada, conectada y **corrida**;
- se mantienen las restricciones de lindero.

---

## 1. Resumen

Hallazgos que ordenan el análisis:

1. **En los muros laterales A y E, las columnas cargan el 68 % del peso.** De los 1574 kN de
   servicio del muro A, 1073 son de sus seis columnas de pórtico (160 a 200 kN cada una) y solo
   500 del muro: 27 kN/m. La «corrida» de A y E es, sobre todo, una fila de seis cargas
   concentradas unidas por un muro ligero.
2. **En el sismo Y, cada muro lateral vuelca en su plano.** Sus extremos reciben ±210 a 227 kN,
   del orden de su carga de gravedad: con 0,9 CM − S, el extremo traccionado DESPEGA. Una zapata
   aislada en el extremo de un muro no puede resolverlo sola: lo resuelve la continuidad a lo
   largo del muro. Por eso el **modelo longitudinal** (D13-3) es la decisión central.
3. **Las cuatro líneas de muro están en el lindero o junto a él** (A y E son medianeras). Con la
   carga en el borde, la resultante cae fuera del núcleo para cualquier ancho útil. Sin un
   mecanismo que restituya el momento, el motor la RECHAZA, y hace bien (D13-4).
4. **Los muros interiores B, D y C no son cimentaciones continuas.** Miden 2,25 a 2,40 m: con
   cualquier ancho razonable L ≤ 10B, de modo que, según E.050 art. 23.3, son zapatas
   (combinadas o aisladas) bajo un muro, no corridas (D13-1).
5. **La zona de la escalera toma el 55 % del cortante basal en X.** La columna 115 (D-3,
   0,24 × 0,25 m) recibe Hx = 249 kN y la escalera (punto 125), 72 kN; el total en X es 587 kN.
   - Es una observación del MODELO ESTRUCTURAL, posiblemente la escalera trabajando como puntal,
     que el proyectista debe conocer.
   - En la cimentación decide el deslizamiento y el despegue de la escalera (D13-6).
6. **El ciclópeo tiene dos límites distintos en E.060:** una resistencia mínima de la MATRIZ y
   un tope del f'c de DISEÑO. El dato «100 kg/cm²» encaja en uno y no en el otro, según cómo se
   lea (D13-5).

---

## 2. El caso: cargas por línea de muro

Las cargas se convierten a la convención del motor con las reglas confirmadas en
`docs/fase13_revision_modelo_dual.md`. Valores en servicio (CM + CV); sismo, sin reducir:

| Línea | Tramo | Longitud | CM + CV | Por metro | Columnas | Sismo Y: extremos | Sismo X: mayor P |
|---|---|---|---|---|---|---|---|
| A (x = 0) | y 0 a 18,25 | 18,25 m | 1574 kN (columnas 1073) | 86 kN/m (muro solo 27) | 6 de 0,40 × 0,25 | −222 / +227 kN | 98 kN |
| E (x = 6,90) | y 0 a 18,25 | 18,25 m | 1562 kN | 86 kN/m | 6 de 0,40 × 0,25 | −208 / +213 kN | 97 kN |
| B (x = 2,30) | y 5,65 a 7,90 | 2,25 m | 365 kN | 162 kN/m | 2 de 0,24 × 0,25 | −147 / +160 kN | 242 kN |
| D (x = 4,60) | y 5,65 a 7,90 | 2,25 m | 365 kN | 162 kN/m | 2 de 0,24 × 0,25 | −181 / +150 kN | **486 kN** |
| C (x = 3,45) | y 15,85 a 18,25 | 2,40 m | 389 kN | 162 kN/m | 2 de 0,24 × 0,25 | −140 / +155 kN | 2 kN |

Columnas de A y E, en servicio:
- Mx ≈ ±18 kN·m, hacia el interior. Es el punto de inserción, que ya viene en el F2K.
- En SX, Mx de −6 a −41 kN·m y Hx de −7 a −19 kN.

Columnas que no están en un muro:

| Punto | Posición | Sección | CM + CV | Sismo X | Sismo Y |
|---|---|---|---|---|---|
| 79, 84 | (2,80 y 4,10; 0) | 0,30 × 0,25 | 191 kN | P ±15, Mx −9 | P −16 |
| 89, 94 | (2,80 y 4,10; 4,40) | 0,30 × 0,25 | 203 kN | P ±17, Mx −12 | P −7 |
| 71 | (3,45; 10,25) | 0,30 × 0,25 | 277 kN | Mx −15, Hx −11 | — |
| 66 | (3,45; 14,05) | 0,30 × 0,25 | 355 kN | Mx −17, Hx −13 | — |
| 125, escalera | (3,45; 5,65) | sin sección | 39 kN | **P +204, Hx −72** | P −29, Hy +27 |

Datos del proyecto: qa = 245,2 kPa; Df = 1,70 m; f'c = 20,6 MPa; fy = 411,9 MPa; ciclópeo
9,8 MPa. Orden de magnitud, sin diseño:
- qa neta, con relleno de unos 20 kN/m³: unos 211 kPa;
- el muro solo, con 27 kN/m, necesitaría 0,13 m de ancho;
- cada columna de A y E, con unos 190 kN, necesita unos 0,9 m²;
- el ancho mínimo lo fija E.050 art. 23.1: con Df = 1,70 m, **B ≥ 0,34 m** para que la
  cimentación sea superficial. Una corrida de 0,30 m es, por definición, profunda (H7, FAIL).

---

## 3. Marco normativo

Se separa lo que exige la norma (R), cómo se lee (I), la hipótesis del modelo (H) y la decisión
de implementación (D). Lo que va entre «» es literal y está confirmado en el texto de la fuente.

| Fuente | Contenido | Tipo |
|---|---|---|
| E.050 5.17 | Cimentación continua: «Cimentación superficial en la que el largo L es mayor que diez veces el ancho B.» | R (definición) |
| E.050 23.1, 23.2, 23.3 | Superficial si Df/B ≤ 5; los cimientos corridos son superficiales; la tabla de formas pone «Continua L > 10 B» | R |
| E.070 art. 32 | «Los cimientos corridos y zapatas de las edificaciones de albañilería serán diseñadas de acuerdo a lo normado en los capítulos Zapatas y Concreto Estructural Simple de la NTE E.060 Concreto Armado.» | R: remite a E.060 caps. 15 y 22; no hay reglas propias |
| E.070 3.3 | La cimentación de concreto confina horizontalmente los muros del primer nivel | R, de detalle |
| E.070 14.6 | «Se asumirá que la cimentación constituye un diafragma rígido en la base de los muros» | R. **Ojo:** diafragma rígido es rigidez EN PLANTA (horizontal), no rigidez a flexión en el plano vertical del muro. No sirve, por sí solo, para justificar el modelo de cuerpo rígido de D13-3 |
| E.060 §15.1.1, §15.1.2 | El cap. 15 rige las zapatas corridas; las de concreto simple, el cap. 22 | R |
| E.060 §15.2.6 | Conexión en suelos de baja capacidad, evaluando la rigidez: «En los casos de muros de albañilería, se podrá lograr esta conexión mediante cimientos o sobrecimientos armados.» | R (potestativo) |
| E.060 §15.4.1 | El momento se calcula pasando un plano por la zapata «corrida, zapata aislada o cabezal» | R |
| E.060 §15.4.2 | Sección crítica de flexión bajo muro de albañilería: «En el punto medio entre el eje y la cara del muro de albañilería» | R. **Distinta de la de columna** (cara) |
| E.060 §15.5.2 | El cortante se mide desde las secciones de §15.4.2 | R |
| E.060 §15.7 | Peralte sobre el refuerzo inferior ≥ 300 mm en suelo; refuerzo mínimo de 10.5.4 | R (concreto armado) |
| E.060 §22.2.2 c) | El concreto simple se admite en muros, zapatas y pedestales | R |
| E.060 §22.2.3 c) | No se admite concreto simple «En elementos estructurales sometidos a solicitaciones sísmicas que hayan sido determinadas en base a la capacidad de la estructura de disipar energía.» | R; su alcance para las cimentaciones es I (D13-5) |
| E.060 §22.4.2 | φ = 0,65 | R |
| E.060 §22.4.8 | Contra el suelo, «la altura o peralte del elemento deberá tomarse 50 mm menor que la dimensión real» | R |
| E.060 §22.5.1, §22.5.4 | Flexión: φMn ≥ Mu, con Mn = 0,42 λ √f'c Sm si controla la tracción. Cortante: Vn = 0,11 λ √f'c bw h como viga (22-9) | R |
| E.060 §22.7.4 | «El espesor de las zapatas de concreto simple estructural no debe ser menor que 300 mm.» | R |
| E.060 §22.7.5 b) | Bajo muro de albañilería, el momento máximo «A media distancia entre el eje y el borde del muro, en zapatas que soporten un muro de albañilería.» | R. Coincide con §15.4.2 |
| E.060 §22.7.6.1, §22.7.6.2 a) | Cortante como viga con la sección crítica a una distancia h del borde de la carga (no d) | R |
| E.060 §22.10.1 a) | Ciclópeo: «La resistencia mínima del concreto de la matriz será f’c = 14 MPa.» | R |
| E.060 §22.10.2.1 | «El uso del concreto ciclópeo estará limitado a cimientos corridos, sobrecimientos, muros de contención de gravedad y falsas zapatas.» | R |
| E.060 §22.10.2.2 | «En elementos en voladizo con una longitud mayor a la mitad de su peralte, será necesario verificar las resistencias en flexión y corte.» | R; la lectura «si no, no se verifica» es I |
| E.060 §22.10.2.3 | φ = 0,5 y, en el diseño, «un valor de f’c no mayor a 10 MPa» | R |
| E.030 arts. 29 y 62.2 | Sismo × 0,8 para las presiones admisibles | R (ya implementado) |
| E.030 art. 64.2 | FS al volteo con sismo ≥ 1,2, sin la reducción del art. 29 | R (ya implementado) |
| E.030 art. 65.1 | Elementos de conexión en ambas direcciones para zapatas aisladas en suelos S3 y S4, zonas 3 y 4, o con presión admisible < 0,10 MPa | R. Con qa = 0,245 MPa depende del perfil y de la zona, que **faltan** (D13-8) |

---

## 4. Decisiones

### D13-1 · Qué es una «corrida» para el programa

**Problema.** El motor rechaza por alcance (H6) toda cimentación con L/B > 10, porque E.050 la
clasifica como continua: otra tipología. Hay que fijar qué entra en la nueva.

- **A (recomendada).** Cuarta tipología, **corrida**: cimentación continua según E.050 5.17
  (L > 10B) bajo un muro recto en una dirección, con las columnas alineadas que caigan dentro de
  su huella. Es la imagen especular de H6, el mismo artículo con el signo cambiado:
  - si una corrida sale con L ≤ 10B, es FAIL por alcance: es una zapata y la resuelven las
    otras tipologías;
  - en este edificio son corridas A y E; B, D y C son zapatas bajo muro.
- **B.** Quitar el límite de 10 a la combinada y tratar la corrida como combinada larga. Mezcla
  dos tipologías que la norma separa y rompe H6, que costó una auditoría.
- **C.** Llamar corrida a «lo que va bajo un muro», sin mirar L/B. Contradice E.050 5.17.

Efecto en lo congelado: ninguno. Es una tipología nueva y aditiva.

### D13-2 · El muro de albañilería como elemento soportado

**Problema.** E.060 §15.4.2 y §22.7.5 b) ponen la sección crítica de flexión bajo un muro de
albañilería en el punto medio entre su eje y su cara, no en la cara. Esto vale para la corrida
y también para las zapatas bajo B, D y C. Hoy `Column.element_type` solo distingue COLUMNA y
PLACA, y por P12-1 A **solo rotula**: no cambia el cálculo.

- **A (recomendada).** Nuevo tipo `MURO_ALBANILERIA`, que SÍ cambia la sección crítica de
  flexión y, por §15.5.2, la de cortante.
  - Una sola implementación de la regla, para las cuatro tipologías (paridad).
  - P12-1 sigue valiendo para COLUMNA y PLACA (I12-1).
  - Es una excepción declarada a «solo rotula», y la justifica el texto de la norma, que nombra
    expresamente al muro de albañilería.
  - El punzonamiento bajo un muro largo no aplica como en una columna: §22.7.6.2 b) y §11.12 lo
    plantean para cargas concentradas. Se decide en la implementación, sin cambiar este
    criterio.
- **B.** Tratar el muro como PLACA, con la sección en la cara. No coincide con §15.4.2: el
  momento sale menor.

Efecto en lo congelado: ninguno. Ningún caso congelado tiene muros de albañilería.

### D13-3 · Modelo longitudinal: cómo se reparte la carga a lo largo de la corrida

**Problema.** En dirección transversal la corrida se calcula por metro: es el diseño clásico.
En dirección longitudinal hay que decidir cómo responde el suelo a las seis columnas y al
vuelco del muro en su plano. El hallazgo 2 muestra que la respuesta cambia el resultado:
- con continuidad, el muro A (1574 kN en 18,25 m) resiste el vuelco de SY con la resultante
  dentro del núcleo longitudinal;
- sin continuidad, el extremo despega.

- **A (recomendada). Cuerpo rígido, declarado.** Muro, sobrecimiento y corrida forman un solo
  cuerpo. La presión a lo largo es lineal, con contacto unilateral si hace falta: la misma
  solución de `unilateral_contact`, en 1-D.
  - Es lo que hace el F2K del proyectista, que modela el muro sobre la cimentación como una
    viga de 2,80 m de peralte.
  - La rigidez no se SUPONE: la DECLARA el proyectista, como en TBD-C1. E.060 §15.2.6 pide
    evaluar el comportamiento de la conexión «de acuerdo a su rigidez». Sin declaración, la
    corrida queda NO VERIFICADA.
  - Exige refuerzo longitudinal: la corrida es ARMADA, y su momento longitudinal sale de ese
    reparto.
- **B. Respuesta local.** El suelo reacciona donde llega cada carga (longitud tributaria de
  cada nudo).
  - Coherente con los apoyos empotrados del análisis de ETABS.
  - No da momento longitudinal.
  - Hace DESPEGAR los extremos en SY: rechaza las corridas de A y E, salvo que se anclen.
- **C. Viga sobre suelo elástico (Winkler).** Necesita k_s, que el estudio no da y que el
  CLAUDE.md prohíbe inventar. El proyectista autorizó asumir datos, pero un k_s supuesto
  cambiaría el reparto entero y, con él, cada resultado: no es un dato menor. Además pide un
  solver nuevo. **No se recomienda en esta fase.**

Sobre una envolvente de A y B: sería más conservadora, pero «más conservador no es correcto»
(CLAUDE.md §3). Se menciona y no se recomienda.

### D13-4 · Excentricidad en el lindero (muros A y E)

**Problema.**
- **Geometría.** La cara exterior está en el lindero:
  - el muro lateral va de −0,05 a +0,10 m del eje, de modo que su centro queda a 0,075 m del
    lindero;
  - las columnas tienen su centro a 0,20 m del lindero.
- **Excentricidad.** La cimentación solo crece hacia adentro, así que la carga queda junto al
  borde. La resultante sale del núcleo cuando el ancho pasa de unas tres veces su distancia al
  lindero: unos 0,23 m para el muro solo y unos 0,9 m para una columna, contando su momento de
  servicio. Entonces:
  - en servicio, el modelo de núcleo (`KernCheckModel`) la rechaza;
  - con área efectiva (E.050 art. 28), B' = B − 2e se reduce casi al ancho del muro.
- **Momento de las columnas.** Los ≈ 18 kN·m de servicio, hacia el interior, ayudan un poco,
  pero no bastan.

- **A. Vigas de conexión transversales A–E.** Siguen los pórticos en X. En los ejes 1 y 2, la
  viga iría de A a la columna interior; en los demás, de A a E (6,90 m).
  - Con dos apoyos excéntricos unidos por una viga rígida, cada uno puede quedar con la
    reacción centrada: la viga lleva un momento casi constante, P·e.
  - Es la estática de la conectada (B*, EQUILIBRIO_EN_CIMENTACION), pero con los DOS extremos
    en lindero, una configuración que el motor no tiene: hoy la zapata interior es concéntrica.
  - Son los pórticos que ya existen; la viga de conexión es la solución habitual en medianera.
- **B. Par en el nivel del piso** (sobrecimiento y losa como tirante, fricción en la base).
  Depende del primer piso y de su conexión, que el motor no modela; exigiría datos de la losa.
- **C. Aceptar la presión excéntrica con contacto unilateral.** Solo compresiones, E.060
  §15.2.3, que el motor ya usa para el diseño. Exige un ancho enorme o no tiene solución.
  Además, en servicio contradice el criterio de núcleo, que es el modelo por defecto.
- **D. Zapatas excéntricas bajo las columnas de A y E, conectadas (A), con una corrida ligera
  bajo el muro entre ellas.** Responde al hallazgo 1, porque las columnas cargan el 68 %.
  - La corrida entre columnas lleva 27 kN/m y la gobierna el ancho mínimo (0,34 m por Df/B).
  - Pero vuelve a plantear D13-3: el vuelco del muro en SY tiene que ir de zapata en zapata a
    lo largo del eje, por la viga corrida.

**Recomendación: A, con D13-3 A.** Las corridas de A y E son elementos continuos y armados,
conectados en X por vigas a lo largo de los pórticos. Antes de implementar hay que cerrar el
modelo de la retícula: corridas en Y más vigas en X forman una parrilla, no una cadena de
conectadas independientes. Se propone resolverlo eje por eje, como la conectada actual: en cada
pórtico, el tramo de corrida tributario como «zapata» del extremo. **Es hipótesis de modelación,
no norma.** Hay que decidir si se acepta que cada eje se equilibre por separado.

Efecto en lo congelado: ninguno en los casos existentes. La conectada actual no cambia; la de
doble lindero es una configuración nueva.

### D13-5 · Concreto simple y ciclópeo

Hay **tres** preguntas:

**a) ¿Dónde se admite concreto simple?** E.070 art. 32 remite los cimientos corridos de
albañilería al cap. 22, que lo admite en zapatas (§22.2.2 c). Pero §22.2.3 c) lo prohíbe en
elementos con fuerzas sísmicas determinadas por la capacidad de disipar energía, y las columnas
de A y E pertenecen a los pórticos en X, cuyo sismo se reduce con su R.
- **A (recomendada).** Concreto simple o ciclópeo solo bajo muros de albañilería que no reciban
  columnas de pórtico. Bajo columnas de pórtico, concreto armado.
- **B.** Admitirlo en toda la corrida, leyendo E.070 art. 32 como norma especial.

**b) ¿Qué es «100 kg/cm²»?** §22.10.1 a) pide a la MATRIZ al menos 14 MPa (142,8 kg/cm²), y
§22.10.2.3 limita el f'c de DISEÑO a 10 MPa (102,0 kg/cm²). Con la matriz de 100 kg/cm²
(9,8 MPa), el ciclópeo **no cumple** §22.10.1 a).
- **A (recomendada).** Leer 100 kg/cm² como el f'c de DISEÑO (≤ 10 MPa, cumple) y declarar
  aparte el f'c de la matriz, que debe ser ≥ 14 MPa. Sin ese dato, queda NO VERIFICADO.
- **B.** Leerlo como f'c de la matriz: FAIL por §22.10.1 a).

**c) Alcance de §22.10.2.2.** Fuera de ese caso, ¿no se verifica la flexión ni el corte?
- **A (recomendada).** Verificar siempre la flexión y el corte de concreto simple
  (§22.5.1 y §22.5.4) y rotular §22.10.2.2 como INFO. Así se dice cuándo la norma lo exige y
  cuándo el programa lo hace igual. No cambia la aceptación, salvo que la verificación falle.
- **B.** No verificarlas por debajo de h/2. Es lo que permite la lectura literal, y deja un
  voladizo corto sin comprobación.

Comunes a los tres apartados: φ = 0,5 para el ciclópeo (§22.10.2.3) y 0,65 para el concreto
simple (§22.4.2); h − 50 mm contra el suelo (§22.4.8); espesor ≥ 300 mm (§22.7.4); cortante
como viga a h del borde de la carga (§22.7.6.2 a).

### D13-6 · Escalera y zona B–D

**Hechos:**
- **Escalera, punto 125:** en servicio solo 39 kN. En SX recibe P = +204 kN y Hx = −72 kN, y
  despega con 0,9 CM − S: unos 29 − 204, es decir, unos −175 kN.
  - Una zapata aislada propia la rechaza el motor desde P12-9 (Pu ≤ 0).
- **Columna 115:** a 1,15 m, recibe en SX P = −486 kN y Hx = −249 kN, de signo contrario al de
  la escalera. Forman un par: la escalera trabaja como puntal en X.

- **A (recomendada).** Una sola zapata combinada para la escalera (125) y el muro D con sus
  columnas (115, 116). El par se cierra dentro de la cimentación.
  - Hace falta que el motor admita en la combinada un apoyo sin sección.
  - La escalera es una carga, no una columna que punzone: es un caso nuevo.
- **B.** Cimentación propia de la escalera, anclada contra el despegue. No está modelada.
- **Observación para el proyectista, no del programa.** Que el 55 % del cortante X vaya por la
  escalera y una columna de confinamiento de 0,24 m es un resultado del modelo de ETABS que
  conviene revisar: aislar la escalera o modelarla como puntal intencional. Si cambia el
  modelo, cambian las cargas de esta zona.

### D13-7 · Verificaciones de la corrida (paridad)

**Recomendación:** la corrida emite todo `COMUNES_A_LAS_TRES`, que pasa a llamarse «las
cuatro». Cada verificación con su variante:

| Verificación | Variante en la corrida |
|---|---|
| Presión de servicio | Por metro y en el modelo de D13-3 |
| Núcleo o área efectiva | Transversal y longitudinal |
| Df/B ≤ 5 (art. 23.1) | Con B el ancho de la corrida |
| Proporción (art. 23.3) | Al revés: exige L > 10B (D13-1) |
| Peralte mínimo | §15.7 si es armada; §22.7.4 (300 mm, menos los 50 de §22.4.8) si es simple |
| Flexión | Transversal en la sección de §15.4.2 / §22.7.5 b); longitudinal si D13-3 A |
| Cortante | Transversal, desde la misma sección |
| Volteo y deslizamiento | `engine.soil.stability`, sin duplicarlo |
| Campo de diseño (P12-9) y levantamiento (P12-6, TBD-C16) | Como en las demás tipologías |
| Anclaje del elemento soportado | Columnas de A y E, y espigas del muro si hay datos |

### D13-8 · Datos supuestos

El proyectista autorizó asumir los datos que falten (2026-11-05). Son **SUPUESTOS**: van
rotulados en la memoria y no se presentan como datos del estudio de suelos.

| Dato | Valor supuesto | Por qué hace falta |
|---|---|---|
| γ del relleno sobre la cimentación | 1,80 tonf/m³ (17,65 kN/m³) | Peso del relleno y qa neta |
| μ, fricción en la base (E.020 art. 22.2: dato del proyectista) | 0,50 | Deslizamiento; sin μ queda NO VERIFICADO |
| γ del concreto armado / ciclópeo | 2,40 / 2,30 tonf/m³ | Peso propio |
| f'c de la matriz del ciclópeo (D13-5 b) | 14 MPa (el mínimo de §22.10.1 a) | Si se acepta D13-5 b A |
| Sobrecarga sobre el terreno | 0 | Opcional (OV-2) |
| Perfil de suelo y zona sísmica | **Z4 y S2, supuestos por el proyectista** (2026-11-05) | Deciden si aplica E.030 art. 65.1: con S2 y qa = 0,245 MPa > 0,10 MPa, **no aplica** |

Valores aceptados por el proyectista el 2026-11-05 (§9).

---

## 5. Lo que queda fuera

- Placas irregulares y muros que no sean rectos en una dirección (decisión del 2026-11-05).
- La retícula general (parrilla) y la platea.
- Winkler (D13-3 C).
- El diseño del sobrecimiento y de la losa del primer piso, salvo como datos de D13-4 B.

## 6. Dependencias con pendientes abiertos

| Pendiente | Relación |
|---|---|
| P12-20 (congelamiento de la fase 12) | Independiente, pero conviene cerrarlo primero: la corrida nace con las verificaciones de la fase 12 |
| P12-14 a P12-19 (acero superior por levantamiento, TBD-C16) | **Afecta.** Los extremos de los muros despegan en SY con el modelo B y las zonas en tracción de la corrida rígida necesitan acero superior. Sin P12-6 A, esas corridas quedarán NO VERIFICADAS |
| Lindero (encargado a Codex) | Necesario para D13-4 |
| Lector del F2K y el Excel (sesión de planta) | Las reglas de signos ya están confirmadas. Faltan agrupar los nudos por línea de muro y asignar las columnas y la escalera |

## 7. Pedidos a la sesión de planta (después de cerrar las decisiones)

Se anotan en `docs/coordinacion_claude_codex_agente.md` cuando se aprueben:
1. **Derivación de elementos desde el F2K:**
   - líneas de muro (los nudos alineados de cada `LINE`/`BEAM`), con sus columnas y sus nudos
     de muro;
   - columnas sueltas;
   - apoyos sin sección, como la escalera.
2. **Clasificación** corrida / zapata bajo muro con el criterio de D13-1, sin decidirla en la
   planta: la decide el motor.
3. **Pórticos en X** para las vigas de conexión de D13-4 A.
4. **Material por elemento** (armado o ciclópeo) según D13-5 a.

## 8. Orden de implementación propuesto (tras las decisiones)

1. Elemento `MURO_ALBANILERIA` (D13-2), con sus pruebas, en las tipologías existentes.
2. Zapatas bajo muro corto (B, D y C) con la combinada o la aislada actuales, más un apoyo sin
   sección (D13-6).
3. Concreto simple y ciclópeo (D13-5) como material de la corrida y de la zapata bajo muro.
4. Tipología corrida, con el modelo longitudinal (D13-3) y las verificaciones de D13-7.
5. Conectada de doble lindero (D13-4 A).
6. API, interfaz, memoria y pedidos a la planta.

Cada paso cierra con pruebas, reconstrucción a mano y un diff contra lo congelado, que debe
quedar vacío: todo es aditivo.

## 9. Decisiones cerradas (2026-11-05)

El proyectista aprobó las recomendaciones sin cambios: «Apruebo tus recomendaciones de D13-1
a D13-8».

| Decisión | Queda así |
|---|---|
| D13-1 A | Cuarta tipología, **corrida**: cimentación continua de E.050 5.17 (L > 10B) bajo un muro recto en una dirección, con las columnas alineadas dentro de su huella. Con L ≤ 10B es FAIL por alcance: la resuelven las otras tipologías. En este edificio, A y E son corridas; B, D y C, zapatas bajo muro |
| D13-2 A | Tipo de elemento `MURO_ALBANILERIA`. **Cambia** la sección crítica de flexión, al punto medio entre el eje y la cara (E.060 §15.4.2, §22.7.5 b), y con ella la de cortante (§15.5.2), en las cuatro tipologías. COLUMNA y PLACA siguen solo rotulando (P12-1, I12-1) |
| D13-3 A | Modelo longitudinal de **cuerpo rígido declarado**: presión lineal a lo largo, con contacto unilateral si hace falta. La rigidez la DECLARA el proyectista; sin declaración, la corrida queda NO VERIFICADA. Corrida armada, con momento longitudinal del reparto. Sin Winkler |
| D13-4 A | **Vigas de conexión transversales** a lo largo de los pórticos en X, con conectada de **doble lindero**. Se equilibra **eje por eje**, tomando el tramo tributario de la corrida como zapata de cada extremo. Es hipótesis de modelación aceptada, no norma |
| D13-5 a A | Concreto simple o ciclópeo solo bajo muros de albañilería que no reciben columnas de pórtico; bajo columnas de pórtico, concreto armado (E.060 §22.2.3 c) |
| D13-5 b A | «100 kg/cm²» es el f'c de DISEÑO del ciclópeo (≤ 10 MPa, §22.10.2.3). El f'c de la MATRIZ se declara aparte y debe ser ≥ 14 MPa (§22.10.1 a); sin él, NO VERIFICADO |
| D13-5 c A | Flexión y cortante de concreto simple siempre verificados (§22.5.1, §22.5.4); §22.10.2.2 se rotula INFO |
| D13-6 A | Una zapata combinada para la escalera (125), el muro D y sus columnas (115, 116). La combinada admite un apoyo sin sección, que es carga y no punzona |
| D13-7 | La corrida emite todo `COMUNES_A_LAS_TRES` (que pasa a ser «las cuatro»), con las variantes de la tabla de D13-7 |
| D13-8 | γ del relleno 1,80 tonf/m³; μ = 0,50; γ del concreto armado 2,40 tonf/m³ y del ciclópeo 2,30 tonf/m³; matriz del ciclópeo de 14 MPa; sobrecarga 0. **Zona Z4 y perfil S2** (supuestos por el proyectista): E.030 art. 65.1 no aplica. Todo dato supuesto se rotula SUPUESTO en la memoria |

Siguen abiertos y condicionan la implementación:
- P12-20, el congelamiento de la fase 12;
- ~~P12-14 a P12-19, el acero superior por levantamiento~~: cerradas e implementadas el
  2026-11-05 (TBD-C16 cerrado en las tres tipologías). La corrida usará el mismo modelo.
