# Fase 13 · paso 4 · Zapata corrida armada (2026-11-08)

Decisiones: D13-1 A, D13-3 A y D13-7 (`docs/fase13_analisis_cimentacion_corrida.md` §9), más las
del proyectista del 2026-11-08:

| Decisión | Queda así |
|---|---|
| Transversal | **Por metro, con la presión pico** a lo largo de la corrida y desde la sección del muro. El mismo armado corre en toda la longitud |
| Punzonamiento | **Solo las columnas.** Para el muro continuo, una entrada INFO: gobierna el cortante como viga |
| Ciclópeo | Se mantienen C2 y D13-5 a. En este edificio ninguna cimentación lo usa: A y E tienen columnas de pórtico, y B, D y C no son corridas. El material queda para después |
| Planta | Diff de `baseline_proyecto.json` aprobado e integración en `main` (`8fee863`) |

## Modelo

La corrida comparte con la combinada el modelo longitudinal (varias cargas sobre un cuerpo rígido),
y por eso usa su solver con `strip=StripDeclaration`. **Sigue siendo otra tipología:** contrato,
rutas y clasificación propios, y la combinada no cambia sin ese argumento.

| Pieza | Comportamiento |
|---|---|
| Clasificación | `e050_soils.check_continuous_foundation`: L > 10B (E.050 5.17). Con L ≤ 10B, FAIL por alcance, el espejo de H6 |
| Rigidez (D13-3 A) | `strip_rigid_body`: declarado, INFO; sin declarar, NO VERIFICADO sin `open_tbd` (dato de proyecto) |
| Longitudinal | El diagrama, las dos caras y el cortante de la combinada. Los nudos del muro entran como `APOYO_SIN_SECCION` |
| Transversal | `strip_footing.per_meter_transverse_demand`: integrales exactas de q⁺ en la línea del extremo más cargado. `q⁺` es convexa, de modo que el máximo está en un extremo. El armado se diseña con Mu/m × L y b = L, equivalente a por metro, para que metrado, escena y memoria sirvan sin cambios |
| Cortante transversal | Por metro, b_w = 1 m, a d de la sección del muro |
| Desarrollo y acero superior | Desde la CARA del muro (M3 B) |
| Punzonamiento y anclaje | Una entrada por columna; una por el muro (`punching_<muro>`, `anchorage_<muro>`), ninguna por nudo |
| Búsqueda automática | `strip_search_ranges`: longitud = la de sus elementos; ancho entre Df/B ≤ 5 y L > 10B. Heurística declarada en `search_note` |

API: `POST /api/design-strip` y `POST /api/report-strip`, con `StripDesignRequest` =
`CombinedDesignRequest` + `strip` (`wall_label`, `wall_thickness_m`, `rigid_body_declaration`,
`wall_vertical_bar`, `wall_vertical_bar_hooked`). `/api/units/rewrite` admite `typology = "corrida"`.
La respuesta es `CombinedDesignResponse`.

## Defecto corregido de paso

Sin momento positivo, el «máximo» del diagrama caía en el extremo libre con M = 0, y la combinada
exigía allí la longitud de desarrollo con 0 cm disponibles: rechazaba la geometría sin que hubiera
demanda. Ahora la referencia es el centro, como en la cara superior con solo el mínimo. Ningún caso
congelado cambia.

## Pruebas

`tests/test_fase13_corrida.py` (9): presión uniforme y presión pico con excentricidad en los dos
sentidos reconstruidas a mano, clasificación, declaración, punzonamiento, desarrollo, rangos
automáticos, API, memoria y unidades. Mutación (`/3` → `/2` en el momento): falla una; revertida.

## Pendiente

- **Interfaz** de la corrida y dibujo del muro en la escena.
- **Lindero:** A y E están en el lindero; sin el doble lindero (paso 5, D13-4 A), la presión de
  contacto los rechaza. Es lo esperado (hallazgo 3 del análisis).
- **Concreto simple y ciclópeo** (C1, C2, C3): sin implementar. Ninguna petición los admite.
