# Análisis · ¿Por qué el programa dice NO VERIFICADO? · 2026-10-24

Tipo de tarea: **análisis** (CLAUDE.md §17). Este documento no cambia código.

**Decisiones del proyectista (2026-10-24):**
- grupo A completo;
- B1: mantener y ocultar en opciones avanzadas;
- B2: implementar el relleno sobre el vano como carga muerta, sin parámetros nuevos;
- B3–B9: en fases aparte, cada una con su análisis normativo y su aprobación.

El registro de implementación va al final. Una
verificación solo puede dejar de ser NO VERIFICADO de tres maneras:

- el proyectista aporta el dato que falta;
- se implementa la verificación que hoy no existe;
- se cambia el criterio.

Las dos últimas cambian estados y resultados, así que son **decisiones de ingeniería** y
requieren aprobación (§3). Convertir un NO VERIFICADO en PASS sin una de esas tres vías está
prohibido (§18).

## Método

1. Se capturaron las peticiones REALES de los datos de ejemplo de la pantalla en el
   navegador: aislada, combinada y conectada.
2. Se recorrieron todas las emisiones de `NOT_VERIFIED` del motor (`engine/`) y las salidas
   de contrato de C3/C4 (`docs/contratos/c3_c4_ciclo2/*_salida.json`).
3. Cada causa se reprodujo con una variante de entrada, lo más cerca posible de lo que hace
   el usuario.

Resultado con los ejemplos de la pantalla, sin tocar nada:

| Tipología | Estado del Top-5 | NO VERIFICADO |
|---|---|---|
| Aislada | 5 CONFORMES | ninguno |
| Combinada | 5 CONFORMES | ninguno |
| Conectada | 5 NO VERIFICADAS | solo TBD-C1: la rigidez de §15.2.6 no está declarada |

El resto de los NO VERIFICADO aparece en otras situaciones:

- al activar la verificación de estabilidad;
- en los modos de carga avanzados;
- con opciones concretas de la conectada;
- en la viga;
- en las pestañas de detalle C3/C4 y Acero.

## Inventario

### Grupo A — falta un dato del proyectista

El motor no lo supone (§1: no inventar μ, FS ni k_s). Se resuelve dando el dato, y la
solución es de **interfaz**: pedirlo donde y cuando hace falta.

| # | Dónde aparece | Causa | Se reproduce con | Solución propuesta |
|---|---|---|---|---|
| A1 | Conectada, todas las ternas | No se declaró la rigidez de la viga, E.060 §15.2.6 (TBD-C1, decisión 4) | Ejemplo de pantalla | Declararla. Comprobado: con la declaración, las ternas pasan a CONFORME. Hacer visible en Resultados qué falta y dónde se declara |
| A2 | Deslizamiento en las tres tipologías | Hay fuerza horizontal y falta μ suelo-concreto (E.020 art. 22.2) | Marcar «Verificar deslizamiento y volteo» con H en el sismo | Pedir μ, y la cohesión si la hay, junto a la casilla de estabilidad, como dato obligatorio de esa verificación. Comprobado: con μ = 0,45 la aislada vuelve a CONFORME |
| A3 | Estabilidad en modo DIRECTO | Sin composición de cargas el motor no separa la carga muerta (E.020 art. 20.1): un cumplimiento con la P total no se puede afirmar | Modo «directo» con H | Ya resuelto con el modo por tipos, el predeterminado. En modo directo, avisar que la estabilidad no podrá salir conforme |
| A4 | Conectada, modo DIRECTO con peso EXPLÍCITO de la viga | No se declaró el factor de carga muerta del peso propio (TBD-C13, decisión A′) | Modo directo + EXPLÍCITO | Ya resuelto en el modo por tipos. En modo directo, pedir el factor junto al selector del peso propio |
| A5 | Presión con área efectiva (E.050 art. 28) | El qadm declarado es para B×L; sobre B′×L′ un cumplimiento no se puede afirmar sin declararlo | Activar el área efectiva | Casilla «qadm válido para el área efectiva» con explicación; ya existe en Suelo |
| A6 | Conectada, peso EXPLÍCITO con fondo de viga por encima del canto de una zapata | z_b > h: la geometría de la viga no está definida respecto de esa zapata | z_b mayor que h | Validar en pantalla y explicar la relación entre z_b y h |
| A7 | Viga de conexión que forma parte del sistema sismorresistente | Se declaró que recibe flexión del sistema lateral, pero no cuál sistema, y §21.2 remite a §21.4 o a §21.5 | Esa declaración sin el sistema | Pedir el sistema (muros o pórticos/dual) cuando se marca la casilla |
| A8 | Viga, estribos | No hay separación adoptada (`spacing_provided` vacío) | Viga sin separación | Pedir la separación o tomar la que propone el motor; se decide al implementar |
| A9 | Detalle C3 (transferencia columna–zapata) | Faltan datos: f'c del apoyo, rugosidad, tipo de concreto, barras | Ejemplos C3 | Listar en la pantalla de C3 los datos que faltan (el motor ya los entrega en `missing`) |
| A10 | Asociación C3 desde una alternativa | Nombres de combinación ambiguos, o f'c del apoyo sin confirmar | Contrato `ambiguo_422` | Mensaje claro y campo de confirmación (ya existe; revisar su redacción) |

### Grupo B — la verificación no está implementada

Son pendientes abiertos. **Cada uno es una decisión de ingeniería**: implementarlo cambia
estados, y en algunos casos números y baselines.

| # | Dónde | Causa | Opciones |
|---|---|---|---|
| B1 | Conectada con PAR_PURO_EN_ZAPATA (TBD-C11) | La rama del par que va al pórtico no se verifica: el motor no tiene el pórtico | (a) Mantener NO VERIFICADO. (b) Rechazar el modo por validación, como TBD-C4. (c) Pedir y verificar las acciones del pórtico: exige el modelo del pórtico, fuera del alcance. **Recomendado (a)**: EQUILIBRIO_EN_CIMENTACION ya resuelve sin pendiente; ocultar PAR_PURO en opciones avanzadas |
| B2 | Conectada, peso EXPLÍCITO con relleno sobre el vano de la viga | El relleno sobre la viga no se contabiliza | (a) Implementarlo como carga muerta con γ del suelo declarado y la geometría (Df, z_b, h y b de la viga): es estática, sin parámetros nuevos. (b) Mantenerlo. **Recomendado (a)**; cambia números solo en ese caso, que hoy es NO VERIFICADO; revisar casos congelados |
| B3 | Viga de conexión del sistema lateral, §21.4 | No implementado: §21.4.3 (cortante por capacidad o sismo × 2,5), §21.4.4.2 (zona sin traslapes) y §21.4.4.4 (confinamiento) | Implementar con el texto de E.060 de `docs/normativa/fuentes/`. Cambio grande, con decisión de alcance |
| B4 | Ídem, §21.5 | No implementado: §21.5.3 (transversal y cortante por capacidad) | Ídem |
| B5 | Combinada, franja transversal | La carga de la columna cae fuera de la franja (\|e\| ≥ W/2, D-1b): no hay campo de presión que la equilibre | (a) Mantener. (b) Ensanchar la franja hasta contener la resultante: cambia el criterio de la franja de D-1a. Decisión |
| B6 | Punzonamiento, todas las tipologías | El cuerpo libre local no queda demostrado: campo no disponible o resultante local ascendente | Caso raro. Implementar el caso local con contacto unilateral. Decisión |
| B7 | C3 · transferencia columna–zapata (TBD-C14) | Sin modelo para: interacción N–M combinada, transferencia normal completa, conexiones prefabricadas o articuladas, fy > 420, distribución asimétrica, detalle 3D de anclajes con gancho | Implementar por partes, cada una con su artículo. Trabajo grande |
| B8 | C4 · sección comercial de la viga (TBD-C15) | Sin modelo para: viga de gran peralte (§10.7), refuerzo de alma (§9.9.6), continuidad, anclaje y empalmes, confinamiento del acero comprimido (§7.10.5), detallado sísmico (§21.12.3.3) | Ídem |
| B9 | Asociación C3 con varios apoyos | No hay modelo de reparto de acciones entre apoyos | Implementar el reparto o pedir el apoyo. Decisión |

### Ya cerrados, no aplican

- TBD-C4 (viga apoyada en el suelo) se rechaza por validación.
- La rama «sin FS de volcamiento» de `stability.py` ya no se alcanza: el programa adopta
  1,50 (D10-2b).

## Recomendación de orden

1. **Grupo A (interfaz).** Es lo que más NO VERIFICADO quita en el uso diario y no cambia la
   ingeniería: el estado cambia solo cuando el proyectista da el dato.
2. **B1 y B2:** decisiones acotadas, con impacto conocido.
3. **B3/B4, B7/B8:** proyectos aparte; cada uno con su análisis normativo previo.
4. **B5 y B6:** casos raros; mantener NO VERIFICADO salvo decisión contraria.

## Registro de implementación (2026-10-24)

### Grupo A — interfaz (no cambia ningún estado del motor)

- **Panel «Por qué dice NO VERIFICADO y cómo se resuelve»** en Resultados de la aislada (para
  la alternativa elegida), la combinada y la conectada (para la recomendada) y en la viga.
  - Una sola tabla, `ui/src/lib/pendientes.ts`, toma cada entrada NO VERIFICADO de la traza
    y dice si se resuelve con un dato —y en qué apartado se declara— o si es una verificación
    no implementada. La explicación técnica es la primera hipótesis del motor.
  - El estado solo cambia cuando el motor recalcula con el dato.
  - Lo usan `components/PendientesNoVerificado.tsx` y las cuatro vistas de resultados.
- **A1, rigidez §15.2.6:** el panel dirige a «Rigidez de la viga (§15.2.6)». Comprobado en el
  navegador con el ejemplo de la conectada.
- **A2, μ:** al marcar «Verificar deslizamiento y volteo», μ y la cohesión se piden ahí
  mismo (`CargasPorTipo`). Es el mismo campo de `soil`, no una copia. Comprobado en el
  navegador: sin μ el panel lo pide; con μ = 0,45 la aislada sale PASS y el panel desaparece.
- **A3/A4, modo directo:** el selector de modo explica que la estabilidad no podrá salir
  conforme y que el peso explícito de la viga exige su factor.
- **A5, área efectiva:** ya existía el aviso en Suelo; el panel remite a él.
- **A6, z_b:** la ayuda del campo explica la relación con el canto de las zapatas. Se retiró
  el «no se incluye todavía» del relleno, que B2 deja obsoleto.
- **A7, sistema sísmico de la viga:** ya existía el aviso; el panel distingue «falta
  declarar el sistema» de «§21.4/§21.5 no implementados».
- **A8, estribos:** el motor siempre fija la separación; si apareciera, el panel la presenta
  como limitación.
- **A9/A10, C3/C4:** resumen arriba de los datos que faltan (`missing_data` del motor) y de
  los NO VERIFICADO que no dependen de un dato (TBD-C14/C15).

### B1 — par puro en opciones avanzadas

- `ConnectedInputPanel`: «Par puro en la zapata» solo se ofrece al marcar «Opciones
  avanzadas del reparto del par», con la explicación de TBD-C11.
- Si un proyecto ya lo tiene elegido, se muestra siempre.
- El motor no cambia.

### B2 — relleno sobre la viga en el vano libre

- **Modelo.** `connected_statics.beam_self_weight_breakdown`:
  W_V = b·(h_v·γc + max(Df − z_t, 0)·γs)·(f_i − L1). Es carga muerta uniforme sobre el mismo
  tramo que el concreto, con el γs y el Df del suelo declarado; sin parámetros nuevos.
  - Entra en la estática, las reacciones, B*, la conservación de carga y los diagramas de la
    viga por el mismo camino que el concreto.
  - Recibe el mismo factor de carga muerta (`scaled`).
  - Campos nuevos de traza: `span_concrete_kN`, `span_fill_kN` y `span_fill_height_m`.
- **Estado.** El relleno deja de ser motivo de NO VERIFICADO en `beam_self_weight_mode`.
  - La limitación `connected_beam_fill_over_span` se CONSERVA en el registro como
    IMPLEMENTADO, igual que las demás ya resueltas, sin borrar su historia.
  - Ese registro viaja entero en la respuesta de la aislada, de modo que
    `docs/contratos/ejemplos/aislada.respuesta.json` difiere SOLO en el texto de esa entrada
    (kind, description, impact y can_cause_false_pass). Comprobado por script.
- **Reconstrucción a mano** (`tests/test_beam_self_weight_phase9ac.py`). Con HV-1, 0,30 m de
  relleno da w_r = 0,35·0,30·18 = 1,89 kN/m y W_V = 37,7055 kN; el total del peso pasa de
  33,2325 a 39,186 kN. Las demás cifras de esa reconstrucción:
  - R_ext = 991,540421 kN;
  - con B*: R_ext = 867,755369, M_par = −649,871527, ΔP = 108,311921 y
    P_int = 1013,118710 kN.
- **Congelamiento.** Cambian solo Z8 y Z15, y solo en números; estados, estados blandos y
  rechazos iguales. Siguen NO VERIFICADOS por TBD-C13 (modo directo sin factor) y Z15
  además por TBD-C11.
  - Variaciones: W = +17,9 %, cargas corregidas +0,2 a +0,3 %, qmax +0,25 % y Mu⁻ de la viga
    −0,43 % (Z8) / +0,22 % (Z15).
  - Diff completo: `docs/analisis/no_verificado_2026_10_24/diff_b2_relleno.txt`.
  - **Pendiente de aprobación** la regeneración dirigida de Z8 y Z15.

### Referencias que esperan aprobación (§11)

| Referencia | Qué cambia | Pruebas que fallan hasta regenerarla |
|---|---|---|
| `tests/freeze/baseline_connected.json`: Z8 y Z15 | Números por el relleno (diff en `docs/analisis/no_verificado_2026_10_24/diff_b2_relleno.txt`); `n_descartes` 2 → 1 (Z8) y 3 → 2 (Z15), porque desaparece el motivo del relleno | `test_freeze_connected::test_numeros_congelados[Z8, Z15]`, `test_punching_failure_cause_phase5b::test_n_descartes_coincide_con_los_baselines` |
| `docs/contratos/ejemplos/aislada.respuesta.json` | Texto de la entrada `connected_beam_fill_over_span` del registro de limitaciones | `test_d9…[aislada]` |

La reconstrucción independiente de la viga rígida de la Fase 5A
(`tests/test_connected_beam_statics_phase5a.py`) se actualizó con el relleno y vuelve a
coincidir con el motor en V y M de las estaciones (rel 1e-9).

### Congelamiento dirigido · aprobado el 2026-10-24 («apruebo aquello que mencionas»)

Script: `docs/analisis/no_verificado_2026_10_24/freeze_b2_dirigido.py`. Antes de escribir
comprobó:
- que los otros 16 casos de la conectada y los 30 de `baseline.json` siguen idénticos;
- que Z8 y Z15 conservan estados, estados blandos y rechazo;
- que la respuesta de la aislada solo difiere en la entrada de la limitación.

Se regeneraron Z8 y Z15 en `baseline_connected.json` (hash nuevo `15cc406a…`, el anterior era
`9ac23c21…`) y la entrada `connected_beam_fill_over_span` de
`docs/contratos/ejemplos/aislada.respuesta.json`. `baseline.json` no se tocó.
