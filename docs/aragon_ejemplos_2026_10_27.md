# Ejemplos de Aragón CR2 en las tres tipologías · contraste con el motor · 2026-10-27

Pedido del proyectista (2026-10-27):
- cargar los datos de los apuntes de Aragón como ejemplo de la aislada, la combinada y la
  conectada;
- poner las unidades por defecto en las de los apuntes;
- correr los ejemplos y evaluar si alguna propuesta del motor coincide con la respuesta del
  libro.

Aragón es **benchmark, no autoridad** (CLAUDE.md §1): las diferencias se documentan y el motor
no se fuerza para coincidir.

Script reproducible: `docs/analisis/aragon_ejemplos/generar_y_evaluar.py`. Resultado completo:
`docs/analisis/aragon_ejemplos/resultado.json`.

## 1. Lo que se cargó

**Unidades por defecto** de las cuatro pantallas: tonf, tonf·m, kgf/cm² (presión y
resistencia), m y tonf/m³. Es preferencia de entrada y presentación; el motor sigue en SI
(§9 bis).

| Tipología | Datos de los apuntes | Proyecto guardado |
|---|---|---|
| Aislada §3.4.1 | Columna 45 × 45; CM P 100, Mx 8; CV P 60, Mx 5; SX P ±15, Mx ±65; SY P ±10, My ±50 (sismo en condición **última**); σadm 2,2 kg/cm² a Df = 1,0 m | `proyectos/Aragon-CR2-3.4.1-aislada.zapata.json` |
| Combinada §3.5 | Columnas 50 × 50 a 5,00 m, C1 al ras del lindero (borde a 0,25 m del eje); C1: CM P 80, M 6; CV P 30, M 2,5; CS P −10, M 50 · C2: CM P 160, M −2; CV P 60, M −0,5; CS P 10, M 70 (sismo en **servicio**); σadm 1,5 kg/cm² a Df = 1,50 m | `proyectos/Aragon-CR2-3.5-combinada.zapata.json` |
| Conectada §3.6 problema 1 | Columnas 50 × 50 a 6,00 m, la exterior en lindero; exterior CM P 60, M 4; CV P 25, M 1,5; CS Ms 90 (servicio); interior CM 120, CV 50; σadm 1,8 kg/cm²; viga 35 × 120 | `proyectos/Aragon-CR2-problema-1-conectada.zapata.json` |

Comunes a los tres:
- f'c 210 y fy 4200 kgf/cm²; concreto 2,4 y suelo 1,8 tonf/m³;
- presión **bruta**;
- **+30 % de σadm con sismo** (E.060 §15.2.4), como hacen los apuntes;
- modo de cargas por tipo.

Supuestos que no salen de los apuntes, y quedan dichos en las notas del suelo:
1. **Sismo en servicio → resistencia ×1,25.** Reproduce exactamente E.060 §9.2.3:
   - (9-4a) 1,25 (CM + CV ± CS) equivale a (9-4) con CS_res = 1,25·CS;
   - (9-4b) 0,9 CM ± 1,25 CS equivale a (9-5);
   - en el suelo, 0,8·CS_res devuelve el CS de servicio.

   **Comprobado:** la misma geometría da resultados idénticos en el modo por casos, con el
   sismo en servicio y (9-4a)/(9-4b).
2. **Df = 0,80 m en la conectada:** el problema 1 no da Df. Es el mínimo de E.050 art. 26.2.
3. **Declaraciones sin valor por defecto** (§13), que se dejan sin declarar en la pantalla y
   en los archivos:
   - en la combinada, la exposición de la cara superior;
   - en la conectada, el modelo, el reparto del par, el apoyo y el peso propio de la viga.

   Para el contraste se usaron:
   - combinada: «enterrada, barras ≥ 3/4"» (50 mm);
   - conectada: ARTICULADO (el del libro), EQUILIBRIO_EN_CIMENTACION, SIN_APOYO y
     DESPRECIADO.
4. **Rango manual en la conectada**, alrededor de la geometría del libro, con el mismo peralte
   en las dos zapatas. Ver AR-3.

## 2. Resultado del contraste

| Tipología | Libro | ¿La geometría del libro pasa en el motor? | Recomendada por el motor |
|---|---|---|---|
| Aislada | 3,40 × 3,40 × 0,60 m (6,94 m³); As X 60 cm², As Y 51,7 cm² | **No**: falla punzonamiento | **3,90 × 2,70 × 0,65 m (6,85 m³), CONFORME**; As requerido X 58,4 cm², Y 33,4 cm². 354 aceptadas, todas CONFORMES |
| Combinada | 7,20 × 3,80 × 0,80 m | **No**: presión (200,4 > 191,2 kPa) y punzonamiento en C1 | **7,20 × 4,10 × 0,90 m, CONFORME**. 58 aceptadas, todas CONFORMES |
| Conectada P1 | exterior 1,40 × 3,70 × 0,60; interior 3,20 × 3,20 × 0,60 m | **No**: presión y punzonamiento en Z1 (con EQUILIBRIO y con PAR_PURO) | **exterior 1,60 × 3,60 × 0,70; interior 3,60 × 2,80 × 0,70 m**, NO VERIFICADA solo por TBD-C1. 445 aceptadas. Una de ellas tiene la interior del libro, 3,20 × 3,20 |

Ninguna geometría del libro pasa tal cual, pero el motor sí propone geometrías del mismo orden:
- **Aislada:** 5 cm más de canto que el libro. 3,40 × 3,40 × 0,65 m es CONFORME. La
  recomendada usa algo menos de concreto que el libro porque alarga la zapata en la dirección
  del momento grande.
- **Combinada:** misma longitud, 0,30 m más de ancho y 0,10 m más de canto.
- **Conectada:** zapata exterior parecida y la interior en el mismo orden de tamaño.

### 2.1 Por qué la geometría del libro no pasa

Son diferencias de **método**, ya documentadas en los contrastes previos, no defectos del motor:

| Diferencia | Efecto |
|---|---|
| El libro toma el peso propio como **solo concreto** y omite el **relleno** sobre la zapata | Con presión **bruta** el relleno pesa sobre el suelo. Es lo que tumba la presión de la combinada (3,80 m) y de la zapata de lindero de la conectada |
| El libro **no verifica la transferencia de momento** en punzonamiento (E.060 §11.12.7) | Es lo que tumba el punzonamiento en los dos casos medidos. **Aislada 3,40 × 3,40 × 0,60:** razón 1,19 en U2 +SX (Mx = 1,25·13 + 65 = 81,25 tonf·m); solo con el cortante directo daría 0,80, y d = 0,501 m es prácticamente el 0,50 del libro. **Combinada, C1 de borde:** razón 1,41 en U2 −SX, con M ≈ 52 tonf·m |
| El libro no evalúa 0,9 CM ± 1,25 CS (9-4b) | En la conectada P2, la geometría del libro **despega** en U5 (σmin = −14,6 kPa) |
| En la conectada, el libro reparte el par con su propio procedimiento (par puro); con EQUILIBRIO_EN_CIMENTACION la reacción de la zapata de lindero es mayor | Con PAR_PURO la terna sigue fallando por presión y punzonamiento, y además queda NO VERIFICADA por TBD-C11 |

## 3. Hallazgos

| # | Hallazgo | Evidencia | Severidad | Estado |
|---|---|---|---|---|
| AR-1 | **La búsqueda de h de la aislada se cortaba antes de la solución.** La poda «la presión ya excede qadm» comparaba el qmax bruto con el qadm declarado, sin el +30 % de §15.2.4 ni la base neta | 3,40 × 3,40 se cortaba en h = 0,50 m y con h = 0,65 m es CONFORME. Con el ejemplo, las aceptadas pasan de 302 a 354 y la recomendada, de 9,33 a 6,85 m³ | **alta** (perdía soluciones y agrandaba la recomendada; no podía aprobar nada inseguro) | **Corregido**: la poda usa el estado de la verificación de presión del propio candidato. `tests/test_poda_presion_peralte.py`, y una mutación que revierte la corrección la detecta. Congelamientos sin cambios |
| AR-2 | La malla automática de la aislada va de 1,70 a 6,50 m con paso 0,20: solo décimas impares, y **3,40 m no se evalúa nunca** | Nota del rango del propio motor | baja (heurística; con el paso de 0,20 la solución vecina aparece) | Sin cambio. Se puede pedir el rango a mano |
| AR-3 | **La búsqueda automática de la conectada no encuentra ninguna terna en el problema 1**, aunque las hay | Pasada gruesa de 1 m en 1 m; sin aceptadas «no se refinó». Con rango manual cada 0,20 m: 445 aceptadas | **media** (el usuario ve «ninguna alternativa» cuando sí existen) | **Corregido el 2026-10-29 (opción A)**: si la gruesa no encuentra nada, se repite con la malla corrida medio paso antes de rendirse. Ver §3.1 |

Propuesta para AR-3, una heurística de búsqueda que no toca ninguna verificación: cuando la
pasada gruesa no encuentra aceptadas, repetirla con el paso fino siguiente de la escala antes
de rendirse. Otra opción es refinar alrededor de la terna que falló «por menos».

### 3.1 Corrección de AR-3 (2026-10-29)

El proyectista aprobó la opción A: repetir la búsqueda antes de rendirse.

**Lo implementado** (`engine/optimization/auto_search.py::shift_half_step`):
- La segunda pasada usa **la misma malla corrida medio paso** en cada eje, peralte incluido, y
  sin salir del rango estimado.
- La malla siguiente de la escala (0,50 m) habría multiplicado por once las ternas del
  problema 1: 42 525 frente a 3 840. La malla corrida cuesta lo mismo que la gruesa, que es el
  costo con que se presentó la opción A.

**Efecto:**
- Solo cambia la búsqueda cuando la gruesa da cero aceptadas. Todo caso que ya encontraba
  alternativas da el mismo resultado: la batería completa pasa, congelamientos incluidos.
- Ninguna verificación cambia.

**Problema 1 en automático:**
- antes: 0 aceptadas en 19 s;
- ahora: 230 aceptadas en unos 80 s. La recomendada es exterior 1,50 × 4,00 × 0,70 e interior
  3,50 × 3,00 × 0,70 m, NO VERIFICADA solo por TBD-C1.

El rango manual alrededor del libro sigue dando una algo menor (1,60 × 3,60 y 3,60 × 2,80):
la búsqueda automática es heurística, y la óptima lo es dentro de lo explorado.

Pruebas en `tests/test_busqueda_conectada_medio_paso.py`, con reconstrucción a mano de la malla
corrida, el caso de Aragón y una mutación que la anula y que la prueba detecta.

## 4. Cómo revisarlo a mano

1. Abrir http://localhost:8000 y recargar. Si el navegador guardó datos anteriores, pulsar
   «Cargar ejemplo» en cada tarjeta.
2. **Aislada:** pulsar «Generar alternativas».
3. **Combinada:** declarar la exposición de la cara superior y pulsar «Calcular».
4. **Conectada:**
   - declarar modelo, reparto del par, apoyo y peso propio de la viga;
   - pulsar «Calcular» (≈ 30 s).
5. También pueden abrirse los archivos de `proyectos/Aragon-CR2-*.zapata.json`.
