# Fase 12 · salida de `docs/datos/fase12_diff_ejemplos_contrato.py` sobre `d726a09` (2026-11-07)

## aislada

### Respuesta de /api/design

- Claves nuevas: 6 apariciones, 6 rutas distintas
  - `top[ALT-001].top_rebar_x_label` ×1
  - `top[ALT-001].top_rebar_y_label` ×1
  - `top[ALT-001].trace[anchorage]` ×1
  - `top[ALT-001].trace[design_field]` ×1
  - `top[ALT-001].trace[top_reinforcement_x]` ×1
  - `top[ALT-001].trace[top_reinforcement_y]` ×1
- Claves que desaparecen: 0
- Listas de distinta longitud: 0
- Orden relativo de las entradas que ya existían cambia en: ninguna lista
- Prosa (`hypotheses`, no congelada) que cambia: 0
- Valores que cambian (fuera de la prosa): 0

### Petición devuelta por /api/units/rewrite

- Claves nuevas: 8 apariciones, 8 rutas distintas
  - `column.element_type` ×1
  - `column.vertical_bar` ×1
  - `column.vertical_bar_hooked` ×1
  - `search.self_weight_dead_load_factor` ×1
  - `search.top_cover` ×1
  - `search.top_hook_type_x` ×1
  - `search.top_hook_type_y` ×1
  - `soil.FS_overturning_seismic_required` ×1
- Claves que desaparecen: 0
- Listas de distinta longitud: 0
- Orden relativo de las entradas que ya existían cambia en: ninguna lista
- Prosa (`hypotheses`, no congelada) que cambia: 0
- Valores que cambian (fuera de la prosa): 0

## combinada

### Respuesta de /api/design-combined

- Claves nuevas: 5 apariciones, 5 rutas distintas
  - `status_summary.NO VERIFICADO` ×1
  - `top[COMB-001].trace[anchorage_C1]` ×1
  - `top[COMB-001].trace[anchorage_C2]` ×1
  - `top[COMB-001].trace[design_field]` ×1
  - `top[COMB-001].trace[top_reinforcement_y]` ×1
- Claves que desaparecen: 1
  - `status_summary.PASS`
- Listas de distinta longitud: 2
  - `accepted_and_compliant`: 1 → 0
  - `not_verified`: 0 → 1
- Orden relativo de las entradas que ya existían cambia en: ninguna lista
- Prosa (`hypotheses`, no congelada) que cambia: 5
- Valores que cambian (fuera de la prosa): 14
  - `accepted_and_compliant_count`: 1 → 0
  - `can_claim_compliance`: true → false
  - `comparison[COMB-001].status`: "PASS" → "NO VERIFICADO"
  - `comparison[COMB-001].status_label`: "CONFORME" → "NO VERIFICADA"
  - `not_verified_count`: 0 → 1
  - `scene.status`: "PASS" → "NO VERIFICADO"
  - `scene.status_label`: "CONFORME" → "NO VERIFICADA"
  - `scene.status_note`: "" → "Esta alternativa NO puede presentarse como conforme: sobrevive al barrido porque ninguna verificación implementada la d
  - `search_note`: "" → "De las 1 alternativa(s) aceptada(s), 1 NO VERIFICADA(S). Aceptada significa que ninguna verificación implementada la de
  - `top[COMB-001].scene.status`: "PASS" → "NO VERIFICADO"
  - `top[COMB-001].scene.status_label`: "CONFORME" → "NO VERIFICADA"
  - `top[COMB-001].scene.status_note`: "" → "Esta alternativa NO puede presentarse como conforme: sobrevive al barrido porque ninguna verificación implementada la d
  - `top[COMB-001].status`: "PASS" → "NO VERIFICADO"
  - `top[COMB-001].status_label`: "CONFORME" → "NO VERIFICADA"

### Petición devuelta por /api/units/rewrite

- Claves nuevas: 8 apariciones, 5 rutas distintas
  - `columns[].element_type` ×2
  - `columns[].vertical_bar` ×2
  - `columns[].vertical_bar_hooked` ×2
  - `search.self_weight_dead_load_factor` ×1
  - `soil.FS_overturning_seismic_required` ×1
- Claves que desaparecen: 0
- Listas de distinta longitud: 0
- Orden relativo de las entradas que ya existían cambia en: ninguna lista
- Prosa (`hypotheses`, no congelada) que cambia: 0
- Valores que cambian (fuera de la prosa): 0

## conectada

### Respuesta de /api/design-connected

- Claves nuevas: 8 apariciones, 8 rutas distintas
  - `trace[zap_ext/anchorage]` ×1
  - `trace[zap_ext/design_field]` ×1
  - `trace[zap_ext/top_reinforcement_x]` ×1
  - `trace[zap_ext/top_reinforcement_y]` ×1
  - `trace[zap_int/anchorage]` ×1
  - `trace[zap_int/design_field]` ×1
  - `trace[zap_int/top_reinforcement_x]` ×1
  - `trace[zap_int/top_reinforcement_y]` ×1
- Claves que desaparecen: 0
- Listas de distinta longitud: 0
- Orden relativo de las entradas que ya existían cambia en: ninguna lista
- Prosa (`hypotheses`, no congelada) que cambia: 0
- Valores que cambian (fuera de la prosa): 2
  - `accepted[CONN-001].implemented_checks_status`: "PASS" → "NO VERIFICADO"
  - `comparison[CONN-001].implemented_checks_status`: "PASS" → "NO VERIFICADO"

### Petición devuelta por /api/units/rewrite

- Claves nuevas: 11 apariciones, 11 rutas distintas
  - `exterior.element_type` ×1
  - `exterior.top_hook_type_x` ×1
  - `exterior.top_hook_type_y` ×1
  - `exterior.vertical_bar` ×1
  - `exterior.vertical_bar_hooked` ×1
  - `interior.element_type` ×1
  - `interior.top_hook_type_x` ×1
  - `interior.top_hook_type_y` ×1
  - `interior.vertical_bar` ×1
  - `interior.vertical_bar_hooked` ×1
  - `soil.FS_overturning_seismic_required` ×1
- Claves que desaparecen: 0
- Listas de distinta longitud: 0
- Orden relativo de las entradas que ya existían cambia en: ninguna lista
- Prosa (`hypotheses`, no congelada) que cambia: 0
- Valores que cambian (fuera de la prosa): 0
