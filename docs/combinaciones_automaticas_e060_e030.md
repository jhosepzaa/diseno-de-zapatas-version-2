# Combinaciones generadas por el programa · E.060 + E.030 · 2026-10-23

**Decisión del proyectista (2026-10-23).** En lugar de escribir combinaciones de servicio y
últimas, se declaran por columna los casos de carga y el programa forma todas las
combinaciones. Motivo, en palabras del proyectista: en la envolvente la combinación última
que gobierna varía, y la memoria debe poder mostrar la envolvente completa con todas las
combinaciones.

Respuestas a las cuatro preguntas de diseño:

| Pregunta | Decisión |
|---|---|
| Datos por columna | CM y CV con P, Mx y My; sismo X y sismo Y como casos independientes, cada uno con P, Mx y My |
| Combinaciones de servicio | Criterio E.060 + E.030: CM + CV, CM + CV ± S y CM ± S. Sismo ×0,8 en el suelo y sin reducir en la estabilidad |
| Cortante del sismo (H) | No se pide por defecto. Una opción «verificar deslizamiento y volteo» la pide al activarse |
| Alcance | Las tres tipologías, como ingreso por defecto. Los modos anteriores quedan como opción avanzada y en la API |

## Requisito normativo, interpretación, hipótesis e implementación

**Requisito normativo.**
- E.060 §9.2: las combinaciones factorizadas. Ec. 9-1: «1.4 CM + 1.7 CV»; ec. 9-4 y 9-5,
  con sismo a nivel de resistencia. Plantillas ya verificadas en las páginas 54–55 del PDF
  designado (`engine/domain/load_templates.py`).
- E.060 §15.2.2: el área de la base se determina «a partir de las fuerzas y momentos no
  amplificados (en servicio)».
- E.030 art. 29: «Cuando se realicen verificaciones por esfuerzos admisibles, las fuerzas
  sísmicas obtenidas con esta Norma Técnica se multiplican por 0,8». El art. 62.2 lo aplica a
  las presiones en el suelo, y E.060 §15.2.5 lo permite.
- E.030 art. 64.2: el factor de seguridad al volteo se calcula «sin considerar la reducción
  establecida en el artículo 29».

**Interpretación declarada.** E.020 art. 19 propone otro esquema, con 0,70 E y el factor α.
Se declara subsidiario («Excepto en los casos indicados en las normas propias de los diversos
materiales estructurales»): rigen E.060 y E.030, como ya hacía `soil_actions`.

**Criterio del programa, elegido por el proyectista.** Las combinaciones de servicio no las
enumera ninguna norma. Las tres adoptadas —CM + CV, CM + CV ± S, CM ± S— cubren la carga
total, el sismo con y sin carga viva y sus dos sentidos. CM ± S es la de mayor excentricidad
cuando la carga viva no está.

**Hipótesis.** Cada sismo actúa en una sola dirección, en sus dos sentidos. Los sismos de
direcciones distintas no se combinan entre sí, porque ningún dato del proyectista dice cómo.

## El conjunto

Para casos `CM`, `CV`, `SX` y `SY` (el sismo a nivel de RESISTENCIA):

| Tipo | Nombre | Expresión | Fuente |
|---|---|---|---|
| Servicio | S1 | CM + CV | E.060 §15.2.2 |
| Servicio | S2 ±SX, S2 ±SY | CM + CV ± S | §15.2.2; ×0,8 en el suelo (E.030 art. 29) |
| Servicio | S3 ±SX, S3 ±SY | CM ± S | ídem; se omite si no hay CV, porque coincidiría con S2 |
| Factorizada | U1 | 1,4 CM + 1,7 CV | E.060 §9.2.1, ec. 9-1 |
| Factorizada | U2 ±SX, U2 ±SY | 1,25 (CM + CV) ± S | E.060 §9.2.3, ec. 9-4 |
| Factorizada | U3 ±SX, U3 ±SY | 0,9 CM ± S | E.060 §9.2.3, ec. 9-5 |

18 combinaciones con dos sismos: 9 de servicio y 9 factorizadas.

## Implementación

- **Motor:** `engine/domain/load_templates.py::standard_combination_set`. Toma los factores
  de las plantillas 9-1, 9-4 y 9-5 (una sola fuente) y rechaza otros tipos de caso, un sismo
  a nivel de servicio o la falta de CM. **Los solvers no cambian**: reciben combinaciones
  derivadas con su composición, igual que en el modo por casos.
- **API:** campo aditivo `combination_set: "E060_E030"` en las tres peticiones. Un
  validador del modelo (`api/schemas.py::_expandir_conjunto_estandar`) lo expande en
  `combination_definitions`, de modo que todos los caminos —diseño, memoria, propuesta de
  acero, C3— reciben las mismas. Es idempotente: una petición reenviada no cambia, y mezclar
  definiciones propias se rechaza. Fuerza `allow_seismic_reduction_80pct`, porque E.030 art.
  29 dice «se multiplican»; la reducción la aplica `depth_solver.soil_actions`, la
  implementación única de siempre.
- **Ruta nueva:** `POST /api/load-combinations/standard`, la misma función, para que la
  interfaz muestre lo que se va a calcular sin formarlo ella.
- **Memoria:** `engine/reports/load_envelope.py`. En la combinada y la conectada, una
  sección con todas las combinaciones de cada columna, con su expresión, y la que gobierna
  cada verificación. En la aislada, la columna «Expresión» y la nota del criterio en su
  sección 4, que ya listaba todas las combinaciones y las gobernantes.
- **Interfaz:** `ui/src/components/CargasPorTipo.tsx`, compartido por los tres paneles. El
  modo se lee de la petición (`modoDeCargas`). La casilla de la reducción al 80 % aparece
  marcada y bloqueada en este modo. Los datos de ejemplo de las tres tipologías pasan a este
  modo.

## Evidencia

`tests/test_combinaciones_automaticas_e060_e030.py`:
- el conjunto exacto, escrito a mano;
- los factores comparados con las plantillas;
- los rechazos;
- **equivalencia en las tres tipologías**: generar da exactamente la misma respuesta que
  declarar a mano esas 18 definiciones con la reducción activa, comparando alternativas reales
  y no resultados vacíos;
- combinaciones derivadas a mano: U2 +SX, P = 1,25·420 + 40 = 565 kN; S2 +SX en el suelo,
  P = 420 + 0,8·40 = 452 kN;
- la cortante del sismo activa el deslizamiento con FS = μ·N/H.

## Lo que no cambia

Los casos congelados, los modos de cargas anteriores y sus pruebas siguen como estaban: este
modo es aditivo. La reducción al 80 % por defecto sigue apagada en los modos avanzados.
