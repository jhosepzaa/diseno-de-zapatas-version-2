# Fase 13 · paso 5 · Conectada de doble lindero (análisis, 2026-11-08)

**Decidido por el proyectista el 2026-11-08: L1 A, L2 A y L3 A.** L1 se aprobó sobre las ecuaciones
de §2, que resultaron no ser las del `CUERPO_RIGIDO` del motor (§2 bis). **Confirmada el mismo día con
el modelo A de §2 bis: el `CUERPO_RIGIDO` existente, generalizado. §2 queda como historial.**

Tipo de tarea: **análisis** (CLAUDE.md §17). **Nada de esto está implementado.** D13-4 A ya está
aprobada: vigas de conexión a lo largo de los pórticos en X, eje por eje, con el tramo tributario
de la corrida como zapata de cada extremo. Es hipótesis de modelación, no norma. Faltan tres
decisiones para implementarla.

## 1. Problema

Las líneas A y E están en el lindero, y la cimentación solo crece hacia adentro. Sin un mecanismo que
restituya el momento, la presión de contacto rechaza la corrida para cualquier ancho útil. Hoy la
conectada tiene una zapata de lindero y una interior concéntrica. En los ejes con viga de A a E
(6,90 m) los DOS extremos son excéntricos.

## 2. Modelo y ecuaciones (como se presentó; corregido en §2 bis)

Un eje del pórtico, con coordenada s medida desde el lindero izquierdo y fuerzas hacia arriba:

```text
P1 en a1 (junto al lindero izquierdo);  P2 en a2 (junto al derecho);  S_t = distancia entre linderos
x1 = B1/2;  x2 = S_t − B2/2;  S = x2 − x1
e1 = x1 − a1 > 0;  e2 = a2 − x2 > 0
```

Una viga rígida une las dos zapatas y las reacciones quedan centradas. Con el equilibrio vertical y
de momentos:

```text
R1 + R2 = P1 + P2
R1·x1 + R2·x2 = P1·a1 + P2·a2 + ΣM

ΔP = (P1·e1 − P2·e2 − ΣM)/S       R1 = P1 + ΔP       R2 = P2 − ΔP
M_viga ≈ P1·e1 en la cara izquierda;  P2·e2 en la derecha;  V_viga = ΔP
```

**Invariante:** con e2 = 0 da la conectada actual, ΔP = P1·e1/S, de modo que los casos congelados no
deben moverse. **Lectura física:** con cargas y anchos parecidos en A y E, ΔP ≈ 0: la viga no reparte
carga, y trabaja a momento casi constante.

## 2 bis. Corrección: §2 no es el `CUERPO_RIGIDO` del motor (2026-11-08)

Al leer `engine/analysis/connected_statics.py::_distribute_rigid_body` antes de implementar: el nombre
aprobado en L1 y las ecuaciones presentadas con él corresponden a dos modelos distintos.

| | A: `CUERPO_RIGIDO` del motor | B: reacciones centradas, lo escrito en §2 |
|---|---|---|
| Presión | Una sola recta p(s) = P/A + M_c·(s − x_c)/I sobre las dos huellas, como una sección | Uniforme bajo cada zapata, con un valor distinto en cada una |
| Resultante en cada zapata | Excéntrica: queda una excentricidad residual | Centrada |
| Cinemática | Un solo giro y un solo asiento (k_s se cancela, TBD-C2) | Un salto de presión exige asiento distinto sin giro: no es un cuerpo rígido |
| Despegue | Se detecta y rechaza como hoy | Solo si una reacción sale negativa |
| Con e2 = 0 | Es la conectada `CUERPO_RIGIDO` actual | Es la conectada **`ARTICULADO`** actual |

**El invariante de §2 estaba mal rotulado.** «Con e2 = 0 da la conectada actual, ΔP = P1·e1/S» es cierto
del `ARTICULADO`, no del `CUERPO_RIGIDO`, y L1 A rechaza precisamente el `ARTICULADO`. Medido con el motor,
en un caso de P1 = 279 kN a 0,155 m, P2 = 500 kN, S = 5,00 m, exterior 1,20 × 3,65 m e interior 2,00 × 2,00 m:

| Motor, mismo caso | R_ext | P_ext corregida | ΔP | Presiones |
|---|---|---|---|---|
| `ARTICULADO` | 306,26 kN | 306,26 kN | 27,26 kN = 279 × 0,445 / 4,555 | uniforme por hipótesis |
| `CUERPO_RIGIDO` | 459,32 kN (con W = 148,92) | 310,40 kN | 31,40 kN | 98,77 a 161,31 kPa |

La reconstrucción a mano (cerrada, sin llamar al motor) da los mismos 459,32 kN, 604,60 kN y 98,77–161,31 kPa.

**Diferencia entre A y B con doble lindero.** Cálculo a mano, orden de magnitud: tramo de 3,65 m, resultante
a 0,155 m de cada lindero, S_t = 7,21 m, Df = 1,70 m y peso de 20 kN/m³ (SUPUESTO, solo para comparar).

| Caso | Modelo | R1 (kN) | R2 (kN) | q (kPa) | M viga, cara 1 (kN·m) | M viga, cara 2 (kN·m) |
|---|---|---|---|---|---|---|
| Iguales, B = 1,20 m | A y B | 427,9 | 427,9 | 97,7 | 124,2 | 124,2 |
| 279 y 180 kN, B = 1,20 m | A | 434,5 | 322,3 | 71,0 a 101,8 | 118,0 | 86,3 |
| | B | 435,3 | 321,6 | 73,4 a 99,4 | 119,8 | 84,5 |
| 279 y 90 kN, B = 1,20 m | A | 440,5 | 226,3 | 46,8 a 105,4 | 112,3 | 51,9 |
| | B | 441,9 | 224,9 | 51,4 a 100,9 | 115,8 | 48,4 |
| Anchos 1,20 y 0,60 m | A | 442,0 | 339,4 | 95,8 a 157,5 | 120,2 | 44,1 |
| | B | 441,2 | 340,2 | 100,7 a 155,3 | 116,2 | 44,4 |

Con cargas y anchos iguales los dos modelos coinciden exactamente. Las líneas A y E de este edificio son casi
iguales (1574 y 1562 kN), de modo que en gravedad el resultado casi no depende de la elección. Sí importa en
el contrato: A no añade ecuaciones ni modelo, B sí.

**Recomendación: A.** Generaliza el modelo que el proyectista nombró, ya auditado y contrastado con el
problema 2 de CR2-93-134 (benchmark, no autoridad). Cambios previstos: la interior anclada a su lindero en
`footprints()`, el término `− P_int_corr·offset_int` en `M_int_corr` y la validación en `_sistema_coherente`.
Con la interior sin ancla ninguno actúa, lo que debe dar diff vacío contra los congelados.

## 3. Órdenes de magnitud (no es un diseño)

Con los datos de `docs/fase13_analisis_cimentacion_corrida.md` §2, en servicio y por eje de A: columna
de unos 180 kN a 0,20 m del lindero, muro de 27 kN/m a 0,075 m y separación de unos 3,65 m.

| Ancho B | Carga del tramo | a de la resultante | e | P·e | Presión |
|---|---|---|---|---|---|
| 0,60 m | 279 kN | 0,155 m | 0,145 m | 40 kN·m | 127 kPa |
| 1,20 m | 279 kN | 0,155 m | 0,445 m | 124 kN·m | 64 kPa |

La presión admisible es de 245 kPa: B lo gobiernan Df/B ≤ 5 (B ≥ 0,34 m), el desarrollo del acero
transversal y el momento que admita la viga, no la presión. Con B pequeño la viga trabaja poco.

Torsión de la corrida entre vigas: el muro está descentrado respecto de la corrida, y entre dos ejes la
corrida lleva ese par por torsión hasta las vigas. Con B = 1,20 m: m = 27 × 0,525 = 14 kN·m/m y
T ≈ 14 × 3,65/2 = 26 kN·m de servicio.

## 4. Decisiones

**L1 · Modelo de análisis.**
- **A (recomendada).** Solo `CUERPO_RIGIDO` con `EQUILIBRIO_EN_CIMENTACION`: las ecuaciones de §2. Con
  una rótula (`ARTICULADO`) y dos extremos excéntricos, los dos cuerpos libres no cierran con las
  reacciones centradas: sobran ecuaciones. `ARTICULADO` y `PAR_PURO` se rechazan por validación, como
  D1.
- **B.** Admitir también `ARTICULADO`, con momento no equilibrado en un extremo. Es otro modelo.

**L2 · Cómo se conectan la corrida y las vigas.** D13-4 A dice «eje por eje», pero la corrida también
se verifica a lo largo como un solo cuerpo (D13-3 A).
- **A (recomendada).** Las dos cosas, con el mismo ancho B por línea:
  - cada eje se resuelve con su tramo tributario (B × ℓ) como zapata: da ΔP y el momento de la viga;
  - la corrida entera recibe esos momentos como restitución: en su resultante,
    `M_t = Σ(M + P·offset) − Σ M_viga`. Con todas las vigas, la excentricidad transversal baja a la
    residual;
  - la corrida sigue dando la presión pico a lo largo y el acero.
- **B.** Solo eje por eje: la corrida no se verifica como resultante. Pierde el vuelco del muro en el
  sismo Y, que es la razón de D13-3 A.

**L3 · Torsión de la corrida entre vigas.** Hoy el motor no la calcula. E.060 §11.6.4.1 permite
despreciarla por debajo del umbral, `Tth` = la cuarta parte del torsor de agrietamiento, y el motor no
tiene diseño a torsión en zapatas.
- **A (recomendada).** Calcular Tu y compararlo con φ·Tth (§11.6.4.1): por debajo, PASS; por encima,
  NO VERIFICADO con un TBD nuevo, porque no hay diseño a torsión. Nunca FAIL: no es un incumplimiento
  demostrado.
- **B.** Implementar además el diseño a torsión (§11.6). Más trabajo, y refuerzo de torsión en una
  corrida.
- **C.** No verificarla y declararlo como hipótesis. Dejaría un efecto real sin mirar.

## 4 bis. Decisiones que aparecieron al implementar (2026-11-08)

Un ensayo con 6 columnas de 180 kN, muro de 27 kN/m y 18,25 m de largo, rechazaba las 625 geometrías
por una sola causa. Se consultó con la evidencia:

**L4 A · Mínimo de §21.12.2.4 sin momento negativo: no exigir desarrollo.** Con muro de 15 cm al ras del
lindero hay 7,5 cm disponibles frente a 72 cm en barra recta, y §12.5.1 pide al menos 15 cm con gancho.
§15.6.2 dice «La tracción o compresión calculadas» y §12.1.1, «La tracción o compresión calculada», y sin
momento negativo no hay ninguna. **Lectura adoptada por el proyectista**, en las tres tipologías, con diff
vacío en los tres congelamientos. Con momento negativo se sigue exigiendo.

**L5 A · Desarrollo inferior transversal hacia el lado del muro: declarable.** §15.6.2 exige desarrollar «a
cada lado». Antes la corrida solo miraba hacia el voladizo. Ahora calcula el otro lado, a través del muro
y barra recta. Si no alcanza queda NO VERIFICADO sin `open_tbd`, y `wall_side_anchorage_declared` lo deja
en INFO bajo responsabilidad del proyectista: el motor no comprueba el detalle.

Con la regla de L4 A, el ensayo da 16 alternativas. Quedan NO VERIFICADAS por L5 A y por el punzonamiento
de las columnas extremas, que en ese ensayo quedan en tracción con 0,9 CM − S: es el cuerpo libre local de H2.

**L6 A · Carga vertical de cada eje: la reacción de la corrida sobre su tramo.** Con los datos reales, el sismo
Y levantaba los tramos extremos si cada uno se miraba solo. En el eje 1 de A, con 0,9 CM − S: 0,9·(138 + 106)
− (222 + 67) ≈ −69 kN. La recta despegaba y se rechazaban las geometrías evaluadas, y D13-3 A dice que ese
vuelco lo resuelve la continuidad del muro. Ahora la carga del eje es la reacción del contacto a lo largo, sin
excentricidad transversal, menos el peso del tramo. El momento sobre el eje de la corrida sigue siendo el de
sus cargas. Una sola pasada, sin iterar con lo que la viga devuelve: es hipótesis declarada.

Con despegue a lo largo, esa reacción no es lineal en los casos. La diferencia con las cargas directas va en una
componente propia, `REPARTO`, que ni estabiliza ni se reduce con el sismo.

## 4 ter. Ensayo con los datos reales (2026-11-08)

Líneas A y E de `D:/zapata-codex/proyectos/Edificio-4-niveles/proyecto-importado.zapata.json`, con las
combinaciones E.060/E.030 del programa. **Esto es un ensayo, no un diseño.** Son SUPUESTOS de este ensayo, no
datos del proyecto:
- viga de 0,35 × 0,70 m (d = 0,62 m);
- zapatas concéntricas de 2,00 × 2,00 × 0,60 m en 79, 84, 89 y 94;
- ganchos de 90° en esas zapatas y en la barra superior de la corrida;
- rigidez (§15.2.6) y detalle de anclaje (L5 A) declarados.

Barrido: 8 anchos por línea (0,40 a 1,80 m) y 16 parejas de peraltes (0,60 a 0,90 m), unos 4 minutos.

| FS al deslizamiento | Sistemas | DESPEGUE en algún eje | Otro FAIL | Aceptadas |
|---|---|---|---|---|
| 1,50, adoptado por el programa | 1024 | 958 | 66, todos con deslizamiento | 0 |
| 1,25, E.020 art. 22.1, declarado | 1020 | 958 | 61 | 1 |

La aceptada, DL-001: B = 1,00 m y h = 0,80 m en las dos líneas, unos 44,9 m³, **NO VERIFICADA**. Las ocho vigas y
las cuatro zapatas salen conformes (Mu⁻ de 141 a 201 kN·m). Queda sin verificar:

- **Torsión (TBD-C17):** Tu = 98 kN·m en U2 +SY frente a φ·Tth = 56,9 kN·m, en las dos corridas.
- **Punzonamiento de las columnas extremas** 56, 6, 61 y 11: en U3 ±SY la columna está en tracción y el cuerpo
  libre local de H2 no queda demostrado.

Observaciones:
- El deslizamiento lo gobierna S2 +SY: H ≈ 680 kN a lo largo del muro. El FS depende mucho del peso de la corrida,
  y el ancho no puede crecer sin que despegue el eje 1.
- El despegue del eje 1 (tramo corto, de 2,33 m, con poca reacción) es sensible a las dimensiones de la zapata
  concéntrica, que aquí son supuestas: conviene buscarlas, no declararlas.
- Las vigas de los ejes 3 a 6 pasan bajo las columnas interiores de esos mismos ejes (106 y 116 en y = 7,90; 71 en
  10,25; 66 en 14,10; 96 en 18,25). El modelo no lo mira: **falta comprobar la interferencia** con sus zapatas.

## 4 quater. Corrección del reparto y decisiones del cierre (2026-11-08)

**Decisiones:** FS al deslizamiento de 1,25 declarado para este proyecto (E.020 art. 22.1); integrar en `main`
(hecho, `c5a6c76`); L7, implementar §11.6 con análisis previo; L8, revisar y avisar los cruces.

**Defecto mío, corregido después de esas decisiones.** Un segmento de muro cae justo en el punto medio entre dos
vigas, porque el importador lo reduce a su centro, y `tributary_tramos` lo daba entero a un tramo. Eso doblaba el
par de ese lado: **Tu bajó de 98 a 49 kN·m**, con φ·Tth = 56,9 kN·m (B = 1,00 m, h = 0,80 m). Ahora se reparte por
mitades. **L7 se aprobó sobre el número inflado**, de modo que queda en consulta.

Barrido real después de la corrección, con FS de 1,25 y los mismos supuestos de §4 ter: 990 sistemas evaluados de
1024, 624 con despegue en algún eje, 353 con otro FAIL y **13 aceptadas**.

| Alternativa | B (A / E) | h (A / E) | Volumen | Estado |
|---|---|---|---|---|
| DL-001 | 1,00 / 1,00 m | 0,90 / 0,80 m | 46,8 m³ | NO VERIFICADA |
| DL-002 | 1,20 / 1,00 m | 0,80 / 0,80 m | 47,6 m³ | NO VERIFICADA |
| DL-006 | 1,40 / 1,00 m | 0,80 / 0,80 m | 50,3 m³ | NO VERIFICADA |

Estas tres quedan sin verificar solo por el punzonamiento de las columnas extremas 56, 6, 61 y 11, sin TBD abierto.
Con B = 1,00 m y h = 0,80 m en las dos líneas el deslizamiento da FS = 1,247, justo por debajo de 1,25.

**L8 implementada:** `BeamTie.crossings`, entrada `beam_crossing`. El motor no conoce los demás elementos del
proyecto: se los declara la petición. Este barrido no los declara. Con ellos, las vigas de los ejes 3 a 6 quedarían
NO VERIFICADAS por los cruces indicados en §4 ter.

**L7, revisada por el proyectista:** §11.6 queda aplazado. TBD-C17 sigue vigente por encima del umbral.

**L9 (declarable):** punzonamiento con la columna en tracción, `tension_punching_declared` por elemento, en las tres
tipologías. Sin declarar, NO VERIFICADO; declarado, INFO, sin cálculo ni cambio de números. Diff vacío en los
congelamientos. No levanta un FAIL.

**Zapatas concéntricas buscadas.** Sin dimensiones, para cada corrida se toma la cuadrada de menor volumen cuyo eje no
despegue y que no falle. Es heurística de búsqueda, declarada en la nota. El barrido filtra antes el despegue, sin las
composiciones, guarda cada zapata por (viga, ancho y peralte de su corrida) y deja de resolver la segunda corrida si la
primera ya falla: mismas 13 aceptadas, 737 descartadas y 240 sin plantear con y sin esa optimización.

Ensayo real con todo esto (FS 1,25, L9 declarado en las columnas, y los demás supuestos de §4 ter): 13 aceptadas.

| Alternativa | B (A / E) | h (A / E) | Volumen | Estado |
|---|---|---|---|---|
| DL-001 | 1,00 / 1,00 m | 0,80 / 0,80 m | 41,6 m³ | CONFORME |
| DL-002 | 1,20 / 1,00 m | 0,80 / 0,80 m | 44,3 m³ | CONFORME |
| DL-006 | 1,40 / 1,00 m | 0,80 / 0,80 m | 47,0 m³ | CONFORME |

**Ese CONFORME tiene condiciones:** descansa en las declaraciones de §15.2.6, L5 A y L9, y en supuestos del ensayo
(sección de viga, ganchos), y este barrido no declara los cruces de L8. Declarándolos, las vigas de los ejes 3 a 6
quedan NO VERIFICADAS. **No es un diseño aprobado.**

**Pantalla:** `ui/src/components/DobleLindero.tsx`, en Proyecto en planta → Doble lindero. Abre la petición de un archivo
JSON y presenta la respuesta: no edita datos ni calcula. Falta que la planta derive esa petición.

## 5. Implementación prevista (tras las decisiones)

1. `ConnectedElement.anchor` también en la interior y el modelo que resulte de §2 bis, con la interior
   sin ancla idéntica bit a bit a lo actual: diff vacío contra los congelados.
2. `strip.beam_restoring`: momentos de las vigas para la resultante de la corrida.
3. Orquestación por par de líneas (A y E): ancho común por línea, en el motor.
4. Verificación de torsión según L3.
5. API, memoria, pantalla y contrato a la planta.

**Estado:** hechos del 1 al 5, con la pantalla de solo lectura de datos. Los ejes 1 y 2, de una corrida a una columna
interior, los resuelve `BeamTie.far_footing` en el mismo sistema, porque su tramo también restituye el momento de la
corrida. **Sin hacer:** que la planta derive la petición, con sus cruces.
