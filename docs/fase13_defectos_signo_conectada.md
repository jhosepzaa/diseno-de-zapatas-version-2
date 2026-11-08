# Fase 13 · Dos defectos de signo en la conectada existente (2026-11-08)

Tipo de tarea: **auditoría** (CLAUDE.md §17). Aparecieron al contrastar el `CUERPO_RIGIDO` antes de
generalizarlo para el doble lindero (`docs/fase13_paso5_doble_lindero.md` §2 bis).

**Aprobado por el proyectista el 2026-11-08: corregir los dos y regenerar solo Z3, Z12 y Z14.** El diff
se midió primero en una copia de trabajo aparte, y el de la corrección definitiva es idéntico. Las 79
claves, con su valor anterior y actual, están en `docs/analisis/signos_conectada_diff_freeze.json`.

## Defecto 1: la excentricidad de cada zapata en `CUERPO_RIGIDO`

**Hallazgo.** `_distribute_rigid_body` entrega a cada zapata la excentricidad con el signo invertido:

```text
M_ext_corr = signo·(e_res_ext·R_ext) − P_ext_corr·offset_ext      signo = offset_sign()
```

`e_res` se mide hacia +s. Con el lindero en X_MIN, s crece con +X, pero `offset_sign()` vale −1. Con
X_MAX, s crece con −X, y vale +1. En los dos casos el signo sale al revés: debe ser `−offset_sign()`.

**Evidencia.** Reconstrucción sin llamar al motor; P = 300 y 900 kN, huellas de 1,60 × 2,00 y
2,20 × 2,20 m. Bajo la exterior, la presión va de 131,30 kPa en el lindero a 155,40 kPa hacia el
interior, es decir, la resultante está corrida hacia el interior.

| Lindero | Zapata | e real en X | e que recibe `evaluate_candidate` |
|---|---|---|---|
| X_MIN | exterior | +0,02242 m | −0,02242 m |
| X_MIN | interior | +0,02898 m | −0,02898 m |
| X_MAX | exterior | −0,02242 m | +0,02242 m |
| X_MAX | interior | −0,02898 m | +0,02898 m |

**Impacto.** |e| no cambia, así que la presión de contacto y sus extremos tampoco. Sí cambia hacia
qué lado de la columna está la presión mayor, y con la columna descentrada eso mueve la flexión, el
cortante y el punzonamiento de la zapata de lindero. La zapata interior concéntrica solo cambia el
signo de su excentricidad. El error va en los dos sentidos: Z14 hoy subestima y Z12 hoy sobrestima.
Ninguna prueba lo detectaba, porque ninguna contrasta el signo.

**Severidad:** media. Es un error real de modelo con magnitud moderada, y solo en `CUERPO_RIGIDO`.

**Diff de la corrección, por caso** (`signo = −offset_sign()`). Los tres congelamientos: solo estos
tres casos de `baseline_connected.json` cambian, sin ningún cambio de estado.

| Magnitud (zapata exterior) | Z3 | Z12 Aragón P2 | Z14 con momento |
|---|---|---|---|
| Mu flexión X (kN·m) | 765,05 → 764,91 | 839,74 → 805,93 | 714,23 → 730,30 |
| As requerida (cm²) | 25,67 → 25,66 | 45,10 → 43,24 | 23,94 → 24,48 |
| Vu cortante X (kN) | 475,26 → 475,15 | 706,20 → 678,83 | 442,18 → 455,17 |
| Razón de punzonamiento con momento | 0,6519 → 0,6518 | 1,6847 → 1,6308 | 0,6093 → 0,6216 |
| Claves numéricas que cambian | 26 | 27 | 26 |

Además varían los `M_ext_corrected_kNm` (0,02 %, 3,95 % y 2,00 %) y cambia el signo de
`eccentricity_governing.ex_m` en las dos zapatas y de `M_int_corrected_kNm`. Estos dos últimos son lo
único que se mueve de la zapata interior.

**Invariantes que se mantienen:** las reacciones, las presiones extremas, los esfuerzos de la viga
y la conservación de carga no cambian en ninguno de los tres casos.

**Pruebas:** sin los congelados y con la corrección en la copia aparte, 2594 aprobadas y 1 omitida,
con 3 fallos, todos de `test_D3_no_mueve_zapatas_ni_reparto`, que compara con la referencia histórica
anterior a D3. Esa referencia no se regenera: las claves aprobadas se dispensan por caso y se comprueban
contra el baseline, igual que `DISPENSADAS_H2_POR_CASO`, y `test_la_dispensa_de_signos_esta_acotada`
limita qué claves pueden estar ahí.

## Defecto 2: el momento de columna con el lindero en X_MAX o Y_MAX

**Hallazgo.** El reparto suma el momento de columna en la coordenada s sin convertirlo, en los dos
modelos. `ex = Mx/Q` (E.050 art. 28.1) está referido a +X, y con el lindero en X_MAX la coordenada s
crece con −X.

**Evidencia: prueba de espejo.** Reflejar la planta cambia X_MIN por X_MAX y Mx por −Mx, y el
reparto no puede cambiar. P = 300 y 900 kN; |M| = 60 kN·m.

| Modelo | ΔP, X_MIN con −60 | ΔP, X_MAX con +60: hoy | ΔP, X_MAX con +60: corregido |
|---|---|---|---|
| `ARTICULADO` | 54,545 kN | 27,273 kN | 54,545 kN |
| `CUERPO_RIGIDO` | 62,666 kN | 37,193 kN | 62,666 kN |

**Impacto.** Afecta a toda conectada con lindero en X_MAX o Y_MAX y momento de columna. La planta sí
deriva ese borde (`planta/derivacion.py:262`, cuando la interior está hacia −X o −Y) y no invierte
los momentos. En este edificio incluye los ejes que arrancan en la línea E, con momentos de hasta
41 kN·m en SX. El error de ΔP puede ir en cualquier sentido. **Severidad:** alta en esos casos.

**Diff de la corrección:** vacío en los tres congelamientos, porque ninguno usa esos bordes. La
batería de la conectada y `tests/planta/test_derivacion.py` no cambian por esta corrección. Sí cambian
los resultados de proyectos reales con esos bordes, sin referencia congelada con la que contrastarlo.

## Corrección aplicada

Un commit propio, antes del doble lindero, con la regla en un solo sitio:
`EdgeAnchor.s_direction()`, que vale `−offset_sign()`. Pruebas en `tests/test_signos_conectada.py`: el
signo de la excentricidad contra la recta escrita a mano y el espejo en los dos modelos y en par puro.
Regeneración dirigida con `docs/datos/fase13_regenerar_signos_conectada.py`, que se detiene si cambia
otro caso o cualquier estado.

`CoupleDistribution.M_ext_kNm` queda referido a `s`, y en `CUERPO_RIGIDO` también `M_int_kNm`. Con el
lindero en X_MIN o Y_MIN coinciden con el dato; con X_MAX o Y_MAX tienen el signo contrario.
