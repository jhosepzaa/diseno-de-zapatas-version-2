# Análisis previo de M3 (sección T invertida) y M4 (análisis elástico de Winkler)

2026-11-23. Mejoras M3 y M4 de `docs/evaluacion_documentos_externos_2026_11_23.md`, ya decididas en lo general por
el proyectista («Corrida y combinada» y «Opcional, con k_s del EMS»). Antes de escribir código (CLAUDE.md §3 y §17),
este documento separa lo que dice la norma, el modelo y las decisiones que faltan. Nada de esto está implementado.

## M3 · Sección T invertida (corrida y combinada)

**Problema.** El expediente de Tablazo diseña la corrida como una losa (ala) con una viga (alma) encima. El motor
solo conoce la sección rectangular B × h, así que, para el mismo momento longitudinal, da un peralte uniforme mucho
mayor y un volumen de concreto que no se puede comparar.

**Modelo.** Ala B × hf a todo lo largo y alma bw × (h − hf) sobre el eje de los elementos.

| Efecto | Sección | Lo que ya existe |
|---|---|---|
| Presión de contacto, estabilidad | huella B × L, peso del concreto en T y del relleno sobre el ala | `self_weight.py` (hay que añadir la forma T, una sola fórmula) |
| Flexión longitudinal | T: con tracción arriba (entre columnas) el ala comprime y la sección es T; con tracción abajo (bajo las columnas), rectangular de ancho bw | diagrama longitudinal de hoy, `design_flexure` para el rectángulo; T nueva |
| Cortante longitudinal | alma bw·d, Vn = Vc + Vs con estribos (decidido) | `engine/beam/beam_shear.py` (Vc, separación máxima) |
| Flexión y cortante transversales | ala en voladizo desde la cara del alma, por metro, con la presión pico | `strip_footing.per_meter_transverse_demand` |
| Punzonamiento | como hoy (decidido) | `check_punching_shear` |

**Decisiones que faltan.**

- **M3-1, E.060 §15.7.** «la altura de las zapatas, medida sobre el refuerzo inferior» no menor de 300 mm: ¿rige el
  peralte del ALA, el del alma o el total? Recomendación: el del ala, porque es la losa que trabaja como zapata en
  voladizo; el alma es una viga.
- **M3-2, punzonamiento.** Con d del peralte total, el perímetro crítico (a d/2 de la cara) puede salir del alma y
  pasar por el ala, más delgada: usar el total sería del lado inseguro. Recomendación: exigir bw ≥ c + d (el perímetro
  cae entero en el alma) y, si no se cumple, punzonar con el d del ala.
- **M3-3, búsqueda.** Recomendación: bw desde el lado transversal mayor de los elementos, en pasos de 5 cm; hf y h en
  sus propios rangos; el orden de siempre (menor volumen).
- **M3-4, estribos del alma.** ¿El alma es una viga de cimentación sujeta a §21.12.3 (como las vigas de conexión, con
  la exigencia por sistema de E.030), o basta el diseño por cortante de §11.5? Recomendación: §11.5 con el mínimo de
  §11.5.6, porque el alma no une zapatas independientes; es parte de la propia zapata.

Diff esperado: ninguno en los congelados. La T es una opción que se declara; sin declararla todo sigue rectangular.

## M4 · Análisis elástico de Winkler (opcional, con k_s del EMS)

**Norma.** E.060 §15.2.6 pide evaluar la conexión según la rigidez y no da método (TBD-C1, D13-3 A). E.050 art. 14.3
menciona el «coeficiente de balasto» entre los parámetros que el PR obtiene del EMS: k_s es dato del proyectista,
nunca un valor por defecto (CLAUDE.md §1).

**Modelo.** Viga de Euler-Bernoulli sobre resortes de rigidez k_s·B por metro, por elementos finitos (pocos cientos de
elementos), con las cargas de los elementos en su posición real. Contacto unilateral: se iteran los resortes en
tracción hasta que ninguno tracciona. Rigidez EI con Ec de E.060 §8.5 e I declarada: bruta (Ig) o fisurada. E.060
§10.10.4 da 0,35 Ig para vigas, pero en el contexto del análisis de segundo orden; usarlo en la cimentación es una
lectura, no un requisito.

**Invariantes.** ΣF y ΣM de la reacción igual a las cargas en cada combinación; con k_s → ∞ relativo a EI, el
diagrama tiende al rígido de hoy (prueba de convergencia); con EI → ∞, la presión es la recta de hoy.

**Decisiones que faltan.**

- **M4-1, presión admisible.** Con Winkler la presión se concentra bajo las columnas. ¿qmax ≤ qa se verifica con la
  presión de Winkler, con la del cuerpo rígido (E.060 §15.2, distribución lineal, la de hoy) o con la mayor de las dos?
  Recomendación: la mayor, para que elegir Winkler no pueda dejar pasar una zapata que el modelo de hoy rechaza.
- **M4-2, rigidez.** ¿Ig, 0,35 Ig (lectura de §10.10.4), o el proyectista elige entre las dos? Recomendación: que la
  declare el proyectista, sin valor por defecto, como el k_s.
- **M4-3, §15.2.6.** Declarar Winkler con su k_s responde §15.2.6 igual que la declaración de cuerpo rígido: la
  corrida deja de quedar NO VERIFICADA por ese motivo. Recomendación: sí.
- **M4-4, diseño.** Flexión y cortante longitudinales con la envolvente de Winkler y del rígido, o solo con Winkler.
  Recomendación: solo Winkler cuando se declara, porque es el modelo que el proyectista eligió y el rígido no es una
  cota superior de los momentos (puede subestimar el momento bajo las columnas).

Diff esperado: ninguno en los congelados; Winkler solo existe si se declara.

## Decisiones del proyectista (2026-11-23)

- **M3-1 y M3-2:** §15.7 al peralte del ALA; punzonamiento con el d total solo si bw ≥ c + d (el perímetro cae entero
  en el alma); si no, con el d del ala.
- **M3-4:** estribos del alma por §11.5 (Vc + Vs) con el mínimo de §11.5.6; no §21.12.3.
- **M4-1:** qmax ≤ qa con la MAYOR de la presión de Winkler y la del cuerpo rígido.
- **M4-2:** siempre Ig (sección bruta), con Ec de §8.5.
- Pendientes de confirmar antes de implementar M4: M4-3 y M4-4. M3-3 (búsqueda) se implementa como se recomienda.
