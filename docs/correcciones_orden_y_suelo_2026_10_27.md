# Correcciones del 2026-10-27 · orden sin pesos, roca, base de presión y peralte efectivo

Pedido del proyectista (2026-10-27), con sus decisiones:

| # | Pedido | Decisión | Estado |
|---|---|---|---|
| 1 | Quitar los parámetros de optimización del motor | Orden por **menor volumen de concreto**; si empatan, menor masa de acero; luego el id | Hecho |
| 2 | Al marcar «Cimentación sobre roca», decir que se deja de exigir Df ≥ 0,80 m | Texto en el panel de suelo | Hecho |
| 3 | Describir la presión bruta y la neta | Descripción según la opción elegida | Hecho |
| 4 | Reconocer siempre el peralte efectivo | §15.7 siempre sobre `d`; opción de peralte total retirada | Hecho |
| 5 | Recubrimiento de 7 cm | **Se mantiene 75 mm** en todas las zapatas (E.060 designada §7.7.1 a), sin notas añadidas | Sin cambio en el motor; corregido el documento que decía 70 mm |

## 1. Orden sin pesos

- **Motor:** `engine/optimization/ordering.py` es el único criterio de las tres tipologías:
  `order_key = (volumen de concreto, masa de acero, id)`.
  - Se retiró `engine/optimization/scoring.py`: `ScoreWeights`, la puntuación y la
    normalización.
  - `ranker.RankingResult` pasa a tener `all_ranked` y no `weights`.
  - La combinada y la conectada devuelven `Ranked…Alternative`, sin puntuación.
  - `arming_ranker`, el ordenador interno de opciones de armado (no expuesto en la API),
    conserva sus pesos y su `MetricBreakdown`.
- **API:**
  - sin `weights` en la petición; un proyecto anterior que lo trae lo ve ignorado;
  - sin `score` ni `score_breakdown` en las respuestas;
  - en la asociación C3, `design.weights` es un campo retirado declarado (`RETIRED_FIELDS`):
    se acepta y la clave de cálculo no cambia; cualquier otro campo desconocido sigue
    siendo un 422.
- **Pantalla:**
  - sin el panel «Criterio de optimización»;
  - sin columnas de puntuación en resultados, comparador, combinada ni conectada;
  - la tabla se ordena por «Orden del motor»;
  - una nota explica el criterio (`ui/src/lib/orden.ts`).
- **Memoria de la conectada:** sin la columna «Puntuación»; la nota del orden usa
  `ORDER_CRITERION_NOTE`.
- **Efecto medido** con el ejemplo de la aislada en pantalla (545 aceptadas):
  - la recomendada no cambia: ALT-111, 2,60 × 2,20 × 0,40 m, 2,288 m³;
  - las posiciones 2 a 5 del Top-5 sí cambian: antes ALT-092, 036, 093 y 114; ahora ALT-090,
    178, 155 y 226.
- **Congelamientos:** `baseline.json` y `baseline_connected.json` no incluyen orden ni
  puntuación, y no cambian.

## 2–3. Suelo

`ui/src/components/SharedInputs.tsx`:
- con la roca marcada aparece «Se deja de exigir la profundidad mínima Df ≥ 0,80 m.»;
- la base de presión describe la bruta (presión total en el desplante, con zapata y
  relleno) o la neta (la bruta menos γ·Df).

Prueba: `ui/src/components/SharedInputs.test.tsx`.

## 4. Peralte efectivo

- **Motor:** `MinDepthInterpretation` conserva solo `EFFECTIVE_DEPTH`, y `min_depth_rule`
  compara siempre `d`.
- **API:** `min_depth_interpretation` admite solo `"EFFECTIVE_DEPTH"`; `TOTAL_DEPTH` es un
  422 en vez de un recálculo silencioso.
- **Pantalla:** sin el selector.
- **Documentación:** `docs/normativa/peralte_minimo_zapatas.md` actualizado, y corregido el
  recubrimiento que citaba (75 mm, no 70).

## Referencias de contrato (§11) · regeneradas el 2026-10-29 con aprobación

Diff en `docs/analisis/orden_2026_10_27/diff_referencias.txt`:
- `docs/contratos/ejemplos/{aislada,combinada,conectada}.respuesta.json` pierden `score` y
  `score_breakdown`. La aislada además actualiza el texto de la limitación
  `min_depth_interpretation`.
- En las tres, la recomendada, el orden del Top, las filas de la tabla y los estados son
  iguales.
- `docs/contratos/ejemplos/aislada.zapata.json` pierde `weights`, que ya no forma parte del
  contrato.

Pruebas que fallan hasta regenerarlas:
- `test_d9…[aislada, combinada, conectada]`;
- `test_contratos_primer_entregable::test_abrir_proyecto…[aislada]`.

**Regeneradas el 2026-10-29**, con la aprobación del proyectista del mismo día, por
`docs/analisis/orden_2026_10_27/regenerar_referencias_contrato.py`:
- **Qué cambió:** lo enumerado arriba y nada más. El script se detiene ante cualquier otra
  diferencia, y no encontró ninguna:
  - aislada, 4 diferencias;
  - combinada, 1;
  - conectada, 2.
- **Qué se conserva:** `elapsed_seconds` y los finales de línea CRLF de las referencias.
- **Resultado:** las 4 pruebas pasan, y las 233 pruebas que leen estos ejemplos también.
- **Congelamientos:** `tests/freeze/` no se tocó.
