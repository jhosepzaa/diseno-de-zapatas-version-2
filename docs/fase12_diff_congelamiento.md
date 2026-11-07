# Fase 12 · diff por caso del congelamiento (2026-11-04)

> **Sustituido** por `docs/p12_20_revision_congelamiento.md` (2026-11-07), que incluye el acero
> superior y los tres congelamientos. Se conserva como registro.

Salida de `py -3 -B docs/datos/fase12_diff_congelamiento.py`, sin regenerar nada. Contexto en `docs/fase12_implementacion_placas.md` §5.

## baseline.json

| Caso | Entradas nuevas (estado) | Estados que cambian | Números que cambian | En fallo |
|---|---|---|---|---|
| 01_cuadrada_centrada | anchorage=NO VERIFICADO, design_field=PASS | `overall_status`: PASS → NO VERIFICADO | — | — |
| 02_momento_uniaxial | anchorage=NO VERIFICADO, design_field=PASS | — | — | — |
| 03_momento_biaxial | anchorage=NO VERIFICADO, design_field=PASS | — | — | — |
| 04_limite_nucleo_central | anchorage=NO VERIFICADO, design_field=PASS | — | — | — |
| 05_falla_capacidad_portante | anchorage=NO VERIFICADO, design_field=PASS | — | — | — |
| 06_falla_punzonamiento | anchorage=NO VERIFICADO, design_field=PASS | — | — | — |
| 07_falla_flexion | anchorage=NO VERIFICADO, design_field=PASS | — | — | — |
| 08_falla_cortante_unidireccional | anchorage=NO VERIFICADO, design_field=PASS | — | — | — |
| 09_rectangular_reparto_direccion_corta | anchorage=NO VERIFICADO, design_field=PASS | — | — | — |
| 10_fuerzas_horizontales | anchorage=NO VERIFICADO, design_field=PASS | — | — | — |
| 11_sismica_con_horizontales | anchorage=NO VERIFICADO, design_field=PASS, uplift_top_steel=INFO | — | — | — |
| 12_columna_rectangular_beta_alto | anchorage=NO VERIFICADO, design_field=PASS | `overall_status`: PASS → NO VERIFICADO | — | — |
| 13_descentrada_un_eje | anchorage=NO VERIFICADO, design_field=PASS | — | — | — |
| 14_descentrada_dos_ejes | anchorage=NO VERIFICADO, design_field=PASS | — | — | — |
| 15_descentrada_voladizo_largo_gobierna | anchorage=NO VERIFICADO, design_field=PASS | — | — | — |
| 16_columna_de_borde | anchorage=NO VERIFICADO, design_field=PASS | — | — | — |
| 17_columna_de_esquina | anchorage=NO VERIFICADO, design_field=PASS | — | — | — |
| 18_borde_con_momento | anchorage=NO VERIFICADO, design_field=PASS | — | — | — |
| K1_dos_columnas_simetricas | anchorage=NO VERIFICADO ×2, design_field=PASS | `overall_status`: PASS → NO VERIFICADO | — | — |
| K2_columna_en_limite_de_propiedad | anchorage=NO VERIFICADO ×2, design_field=PASS | `overall_status`: PASS → NO VERIFICADO | — | — |
| K3_tres_columnas_desiguales | anchorage=NO VERIFICADO ×3, design_field=PASS | `overall_status`: PASS → NO VERIFICADO | — | — |
| K4_voladizos_largos_sin_momento_negativo | anchorage=NO VERIFICADO ×2, design_field=PASS | `overall_status`: PASS → NO VERIFICADO | — | — |
| S1_barrido_axial | anchorage=NO VERIFICADO, design_field=PASS | `depth_trials[2].overall_status`: PASS → NO VERIFICADO; `overall_status`: PASS → NO VERIFICADO | — | — |
| S2_barrido_con_momento | anchorage=NO VERIFICADO, design_field=PASS | — | — | — |
| V1_flexion_y_cortante_sin_axial | — | — | — | — |
| V2_axial_disparado_por_qadm | — | — | — | — |
| V3_axial_disparado_por_perfil_y_zona | — | — | — | — |
| V4_21_12_3_3_con_21_4_muros | — | — | — | — |
| V5_21_12_3_3_con_21_5_porticos | — | — | — | — |
| V6_cortante_por_encima_de_la_seccion | — | — | — | — |

## baseline_connected.json

| Caso | Entradas nuevas (estado) | Estados que cambian | Números que cambian | En fallo |
|---|---|---|---|---|
| Z10_geometria_imposible_huellas_solapadas | — | — | — | — |
| Z11_aragon_p1_articulado | anchorage=NO VERIFICADO ×2, design_field=PASS ×2 | `interior.overall_status`: PASS → NO VERIFICADO | — | — |
| Z12_aragon_p2_cuerpo_rigido | anchorage=NO VERIFICADO ×2, design_field=PASS ×2 | — | — | — |
| Z13_articulado_con_momento_de_columna | anchorage=NO VERIFICADO ×2, design_field=PASS ×2 | `exterior.overall_status`: PASS → NO VERIFICADO; `implemented_checks_status`: PASS → NO VERIFICADO; `interior.overall_status`: PASS → NO VERIFICADO | — | — |
| Z14_cuerpo_rigido_con_momento_de_columna | anchorage=NO VERIFICADO ×2, design_field=PASS ×2 | — | — | — |
| Z15_par_puro_con_peso_propio_de_viga_explicito | anchorage=NO VERIFICADO ×2, design_field=PASS ×2 | `exterior.overall_status`: PASS → NO VERIFICADO; `interior.overall_status`: PASS → NO VERIFICADO | — | — |
| Z1_articulado_equilibrio | anchorage=NO VERIFICADO ×2, design_field=PASS ×2 | `exterior.overall_status`: PASS → NO VERIFICADO; `implemented_checks_status`: PASS → NO VERIFICADO; `interior.overall_status`: PASS → NO VERIFICADO | — | — |
| Z1b_articulado_sin_FS_de_volcamiento | anchorage=NO VERIFICADO ×2, design_field=PASS ×2 | `exterior.overall_status`: PASS → NO VERIFICADO; `implemented_checks_status`: PASS → NO VERIFICADO; `interior.overall_status`: PASS → NO VERIFICADO | — | — |
| Z2_articulado_par_puro | anchorage=NO VERIFICADO ×2, design_field=PASS ×2 | `exterior.overall_status`: PASS → NO VERIFICADO; `implemented_checks_status`: PASS → NO VERIFICADO; `interior.overall_status`: PASS → NO VERIFICADO | — | — |
| Z3_cuerpo_rigido_equilibrio | anchorage=NO VERIFICADO ×2, design_field=PASS ×2 | — | — | — |
| Z4_cuerpo_rigido_par_puro | — | — | — | — |
| Z5_eje_longitudinal_Y | anchorage=NO VERIFICADO ×2, design_field=PASS ×2 | `exterior.overall_status`: PASS → NO VERIFICADO; `implemented_checks_status`: PASS → NO VERIFICADO; `interior.overall_status`: PASS → NO VERIFICADO | — | — |
| Z6_holgura_al_lindero_no_nula | anchorage=NO VERIFICADO ×2, design_field=PASS ×2 | `exterior.overall_status`: PASS → NO VERIFICADO; `implemented_checks_status`: PASS → NO VERIFICADO; `interior.overall_status`: PASS → NO VERIFICADO | — | — |
| Z8_peso_propio_de_viga_explicito | anchorage=NO VERIFICADO ×2, design_field=PASS ×2 | `exterior.overall_status`: PASS → NO VERIFICADO; `interior.overall_status`: PASS → NO VERIFICADO | — | — |
| Z9_despegue_rechaza_la_terna | — | — | — | — |
| ZB1_micro_barrido_peralte_compartido | — | — | — | — |
| ZB2_micro_barrido_peraltes_independientes | — | — | — | — |
| ZB3_micro_barrido_con_despegue | — | — | — | — |

## Resumen

- anchorage=NO VERIFICADO: 53
- design_field=PASS: 48
- estado implemented_checks_status: PASS → NO VERIFICADO: 6
- estado overall_status: PASS → NO VERIFICADO: 25
- uplift_top_steel=INFO: 1

## baseline_proyecto.json

Salida de `tests/freeze/test_freeze_proyecto.py`. El campo nuevo `soil.FS_overturning_seismic_required = None`
ya no aparece: se declaró opcional cuando vale None (`_OPCIONALES_SI_NONE`, CLAUDE.md §11).

| Proyecto | Estados que cambian | Números que cambian |
|---|---|---|
| P1_dos_aisladas_tonf | G1 y G2: PASS → NO VERIFICADO (CONFORME → NO VERIFICADA); proyecto: PASS → NO VERIFICADO | — |
| P2_tres_tipologias_si | G2 y G3: PASS → NO VERIFICADO (CONFORME → NO VERIFICADA) | — |
