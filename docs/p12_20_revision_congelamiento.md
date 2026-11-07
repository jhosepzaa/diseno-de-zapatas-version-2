# P12-20 · Revisión del congelamiento de la Fase 12 (2026-11-07)

Documento para la aprobación del proyectista (CLAUDE.md §11). **Aprobado el 2026-11-07: opción A
y las propuestas para las 39 pruebas.** La ejecución está en §7.
Sustituye a `docs/fase12_diff_congelamiento.md` (2026-11-04), que no incluía el acero superior.

Código revisado: rama `fase12-placas`, commit `d726a09`. Todo lo que sigue sale de la ejecución
de los scripts citados; las salidas completas están en `docs/datos/`.

| Evidencia | Script | Salida completa |
|---|---|---|
| Diff de los tres congelamientos | `docs/datos/p12_20_diff_congelamiento.py` | `docs/datos/p12_20_diff_salida.md` |
| El mismo diff con la barra vertical supuesta (experimento, revertido) | el mismo, con un parche temporal | `docs/datos/p12_20_diff_con_barra_supuesta.md` |
| Diff de los ejemplos de contrato | `docs/datos/fase12_diff_ejemplos_contrato.py` | `docs/datos/fase12_diff_ejemplos_salida.md` |

## 1. Qué cambió en la Fase 12 y llega a los congelados

Entradas de traza nuevas, todas aditivas:
- `design_field` (P12-9 B), en cada zapata;
- `anchorage` / `anchorage_<columna>` (P12-5 A), en cada zapata y en cada columna de la combinada;
- `top_reinforcement_x` / `top_reinforcement_y` (P12-6 A, P12-14 a P12-19), en aislada y conectada;
  en la combinada solo la transversal (`top_reinforcement_y` en estos casos);
- `uplift_top_steel` (§21.12.2.4), solo donde hay combinaciones con sismo (caso 11).

Campo nuevo `top_reinforcement` del resultado, solo cuando se requiere (casos 16, 17 y 18).

Datos de entrada cambiados en los congelados, ya aprobados por el proyectista:
- casos 13 a 18: factor de CM del peso propio 1,25 (2026-11-05);
- casos 16 a 18: gancho de 90° de la barra superior (P12-21 B, 2026-11-07).

## 2. Resultado del diff (código actual, sin declarar la barra vertical)

Totales de `docs/datos/p12_20_diff_salida.md`:

| Concepto | Cantidad |
|---|---|
| Valores numéricos ya congelados que cambian | **0** |
| Claves congeladas que desaparecen | **0** |
| Casos en que cambia el orden de las entradas que ya existían | **0** (en todos «idéntico, solo se intercalan las nuevas») |
| Casos con `trazas_en_fallo` o `n_descartes` distintos | **0** |
| Estados que cambian | 41, **todos PASS → NO VERIFICADO** (o CONFORME → NO VERIFICADA) |
| Entradas de traza nuevas | 194 |
| Campos nuevos fuera de la traza (∅ → valor) | 336 |

### Estados que cambian, caso por caso

| Archivo | Caso | Cambio |
|---|---|---|
| baseline.json | 01_cuadrada_centrada, 12_columna_rectangular_beta_alto | `overall_status` PASS → NO VERIFICADO |
| baseline.json | K1, K2, K3, K4 | `overall_status` PASS → NO VERIFICADO |
| baseline.json | S1_barrido_axial | `overall_status` y `depth_trials[2].overall_status` PASS → NO VERIFICADO |
| baseline_connected.json | Z11 | `interior.overall_status` PASS → NO VERIFICADO |
| baseline_connected.json | Z1, Z1b, Z2, Z5, Z6, Z13 | `exterior` e `interior.overall_status` y `implemented_checks_status` PASS → NO VERIFICADO |
| baseline_connected.json | Z8, Z15 | `exterior` e `interior.overall_status` PASS → NO VERIFICADO |
| baseline_proyecto.json | P1_dos_aisladas_tonf | G1, G2 y el proyecto: PASS → NO VERIFICADO, CONFORME → NO VERIFICADA |
| baseline_proyecto.json | P2_tres_tipologias_si | G2 y G3: PASS → NO VERIFICADO, CONFORME → NO VERIFICADA |

Sin ninguna diferencia: V1 a V6, Z4, Z9, Z10, ZB1, ZB2 y ZB3.

### Causa de los cambios de estado (comprobada)

- **baseline.json y baseline_connected.json.** En cada caso que cambia de estado, las únicas
  entradas nuevas en NO VERIFICADO son `anchorage` (o `anchorage_C1…C3`, o `zap_ext/anchorage` y
  `zap_int/anchorage`). Se listaron una por una.
- **baseline_proyecto.json.** La respuesta de la planta no trae la traza, así que la causa no se
  puede leer directamente. Se comprobó por experimento (§3): con la barra vertical supuesta,
  P1 no tiene ninguna diferencia y P2 ya no cambia de estado.
- Motivo: los datos congelados no declaran la barra vertical del elemento
  (`vertical_bar`, `vertical_bar_hooked`). Sin ellos, P12-5 A deja el anclaje NO VERIFICADO sin
  `open_tbd` (dato faltante), por decisión ya aprobada.

### Lo nuevo en 16, 17 y 18

El acero superior se requiere y queda en PASS, con los datos aprobados (factor 1,25 y gancho
superior de 90°). Esos casos siguen rechazados por la presión de contacto, como antes;
`trazas_en_fallo` y `n_descartes` no cambian.

## 3. Decisión que pide esta revisión: ¿se declara la barra vertical en los datos congelados?

Antecedente, palabras del proyectista del 2026-11-05: «Lo de declarar 1/2" con gancho en todos
los casos congelados puede ser tarea del agente ya que esta suponiendo eso… Por ahora usa las
supuestas». No lo interpreto por mi cuenta: se presentan las dos opciones con su efecto medido.

**Opción A: regenerar con los datos tal como están (sin barra vertical).**
- Solo cambios aditivos y los 41 estados PASS → NO VERIFICADO de la tabla de arriba.
- Ningún número congelado cambia.
- Los casos que hoy prueban que «PASS es alcanzable» quedan NO VERIFICADOS por dato faltante.

**Opción B: declarar 1/2" con gancho en los datos congelados y luego regenerar.**
Medido con el experimento (`docs/datos/p12_20_diff_con_barra_supuesta.md`):
- desaparecen los 41 cambios de estado: los casos conservan su estado congelado;
- **cambian números en dos casos**, porque a h = 0,40 m la barra de 1/2" con gancho no se ancla
  en compresión:
  - **S1_barrido_axial**: el ensayo de h = 0,40 m pasa de PASS a FAIL por anclaje y el barrido
    elige h = 0,45 m; cambian 123 números (peralte, acero, punzonamiento, cortante, desarrollo,
    pesos y presiones);
  - **P2_tres_tipologias_si, G3 (aislada)**: el motor acepta 70 alternativas en vez de 72, y la
    elegida pasa de un canto de 0,40 a 0,45 m. El volumen va de 1,656 a 1,863 m³ y la masa de
    acero de 56,05 a 59,39 kg;
- en cuatro casos que ya fallaban (04, 06, 07 y S2) `anchorage` se suma a `trazas_en_fallo` y
  `n_descartes` sube en 1;
- P1 queda sin ninguna diferencia.

Advertencia sobre el experimento: el parche tomaba 1/2" con gancho en el motor cuando faltaba el
dato. Declararlo en los datos debería dar lo mismo; se confirmará con el diff real antes de
regenerar.

**Recomendación: A.** Congela lo que el motor hace hoy con los datos históricos, sin mover ningún
número. Además, la declaración por defecto de la barra es tarea del agente (encargo del
2026-11-05), no de los casos históricos. Los casos que deben seguir probando que PASS es
alcanzable se resuelven declarando la barra en las pruebas, no en los congelados (§4).

## 4. Pruebas fuera del congelamiento que fallan (39)

Lista de la última suite completa (`d726a09`: 151 fallas, 112 del congelamiento y 39 fuera de
él). Ninguna falla porque cambie un número. Se clasificaron con el mismo experimento: con la barra
supuesta, **27 pasan** y **12 siguen fallando** por otras causas, que se revisaron una por una.

### 4.1 Solo el anclaje sin datos (27)

Pasan si el elemento declara la barra vertical. Esperan CONFORME o PASS y reciben NO VERIFICADA.

| Archivo | Pruebas |
|---|---|
| tests/agente/test_agente.py | test_bucle_ejecuta_la_herramienta_y_responde |
| tests/golden_cases/test_case_01_centered_square.py | test_case_01_no_check_fails |
| tests/planta/test_c2_motor.py | test_comparador_aisladas_que_se_pisan_frente_a_combinada, test_lotes_elemento_sin_cimentacion_impide_conforme |
| tests/planta/test_manual.py | test_crear_aprobar_guardar_abrir_y_disenar |
| tests/test_combined_acceptance_no_fail_d6.py | 3 pruebas |
| tests/test_combined_horizontal_forces_d4.py | test_sin_fuerza_horizontal_no_cambia_nada |
| tests/test_combined_scene_pendiente1.py | test_una_alternativa_conforme_no_lleva_aviso |
| tests/test_combined_shear_concrete_only_cv.py | 2 pruebas |
| tests/test_combined_stability_pendiente7.py | 2 pruebas |
| tests/test_connected_beam_statics_phase5a.py | test_D3_no_mueve_zapatas_ni_reparto[Z13], test_la_dispensa_no_se_ha_quedado_obsoleta |
| tests/test_connected_presentation_phase4e.py | test_la_traza_conserva_open_tbd_y_scope |
| tests/test_decisiones_conectada_2026_09_20.py | test_el_rotulo_CONFORME_exige_la_declaracion_Y_todo_lo_demas |
| tests/test_discard_explainer.py | test_non_failing_candidate_is_never_labelled_as_discarded |
| tests/test_limitations.py | 4 pruebas |
| tests/test_poda_presion_peralte.py | test_el_rango_de_h_ya_no_corta_antes_de_la_solucion |
| tests/test_status_vocabulary_pendiente8.py | test_la_api_entrega_estado_crudo_y_rotulo_por_separado |
| tests/test_trace_and_state_audit.py | 2 pruebas |

**Propuesta:** declarar 1/2" con gancho en los datos de esas pruebas, para que sigan probando lo
que prueban. Pide aprobación aparte:
- el caso de referencia 01 (`tests/golden_cases/`), que es referencia histórica (CLAUDE.md §11);
- las tres de `tests/planta/` y la de `tests/agente/`, que pertenecen a la sesión de planta
  (CLAUDE.md §15): se le piden a ella.

Una sola salvedad: en las pruebas que corran un barrido, la barra declarada puede mover el
peralte elegido, como en S1. Si pasa, se informa antes de tocar la expectativa.

### 4.2 Otras causas (12)

| Prueba | Causa comprobada | Propuesta |
|---|---|---|
| test_auditoria_paridad_tipologias::test_una_combinada_holgada_cumple_y_no_estorba | Con la barra supuesta, a h = 0,40 m `anchorage_C1` y `anchorage_C2` salen FAIL (la barra de 1/2" con gancho no se ancla en compresión). A h = 0,50 y 0,60 m la zapata sale PASS | Declarar la barra y subir h a 0,50 m. La prueba sigue comprobando que §15.7 no estorba a una combinada holgada. **Decisión** |
| test_column_transfer_adapter::test_new_association_rejects_unsupported_fields_ignored_by_legacy[column] | Usa `element_type = "MURO"` como campo «no representado». Desde P12-1 `element_type` existe (COLUMNA o PLACA); sigue dando 422, pero por el valor y no con el mensaje que la prueba busca | Usar otro campo que siga sin existir. Mantenimiento de la prueba, sin efecto en el motor |
| test_connected_beam_statics_phase5a::test_D3_no_cambia_el_orden_de_la_traza_fuera_de_la_viga (Z3, Z12, Z13, Z14) | Las únicas entradas que sobran son las nuevas de la fase 12: `anchorage`, `design_field`, `top_reinforcement_x` y `_y`, en las dos zapatas. El orden de las demás es idéntico al de la referencia | Añadir esas 8 claves a la lista de entradas posteriores (`ENTRADAS_NUEVAS_TRAS_5A`). La referencia `reference_pre_5a_non_beam.json` no se toca |
| test_contratos_primer_entregable::test_abrir_proyecto_y_cambiar_unidades_conserva_geometria_y_estado (aislada, combinada y conectada) | `/api/units/rewrite` devuelve la petición con los campos nuevos y sus valores por defecto (`element_type`, `vertical_bar`, `vertical_bar_hooked`, `FS_overturning_seismic_required`, `self_weight_dead_load_factor`, `top_cover`, `top_hook_type_x/_y`). **Ningún valor existente cambia** | Actualizar las peticiones de ejemplo de `docs/contratos/ejemplos/` con esos campos. **Referencia aprobada: pide aprobación** |
| test_d9_datos_tecnicos_explicitados::test_peticion_completa_conserva_exactamente_la_respuesta_anterior_a_d9 (aislada, combinada y conectada) | Indexando la traza por (scope, id): aislada, solo claves nuevas; combinada, claves nuevas y su estado PASS → NO VERIFICADO; conectada, claves nuevas e `implemented_checks_status` PASS → NO VERIFICADO. En las dos, las entradas nuevas en NO VERIFICADO son solo las de anclaje (`anchorage_C1/C2`; `zap_ext` y `zap_int/anchorage`). Cero valores numéricos cambiados | Regenerar las respuestas de ejemplo después de decidir §3. **Referencia aprobada: pide aprobación** |

## 5. Qué haré con su aprobación

1. Opción elegida en §3.
2. Las correcciones de pruebas de §4 que apruebe, y el pedido a la sesión de planta por las suyas.
3. Un diff real con los datos cambiados. Si algo difiere de este documento, me detengo y lo informo.
4. Regeneración DIRIGIDA de los tres congelamientos y de los ejemplos de contrato aprobados.
5. La suite completa en verde y el commit, con el diff del baseline como evidencia.

## 6. Invariantes que este congelamiento mantiene

- Ningún número congelado cambia (opción A).
- Ninguna clave congelada desaparece.
- El orden de las entradas existentes es idéntico en todos los casos.
- Solo FAIL descarta: los cambios de estado son a NO VERIFICADO, que no descarta, y
  `n_descartes` no cambia en ningún caso.
- Un NO VERIFICADO no se presenta como conforme: los rótulos pasan de CONFORME a NO VERIFICADA.

## 7. Ejecución (2026-11-07)

1. **Congelamientos (commit `ca767dd`).** Antes de regenerar, el diff se volvió a sacar y era
   idéntico al revisado. Después, los baselines nuevos se compararon con la copia anterior usando
   el mismo clasificador, y el resultado fue **exactamente** el de §2. La regeneración había
   cambiado los finales de línea de `baseline.json` y `baseline_connected.json` (de LF a CRLF);
   se restauraron los originales para que el diff de git muestre solo el cambio real.
2. **Pruebas.** Se aplicaron las propuestas de §4. La barra se declara en los datos de cada
   prueba, no en los casos congelados. Donde la prueba resuelve un caso congelado (5A, D4 y
   decisiones de la conectada), se declara en la copia que resuelve la prueba.
3. **Ejemplos de contrato.** Script `docs/datos/p12_20_regenerar_ejemplos_contrato.py`: se
   detiene si el diff no es el revisado, si la petición cambia algo más que añadir campos, o si
   la respuesta difiere entre la petición completada y la original. No se detuvo. CRLF conservado.
4. **Pedido a la sesión de planta** por sus cuatro pruebas (§4.1), en
   `docs/coordinacion_claude_codex_agente.md`.

**Dos cosas que este documento no había previsto**, ambas consecuencia directa de lo aprobado:
- `tests/freeze/test_freeze_connected.py::test_el_estado_de_las_verificaciones_implementadas_es_contrato_duro`
  es una prueba de PROPIEDAD dentro de `tests/freeze/`, no una comparación de baseline: la había
  contado por error entre las 112 comparaciones. Exigía que en Z1 y Z3 la única entrada sin
  pendiente peor que PASS fuera el volcamiento. Con la opción A el anclaje sin barra también lo
  es (es el cambio de `implemented_checks_status` de Z1 aprobado en §2). Se admite esa segunda
  causa, solo con el estado NO VERIFICADO y solo en las dos entradas de anclaje; lo demás se
  sigue exigiendo igual.
- `tests/test_d9_datos_tecnicos_explicitados.py::test_d9_no_modifica_las_referencias_aprobadas_de_c1_h2`
  fija el hash de `baseline.json` y `baseline_connected.json`. Se actualizó con nota y hash
  anterior, como en las regeneraciones aprobadas del 2026-10-22 y del 2026-10-24.
