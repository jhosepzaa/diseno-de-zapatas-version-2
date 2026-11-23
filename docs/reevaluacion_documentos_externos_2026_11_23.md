# Reevaluación con los expedientes, después de las mejoras M1 a M10 (2026-11-23)

Mismos documentos y datos que `docs/evaluacion_documentos_externos_2026_11_23.md`: Pachitea Z-1 a Z-3 (expediente),
Aguilar P1 (memoria privada) y las cuatro corridas de Tablazo Norte (expediente). Guion y resultados completos en
`docs/analisis/reevaluacion_2026_11_23/` (`reevaluar.py`, `resultados.json`). El motor se usó por la API.

Qué se declaró ahora y antes no se podía:
- **Grado 60** del acero (M1) en todos los casos.
- **Ganchos de 90°** en la parrilla inferior (M5), lo que la planta supone cuando falta.
- El **armado del documento** como armado declarado (M7), cuando el documento lo da.
- En Tablazo, la **sección T** (M3), el paso automático **corrida → combinada** (M2) y **Winkler** (M4).

Unidades del documento: t, t·m, kg/cm². Admisible BRUTA (la σt del estudio), salvo que se diga otra cosa.

## 1. Resumen

| Aspecto | Antes | Ahora | Documento | Lectura |
|---|---|---|---|---|
| Demandas de la aislada (Mu, punzonamiento, cortante) | Iguales al documento | Iguales; y ahora por metro, como el documento | — | Coinciden |
| Acero mínimo de la aislada | 10,0 cm²/m (ρ 0,0020·b·h) | **9,0 cm²/m** (ρ 0,0018·b·h, Grado 60) | 7,2 cm²/m (0,0018·b·**d**) | Queda solo la diferencia h frente a d (25 %), que es del documento |
| Armado del documento (1/2" @ 0,15) | No se podía verificar | Z-2 cumple; **Z-1 no cumple en Y** (15,48 < 15,75 cm²); **Z-3 no cumple** (11,61 < 11,70 cm²) | Lo adopta | Falta acero mínimo por usar d en vez de h |
| Desarrollo en Pachitea | Z-2 y Z-3 fallaban con barra recta | Cumplen con el gancho de 90° supuesto | No lo verifica | Resuelto por M5 |
| Volumen buscado, Pachitea | Z-1 1,33 · Z-2 1,36 · Z-3 0,90 m³ | Z-1 1,33 · Z-2 1,36 · **Z-3 0,69 m³** | 1,44 · 1,47 · 0,85 m³ | El motor sigue por debajo del documento porque cuenta el peso y elige h = 0,40 |
| Corrida B01 C-C | Sin solución como corrida; la combinada hubo que correrla aparte | **Pasa sola a combinada**: 21,2 × 2,50 × 0,55 m, 29,15 m³ | 29,2 m³ (T) | Resuelto por M2 (y un defecto corregido, §4) |
| Momento longitudinal de Tablazo | Rígido: 4,6 a 7,7 veces el del documento | Rígido igual; **con Winkler, 2,1 a 2,7 veces** | 15 a 22 t·m | Winkler acerca el método; la diferencia restante es del método del documento |
| Acero longitudinal de la T | Sin T | T: 18 a 34 cm² arriba | 3 ∅3/4" (8,55 cm²) | El documento queda por debajo del mínimo (§3.3) |
| Volumen de las corridas con T (búsqueda) | Rect.: 29,1 · 17,2 · 16,9 · 22,9 m³ | **T: 24,7 · 25,0 · sin solución · 23,9 m³** | 29,2 · 26,7 · 26,7 · 29,2 | La T ahorra concreto donde manda el momento (B01 C-C, B02 C-C) |

## 2. Zapatas aisladas

### 2.1 Pachitea (σt = 1,41 kg/cm², Df = 1,80 m, s/c 0,50 t/m², Grado 60 y gancho de 90° declarados)

| Zapata | Documento | Motor con la pieza del documento | Armado del documento verificado (M7) | Motor buscando |
|---|---|---|---|---|
| Z-1 1,75 × 1,65 × 0,50 | 1/2" @ 0,15 | qmax 15,64 > 14,10 t/m² (no cabe). Mu 3,44 t·m/m (= documento). As mín. 9,0 cm²/m → 1/2" @ 0,125 | X cumple (9,38 ≥ 9,0 cm²/m); **Y no** (15,48 < 15,75 cm²) | 1,55 × 2,15 × 0,40; 1,33 m³ (doc 1,44); 3/8" @ 0,10 |
| Z-2 2,10 × 1,40 × 0,50 | 1/2" @ 0,15 | qmax 15,70 > 14,10. Mu 2,40 / 2,18 t·m/m | **Cumple** en X e Y, con gancho | 2,35 × 1,45 × 0,40; 1,36 m³ (doc 1,47) |
| Z-3 1,30 × 1,30 × 0,50 | 1/2" @ 0,15 | qmax 14,28 > 14,10. Mu 1,28 / 1,62 t·m/m | **No cumple** en X ni Y (9 barras, 11,61 < 0,0018·130·50 = 11,70 cm²) | **1,15 × 1,50 × 0,40; 0,69 m³** (doc 0,85; antes 0,90) |

Para leer el armado y los momentos sobre la pieza del documento, que no pasa la presión, se repitió la verificación con
la admisible desactivada (solo para esa lectura; rotulado en el guion).

- **Lo que coincide:** momentos por metro (M8), punzonamiento y cortante, igual que en la evaluación anterior.
- **Lo que cambió con las mejoras:**
  - Grado 60: el mínimo pasa de 10,0 a 9,0 cm²/m.
  - Gancho de 90°: el desarrollo de Z-2 y Z-3 ya cumple.
  - Z-3 encuentra una planta más pequeña (0,69 a 0,70 m³). Cualquiera de las dos mejoras basta por separado: el
    Grado 60 baja el mínimo y el gancho deja desarrollar con menos vuelo.
- **Lo que sigue distinto, y por qué:**
  - **Presión.** El documento no suma el peso de la zapata ni el del relleno. La memoria del motor ahora lo desglosa
    (M10): en Z-1, P/A = 11,60, zapata 1,20, relleno 2,34 y s/c 0,50 t/m², que suman 15,64 t/m².
  - **Acero mínimo con d en vez de h.** Es lo que hace que el 1/2" @ 0,15 del documento no alcance en Z-1 (Y) ni en Z-3.
    E.060 §9.7.2 habla de la sección total.

### 2.2 Aguilar P1 (qa = 60 t/m², 4,10 × 2,80 × 1,00 m)

- **Presión y demandas: iguales a la evaluación anterior.** Presión 42,06 t/m²; Mu 36,6 t·m/m en el voladizo corto y
  93,8 t·m/m en el largo.
- **Con Grado 60:** el mínimo baja de 20,0 a 18,0 cm²/m y el armado en X pasa de 3/4" @ 0,125 a 5/8" @ 0,10. La
  memoria da 17,30 cm²/m, ahora a 4 % del mínimo del motor; antes, a 16 %.
- **Sigue la diferencia de fondo:** la memoria diseña una sola dirección y el motor muestra que la larga pide unas 2,5
  veces su acero.
- **Búsqueda:** sin cambio en la geometría, 2,45 × 3,25 × 0,90 m, 7,17 m³ frente a 11,48 m³.

## 3. Tablazo Norte (cuatro corridas, admisible BRUTA del estudio, Grado 60, ganchos de 90°)

### 3.1 Corrida rectangular con el paso automático a combinada (M2)

| Eje | Antes | Ahora | Documento (T) |
|---|---|---|---|
| B01 C-C | Sin solución como corrida; combinada corrida aparte: 21,18 × 2,50 × 0,55, 29,1 m³ | **Combinada automática**: 21,2 × 2,50 × 0,55, 29,15 m³ (`designed_as = combinada`) | B 2,00; 29,2 m³ |
| B01 (2.º) | Corrida 21,18 × 1,80 × 0,45, 17,2 m³ | Corrida 21,18 × 1,80 × 0,55, 21,0 m³ | B 1,80; 26,7 m³ |
| B02 A-A | Combinaciones del expediente: sin solución | Igual, y se prueba la combinada, que tampoco tiene solución (proporción) | B 1,80; 26,7 m³ |
| B02 C-C | Combinada corrida aparte: 21,18 × 2,40 × 0,45, 22,9 m³ | Con las combinaciones del programa: **combinada automática**, 21,2 × 2,25 × 0,55, 26,2 m³ | B 2,00; 29,2 m³ |

- **B01 (2.º) sube de 0,45 a 0,55 m.** Comprobado: con h = 0,45 m solo falla el anclaje de la columna (§15.7). En
  esta reevaluación las columnas llevan una barra vertical de 5/8" con gancho, un SUPUESTO del guion porque el
  expediente no la da. Antes, sin la barra, esa verificación quedaba NO VERIFICADA y no descartaba.
- **B02 A-A** sigue sin solución con las combinaciones del expediente, por el levantamiento de §21.12.2.4, como en la
  evaluación anterior.

### 3.2 Sección T (M3)

- **La T del expediente no es admisible tal cual.** Su alma de 0,30 m soporta columnas de 0,50 a 0,70 m de ancho; el
  motor exige que el alma cubra el elemento más ancho y rechaza la geometría.
- **La pieza más cercana admisible** es la T del expediente (ala de 0,60 m, h = 1,20 m) con alma de 0,70 m. Tampoco
  pasa la presión, porque el documento no suma los pesos.
- En la búsqueda libre de T (alma de 0,70 a 1,30 m, ala de 0,40 a 0,70 m):

| Eje | T del motor | Volumen | Rect. del motor | Documento |
|---|---|---|---|---|
| B01 C-C | Combinada en T: B 2,50, h 0,55, alma 1,10, ala 0,40 | **24,7 m³** | 29,15 m³ | 29,2 m³ |
| B01 (2.º) | Corrida en T: B 1,80, h 0,90, alma 0,70, ala 0,50 | 25,0 m³ | 21,0 m³ | 26,7 m³ |
| B02 A-A | Sin solución (levantamiento y proporción) | — | — | 26,7 m³ |
| B02 C-C | Combinada en T: B 2,40, h 0,55, alma 1,10, ala 0,40 | **23,9 m³** | 26,2 m³ | 29,2 m³ |

- **Dónde ahorra la T:** donde manda el momento longitudinal (B01 C-C y B02 C-C), entre 9 y 15 % de concreto frente
  a la losa rectangular y unos 18 % frente al documento.
- **Dónde no ahorra:** en B01 (2.º) la losa rectangular de 0,55 m ya basta y la T no la mejora en concreto. Sí la
  mejora en acero: 38 cm² arriba en lugar de 70.

### 3.3 Misma pieza, cuerpo rígido frente a Winkler (M4)

Pieza: la T del documento con alma de 0,70 m, admisible desactivada para leer los esfuerzos.

El estudio de suelos de Tablazo no da coeficiente de balasto. El «Cb = 9900 kg/m²» de su memoria es la capacidad
portante de 0,99 kg/cm² de una tabla desalineada. Se usaron **1,93 y 5,08 kg/cm³**, los k_s de otros dos estudios
revisados (Tumbes y Sayán): **SUPUESTO para un estudio de sensibilidad, no dato del proyecto**.

| Eje | Documento: M máx. | Rígido: M− / M+ | Winkler 1,93: M− / M+ | Winkler 5,08: M− / M+ | Acero arriba (rígido → Winkler) | Documento |
|---|---|---|---|---|---|---|
| B01 C-C | 19,9 t·m | 142,9 / 0,1 | **53,2 / 11,0** | 47,9 / 22,9 | 1" @ 0,10 (33,7 cm²) → 3/4" @ 0,10 (19,4) | 3 ∅3/4" (8,55 cm²) |
| B01 (2.º) | 15,3 | 117,6 / 0,4 | **5,8 / 37,7** | 12,0 / 33,0 | 27,7 → 18,0 cm² | 8,55 cm² |
| B02 A-A | 22,1 | sin solución (levantamiento, §21.12.2.4) | — | — | — | 8,55 cm² |
| B02 C-C | 21,8 | 99,3 / 0,1 | **21,6 / 47,5** | 20,8 / 44,8 | 23,3 → 19,4 cm² | 8,55 cm² |

- **Winkler acerca los momentos a los del documento:** el cuerpo rígido da de 4,6 a 7,7 veces el momento del
  documento; Winkler, de 2,1 a 2,7 veces. Cambia además el signo dominante: con la viga flexible el momento positivo
  bajo las columnas aparece y el negativo entre ellas baja. Es lo que el expediente modela con su viga continua.
- **Lo que sigue distinto es del método del documento,** no del motor:
  - la viga continua con presión uniforme no equilibra las cargas (reacciones 426 t frente a 380 t, §4.2 de la
    evaluación);
  - el documento no suma los pesos en la presión.
- **Acero longitudinal:** con Winkler, el motor queda en el mínimo (19,4 cm²) y el documento usa 8,55 cm².
  - El mínimo del motor sale de ρ de §9.7 y 0,0012 de §10.5.4 sobre el área bruta de la T.
  - El mínimo de viga de §10.5.2 en el alma da del mismo orden: 0,22·√f'c/fy·bw·d ≈ 18,9 cm².
  - El documento queda por debajo de los dos.
  - **Esta lectura del mínimo en la T fue una elección de implementación, no una decisión tuya: conviene
    confirmarla** (§5).
- **Presión:** con la admisible real, Winkler da picos de 11,6 a 16,7 t/m² bajo las columnas. Rige la mayor de las dos
  (M4-1).
- **Cortante del alma:** con 0,70 m de alma el concreto basta (Vs = 0) y se disponen estribos mínimos de 3/8" @ 0,23.
  El documento usa 1/2" con la misma distribución en los cuatro ejes (valores copiados, §4.4 de la evaluación).
- **Transversal:** el ala vuela 0,65 m desde un alma de 0,70 en lugar de 0,85 m desde una de 0,30. Por eso Mu baja a
  2,04 t·m/m (documento 3,64 con su alma). El acero transversal es 10,8 cm²/m (0,0018 × 0,60 m); el documento,
  9,95 cm²/m (5/8" @ 0,20).

## 4. Defecto encontrado y corregido en esta reevaluación

**Búsqueda automática de la combinada con más de 15 m entre elementos.**
- **Efecto:** el tope de búsqueda de 15 m se aplicaba aunque los elementos ya ocupen más. El rango de longitud quedaba
  invertido (21,2 > 15,0) y la petición fallaba. Ocurría también en la pasada fina. Lo hizo visible M2 en B01 C-C.
- **Corrección** (`engine/optimization/auto_search.py`): el tope nunca queda por debajo de lo que ocupan los elementos.
  Es heurística de búsqueda: no cambia cómo se verifica una geometría.
- **Prueba:** `tests/test_mejoras_evaluacion_externa.py::test_m2_la_busqueda_automatica_admite_combinadas_mas_largas_que_su_tope`.

## 5. Conclusiones

1. **Donde ambos usan el mismo modelo, el motor reproduce los documentos.** Es el caso de las demandas de la aislada:
   momentos por metro, punzonamiento y cortante.
2. **Las mejoras eliminaron las diferencias que eran del programa:**
   - el acero mínimo de más por el umbral de 4200 kg/cm²;
   - las barras rectas que no desarrollaban;
   - la corrida que no pasaba sola a combinada;
   - la falta de sección T y de análisis elástico;
   - la imposibilidad de verificar el armado de un documento.
3. **Las diferencias que quedan son del método o de errores de los documentos:**
   - presión sin pesos;
   - acero mínimo con d;
   - viga continua que no equilibra;
   - combinación 9-5 omitida;
   - valores copiados entre ejes;
   - alma más angosta que las columnas.
   El motor ahora las hace visibles: desglose de presión, armado declarado que no cumple, rótulos de M2.
4. **Pendiente de tu decisión: el acero mínimo longitudinal de la sección T.** Hoy se aplica ρ de §9.7 y 0,0012 de
   §10.5.4 sobre el área bruta de la T. La alternativa es el mínimo de viga de §10.5.2 en el alma. En Tablazo dan
   valores parecidos, pero es una lectura de la norma que no decidiste. Por ahora queda como está y lo marco aquí.
