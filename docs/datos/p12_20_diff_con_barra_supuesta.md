# P12-20 · experimento: barra vertical 1/2" con gancho supuesta en TODO elemento (2026-11-07)

Salida del mismo script con un parche TEMPORAL en `engine/foundation/supported_element.py` que toma 1/2" con gancho cuando falta el dato. El parche se revirtió; no está en el repositorio. Sirve para medir qué pasaría si se declarara la barra en los datos congelados.

## baseline.json

### 01_cuadrada_centrada

- trazas nuevas: `anchorage`, `design_field`, `top_reinforcement_x`, `top_reinforcement_y`
- campos nuevos (∅ → valor): `anchorage.*` ×1, `design_field.*` ×1, `top_reinforcement_x.*` ×1, `top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)

### 02_momento_uniaxial

- trazas nuevas: `anchorage`, `design_field`, `top_reinforcement_x`, `top_reinforcement_y`
- campos nuevos (∅ → valor): `anchorage.*` ×1, `design_field.*` ×1, `top_reinforcement_x.*` ×1, `top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)

### 03_momento_biaxial

- trazas nuevas: `anchorage`, `design_field`, `top_reinforcement_x`, `top_reinforcement_y`
- campos nuevos (∅ → valor): `anchorage.*` ×1, `design_field.*` ×1, `top_reinforcement_x.*` ×1, `top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)

### 04_limite_nucleo_central

- trazas nuevas: `anchorage`, `design_field`, `top_reinforcement_x`, `top_reinforcement_y`
- campos nuevos (∅ → valor): `anchorage.*` ×1, `design_field.*` ×1, `top_reinforcement_x.*` ×1, `top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)
- trazas_en_fallo: ["contact_pressure", "development_x", "punching", "shear_x"] → ["anchorage", "contact_pressure", "development_x", "punching", "shear_x"]
- n_descartes: 4 → 5

### 05_falla_capacidad_portante

- trazas nuevas: `anchorage`, `design_field`, `top_reinforcement_x`, `top_reinforcement_y`
- campos nuevos (∅ → valor): `anchorage.*` ×1, `design_field.*` ×1, `top_reinforcement_x.*` ×1, `top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)

### 06_falla_punzonamiento

- trazas nuevas: `anchorage`, `design_field`, `top_reinforcement_x`, `top_reinforcement_y`
- campos nuevos (∅ → valor): `anchorage.*` ×1, `design_field.*` ×1, `top_reinforcement_x.*` ×1, `top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)
- trazas_en_fallo: ["punching"] → ["anchorage", "punching"]
- n_descartes: 1 → 2

### 07_falla_flexion

- trazas nuevas: `anchorage`, `design_field`, `top_reinforcement_x`, `top_reinforcement_y`
- campos nuevos (∅ → valor): `anchorage.*` ×1, `design_field.*` ×1, `top_reinforcement_x.*` ×1, `top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)
- trazas_en_fallo: ["contact_pressure", "flexure_x", "flexure_y", "min_depth", "punching", "rebar_options_development_x", "rebar_options_development_y", "rebar_x", "rebar_y", "shear_x", "shear_y"] → ["anchorage", "contact_pressure", "flexure_x", "flexure_y", "min_depth", "punching", "rebar_options_development_x", "rebar_options_development_y", "rebar_x", "rebar_y", "shear_x", "shear_y"]
- n_descartes: 11 → 12

### 08_falla_cortante_unidireccional

- trazas nuevas: `anchorage`, `design_field`, `top_reinforcement_x`, `top_reinforcement_y`
- campos nuevos (∅ → valor): `anchorage.*` ×1, `design_field.*` ×1, `top_reinforcement_x.*` ×1, `top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)

### 09_rectangular_reparto_direccion_corta

- trazas nuevas: `anchorage`, `design_field`, `top_reinforcement_x`, `top_reinforcement_y`
- campos nuevos (∅ → valor): `anchorage.*` ×1, `design_field.*` ×1, `top_reinforcement_x.*` ×1, `top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)

### 10_fuerzas_horizontales

- trazas nuevas: `anchorage`, `design_field`, `top_reinforcement_x`, `top_reinforcement_y`
- campos nuevos (∅ → valor): `anchorage.*` ×1, `design_field.*` ×1, `top_reinforcement_x.*` ×1, `top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)

### 11_sismica_con_horizontales

- trazas nuevas: `anchorage`, `design_field`, `top_reinforcement_x`, `top_reinforcement_y`, `uplift_top_steel`
- campos nuevos (∅ → valor): `anchorage.*` ×1, `design_field.*` ×1, `top_reinforcement_x.*` ×1, `top_reinforcement_y.*` ×1, `uplift_top_steel.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)

### 12_columna_rectangular_beta_alto

- trazas nuevas: `anchorage`, `design_field`, `top_reinforcement_x`, `top_reinforcement_y`
- campos nuevos (∅ → valor): `anchorage.*` ×1, `design_field.*` ×1, `top_reinforcement_x.*` ×1, `top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)

### 13_descentrada_un_eje

- trazas nuevas: `anchorage`, `design_field`, `top_reinforcement_x`, `top_reinforcement_y`
- campos nuevos (∅ → valor): `anchorage.*` ×1, `design_field.*` ×1, `top_reinforcement_x.*` ×1, `top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)

### 14_descentrada_dos_ejes

- trazas nuevas: `anchorage`, `design_field`, `top_reinforcement_x`, `top_reinforcement_y`
- campos nuevos (∅ → valor): `anchorage.*` ×1, `design_field.*` ×1, `top_reinforcement_x.*` ×1, `top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)

### 15_descentrada_voladizo_largo_gobierna

- trazas nuevas: `anchorage`, `design_field`, `top_reinforcement_x`, `top_reinforcement_y`
- campos nuevos (∅ → valor): `anchorage.*` ×1, `design_field.*` ×1, `top_reinforcement_x.*` ×1, `top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)

### 16_columna_de_borde

- trazas nuevas: `anchorage`, `design_field`, `top_reinforcement_x`, `top_reinforcement_y`
- campos nuevos (∅ → valor): `anchorage.*` ×1, `design_field.*` ×1, `top_reinforcement.*` ×41, `top_reinforcement_x.*` ×1, `top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)

### 17_columna_de_esquina

- trazas nuevas: `anchorage`, `design_field`, `top_reinforcement_x`, `top_reinforcement_y`
- campos nuevos (∅ → valor): `anchorage.*` ×1, `design_field.*` ×1, `top_reinforcement.*` ×60, `top_reinforcement_x.*` ×1, `top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)

### 18_borde_con_momento

- trazas nuevas: `anchorage`, `design_field`, `top_reinforcement_x`, `top_reinforcement_y`
- campos nuevos (∅ → valor): `anchorage.*` ×1, `design_field.*` ×1, `top_reinforcement.*` ×41, `top_reinforcement_x.*` ×1, `top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)

### K1_dos_columnas_simetricas

- trazas nuevas: `anchorage_C1`, `anchorage_C2`, `design_field`, `top_reinforcement_y`
- campos nuevos (∅ → valor): `anchorage_C1.*` ×1, `anchorage_C2.*` ×1, `design_field.*` ×1, `top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)

### K2_columna_en_limite_de_propiedad

- trazas nuevas: `anchorage_C1`, `anchorage_C2`, `design_field`, `top_reinforcement_y`
- campos nuevos (∅ → valor): `anchorage_C1.*` ×1, `anchorage_C2.*` ×1, `design_field.*` ×1, `top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)

### K3_tres_columnas_desiguales

- trazas nuevas: `anchorage_C1`, `anchorage_C2`, `anchorage_C3`, `design_field`, `top_reinforcement_y`
- campos nuevos (∅ → valor): `anchorage_C1.*` ×1, `anchorage_C2.*` ×1, `anchorage_C3.*` ×1, `design_field.*` ×1, `top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)

### K4_voladizos_largos_sin_momento_negativo

- trazas nuevas: `anchorage_C1`, `anchorage_C2`, `design_field`, `top_reinforcement_y`
- campos nuevos (∅ → valor): `anchorage_C1.*` ×1, `anchorage_C2.*` ×1, `design_field.*` ×1, `top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)

### S1_barrido_axial

- trazas nuevas: `anchorage`, `design_field`, `top_reinforcement_x`, `top_reinforcement_y`
- campos nuevos (∅ → valor): `anchorage.*` ×1, `depth_trials[3].*` ×3, `design_field.*` ×1, `top_reinforcement_x.*` ×1, `top_reinforcement_y.*` ×1
- CAMBIA [numeros] `contact_pressure.qavg_kPa`: 127.305785 → 127.605785
- CAMBIA [numeros] `contact_pressure.qmax_kPa`: 127.305785 → 127.605785
- CAMBIA [numeros] `contact_pressure.qmin_kPa`: 127.305785 → 127.605785
- CAMBIA [numeros] `d_m`: 0.31075 → 0.35595
- CAMBIA [numeros] `development_x.bar_diameter_mm`: 9.5 → 12.7
- CAMBIA [numeros] `development_x.cb_m`: 0.05 → 0.075
- CAMBIA [numeros] `development_x.clear_spacing_m`: 0.0905 → 0.1373
- CAMBIA [numeros] `development_x.deficit_m`: -0.490119468 → -0.377317605
- CAMBIA [numeros] `development_x.ld_required_m`: 0.334880532 → 0.447682395
- CAMBIA [numeros] `development_x.spacing_m`: 0.1 → 0.15
- CAMBIA [numeros] `development_x.straight_result.ld_before_minimum_m`: 0.334880532 → 0.447682395
- CAMBIA [numeros] `development_x.straight_result.ld_m`: 0.334880532 → 0.447682395
- CAMBIA [numeros] `development_x.utilization`: 0.405915796 → 0.542645327
- CAMBIA [numeros] `development_y.bar_diameter_mm`: 9.5 → 12.7
- CAMBIA [numeros] `development_y.cb_m`: 0.05 → 0.075
- CAMBIA [numeros] `development_y.clear_spacing_m`: 0.0905 → 0.1373
- CAMBIA [numeros] `development_y.deficit_m`: -0.490119468 → -0.377317605
- CAMBIA [numeros] `development_y.ld_required_m`: 0.334880532 → 0.447682395
- CAMBIA [numeros] `development_y.spacing_m`: 0.1 → 0.15
- CAMBIA [numeros] `development_y.straight_result.ld_before_minimum_m`: 0.334880532 → 0.447682395
- CAMBIA [numeros] `development_y.straight_result.ld_m`: 0.334880532 → 0.447682395
- CAMBIA [numeros] `development_y.utilization`: 0.405915796 → 0.542645327
- CAMBIA [numeros] `flexure_x.As_design_m2`: 0.001584 → 0.001782
- CAMBIA [numeros] `flexure_x.As_min_m2`: 0.001584 → 0.001782
- CAMBIA [numeros] `flexure_x.As_required_m2`: 0.00111858461 → 0.000971936368
- CAMBIA [numeros] `flexure_y.As_design_m2`: 0.001584 → 0.001782
- CAMBIA [numeros] `flexure_y.As_min_m2`: 0.001584 → 0.001782
- CAMBIA [numeros] `flexure_y.As_required_m2`: 0.00111858461 → 0.000971936368
- CAMBIA [numeros] `h_m`: 0.4 → 0.45
- CAMBIA [numeros] `punching.Vc_eq_11_33_kN`: 2064.75164 → 2515.48588
- CAMBIA [numeros] `punching.Vc_eq_11_34_kN`: 2141.2195 → 2746.40509
- CAMBIA [numeros] `punching.Vc_eq_11_35_kN`: 1336.01577 → 1627.66733
- CAMBIA [numeros] `punching.Vc_kN`: 1336.01577 → 1627.66733
- CAMBIA [numeros] `punching.Vu_kN`: 626.938865 → 617.350768
- CAMBIA [numeros] `punching.bo_m`: 2.843 → 3.0238
- CAMBIA [numeros] `punching.critical_area_m2`: 0.505165562 → 0.571460402
- CAMBIA [numeros] `punching.critical_offset_m`: 0.155375 → 0.177975
- CAMBIA [numeros] `punching.phi_Vc_kN`: 1135.6134 → 1383.51723
- CAMBIA [numeros] `punching.ratio`: 0.552070681 → 0.446218344
- CAMBIA [numeros] `punching.soil_relief_kN`: 73.0611351 → 82.6492318
- CAMBIA [numeros] `rebar_geometry.d_used_by_engine_m`: 0.31075 → 0.35595
- CAMBIA [numeros] `rebar_geometry.layer_x.bar_diameter_m`: 0.0095 → 0.0127
- CAMBIA [numeros] `rebar_geometry.layer_x.clear_spacing_m`: 0.0905 → 0.1373
- CAMBIA [numeros] `rebar_geometry.layer_x.d_m`: 0.32025 → 0.36865
- CAMBIA [numeros] `rebar_geometry.layer_x.depth_to_bar_center_from_bottom_m`: 0.07975 → 0.08135
- CAMBIA [numeros] `rebar_geometry.layer_x.n_bars`: 23.0 → 15.0
- CAMBIA [numeros] `rebar_geometry.layer_x.spacing_m`: 0.1 → 0.15
- CAMBIA [numeros] `rebar_geometry.layer_y.bar_diameter_m`: 0.0095 → 0.0127
- CAMBIA [numeros] `rebar_geometry.layer_y.clear_spacing_m`: 0.0905 → 0.1373
- CAMBIA [numeros] `rebar_geometry.layer_y.d_m`: 0.31075 → 0.35595
- CAMBIA [numeros] `rebar_geometry.layer_y.depth_to_bar_center_from_bottom_m`: 0.08925 → 0.09405
- CAMBIA [numeros] `rebar_geometry.layer_y.n_bars`: 23.0 → 15.0
- CAMBIA [numeros] `rebar_geometry.layer_y.spacing_m`: 0.1 → 0.15
- CAMBIA [numeros] `rebar_options_x[0].As_min_m2`: 0.001584 → 0.001782
- CAMBIA [numeros] `rebar_options_x[0].As_required_m2`: 0.00111858461 → 0.000971936368
- CAMBIA [numeros] `rebar_options_x[0].overprovision`: 1.34469697 → 1.1952862
- CAMBIA [numeros] `rebar_options_x[0].utilization`: 0.743661972 → 0.836619718
- CAMBIA [numeros] `rebar_options_x[1].As_min_m2`: 0.001584 → 0.001782
- CAMBIA [numeros] `rebar_options_x[1].As_provided_m2`: 0.001677 → 0.001935
- CAMBIA [numeros] `rebar_options_x[1].As_required_m2`: 0.00111858461 → 0.000971936368
- CAMBIA [numeros] `rebar_options_x[1].n_bars`: 13.0 → 15.0
- CAMBIA [numeros] `rebar_options_x[1].overprovision`: 1.05871212 → 1.08585859
- CAMBIA [numeros] `rebar_options_x[1].spacing_m`: 0.175 → 0.15
- CAMBIA [numeros] `rebar_options_x[1].utilization`: 0.944543828 → 0.920930233
- CAMBIA [numeros] `rebar_options_x[2].As_min_m2`: 0.001584 → 0.001782
- CAMBIA [numeros] `rebar_options_x[2].As_provided_m2`: 0.001791 → 0.00199
- CAMBIA [numeros] `rebar_options_x[2].As_required_m2`: 0.00111858461 → 0.000971936368
- CAMBIA [numeros] `rebar_options_x[2].n_bars`: 9.0 → 10.0
- CAMBIA [numeros] `rebar_options_x[2].overprovision`: 1.13068182 → 1.11672278
- CAMBIA [numeros] `rebar_options_x[2].spacing_m`: 0.25 → 0.225
- CAMBIA [numeros] `rebar_options_x[2].utilization`: 0.884422111 → 0.895477387
- CAMBIA [numeros] `rebar_options_y[0].As_min_m2`: 0.001584 → 0.001782
- CAMBIA [numeros] `rebar_options_y[0].As_required_m2`: 0.00111858461 → 0.000971936368
- CAMBIA [numeros] `rebar_options_y[0].overprovision`: 1.34469697 → 1.1952862
- CAMBIA [numeros] `rebar_options_y[0].utilization`: 0.743661972 → 0.836619718
- CAMBIA [numeros] `rebar_options_y[1].As_min_m2`: 0.001584 → 0.001782
- CAMBIA [numeros] `rebar_options_y[1].As_provided_m2`: 0.001677 → 0.001935
- CAMBIA [numeros] `rebar_options_y[1].As_required_m2`: 0.00111858461 → 0.000971936368
- CAMBIA [numeros] `rebar_options_y[1].n_bars`: 13.0 → 15.0
- CAMBIA [numeros] `rebar_options_y[1].overprovision`: 1.05871212 → 1.08585859
- CAMBIA [numeros] `rebar_options_y[1].spacing_m`: 0.175 → 0.15
- CAMBIA [numeros] `rebar_options_y[1].utilization`: 0.944543828 → 0.920930233
- CAMBIA [numeros] `rebar_options_y[2].As_min_m2`: 0.001584 → 0.001782
- CAMBIA [numeros] `rebar_options_y[2].As_provided_m2`: 0.001791 → 0.00199
- CAMBIA [numeros] `rebar_options_y[2].As_required_m2`: 0.00111858461 → 0.000971936368
- CAMBIA [numeros] `rebar_options_y[2].n_bars`: 9.0 → 10.0
- CAMBIA [numeros] `rebar_options_y[2].overprovision`: 1.13068182 → 1.11672278
- CAMBIA [numeros] `rebar_options_y[2].spacing_m`: 0.25 → 0.225
- CAMBIA [numeros] `rebar_options_y[2].utilization`: 0.884422111 → 0.895477387
- CAMBIA [numeros] `rebar_x.As_provided_m2`: 0.001633 → 0.001935
- CAMBIA [numeros] `rebar_x.As_required_m2`: 0.001584 → 0.001782
- CAMBIA [numeros] `rebar_x.diameter_mm`: 9.5 → 12.7
- CAMBIA [numeros] `rebar_x.n_bars`: 23.0 → 15.0
- CAMBIA [numeros] `rebar_x.spacing_m`: 0.1 → 0.15
- CAMBIA [numeros] `rebar_y.As_provided_m2`: 0.001633 → 0.001935
- CAMBIA [numeros] `rebar_y.As_required_m2`: 0.001584 → 0.001782
- CAMBIA [numeros] `rebar_y.diameter_mm`: 9.5 → 12.7
- CAMBIA [numeros] `rebar_y.n_bars`: 23.0 → 15.0
- CAMBIA [numeros] `rebar_y.spacing_m`: 0.1 → 0.15
- CAMBIA [numeros] `self_weight.W_footing_kN`: 46.464 → 52.272
- CAMBIA [numeros] `self_weight.W_soil_backfill_kN`: 69.696 → 65.34
- CAMBIA [numeros] `self_weight.W_total_kN`: 116.16 → 117.612
- CAMBIA [numeros] `shear_x.Vu_kN`: 187.488636 → 173.106818
- CAMBIA [numeros] `shear_x.phi_Vc_kN`: 452.700853 → 518.54825
- CAMBIA [numeros] `shear_x.ratio`: 0.414155695 → 0.333829722
- CAMBIA [numeros] `shear_y.Vu_kN`: 187.488636 → 173.106818
- CAMBIA [numeros] `shear_y.phi_Vc_kN`: 452.700853 → 518.54825
- CAMBIA [numeros] `shear_y.ratio`: 0.414155695 → 0.333829722
- CAMBIA [numeros] `short_direction.As_total_after_distribution_m2`: 0.001584 → 0.001782
- CAMBIA [numeros] `short_direction.bands[0].As_min_m2`: 0.001584 → 0.001782
- CAMBIA [numeros] `short_direction.bands[0].As_required_m2`: 0.001584 → 0.001782
- CAMBIA [numeros] `traza[contact_pressure].result_value`: 127.305785 → 127.605785
- CAMBIA [numeros] `traza[development_x].result_value`: 0.405915796 → 0.542645327
- CAMBIA [numeros] `traza[development_y].result_value`: 0.405915796 → 0.542645327
- CAMBIA [numeros] `traza[flexure_x].result_value`: 0.001584 → 0.001782
- CAMBIA [numeros] `traza[flexure_y].result_value`: 0.001584 → 0.001782
- CAMBIA [numeros] `traza[min_depth].result_value`: 0.31075 → 0.35595
- CAMBIA [numeros] `traza[punching].result_value`: 0.552070681 → 0.446218344
- CAMBIA [numeros] `traza[rebar_x].result_value`: 0.001633 → 0.001935
- CAMBIA [numeros] `traza[rebar_y].result_value`: 0.001633 → 0.001935
- CAMBIA [numeros] `traza[self_weight].result_value`: 116.16 → 117.612
- CAMBIA [numeros] `traza[shear_x].result_value`: 0.414155695 → 0.333829722
- CAMBIA [numeros] `traza[shear_y].result_value`: 0.414155695 → 0.333829722
- CAMBIA [estados] `depth_trials[2].overall_status`: "PASS" → "FAIL"
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)

### S2_barrido_con_momento

- trazas nuevas: `anchorage`, `design_field`, `top_reinforcement_x`, `top_reinforcement_y`
- campos nuevos (∅ → valor): `anchorage.*` ×1, `design_field.*` ×1, `top_reinforcement_x.*` ×1, `top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)
- trazas_en_fallo: ["contact_pressure", "min_depth", "punching", "shear_x", "shear_y"] → ["anchorage", "contact_pressure", "min_depth", "punching", "shear_x", "shear_y"]
- n_descartes: 5 → 6

### V1_flexion_y_cortante_sin_axial

- sin diferencias

### V2_axial_disparado_por_qadm

- sin diferencias

### V3_axial_disparado_por_perfil_y_zona

- sin diferencias

### V4_21_12_3_3_con_21_4_muros

- sin diferencias

### V5_21_12_3_3_con_21_5_porticos

- sin diferencias

### V6_cortante_por_encima_de_la_seccion

- sin diferencias


## baseline_connected.json

### Z10_geometria_imposible_huellas_solapadas

- sin diferencias

### Z11_aragon_p1_articulado

- trazas nuevas: `anchorage` ×2, `design_field` ×2, `top_reinforcement_x` ×2, `top_reinforcement_y` ×2
- campos nuevos (∅ → valor): `zap_ext/anchorage.*` ×1, `zap_ext/design_field.*` ×1, `zap_ext/top_reinforcement_x.*` ×1, `zap_ext/top_reinforcement_y.*` ×1, `zap_int/anchorage.*` ×1, `zap_int/design_field.*` ×1, `zap_int/top_reinforcement_x.*` ×1, `zap_int/top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)

### Z12_aragon_p2_cuerpo_rigido

- trazas nuevas: `anchorage` ×2, `design_field` ×2, `top_reinforcement_x` ×2, `top_reinforcement_y` ×2
- campos nuevos (∅ → valor): `zap_ext/anchorage.*` ×1, `zap_ext/design_field.*` ×1, `zap_ext/top_reinforcement_x.*` ×1, `zap_ext/top_reinforcement_y.*` ×1, `zap_int/anchorage.*` ×1, `zap_int/design_field.*` ×1, `zap_int/top_reinforcement_x.*` ×1, `zap_int/top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)

### Z13_articulado_con_momento_de_columna

- trazas nuevas: `anchorage` ×2, `design_field` ×2, `top_reinforcement_x` ×2, `top_reinforcement_y` ×2
- campos nuevos (∅ → valor): `zap_ext/anchorage.*` ×1, `zap_ext/design_field.*` ×1, `zap_ext/top_reinforcement_x.*` ×1, `zap_ext/top_reinforcement_y.*` ×1, `zap_int/anchorage.*` ×1, `zap_int/design_field.*` ×1, `zap_int/top_reinforcement_x.*` ×1, `zap_int/top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)

### Z14_cuerpo_rigido_con_momento_de_columna

- trazas nuevas: `anchorage` ×2, `design_field` ×2, `top_reinforcement_x` ×2, `top_reinforcement_y` ×2
- campos nuevos (∅ → valor): `zap_ext/anchorage.*` ×1, `zap_ext/design_field.*` ×1, `zap_ext/top_reinforcement_x.*` ×1, `zap_ext/top_reinforcement_y.*` ×1, `zap_int/anchorage.*` ×1, `zap_int/design_field.*` ×1, `zap_int/top_reinforcement_x.*` ×1, `zap_int/top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)

### Z15_par_puro_con_peso_propio_de_viga_explicito

- trazas nuevas: `anchorage` ×2, `design_field` ×2, `top_reinforcement_x` ×2, `top_reinforcement_y` ×2
- campos nuevos (∅ → valor): `zap_ext/anchorage.*` ×1, `zap_ext/design_field.*` ×1, `zap_ext/top_reinforcement_x.*` ×1, `zap_ext/top_reinforcement_y.*` ×1, `zap_int/anchorage.*` ×1, `zap_int/design_field.*` ×1, `zap_int/top_reinforcement_x.*` ×1, `zap_int/top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)

### Z1_articulado_equilibrio

- trazas nuevas: `anchorage` ×2, `design_field` ×2, `top_reinforcement_x` ×2, `top_reinforcement_y` ×2
- campos nuevos (∅ → valor): `zap_ext/anchorage.*` ×1, `zap_ext/design_field.*` ×1, `zap_ext/top_reinforcement_x.*` ×1, `zap_ext/top_reinforcement_y.*` ×1, `zap_int/anchorage.*` ×1, `zap_int/design_field.*` ×1, `zap_int/top_reinforcement_x.*` ×1, `zap_int/top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)

### Z1b_articulado_sin_FS_de_volcamiento

- trazas nuevas: `anchorage` ×2, `design_field` ×2, `top_reinforcement_x` ×2, `top_reinforcement_y` ×2
- campos nuevos (∅ → valor): `zap_ext/anchorage.*` ×1, `zap_ext/design_field.*` ×1, `zap_ext/top_reinforcement_x.*` ×1, `zap_ext/top_reinforcement_y.*` ×1, `zap_int/anchorage.*` ×1, `zap_int/design_field.*` ×1, `zap_int/top_reinforcement_x.*` ×1, `zap_int/top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)

### Z2_articulado_par_puro

- trazas nuevas: `anchorage` ×2, `design_field` ×2, `top_reinforcement_x` ×2, `top_reinforcement_y` ×2
- campos nuevos (∅ → valor): `zap_ext/anchorage.*` ×1, `zap_ext/design_field.*` ×1, `zap_ext/top_reinforcement_x.*` ×1, `zap_ext/top_reinforcement_y.*` ×1, `zap_int/anchorage.*` ×1, `zap_int/design_field.*` ×1, `zap_int/top_reinforcement_x.*` ×1, `zap_int/top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)

### Z3_cuerpo_rigido_equilibrio

- trazas nuevas: `anchorage` ×2, `design_field` ×2, `top_reinforcement_x` ×2, `top_reinforcement_y` ×2
- campos nuevos (∅ → valor): `zap_ext/anchorage.*` ×1, `zap_ext/design_field.*` ×1, `zap_ext/top_reinforcement_x.*` ×1, `zap_ext/top_reinforcement_y.*` ×1, `zap_int/anchorage.*` ×1, `zap_int/design_field.*` ×1, `zap_int/top_reinforcement_x.*` ×1, `zap_int/top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)

### Z4_cuerpo_rigido_par_puro

- sin diferencias

### Z5_eje_longitudinal_Y

- trazas nuevas: `anchorage` ×2, `design_field` ×2, `top_reinforcement_x` ×2, `top_reinforcement_y` ×2
- campos nuevos (∅ → valor): `zap_ext/anchorage.*` ×1, `zap_ext/design_field.*` ×1, `zap_ext/top_reinforcement_x.*` ×1, `zap_ext/top_reinforcement_y.*` ×1, `zap_int/anchorage.*` ×1, `zap_int/design_field.*` ×1, `zap_int/top_reinforcement_x.*` ×1, `zap_int/top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)

### Z6_holgura_al_lindero_no_nula

- trazas nuevas: `anchorage` ×2, `design_field` ×2, `top_reinforcement_x` ×2, `top_reinforcement_y` ×2
- campos nuevos (∅ → valor): `zap_ext/anchorage.*` ×1, `zap_ext/design_field.*` ×1, `zap_ext/top_reinforcement_x.*` ×1, `zap_ext/top_reinforcement_y.*` ×1, `zap_int/anchorage.*` ×1, `zap_int/design_field.*` ×1, `zap_int/top_reinforcement_x.*` ×1, `zap_int/top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)

### Z8_peso_propio_de_viga_explicito

- trazas nuevas: `anchorage` ×2, `design_field` ×2, `top_reinforcement_x` ×2, `top_reinforcement_y` ×2
- campos nuevos (∅ → valor): `zap_ext/anchorage.*` ×1, `zap_ext/design_field.*` ×1, `zap_ext/top_reinforcement_x.*` ×1, `zap_ext/top_reinforcement_y.*` ×1, `zap_int/anchorage.*` ×1, `zap_int/design_field.*` ×1, `zap_int/top_reinforcement_x.*` ×1, `zap_int/top_reinforcement_y.*` ×1
- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)

### Z9_despegue_rechaza_la_terna

- sin diferencias

### ZB1_micro_barrido_peralte_compartido

- sin diferencias

### ZB2_micro_barrido_peraltes_independientes

- sin diferencias

### ZB3_micro_barrido_con_despegue

- sin diferencias


## baseline_proyecto.json

### P1_dos_aisladas_tonf

- sin diferencias

### P2_tres_tipologias_si

- CAMBIA [numeros] `G3.masa_acero_kg`: 56.0501775 → 59.3919225
- CAMBIA [numeros] `G3.piezas[0].zapata.z_sup_m`: -1.1 → -1.05
- CAMBIA [numeros] `G3.piezas[1].columna.C5.z_inf_m`: -1.1 → -1.05
- CAMBIA [numeros] `G3.volumen_concreto_m3`: 1.656 → 1.863
- CAMBIA [estados] `G3.aceptadas_por_el_motor`: 72 → 70


## Resumen

- cambia As_design_m2: 0.001584 → 0.001782: 2
- cambia As_min_m2: 0.001584 → 0.001782: 9
- cambia As_provided_m2: 0.001633 → 0.001935: 2
- cambia As_provided_m2: 0.001677 → 0.001935: 2
- cambia As_provided_m2: 0.001791 → 0.00199: 2
- cambia As_required_m2: 0.00111858461 → 0.000971936368: 8
- cambia As_required_m2: 0.001584 → 0.001782: 3
- cambia As_total_after_distribution_m2: 0.001584 → 0.001782: 1
- cambia Vc_eq_11_33_kN: 2064.75164 → 2515.48588: 1
- cambia Vc_eq_11_34_kN: 2141.2195 → 2746.40509: 1
- cambia Vc_eq_11_35_kN: 1336.01577 → 1627.66733: 1
- cambia Vc_kN: 1336.01577 → 1627.66733: 1
- cambia Vu_kN: 187.488636 → 173.106818: 2
- cambia Vu_kN: 626.938865 → 617.350768: 1
- cambia W_footing_kN: 46.464 → 52.272: 1
- cambia W_soil_backfill_kN: 69.696 → 65.34: 1
- cambia W_total_kN: 116.16 → 117.612: 1
- cambia aceptadas_por_el_motor: 72 → 70: 1
- cambia bar_diameter_m: 0.0095 → 0.0127: 2
- cambia bar_diameter_mm: 9.5 → 12.7: 2
- cambia bo_m: 2.843 → 3.0238: 1
- cambia cb_m: 0.05 → 0.075: 2
- cambia clear_spacing_m: 0.0905 → 0.1373: 4
- cambia critical_area_m2: 0.505165562 → 0.571460402: 1
- cambia critical_offset_m: 0.155375 → 0.177975: 1
- cambia d_m: 0.31075 → 0.35595: 2
- cambia d_m: 0.32025 → 0.36865: 1
- cambia d_used_by_engine_m: 0.31075 → 0.35595: 1
- cambia deficit_m: -0.490119468 → -0.377317605: 2
- cambia depth_to_bar_center_from_bottom_m: 0.07975 → 0.08135: 1
- cambia depth_to_bar_center_from_bottom_m: 0.08925 → 0.09405: 1
- cambia diameter_mm: 9.5 → 12.7: 2
- cambia h_m: 0.4 → 0.45: 1
- cambia ld_before_minimum_m: 0.334880532 → 0.447682395: 2
- cambia ld_m: 0.334880532 → 0.447682395: 2
- cambia ld_required_m: 0.334880532 → 0.447682395: 2
- cambia masa_acero_kg: 56.0501775 → 59.3919225: 1
- cambia n_bars: 13.0 → 15.0: 2
- cambia n_bars: 23.0 → 15.0: 4
- cambia n_bars: 9.0 → 10.0: 2
- cambia overall_status: PASS → FAIL: 1
- cambia overprovision: 1.05871212 → 1.08585859: 2
- cambia overprovision: 1.13068182 → 1.11672278: 2
- cambia overprovision: 1.34469697 → 1.1952862: 2
- cambia phi_Vc_kN: 1135.6134 → 1383.51723: 1
- cambia phi_Vc_kN: 452.700853 → 518.54825: 2
- cambia qavg_kPa: 127.305785 → 127.605785: 1
- cambia qmax_kPa: 127.305785 → 127.605785: 1
- cambia qmin_kPa: 127.305785 → 127.605785: 1
- cambia ratio: 0.414155695 → 0.333829722: 2
- cambia ratio: 0.552070681 → 0.446218344: 1
- cambia result_value: 0.001584 → 0.001782: 2
- cambia result_value: 0.001633 → 0.001935: 2
- cambia result_value: 0.31075 → 0.35595: 1
- cambia result_value: 0.405915796 → 0.542645327: 2
- cambia result_value: 0.414155695 → 0.333829722: 2
- cambia result_value: 0.552070681 → 0.446218344: 1
- cambia result_value: 116.16 → 117.612: 1
- cambia result_value: 127.305785 → 127.605785: 1
- cambia soil_relief_kN: 73.0611351 → 82.6492318: 1
- cambia spacing_m: 0.1 → 0.15: 6
- cambia spacing_m: 0.175 → 0.15: 2
- cambia spacing_m: 0.25 → 0.225: 2
- cambia utilization: 0.405915796 → 0.542645327: 2
- cambia utilization: 0.743661972 → 0.836619718: 2
- cambia utilization: 0.884422111 → 0.895477387: 2
- cambia utilization: 0.944543828 → 0.920930233: 2
- cambia volumen_concreto_m3: 1.656 → 1.863: 1
- cambia z_inf_m: -1.1 → -1.05: 1
- cambia z_sup_m: -1.1 → -1.05: 1
- campos nuevos: 339
- casos con n_descartes distinto: 4
- casos con trazas_en_fallo distinto: 4
- claves que CAMBIAN: 129
- claves que desaparecen: 0
- traza nueva anchorage: 44
- traza nueva anchorage_C1: 4
- traza nueva anchorage_C2: 4
- traza nueva anchorage_C3: 1
- traza nueva design_field: 48
- traza nueva top_reinforcement_x: 44
- traza nueva top_reinforcement_y: 48
- traza nueva uplift_top_steel: 1
