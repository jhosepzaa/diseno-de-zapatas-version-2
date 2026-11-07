# Fase 13 · paso 1 · Decisiones pendientes del muro de albañilería (2026-11-07)

D13-2 A ya está aprobada: el tipo `MURO_ALBANILERIA` lleva la sección crítica de flexión al punto
medio entre el eje y la cara (E.060 §15.4.2) y, con ella, la de cortante (§15.5.2). Para
implementarla quedan tres preguntas que la decisión no cerró. Además hay una de la fase 12, sobre
la masa de acero. Todas se presentan aquí con el texto de la norma; **nada de esto está
implementado.**

Textos usados, de `docs/normativa/texto/e.060-concreto-armado-sencico.txt` y
`docs/normativa/texto/e.070-albanileria-sencico.txt`:
- E.060 §15.4.2, tabla: «En el punto medio entre el eje y la cara del muro de albañilería»,
  frente a «Muro de albañilería».
- E.060 §15.5.2: «La ubicación de la sección crítica para cortante de acuerdo con el Capítulo 11
  debe medirse desde las secciones indicadas en 15.4.2.»
- E.060 §11.12.1.2 a): el perímetro «no necesita estar más cerca de d/2» desde «los bordes o
  las esquinas de las columnas, cargas concentradas, o áreas de reacción».
- E.060 §15.6.3: las secciones críticas para el desarrollo son los «mismos planos definidos en
  15.4.2».
- E.070 12.2: «La parte recta de la longitud de anclaje del refuerzo vertical deberá penetrar al
  interior de la viga solera o cimentación».

## M1 · Punzonamiento bajo un muro de albañilería

§11.12.1 rige la resistencia a cortante «en la cercanía de las columnas, de las cargas
concentradas o de las reacciones». Un muro es un área de reacción, así que el punzonamiento
aplica. La pregunta es desde dónde se mide el perímetro.

- **A (recomendada).** A d/2 de la sección de §15.4.2: el núcleo de espesor b/2 centrado en el
  eje del muro. Es la lectura literal de §15.5.2, que habla de «la sección crítica para cortante
  de acuerdo con el Capítulo 11» sin distinguir entre una y dos direcciones. El perímetro sale
  menor, así que es la lectura más exigente, y coincide con la que ya se aprobó para el cortante
  en una dirección.
- **B.** A d/2 de las caras del muro (§11.12.1.2 a), dejando §15.5.2 solo para el cortante en una
  dirección.
- **C.** No verificar punzonamiento bajo un muro. No se recomienda: §11.12.1 lo exige para
  «reacciones».

Efecto: ninguno en lo congelado, porque no hay muros de albañilería congelados.

## M2 · Anclaje del elemento (P12-5) bajo un muro de albañilería

En la albañilería confinada, el refuerzo vertical está en las columnas de confinamiento: E.070
12.2 pide anclarlo en la cimentación. Esas columnas son elementos aparte y se verifican como
columnas. El paño del muro no tiene barras propias. Un muro de albañilería ARMADA sí las tiene.
El programa no puede saber cuál de los dos casos es.

- **A (recomendada).** Declaración explícita. Nuevo valor «sin refuerzo vertical», admitido solo
  para `MURO_ALBANILERIA`:
  - con él, el anclaje sale INFO, con la nota de que el refuerzo está en las columnas de
    confinamiento;
  - con barra declarada (albañilería armada), se verifica como hoy;
  - sin declarar nada, queda NO VERIFICADO por dato faltante, igual que una columna.

  El agente podrá declararlo por defecto en muros confinados, rotulado SUPUESTO.
- **B.** Igual que las columnas, sin valor nuevo: todo muro sin barra queda NO VERIFICADO.
- **C.** Para el muro, el anclaje no aplica (INFO) sin preguntar. No se recomienda: un muro armado
  sin barra declarada pasaría como verificado.

## M3 · Acero superior y desarrollo del refuerzo bajo un muro de albañilería

P12-16 fija la flexión del acero superior «en la cara del elemento (§15.4.2)». §15.6.3 pone las
secciones de desarrollo en «los mismos planos definidos en 15.4.2». Para el muro de albañilería,
ese plano es el punto medio entre el eje y la cara.

- **A (recomendada).** Aplicar en los dos casos la sección de §15.4.2 del muro, como en la flexión
  inferior: el voladizo y la longitud disponible se miden desde el punto medio. Es aplicación
  directa de decisiones ya tomadas; se pregunta porque cambia los números de esos dos cálculos
  respecto de usar la cara.
- **B.** Mantener la cara del muro para el acero superior y el desarrollo.

## MA · Masa de acero con la parrilla superior (pendiente de la fase 12)

`steel_mass_kg` sigue contando solo la parrilla inferior. Se usa:
- como desempate del orden de las alternativas (`engine/optimization/ordering.py`), después del
  volumen;
- **en la búsqueda**: `alternative_generator` conserva un peralte mayor solo si BAJA el acero y
  deja de mirar cuando el mínimo gobierna las dos direcciones.

Ese corte es seguro con la parrilla inferior, porque su mínimo crece con h. Con la superior no lo
es: un peralte mayor pesa más, la excentricidad baja y el acero superior puede dejar de hacer
falta.

- **A.** `steel_mass_kg` = inferior + superior. Exige revisar el corte de la búsqueda, y puede
  cambiar qué alternativas se conservan y su orden.
- **B (recomendada).** Campo nuevo `top_steel_mass_kg` y un total presentado en el metrado y en la
  memoria. El orden y la búsqueda no cambian: siguen con la parrilla inferior, como limitación
  declarada.
- **C.** Dejarlo como está y decirlo en la memoria.
