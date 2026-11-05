# Fase 12 · Cimentación de placas — análisis

Fecha: 2026-11-03. Tipo de tarea: **análisis** (CLAUDE.md §17). No se implementa nada hasta
cerrar las decisiones de §7. No cambia ecuaciones, estados, parámetros ni casos congelados.

Pedido del proyectista: «busca información sobre cómo es el diseño de las cimentaciones de
placas, que en realidad es lo mismo que las columnas solo que con una sección diferente […]
averigua en internet y busca procedimientos».

Este análisis continúa la DI-3 (`docs/fase1_decisiones_interfaz_cima.md`). Allí quedó
aprobada la opción A —placas dibujadas, con cargas leídas y «fuera de alcance»— y la B
para después: la placa rectangular como una columna alargada, previa auditoría. También
retoma la investigación de la sesión de planta del 2026-10-31
(`docs/investigacion_placas_holgura_vecinos_2026_10_31.md` §2).

---

## 1. Resumen

1. **La premisa del proyectista se confirma en lo esencial.** La norma trata la zapata de un
   muro de concreto con las mismas reglas que la de una columna:
   - la sección crítica de momento está en la cara del muro (§15.4.2);
   - el cortante se mide desde ahí (§15.5.2);
   - el punzonamiento ya contempla el área cargada alargada con β (§11.12.2.1).

   La práctica peruana publicada sigue ese mismo procedimiento (§3).
2. **El motor ya diseña una placa rectangular como columna alargada.** Una prueba con una
   placa de 3,00 × 0,25 m dio β = 12 en el punzonamiento, con la ecuación (11-41)
   gobernando, como pide la norma (§5). Lo que hoy la deja fuera es la planta
   (`planta/derivacion.py`: «es una placa: fuera de alcance (DI-3)»), no el motor.
3. **Lo que sí distingue a una placa es la magnitud del momento sísmico en su plano.** Con
   momentos grandes aparecen cuatro problemas que en columnas casi nunca gobiernan:
   - la resultante sale del núcleo central y el modelo por defecto descarta la geometría;
   - el volteo sísmico, con el FS 1,50 que adopta el programa;
   - el peralte necesario para anclar las barras de borde de la placa (§15.7 y §21.12.2.1),
     que el motor **no verifica hoy**, tampoco para columnas;
   - el acero superior de la zapata cuando hay levantamiento (§21.12.2.4), que el motor
     tampoco verifica;
   - con la combinación factorizada 0,9 CM ± S y el sismo completo, la resultante de diseño
     puede caer fuera de la huella aunque la de servicio (sismo al 80 %) caiga dentro. Entonces
     no existe un campo de presión de diseño y el punzonamiento queda NO VERIFICADO (§5.2,
     P12-9).
4. **Fuera de alcance, también después de esta fase:**
   - placas en L, T o núcleos;
   - columnas de borde unidas a la placa (el conjunto muro–columna);
   - placas giradas un ángulo que no sea múltiplo de 90°;
   - muros que exigen cimiento corrido (E.050 art. 23.3, L/B > 10).

---

## 2. Qué dice la norma (texto de `docs/normativa/fuentes/`)

Fuente: `docs/normativa/texto/e.060-concreto-armado-sencico.txt`, E.060 designada
(propuesta 2019). Las citas entre «» son literales.

| Artículo | Qué dice | Qué significa para la placa |
|---|---|---|
| §15.2.2 | El área de la zapata se determina con las fuerzas y los momentos de servicio y la presión admisible | Igual que para una columna |
| §15.2.3 | «En el cálculo de las presiones de contacto entre las zapatas y el suelo solo se aceptará que ocurran compresiones sobre el suelo.» | Es el artículo que se interpreta en P12-3 |
| §15.2.4 y §15.2.5 | Incremento del 30 % de la presión admisible con sismo o viento, y el sismo al 80 % para el suelo | Ya implementados en las tres tipologías |
| §15.4.2 | Tabla de secciones críticas de momento: en la fila del muro de concreto, la sección crítica es la «Cara del muro» | **La misma regla que la columna**: la sección crítica está en la cara del elemento |
| §15.5.2 | La sección crítica de cortante se mide desde las secciones de §15.4.2 | Igual que la columna |
| §11.12.1.2 | Punzonamiento: perímetro mínimo, no más cerca de d/2 de los bordes de «columnas, cargas concentradas, o áreas de reacción» | La placa es un área de reacción alargada |
| §11.12.2.1(a) | Ec. (11-41), donde β «es la relación del lado largo al lado corto de la sección de la columna, la carga concentrada o el área de reacción» | **La norma ya cubre la placa rectangular.** Con β grande, Vc baja hacia el valor de viga ancha. Para áreas no rectangulares, la Fig. 11-12.2.1 define β = an/bn |
| §15.6.3 | Las secciones críticas del desarrollo del refuerzo son los planos de §15.4.2 | Igual que la columna. Ya implementado: `development_length_available` |
| §15.7 | «El peralte de la zapata deberá ser compatible con los requerimientos de anclaje de las armaduras de las columnas, pedestales y muros que se apoyen en la zapata.» | **No se verifica hoy en ninguna tipología** (§5.3) |
| §15.8.2.2 | «Para muros construidos en obra, la cuantía del refuerzo a través de la interfase (junta) no debe ser menor que 0,0015.» | Ya está en el módulo de transferencia C3 (`engine/foundation/column_transfer.py`: 0,005 para columna, 0,0015 para muro) |
| §15.1.3 y §21.12.1.1 | Las cimentaciones que transfieren fuerzas sísmicas cumplen además el capítulo 21 | Aplica a casi toda placa |
| §21.12.2.1 | El refuerzo longitudinal de columnas y muros estructurales se extiende dentro de la zapata y «debe estar anclado para desarrollar totalmente la tracción en la interfase» | Endurece §15.7: el anclaje es **en tracción**, no solo en compresión |
| §21.12.2.3 | Si el borde de una columna o elemento de borde está a la mitad del peralte de la zapata o menos de su borde, los estribos se prolongan dentro de la zapata | Típico de la placa en lindero. Es detalle |
| §21.12.2.4 | «Cuando los efectos sísmicos crean fuerzas de levantamiento en las columnas o en los elementos de borde de los muros estructurales, se debe proporcionar refuerzo de flexión en la parte superior de la zapata» | **Acero superior: no implementado** (§5.4) |
| E.050 art. 23.3 | Proporción en planta L/B ≤ 10. Por encima es cimentación continua | Ya implementado (H6). Una placa muy larga sobre zapata estrecha cae aquí y es FAIL por alcance |
| E.030 art. 64.2 | Volteo sísmico, FS ≥ 1,20 | El programa adopta 1,50 (D10-2b). Ver P12-4 |

**La norma no tiene un capítulo propio de «zapata de placa».** No hay que inventar uno:
basta con que el motor aplique a la placa lo que ya aplica a la columna y complete lo que
falta para las dos.

---

## 3. Qué se hace en la práctica (fuentes de internet, bibliográficas)

No son fuente normativa (CLAUDE.md §8): sirven para conocer el procedimiento habitual y
contrastar, no para tomar factores.

### Práctica peruana

**Tesis PUCP de Portocarrero (2008), asesor Antonio Blanco Blasco.** Capítulo 12, «Diseño
de la Cimentación»:
- **Dimensionamiento:** el área de la zapata de una columna o placa se tantea con las cargas
  de servicio. Se verifica primero con los momentos de gravedad y luego con los de sismo
  contra 1,30 × qadm.
- **Punzonamiento:** la sección crítica está a d/2 «de la cara de la columna o placa», con
  βc = lado largo / lado corto en la fórmula de Vc.
- **Cortante y flexión:** el cortante a d de la cara y la flexión en la cara «de los
  elementos verticales».
- **Placa en el lindero (PL9, 8,00 × 0,90 m de zapata):**
  - para el momento del sismo en el plano de la placa (≈ 208 t·m) se usa una **distribución
    triangular** de presiones cuando hay tracción;
  - si esa distribución excede la admisible, se pasa a una **rectangular**, que «corresponde
    a asumir una plastificación del suelo»;
  - cuando ninguna alcanza, se usa una viga de cimentación.
- **Placas unidas por sus extremos:** se modelan como una parrilla sobre resortes.
- Para la presión de diseño factorizada usa un factor aproximado (1,6 sin sismo; 1,25 con
  sismo). El motor no hace eso: factoriza las combinaciones de E.060 §9.2.

**Tesis PUCP de Moreno y Zevallos (2019), asesor Juan Antonio Montalbetti:**
- verifica las presiones con distribución lineal en cuatro estados: sin sismo, sismo X,
  sismo Y y biaxial, con el 30 % de E.060 §15.2.4;
- el punzonamiento a d/2 y la flexión en la cara siguen las expresiones de J. Higashi,
  *Diseño de Cimentaciones Superficiales*;
- la zapata combinada central se diseñó en SAFE;
- en las vigas de cimentación, las placas se suponen un sólido rígido.

### Práctica internacional

- **StructurePoint**, zapata corrida de un muro de corte, ACI 318-14:
  - el cortante en una dirección gobierna y se toma a d de la cara del muro;
  - la flexión, en la cara (13.2.7.1);
  - a lo largo del muro solo pone acero de contracción y temperatura;
  - **no** verifica el punzonamiento, porque es un muro largo, ni el volteo ni el levantamiento.

  Es el caso de cimiento corrido, que aquí queda fuera de alcance por E.050 art. 23.3.
- **ACI 318, comentario R22.6.5.2** (vía la documentación que lo transcribe): la ecuación
  con β existe porque los ensayos muestran que el Vc de un área cargada alargada no
  aumenta en proporción a su perímetro.
- **SEAONC 2023**, «Punching shear at wall ends and corners»: los extremos y esquinas de los
  muros concentran el cortante en dos direcciones. Es tema de investigación, no criterio de
  la norma peruana. Confirma que el punzonamiento sigue siendo una verificación válida bajo
  muros cortos, que es lo que hace §11.12.
- **ASCE 7 §12.13.4** (vía foros técnicos): permite reducir el momento de volteo en la
  interfaz suelo–cimentación y reconoce que un levantamiento parcial de un borde no daña la
  estructura. **No es norma peruana**: se cita solo para ubicar por qué en la práctica se
  acepta el contacto parcial con sismo (P12-3). No se toma ningún factor de ahí.
- **CSI y SAFE** (de la investigación del 2026-10-31): un pier puede reunir frames y shells.
  Las reacciones de una placa se suman en un mismo punto **una sola vez**, sin mezclar
  esfuerzos de pier con reacciones nodales.

### Lo que se lleva al programa

| Paso del procedimiento habitual | Estado en el motor |
|---|---|
| Área con cargas de servicio y momentos, 1,30·qadm con sismo, sismo al 80 % | **Hecho** |
| Presión con momento grande: triangular o rectangular | **Parcial**: núcleo central por defecto; área efectiva de E.050 art. 28 (rectangular) como opción. La triangular de servicio no existe (P12-3) |
| Punzonamiento a d/2 con β = lado largo / lado corto | **Hecho** (β = 12 con la placa de prueba) |
| Cortante a d de la cara, en dos direcciones | **Hecho** |
| Flexión en la cara de la placa y acero mínimo | **Hecho** |
| Desarrollo del acero de la zapata desde la cara | **Hecho** (incluye la placa descentrada en el lindero) |
| Anclaje de las barras de la placa dentro de la zapata (§15.7, §21.12.2.1) | **Falta**, también para columnas (P12-5) |
| Acero superior por levantamiento (§21.12.2.4) | **Falta** (P12-6) |
| Volteo y deslizamiento | **Hecho**, con FS adoptados (P12-4) |
| Placa en lindero con viga de cimentación | **Hecho** como conectada, una vez admitida la placa (P12-1) |
| Placas unidas o núcleos (parrilla, SAFE) | **Fuera de alcance** (losa o cimentación conjunta: otra fase) |

---

## 4. Modelo propuesto

**La placa rectangular es una columna rectangular de sección bx × by:**
- su sección en planta es la de la placa, ya leída de ETABS por el lector C1;
- sus cargas son la suma de las reacciones de todos sus apoyos de base respecto de su
  centro, también del lector C1 (`etabs/asignacion.py`);
- su orientación es la del elemento, con θ múltiplo de 90°, como las columnas
  (`planta/derivacion.py` ya intercambia bx y by con θ = 90°).

**Hipótesis del modelo, que la traza tiene que decir:**
- **H12-1.** La zapata es rígida bajo la placa: la presión de contacto es la de siempre, con
  sus tres modelos (núcleo central, área efectiva o contacto unilateral en el diseño). Con una
  placa larga sobre una zapata delgada esto deja de ser cierto. Lo controla la proporción
  L/B ≤ 10 (E.050 art. 23.3), pero **no** existe un límite de rigidez relativa en la norma.
  Se declara como hipótesis, no como verificación.
- **H12-2.** La placa transmite una resultante: P, Mx, My, Hx y Hy en su centro. La
  distribución interna (tracción en un borde, compresión en el otro) no se modela. Esto es
  lo que deja abierto el §21.12.2.4 (P12-6).
- **H12-3.** El punzonamiento usa el perímetro rectangular a d/2 de la placa con β = lado
  largo / lado corto, como dice §11.12.2.1(a) para el área de reacción. No se reduce el
  perímetro «efectivo» de los extremos: la norma peruana no lo pide.

Lo que no cambia: el contrato del motor (ya admite `shape = "rectangular"` con cualquier
bx, by), las ecuaciones y los casos congelados.

---

## 5. Prueba del motor con una placa (2026-11-03)

Placa sintética de 3,00 × 0,25 m, sin relación con el proyecto real. CM 700 kN, CV 150 kN,
sismo X (resistencia) P 60 kN con el momento en el plano Mx variable, sismo Y P 10 kN y
My 20 kN·m. qadm 300 kPa, Df 1,5 m, con el 30 %. Combinaciones del programa (E060_E030).
B de 3,4 a 6,0 m, L de 1,0 a 3,0 m y h de 0,5 a 1,0 m. Script reproducible:
`docs/datos/fase12_prueba_placa.py`.

| Mx sismo (kN·m) | Modelo de presión | Evaluadas | Aceptadas | Primera | Descarte dominante |
|---|---|---|---|---|---|
| 0 | núcleo (defecto) | 154 | 90 | 4,2 × 1,4 × 0,50 m, CONFORME | desarrollo del acero de la zapata |
| 600 | núcleo | 154 | 90 | 4,2 × 1,4 × 0,50 m, CONFORME, qmax 299 kPa | desarrollo |
| 1500 | núcleo | 154 | **2** | 6,0 × 3,0 × 0,60 m, 10,8 m³ | **152 fuera del núcleo**, 82 por volteo en X |
| 1500 | área efectiva (art. 28) | 154 | 64 | 5,2 × 1,6 × 0,60 m, 5,0 m³, **NO VERIFICADA** | volteo en X, desarrollo |

### 5.1 Punzonamiento

En la primera de Mx = 600:
- la sección crítica es de 3,406 × 0,656 m, con bo = 8,124 m;
- β = 12,00 y αs = 40;
- gobierna la ec. (11-41): 0,17·(1 + 2/12)·√21·8124·406 = 2997 kN, y φVc es holgado frente
  a Vu = 696 kN.

El motor aplica la norma tal cual.

### 5.2 Presión y volteo

Con momento grande el núcleo central descarta casi todo, y la única aceptada es una zapata
con el doble de concreto. El área efectiva (E.050 art. 28) acepta 32 veces más, pero sale NO
VERIFICADA. La razón está en CLAUDE.md §13: la qadm se declaró para B × L y el art. 28
evalúa sobre B' × L', y sin `qadm_declared_for_effective_area` no se puede dar por
cumplido. El volteo con el FS 1,50 descarta 82 de 154.

En esa misma alternativa (5,2 × 1,6 × 0,60 m), el **punzonamiento también queda NO
VERIFICADO**:
- la traza dice «no existe un campo de presión de diseño en equilibrio sobre la huella»;
- con la combinación factorizada 0,9 CM ± S (ec. 9-5), el sismo entra completo —la reducción
  al 80 % es solo para el suelo, §15.2.5— y la carga vertical es pequeña;
- la excentricidad factorizada (≈ 1500 kN·m sobre ≈ 570 kN, unos 2,6 m) alcanza el borde de
  la huella (B/2 = 2,6 m), y el contacto unilateral no tiene solución (`ContactFieldImpossible`).

Es el pendiente B6 de `docs/analisis_no_verificado_2026_10_24.md`, que en placas deja de
ser raro (P12-9). La práctica de las tesis lo esquiva porque amplifica la presión de servicio
con un factor (1,25), en lugar de factorizar las cargas. El motor no hace eso y no debe
inventarlo.

### 5.3 Anclaje de la placa (§15.7, §21.12.2.1)

La zapata elegida tiene h = 0,50 m. Si los elementos de borde de la placa llevan, por
ejemplo, barras de 3/4", su longitud de desarrollo en tracción con gancho puede superar el
peralte disponible. El motor no lo mira:
- `depth_solver` solo aplica el peralte mínimo de §15.7 (300 mm sobre el refuerzo inferior);
- no aplica la segunda frase del artículo, la del anclaje.

Para columnas pasa lo mismo, así que es un pendiente de **paridad** (CLAUDE.md §13), no solo
de placas. Dato que falta: el diámetro de las barras verticales del elemento soportado y si
llevan gancho. Hoy el motor no lo pide.

### 5.4 Levantamiento (§21.12.2.4)

El motor solo diseña el acero inferior. Con contacto parcial no verifica el voladizo que
queda sin presión del suelo y soporta peso propio y relleno (momento negativo), ni la
tracción en el borde de la placa.

---

## 6. Invariantes que tendrían que cumplirse

- **I12-1.** Una placa rectangular de sección bx × by y una columna rectangular de la misma
  sección, con las mismas cargas, dan **el mismo resultado bit a bit**. La placa no es otra
  ingeniería, es otra etiqueta.
- **I12-2.** Las reacciones de la placa se cuentan una sola vez: la suma de P de todos sus
  apoyos es la P de la placa. Los momentos son r × F respecto de su centro, ya probado en C1.
- **I12-3.** Ningún caso congelado cambia por admitir placas. Si P12-5 o P12-6 añaden
  verificaciones a las columnas, eso es otra decisión con su diff por caso (§11).

---

## 7. Decisiones para el proyectista

Cada una con su recomendación. Ninguna se implementa sin su aprobación.

**P12-1 · Alcance.** ¿Se admite la placa rectangular como columna alargada en las tres
tipologías (aislada, combinada y conectada)?
- A. Sí, en las tres (paridad).
- B. Solo en la aislada.
- C. No: se mantiene «fuera de alcance».
- **Recomendado: A.**
  - El motor ya lo resuelve con la norma, y la placa en el lindero es justo el caso conectado
    de la tesis PUCP.
  - La placa en L sigue fuera de alcance: la norma da β para áreas no rectangulares
    (Fig. 11-12.2.1), pero la flexión y el cortante con secciones críticas en L no están en el
    motor.
  - Cambia el `planta/derivacion.py` de la sesión de planta, que hay que pedirle.

**P12-2 · Placa muy larga.** ¿Hace falta un límite propio de la placa (por ejemplo, un β
máximo)?
- A. No: rigen la ec. (11-41) con su β y E.050 art. 23.3 (L/B ≤ 10 de la zapata), que ya
  existen.
- B. Sí, con un número que habría que justificar.
- **Recomendado: A.** La norma no da otro número y no se inventa. La traza muestra β, y la
  hipótesis H12-1 declara la zapata rígida.

**P12-3 · Presión con momento sísmico grande** (el punto que más pesa en placas). Hoy el
modelo por defecto exige la resultante dentro del núcleo central en TODA combinación de
servicio, que es la lectura de §15.2.3 que hace el programa.
- A. Mantener el núcleo central por defecto y usar, cuando el proyectista lo elija, el área
  efectiva de E.050 art. 28, ya implementada y normativa. Para que no quede NO VERIFICADA,
  el proyectista declara que su qadm vale para el área efectiva
  (`qadm_declared_for_effective_area`).
- B. Añadir un tercer modelo, la **distribución triangular** con contacto parcial
  (q = 2P / [3·(B/2 − e)·L]), como en la práctica peruana. §15.2.3 se leería como «calcular
  solo con compresiones», no como «prohibir la excentricidad fuera del núcleo». Sería una
  interpretación nueva de un artículo, con efecto en las tres tipologías. Habría que decidir
  si solo en combinaciones con sismo y hasta qué fracción de contacto.
- C. Aplicar B solo a placas: rompe la paridad, y la norma no distingue columna de muro.
- **Recomendado: A ahora y B como decisión aparte**, con su análisis y su diff, si la
  práctica la necesita.
  - A ya permite diseñar placas con momento grande, sin interpretación nueva.
  - B cambia la lectura de un artículo para todos los elementos.

**P12-4 · Volteo con sismo.** El programa adopta FS = 1,50 también con sismo (D10-2b), más
estricto que E.030 art. 64.2 (1,20). En placas esto gobierna mucho. El FS que declara el
proyectista (`FS_overturning_required`) es uno solo y vale para todas las combinaciones, así
que declarar 1,20 bajaría también el de gravedad, que E.020 art. 21 fija en 1,50.
- A. Dejar D10-2b como está.
- B. Separar el FS declarable con sismo y sin sismo (campo nuevo, aditivo), para que el
  proyectista pueda usar el 1,20 de E.030 con sismo sin tocar el de gravedad.
- C. Cambiar el adoptado con sismo a 1,20.
- **Recomendado: B.**
  - No cambia ningún caso congelado: sin declarar, sigue 1,50.
  - Deja la decisión en el proyecto.
  - C reabre D10-2b para todos.

**P12-5 · Peralte compatible con el anclaje de la placa o la columna** (§15.7, segunda frase,
y §21.12.2.1).
- A. Nueva verificación, común a columnas y placas. Datos nuevos y opcionales: diámetro de
  las barras verticales y si llevan gancho. Declarados, se verifica la longitud de
  desarrollo en tracción (capítulo 12) contra el peralte disponible. Sin declarar, NO
  VERIFICADO sin `open_tbd` (dato de proyecto que falta, CLAUDE.md §6).
- B. Igual, pero sin declarar solo se informa, sin cambiar el estado.
- C. No implementarlo.
- **Recomendado: A.** Es un requisito textual y, en placas sísmicas, a menudo gobierna el
  peralte. **Efecto:** con A, todo caso congelado sin ese dato pasaría a NO VERIFICADO.
  Requiere diff por caso y su aprobación (§11), o declararlo en esos casos.

**P12-6 · Acero superior por levantamiento** (§21.12.2.4).
- A. Verificación nueva: cuando el campo de contacto de diseño tiene despegue (el contacto
  unilateral ya lo calcula), se calcula el momento negativo del voladizo sin presión, con el
  peso propio y el relleno factorizados, y se diseña el acero superior con el mínimo de
  §10.5.
- B. Declararlo como limitación NO VERIFICADO siempre que haya despegue en una combinación
  con sismo.
- C. Nada.
- **Recomendado: B ahora y A en una subfase**, porque A es un diseño nuevo de acero.

**P12-7 · Estribos prolongados en la zapata** (§21.12.2.3). Es una regla geométrica: el borde
del elemento a una distancia ≤ h/2 del borde de la zapata.
- A. Verificarla y escribirla en la memoria como indicación de detalle (INFO).
- B. No hacerla.
- **Recomendado: A.** No cambia ningún estado y avisa justo en la placa de lindero.

**P12-8 · Conjunto placa–columnas de borde, placas en L, T y núcleos.**
- **Recomendado:** siguen fuera de alcance, con su mensaje, hasta la fase de losa o de
  cimentación conjunta. Así lo concluyó la investigación del 2026-10-31: no se elimina el
  muro ni la columna, ni se convierte el conjunto en un rectángulo.

**P12-9 · Resultante factorizada fuera de la huella** (combinación 0,9 CM ± S). Hoy el
punzonamiento, y lo que use el campo de diseño, quedan NO VERIFICADOS.
- A. Mantenerlo: el motor no puede demostrar el diseño y lo dice.
- B. Rechazar la geometría (FAIL): bajo las cargas factorizadas la zapata no está en
  equilibrio sobre el suelo, así que la búsqueda tiene que ir a una zapata más larga.
- C. Usar otro campo de diseño (por ejemplo, el de servicio amplificado, como las tesis).
  Exige un factor que la norma no da: no se recomienda.
- **Recomendado: B**, con su diff por caso.
  - Que la resultante de diseño salga de la huella es una imposibilidad física, como la
    resultante de servicio fuera de la huella, que ya es FAIL en el modelo de área efectiva.
  - Con A el programa ofrece como «primera» una zapata que nunca podrá pasar a CONFORME.
  - Afecta a las tres tipologías y puede tocar casos congelados con sismo grande.

---

## 8. Plan de implementación propuesto (tras las decisiones)

| Subfase | Contenido | Capas | Congelamiento |
|---|---|---|---|
| 12A | Admitir la placa rectangular (P12-1): derivación de la planta (pedido a la sesión de planta), pantalla (la placa deja de estar «fuera de alcance»), memoria con «placa» y su β, y prueba de la invariante I12-1 | `planta/`, `api/`, `ui/`, pruebas | Casos nuevos de placa en `baseline_proyecto.json`, con aprobación |
| 12B | FS de volteo con sismo declarable aparte (P12-4 B) | `engine/soil/stability.py`, `api/schemas.py`, `unit_fields`, `ui/` | Sin cambios, porque el defecto no cambia |
| 12C | Anclaje del elemento soportado (P12-5) | `engine/` (las tres tipologías), API, pantalla y memoria | **Afecta casos congelados**: diff por caso y aprobación |
| 12D | §21.12.2.3 (INFO), §21.12.2.4 (P12-6 B, y A más adelante) y resultante factorizada fuera de la huella (P12-9) | `engine/`, memoria | **Revisar diff por caso** |
| 12E | E2E con la planta de Juliaca o un modelo de prueba con placas, y auditoría | `ui/e2e`, `docs/` | — |

---

## 9. Fuentes

Normativas (las únicas admitidas para criterios): E.060 (propuesta 2019), E.050, E.030
(2026) y E.020, en `docs/normativa/fuentes/`.

Bibliográficas (procedimiento habitual; no se toma ningún factor de ellas):
- J. M. Portocarrero Guzmán, *Diseño estructural de un edificio destinado a vivienda con
  cinco pisos con departamentos en dúplex, ubicado en el distrito de Miraflores*, tesis PUCP,
  2008, asesor A. Blanco Blasco, cap. 12.
  https://tesis.pucp.edu.pe/server/api/core/bitstreams/f5dd2e58-74d1-4e8a-86e3-223308252d93/content
- J. Moreno Ramírez y D. Zevallos Gazzolo, *Proyecto de estructuras de un edificio de
  vivienda multifamiliar de ocho pisos*, tesis PUCP, 2019, asesor J. A. Montalbetti, §9.2;
  cita a J. Higashi, *Diseño de Cimentaciones Superficiales*.
  https://tesis.pucp.edu.pe/server/api/core/bitstreams/dae4ed4b-45f4-4a6d-bfaa-13426d061fd0/content
- StructurePoint, *Reinforced Concrete Shear Wall Foundation (Strip Footing) Analysis and
  Design*, ACI 318-14.
  https://www.structurepoint.org/pdfs/Concrete-Shear-Wall-Strip-Footing-Foundation-Analysis-Design-ACI318-14.htm
- S. K. Puchner, *Punching Shear at Wall Ends and Corners*, SEAONC, 2023.
  https://cdn.ymaws.com/www.seaonc.org/resource/resmgr/docs/university_program_reports/2023/punching_shear_at_wall_ends_.pdf
- Documentación de ACI 318-19, punzonamiento y β (Tekla, Dlubal).
  https://support.tekla.com/doc/tekla-structural-designer/2022/ref_punching_shear_checks_to_aci318
- ASCE 7 §12.13.4, reducción del volteo en la cimentación (discusión técnica, no norma
  peruana). https://eng-tips.com/threads/asce-7-05-foundation-question.250845
- Investigación previa del proyecto: `docs/investigacion_placas_holgura_vecinos_2026_10_31.md`
  (CSI, NIST, SAFE, ACI sobre piers y elementos de borde).
