# Losa de cimentación (platea): solución B, planteada y sin implementar (2026-11-24)

Pedido del proyectista (2026-11-24): «implementa A y deja planteada la B». Este documento plantea la B. **No contiene
decisiones**: enumera las que hacen falta antes de escribir una línea del motor (CLAUDE.md §3 y §17, análisis).

## 1. Por qué aparece

Proyecto «16-11» (24 columnas y 13 placas en un lote de 6,90 × 18,25 m), «Proponer toda la cimentación»:

| Sistema declarado (X / Y) | Antes de A | Con A |
|---|---|---|
| sin declarar | sistema T5: 20 zapatas, 27 vigas, 65,6 m³ | igual |
| pórticos / muros estructurales, dual / dual | la fusión AC-7 une todo en UNA zapata, el motor la rechaza («footings: List should have at least 2 items») y quedan 4 aisladas y 33 elementos sin propuesta | sistema T5 entregado, vigas cortas NO VERIFICADAS, traza `ac7_platea` |
| muros estructurales / albañilería | fusión parcial (solo las vigas en X), el sistema fundido despega: 4 aisladas y 33 sin propuesta | **igual**: A no cubre este caso (§5) |

Las 27 vigas del sistema tienen ℓn < 4h (ℓn de 0,00 a 2,65 m) y las zapatas cubren 73,2 m² de 125,9 m² del lote
(58 %). Las zapatas casi se tocan: la cimentación ya trabaja como una losa.

## 2. Lo que dicen las fuentes admitidas

Textos confirmados en `docs/normativa/texto/` (extractos `-raw`):

- **E.050 5.24** (definición): «Cimentación constituida por una losa rígida sobre la cual se apoyan varias columnas o
  placas.»
- **E.050 23.2**: las plateas son cimentaciones SUPERFICIALES; **23.3**: deben tener forma regular (la misma tabla de
  formas de H6).
- **E.050 26.3**: «Las plateas de cimentación son losas rígidas de concreto armado con acero en dos direcciones»,
  apoyadas sobre relleno controlado con viga perimetral confinante (peralte mínimo 0,40 m, 0,80 m si el relleno pasa
  de 0,80 m). Las vigas interiores, el espesor de la losa y el peralte de las vigas los determina el proyectista.
- **E.050 17.3**: en el asentamiento con sótanos se puede descontar el peso del suelo excavado (el motor no calcula
  asentamientos).
- **E.060 15.1.1**: el capítulo 15 se aplica, «cuando sean aplicables», a zapatas combinadas y losas de cimentación.
- **E.060 15.10.1 a 15.10.4**: diseño para las cargas amplificadas y las reacciones inducidas; **no** se usan el
  Método Directo ni el de Coeficientes del capítulo 13 (15.10.2); la presión del terreno «debe ser consistentes con
  las propiedades del suelo y la estructura» (15.10.3); refuerzo mínimo según 10.5.4 (15.10.4).
- **E.060 21.10.5** (solo edificaciones de **muros de ductilidad limitada**): uñas de borde de al menos 600 mm o dos
  veces el espesor de la losa, uñas interiores de dos veces el espesor, ancho no menor que el espesor ni que 250 mm, y
  capacidad portante del relleno especificada en planos. Hay que decidir si el proyecto es de ese sistema (§4, B-7).

Lo que **no** dicen: un método de análisis (rígido, Winkler, placa sobre resortes), una sección crítica de flexión
para la losa ni un criterio de cuándo pasar de zapatas a platea. Eso es hipótesis de modelación o criterio del
programa, y se decide.

## 3. Alcance propuesto

Una losa rectangular de espesor uniforme bajo todos los elementos de un grupo, con su viga perimetral (E.050 26.3),
sobre el suelo del proyecto. Placas rectangulares y columnas, como en las otras tipologías. Fuera de alcance: losas
no rectangulares, sótanos, asentamientos y losas postensadas.

## 4. Decisiones que hacen falta

| # | Pregunta | Alternativas razonables | Lo que cambia |
|---|---|---|---|
| B-1 | Modelo de la presión de contacto | (a) losa RÍGIDA: plano de presión por equilibrio, el mismo `unilateral_contact`; (b) placa sobre resortes (Winkler 2D, k_s del EMS, como M4 en 1D); (c) (a) para el suelo y (b) para el diseño | (a) es lo que el motor ya sabe hacer y lo que E.050 26.3 llama «losa rígida», pero exige demostrar la rigidez (§15.2.6, como TBD-C1); (b) exige un solver de placas nuevo y k_s, que no se supone |
| B-2 | Esfuerzos de la losa | (a) franjas de columnas en las dos direcciones con la presión del modelo B-1 (pórtico equivalente sin los coeficientes del cap. 13, que 15.10.2 prohíbe); (b) elementos finitos de placa | (a) es auditable a mano; (b) es más fiel y mucho más costoso de verificar |
| B-3 | Punzonamiento | cada columna y cada placa con la sección crítica de §11.12 y la causa explícita (`PunchingFailureCause`), con la carga de cada una en su posición real (como `inner_planes`) | Ninguna alternativa razonable distinta: se pide confirmarlo |
| B-4 | Viga perimetral | (a) dato del proyectista con los mínimos de E.050 26.3; (b) buscada | Su peralte entra en la rigidez de B-1 |
| B-5 | Cuándo proponer platea en la planta | (a) solo cuando la fusión AC-7 colapsa (lo que hoy entrega A); (b) también por cobertura del lote (p. ej. ≥ 50 %, criterio del programa); (c) siempre como alternativa comparada por volumen | Ninguna regla es normativa; la eligen el proyectista y el agente |
| B-6 | Peralte mínimo | §15.7 sobre d, como las otras tipologías, más lo que salga de B-1 | Confirmar que §15.7 se aplica a la losa |
| B-7 | Edificios de muros de ductilidad limitada | aplicar §21.10.5 solo si el proyecto lo declara (sistema de E.030 por dirección) | Sin declararlo, uñas NO VERIFICADAS sin `open_tbd` |
| B-8 | Estabilidad | volteo y deslizamiento de la losa entera con las reglas de `engine/soil/stability.py` | Paridad con las tres tipologías |

## 5. Lo que A no resuelve y conviene decidir aparte

Con muros estructurales en X y albañilería en Y la fusión es parcial: solo las vigas en X son de §21.4 o §21.5. Las
filas fundidas despegan y el sistema queda sin solución, de modo que la planta vuelve a las aisladas. A solo actúa
cuando la fusión deja una sola zapata. Extensión posible, **pendiente de decisión**: si el sistema fundido no tiene
solución, entregar el sistema sin fundir con las vigas cortas NO VERIFICADAS y la misma traza. Cambia lo que la planta
entrega en ese caso; ningún baseline lo contiene.

## 6. Capas que tocaría

- `engine/foundation/mat_foundation.py` (nuevo) y su búsqueda, o una extensión del grupo de zapatas;
- `/api/design-mat`, informes y escena 3D;
- planta: la regla de B-5 en `planta/total.py` y `planta/grupo_zapatas.py` (sesión de planta);
- pruebas: reconstrucción a mano del plano de presión y de una franja, punzonamiento por elemento y paridad
  (`COMUNES_A_LAS_TRES`, que pasaría a cuatro tipologías);
- `docs/`, la memoria y las instrucciones del agente.
