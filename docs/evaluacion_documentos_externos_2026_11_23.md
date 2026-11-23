# Evaluación del motor con documentos externos · 2026-11-23

Pedido del proyectista: trabajar con dos expedientes técnicos y dos memorias de cálculo de proyectos privados, comparar
sus resultados (dimensiones, presiones, momentos, acero y su distribución) con los del motor y proponer mejoras, **sin
modificar el programa**. Es una evaluación general: ningún resultado de este documento cambia el motor ni sus baselines.

Datos extraídos, scripts y salidas del motor: `docs/analisis/evaluacion_externa_2026_11_23/`.

## 1. Resumen

1. **El motor reproduce bien las demandas estructurales cuando el problema es el mismo.** En las zapatas aisladas de
   Pachitea, con la geometría del expediente, coinciden:
   - la flexión: 3,44 t·m/m en los dos;
   - el punzonamiento: Vu = 38,17 t en el expediente y 37,99 t en el motor;
   - el cortante: 6,54 t frente a 6,37 t (la diferencia viene de d = 0,40 m frente a 0,406 m).
   En la corrida de Tablazo, el momento longitudinal del motor (142,89 t·m) se **reconstruyó a mano** con la misma estática
   de cuerpo rígido y coincide al centésimo.
2. **Las diferencias grandes no vienen de errores del motor.** Vienen de tres fuentes:
   - **errores o inconsistencias de los propios documentos** (§6.1): presión sin el peso de zapata y relleno, acero
     mínimo sobre d en vez de h, valores copiados de un eje a otro, datos de la columna que no cierran, combinación 9-5
     omitida;
   - **diferencias de método** (§6.2): viga continua invertida con coeficientes frente a estática de cuerpo rígido, y
     ACI 318-19 frente a la E.060 designada;
   - **limitaciones del motor** (§6.3): sin sección T invertida, la corrida no pasa sola a combinada, y la conversión de
     4200 kgf/cm² deja el fy por debajo del umbral de 420 MPa.
3. **Las geometrías de los dos expedientes no cumplen la presión admisible bruta** cuando se suman el peso de la zapata
   y el del relleno:
   - Pachitea: 15,6 t/m² frente a 14,1 t/m²;
   - Tablazo: 11,7 t/m² frente a 9,9 t/m².
   Los expedientes comparan P/A con la admisible sin descontar esos pesos. El motor lo hace bien. **Hay que confirmar
   con el proyectista que la admisible de un EMS es bruta.**
4. **Momentos longitudinales de la corrida: el motor da de 3 a 7 veces los del expediente.** El expediente supone las
   columnas como apoyos fijos y una presión uniforme igual a la máxima (σu = 10,07 t/m² en todo el largo). Con eso, las
   reacciones que supone no coinciden con las cargas de las columnas: 426 t frente a 380 t en total, con diferencias de
   −11 a +17 t por columna. El motor, por estática, cumple el equilibrio. Cuál de los dos describe mejor la viga real
   depende de su rigidez: es la pregunta de E.060 §15.2.6, que hoy responde el proyectista.

## 2. Documentos elegidos

| Tipo | Documento | Por qué | Contenido útil |
|---|---|---|---|
| Expediente 1 | **Rehabilitación de la I.E.I. N.° 723, Tablazo Norte** (La Unión, Piura, 2022), [gob.pe](https://cdn.www.gob.pe/uploads/document/file/3165758/Exp.%20Tec.%20Tablazo%20Norte%20-%20Firmado.pdf), 977 págs. | Diseño completo de 4 cimentaciones corridas en T invertida, con las cargas de ETABS por caso | qadm, hf, γ, perfil y zona sísmica (EMS); PD, PL y PS con MD, ML y MS en las dos direcciones, por columna; presiones, momentos, acero longitudinal y transversal, estribos |
| Expediente 2 | **Estadio municipal de Cebada Loma** (Chaglla, Pachitea, Huánuco, 2021), memoria de cálculo en [SlideShare](https://www.slideshare.net/slideshow/memoria-de-calculo-estructuraldocx/256096068) | Zapatas aisladas con todos los pasos escritos | σt, hf, γs, γc, s/c, P de servicio y Pu, sección de columna, B × L × h, punzonamiento, cortante, Mu, As y distribución |
| Memoria privada 1 | **Edificio multifamiliar Aguilar** (MEGA Ingenieros, Magdalena del Mar, 2024, Ing. CIP 177450), [PDF](https://capacasociados.com/wp-content/uploads/2025/06/4.-MEMORIA-DE-ESTRUCTURAS.pdf) | La única memoria privada encontrada con la verificación numérica de una zapata escrita | qadm, B × L × h, Pu, esfuerzos últimos por tipo de carga, punzonamiento, Mu, As y cortante |
| Memoria privada 2 | **No conseguida** | Ver §2.1 | — |

### 2.1 Documentos revisados y descartados

| Documento | Motivo |
|---|---|
| IE N.° 003 Jorge Guimac Bonifaz (Gob. Regional de Tumbes) | La cimentación se diseña en SAFE y sus resultados son imágenes: no hay cargas por columna en texto |
| I.E. San José de Tiwinza (Municipalidad de Sayán, gob.pe, dos memorias) | SAFE; cargas e isovalores en imágenes |
| I.E. N.° 86370 (Huari) | El cálculo de zapata es un ejemplo de libro (PD = 180 t), no el del proyecto |
| Residencial Kora, Allegra y Capri (DKasa) | Describen el diseño de zapatas sin números |
| I.E.I. N.° 624 Inkari, vivienda en Santa Isabel, Edificio Vigil | SAFE o descripción sin cálculo de cimentación |
| «Construcción vivienda multifamiliar» (PDFCoffee) | Una zapata con carga axial; es boliviana (hormigón, fy 500 MPa) |
| Tesis de la PUCP (Castro Minaya y otras) y su espejo en core.ac.uk | Los repositorios bloquean la descarga automática con una verificación anti-robots que no se intentó saltar |

Las memorias privadas que circulan en internet casi nunca traen el cálculo de cimentación en texto: lo dejan en imágenes
de SAFE. Para la segunda memoria privada hace falta que el proyectista descargue un documento (por ejemplo, una tesis de
la PUCP con el proyecto completo de un edificio) o entregue una memoria propia.

## 3. Método

- Datos de entrada tomados del documento; lo deducido se marca como **supuesto**.
- Cada caso corre por la API del motor (sin tocar el programa) en dos modos:
  - **verificar:** la geometría del documento fija, para comparar las demandas y el acero sobre la misma pieza;
  - **buscar:** dimensiones libres, para ver qué propone el motor.
- **Combinaciones:**
  - las del documento, declaradas por casos: servicio D + L y D + L ± S (sismo al 100 %), factorizadas 1,4 D + 1,7 L y
    1,25 (D + L) ± S;
  - y, en Tablazo, también las del programa (E060_E030: añade 0,9 D ± S y reduce el sismo al 80 % para el suelo).
- **Unidades:** las del documento (tonf, tonf·m, kgf/cm², m), convertidas por el motor.
- Los rótulos NO VERIFICADA del motor vienen sobre todo de datos que los documentos no dan (barra vertical de la columna
  para el anclaje de §15.7, μ para el deslizamiento). No son fallas de diseño.

## 4. Expediente 1 · Tablazo Norte (cimentaciones corridas en T invertida)

### 4.1 Datos

- **Suelo y sitio:** EMS con zona 4, perfil S3, U = 1,5, γ = 1,8 t/m³, φ = 31 a 32°, c = 0,03 kg/cm². El EMS recomienda
  1,1 kg/cm² a Df = 1,50 m para cimientos corridos; **la memoria usa 0,99 y 1,09 kg/cm²** a hf = 1,65 m.
- **Geometría:** 6 columnas por eje, de 0,25 m a lo largo del eje por 0,50 o 0,70 m transversal (supuesto deducido del
  vuelo de 0,125 m), separadas 4,12, 4,12, 4,45, 4,12 y 4,12 m; L = 21,18 m.
- **Sección del expediente:** T invertida, ala de B × 0,60 m y alma de 0,30 × 1,20 m; f'c 210, fy 4200 kgf/cm².
- **Modelación en el motor:**
  - corrida con el alma como «muro» (supuesto: nudos de muro sin carga y muro de 0,30 m, porque la corrida del motor los
    exige);
  - en **verificar**, h = 0,60 m (el ala) y la admisible del expediente declarada como NETA, que es lo más cercano a lo
    que hizo el expediente (comparar P/A sin pesos);
  - en **buscar**, admisible BRUTA.

### 4.2 Resultados (combinaciones del expediente)

| Eje | Documento: B, sección, vol. | Doc. M long. máx. | Motor M− (rígido) | Doc. acero long. | Motor acero sup./inf. (losa h 0,60) | Doc. transversal | Motor transversal |
|---|---|---|---|---|---|---|---|
| B01 C-C | 2,00; T; 29,2 m³ | 19,9 t·m | **142,9 t·m** | 3 ∅3/4" arriba y abajo | 1" @ 0,125 (76,0 cm²) / 3/8" @ 0,10 | Mu 3,64 t·m/m; 5/8" @ 0,20 | Mu 4,11 t·m/m; 12,0 cm²/m |
| B01 (2.º eje) | 1,80; T; 26,7 m³ | 15,3 t·m | **117,6 t·m** | 3 ∅3/4" | 1" @ 0,125 (62,1 cm²) / 5/8" @ 0,10 | 2,18 t·m/m; 5/8" @ 0,20 | 2,44 t·m/m; 12,0 cm²/m |
| B02 A-A | 1,80; T; 26,7 m³ | 22,1 t·m | **68,1 t·m** (M+ 14,0) | 3 ∅3/4" | 5/8" @ 0,10 / 1/2" @ 0,10 | 3,13 t·m/m; 5/8" @ 0,20 | 3,14 t·m/m; 12,0 cm²/m |
| B02 C-C | 2,00; T; 29,2 m³ | 21,8 t·m | **99,3 t·m** | 3 ∅3/4" | 3/4" @ 0,10 / 1/2" @ 0,125 | 3,98 t·m/m; 5/8" @ 0,20 | 4,21 t·m/m; 12,0 cm²/m |

**Comprobación independiente.** El momento del motor en B01 C-C se reconstruyó a mano: presión lineal por equilibrio y
momentos de las cargas reales, con la combinación 1,25 (D + L) + SY. Da 142,89 t·m en x = 10,62 m, igual al motor.

**Método del expediente.** Viga continua invertida: presión uniforme σu = 10,07 t/m², la máxima de esquina aplicada en
todo el largo, por B = 2,0 m, con lo que w = 20,13 t/m, y momentos de wL²/18 a wL²/20. Con ese supuesto, las reacciones
no equilibran las cargas:

| Columna | Reacción supuesta (w × ancho tributario) | Carga real 1,25 (D + L) + SY |
|---|---|---|
| C1 y C6 | 44,0 t | 55,1 t |
| C2 y C5 | 82,9 t | 66,0 t |
| C3 y C4 | 86,3 t | 68,9 t |
| Suma | 426,4 t | 380,0 t |

### 4.3 Búsqueda del motor (dimensiones propias, admisible BRUTA)

| Eje | Resultado del motor |
|---|---|
| B01 C-C | Como corrida no hay solución: para la presión hace falta B ≥ 2,2 m y entonces L/B ≤ 10, de modo que **E.050 art. 23.3 la clasifica como zapata (combinada), no como corrida**. Como combinada: **21,18 × 2,50 × 0,55 m, 29,1 m³** (expediente 29,2 m³), acero superior 1" @ 0,15 (83,5 cm²) |
| B01 (2.º) | Corrida 21,18 × 1,80 × 0,45 m, 17,2 m³ (expediente 26,7 m³) |
| B02 A-A | Con las combinaciones del programa: corrida 21,18 × 2,00 × 0,40 m, 16,9 m³. Con las del expediente no hay solución: fallan el acero superior transversal por levantamiento (§21.12.2.4) y, al ensanchar, la proporción de E.050 art. 23.3 |
| B02 C-C | Como combinada: **21,18 × 2,40 × 0,45 m, 22,9 m³** (expediente 29,2 m³), acero superior 1" @ 0,15 (73,8 cm²) |

### 4.4 Hallazgos del expediente

- **Presión:** compara P/A con 9,90 t/m² sin el peso de la zapata (alma incluida) ni el del relleno. Con ellos, la
  presión bruta llega a 11,7 t/m², por encima de 9,9.
- **Combinación omitida:** no considera 0,9 CM ± S (E.060 §9.2.3, 9-5). En B02 A-A la geometría pasa con las
  combinaciones del expediente y falla con las del programa, cuya única factorizada adicional es la 9-5: la
  resultante transversal sale de la huella de 1,80 m (FAIL P12-9).
- **Valores copiados entre ejes:** el cortante de la viga (Vu = 70 440 kg) y los estribos (Nº 4: 2 @ 0,05, 4 @ 0,10,
  3 @ 0,15, resto @ 0,20) son **idénticos en los cuatro ejes**, aunque las cargas difieren hasta 3 veces.
- **Peralte:** se dimensiona con Mu = 2,86 t·m, que no coincide con los momentos de los tramos (15 a 22 t·m).
- **Acero mínimo:** el de la viga usa 0,0018 × bw × d, la cuantía de temperatura, y no el mínimo de flexión de vigas
  (§10.5). El transversal usa 0,0018 × b × d en vez de b × h.

## 5. Expediente 2 · Pachitea y memoria privada 1 · Aguilar (zapatas aisladas)

### 5.1 Pachitea (columnas de 0,50 × 0,40 m; Z-2 de 1,05 × 0,40 m)

- **Datos:** σt = 1,41 kg/cm², hf = 1,80 m, γs = 1,80 t/m³, s/c = 0,50 t/m², f'c 210, fy 4200 kgf/cm².
- **Cargas:** sin sismo. CM y CV se deducen de P y Pu con Pu = 1,4 CM + 1,7 CV (supuesto).

| Zapata | Documento | Motor con la geometría del documento | Motor buscando |
|---|---|---|---|
| Z-1 | 1,75 × 1,65 × 0,50; 1/2" @ 0,15 | **qmax 15,64 > 14,10 t/m²** (admisible bruta); Mu 3,44 t·m/m (=); Vu punz. 37,99 t (doc 38,17); Vu corte 6,37 t (doc 6,54); As mín. 10,0 cm²/m frente a 7,2 → 1/2" @ 0,125 | 1,55 × 2,15 × 0,40; 1,33 m³ (doc 1,44); 1/2" @ 0,15 |
| Z-2 | 2,10 × 1,40 × 0,50; 1/2" @ 0,15 | qmax 15,70 > 14,10; misma coincidencia de demandas | 2,35 × 1,45 × 0,40; 1,36 m³ (doc 1,47) |
| Z-3 | 1,30 × 1,30 × 0,50; 1/2" @ 0,15 | qmax 14,28 > 14,10 | 1,55 × 1,45 × 0,40; 0,90 m³ (doc 0,85) |

**Hallazgos:**
- **Presión:** el expediente calcula su presión neta (σn = 9,82 t/m²), pero dimensiona el área con la bruta (14,10)
  añadiendo solo un 9 % por peso propio. Con su propia σn, el área de Z-1 sería 3,41 m², no 2,89.
- **Acero mínimo:** usa 0,0018 × b × **d** (7,2 cm²/m). El motor aplica 0,0020 × b × **h** (10,0 cm²/m). Hay dos causas:
  - el área bruta, que es lo que dice la norma (§9.7.2 habla de la «sección total»);
  - el umbral de fy (§6.3).
- **Desarrollo del refuerzo:** no se verifica. Con barras rectas, el motor rechaza Z-2 y Z-3 por desarrollo; con
  gancho de 90°, que el expediente no declara pero es la práctica habitual, cumplen.
- **Peralte:** el motor acepta h = 0,40 m (d = 0,306 ≥ 0,30 de §15.7); el expediente adopta 0,50.

### 5.2 Aguilar, zapata P1 (memoria privada)

- **Datos:** qadm = 60 t/m², columna declarada de 0,55 × 0,50 m, Pu = 664,7 t.
- **Cargas deducidas:** PD = 364,4 t y PL = 90,9 t, a partir de σcmu = 47,80 y σcvu = 13,46 t/m², cerrando
  1,4 PD + 1,7 PL = 664,7 t (supuesto).
- **Df:** la memoria no lo da. Se toma igual a h, sin relleno, porque la memoria solo suma el peso de la zapata.

| Concepto | Memoria | Motor con 4,1 × 2,8 × 1,0 m |
|---|---|---|
| Presión de servicio | 42,06 t/m² | 42,06 t/m² (=) |
| Punzonamiento | Vu 484,0 t; φVn 550,1 t (ACI 318-19, con λs = 0,66) | Vu 548,3 t; φVc 657,7 t (E.060, sin efecto de tamaño); 0,83 |
| Flexión | Un solo voladizo de 1,15 m: Mu 40,5 y 57,5 t·m; As 17,30 cm²/m | Voladizo corto 1,125 m: 36,6 t·m/m. **Voladizo largo 1,80 m: 93,8 t·m/m**, 28,9 cm²/m |
| Cortante | Vu 15,31 t | Vu 55,0 t en la dirección corta y 147 t en la larga, que gobierna (ratio 0,88) |
| Acero | — (solo As por metro) | 3/4" @ 0,125 en X y 1" @ 0,175 en Y |
| Motor buscando | — | 2,45 × 3,25 × 0,90 m, 7,17 m³ frente a 11,48 m³; qmax 59,5 t/m² |

**Hallazgos:**
- **Los datos de la memoria no cierran.** El área crítica de punzonamiento (A0 = 2,95 m²) y el perímetro
  (b0 = 7,1 m) corresponden a un elemento de unos 0,55 × 1,2 m, no a la columna de 0,55 × 0,50 m declarada. Y el
  voladizo único de 1,15 m solo es posible con un elemento de 0,5 × 1,8 m.
- **Diseño en una sola dirección:** si P1 es la columna declarada, la memoria diseña solo una dirección, y la larga pide
  unas 2,5 veces su acero.
- **Punzonamiento:** usa ACI 318-19 (factor de tamaño), más conservador que la E.060 designada; el motor sigue la E.060.
- **Flexión:** Mu1 se calcula con σu incluido el peso propio de la zapata, que no produce flexión; es conservador.

## 6. Síntesis de las diferencias

### 6.1 Errores o inconsistencias de los documentos (el motor actúa bien)

| Hallazgo | Documento | Efecto |
|---|---|---|
| Presión sin el peso de zapata y relleno | Tablazo, Pachitea | Zapatas bajo el mínimo de área: hasta 18 % sobre la admisible |
| Acero mínimo con d en vez de h | Tablazo, Pachitea | De 14 a 20 % menos acero mínimo |
| Combinación 9-5 (0,9 D ± S) omitida | Tablazo (Aguilar no la muestra) | En B02 A-A la resultante sale de la huella |
| Valores copiados de un eje a otro (Vu, estribos) | Tablazo | Estribos sin relación con las cargas de cada eje |
| Datos de la columna que no cierran; una sola dirección diseñada | Aguilar | Si P1 es la columna declarada, falta acero en la dirección larga |
| Desarrollo del refuerzo no verificado | Pachitea | Barras rectas que no desarrollan en Z-2 y Z-3 |

### 6.2 Diferencias de método o de norma (ninguno de los dos está «mal»)

| Diferencia | Efecto |
|---|---|
| Viga continua invertida frente a estática de cuerpo rígido | Momentos longitudinales de 3 a 7 veces mayores en el motor; ver §4.2 |
| ACI 318-19 (λs) frente a la E.060 designada | Memoria Aguilar: φVn de punzonamiento 16 % menor que el del motor |
| Sismo al 100 % en servicio frente a la reducción al 80 % para el suelo (E.030 art. 29) | Combinaciones del programa: presiones de servicio de 4 a 7 % menores |

### 6.3 Limitaciones del motor que alejan sus resultados de los de la práctica

1. **fy = 4200 kgf/cm² se convierte a 411,9 MPa**, por debajo del umbral de 420 MPa de §9.7.2, y el motor aplica
   ρmín = 0,0020 en vez de 0,0018. En el Perú, «4200 kg/cm²» es el grado 60 (420 MPa). Es la causa de un 11 % más de
   acero mínimo en todas las zapatas de estos documentos.
2. **No hay sección T invertida.** Las vigas de cimentación con ala son la solución habitual en estos expedientes. El
   motor solo modela la losa de canto constante, así que una corrida de 21 m sale con 74 a 84 cm² de acero superior en
   una losa de 0,45 a 0,55 m, donde la T resolvería con un alma de 1,20 m.
3. **La corrida no pasa sola a combinada.** Cuando la presión pide B tal que L/B ≤ 10, la corrida falla por E.050
   art. 23.3 y el servicio no prueba la combinada; hubo que correrla aparte.
4. **El análisis longitudinal es solo de cuerpo rígido.** Para vigas de cimentación largas y flexibles es conservador
   en el momento global y no da los momentos locales bajo las columnas. No hay alternativa elástica: el motor no
   inventa k_s, y lo daría el EMS (Tumbes 1,93 kg/cm³, Sayán 5,08, Inkari 2,02).
5. **Ganchos:** sin declarar, la barra es recta. En los documentos se usan siempre, aunque no se declaren, y la
   búsqueda descarta así muchas geometrías válidas.
6. **Presión «neta»:** el motor entiende q_bruta − γ·Df (Terzaghi). En el Perú se usa σn = σt − γm·hf − s/c, que
   descuenta también la zapata y la sobrecarga. Si el proyectista copia «σn» del EMS como NETA, el motor sobreestima la
   admisible. Conviene preguntarlo explícitamente en pantalla.
7. **No se puede verificar un armado dado.** El motor diseña el acero y no comprueba uno existente (por ejemplo,
   «3 ∅3/4" + 1/2" @ 0,15»), que es lo que se necesita para revisar proyectos ajenos.
8. **Los resultados de la aislada van en totales** (kN·m y cm² en todo el ancho). Los documentos usan valores por
   metro; mostrar los dos facilita la revisión.
9. **No hay entrada rápida de cargas por columna** (tabla PD, PL, PS, MD, ML, MS como en los expedientes). Cargar un
   proyecto externo hoy exige armar la petición a mano.

## 7. Mejoras propuestas (por prioridad)

Todas son decisiones del proyectista antes de implementar (CLAUDE.md §3). Ninguna toca los baselines sin el proceso de
§11.

| # | Mejora | Qué resuelve | Decisión que pide |
|---|---|---|---|
| M1 | Declarar el **grado del acero** (grado 60 = 420 MPa) además de fy, o tratar 4200 kgf/cm² como 420 MPa en el umbral de §9.7.2 | 11 % de acero mínimo de más, en todas las zapatas | Cuál de las dos lecturas; cambia baselines (diff por caso) |
| M2 | **Corrida → combinada automática** cuando la presión lleva L/B ≤ 10, en el servicio y en la propuesta de planta | Corridas sin solución que sí la tienen como combinada | Si se hace en el motor o en la planta |
| M3 | **Sección T invertida** (ala + alma) para corridas y vigas de cimentación | La solución habitual de los expedientes; mucho menos acero con el mismo concreto | Alcance: solo corrida, o también la viga del grupo; detallado del alma |
| M4 | **Análisis longitudinal elástico** (Winkler) como alternativa al rígido, con el k_s del EMS declarado | Vigas largas y flexibles; momentos bajo columnas | Si se admite, con qué rigidez y cuándo se usa cada modelo (E.060 §15.2.6) |
| M5 | **Gancho de 90° como SUPUESTO por defecto** en la planta, rotulado, como la barra vertical | Descartes por desarrollo que la práctica resuelve con gancho | Si se adopta como supuesto autorizado |
| M6 | **Aclarar la presión neta**: o se pide σt bruta del EMS, o una «σn peruana» con su definición | Errores de declaración | Qué opción y cómo rotularla |
| M7 | **Verificar un armado dado** (barras y separación del proyecto) en aislada, combinada y corrida | Revisión de proyectos existentes | Contrato nuevo (aditivo) |
| M8 | Momentos y As **por metro** en la salida y la memoria de la aislada | Comparación directa con la práctica | Mecánico |
| M9 | **Importar una tabla de cargas por columna** (PD, PL, PS, MD, ML, MS) | Cargar proyectos externos sin armar la petición | Mecánico |
| M10 | En la memoria, **advertir cuando una presión «de servicio» del usuario no incluye los pesos** | Ayuda a revisar documentos ajenos | Mecánico |

## 8. Pendiente

- **Segunda memoria privada:** hace falta que el proyectista descargue un documento con el cálculo de cimentación en
  texto. La recomendada es la tesis de Castro Minaya (PUCP, 2023), un edificio de albañilería confinada de 4 pisos con
  texto completo libre en tesis.pucp.edu.pe. También sirve una memoria de un proyecto propio.
- Si el proyectista lo pide, repetir Tablazo con la sección T cuando exista (M3) y con un análisis elástico (M4), para
  separar qué parte de la diferencia es del modelo y qué parte es del método del expediente.
