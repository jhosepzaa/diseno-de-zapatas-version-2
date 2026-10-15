# Informe técnico — cortante longitudinal de la zapata combinada a d de la cara

Fecha: 2026-10-14. Autor: Claude Code, rama `claude/tarea` (worktree `D:/zapata-claude`).
Destinatarios: el usuario y Codex, que **lidera la conciliación** (punto C1 de su ruta).

> **Estado: EN CONCILIACIÓN. Este informe no cierra nada.** No modifica el motor, ni los
> baselines K1–K4, ni las referencias protegidas, ni los valores esperados de ninguna
> prueba. Los valores «propuestos» de §6 son **propuesta para la decisión**, no cambios
> aplicados. La decisión es del usuario (CLAUDE.md §3 y §11).

---

## 1. Qué cambió y dónde está

| | Criterio anterior | Criterio de `b39b320` |
|---|---|---|
| Demanda | `Vu = máx |V(x)|` en todo el diagrama | `Vu` en la sección a **d de la cara** de cada columna, a cada lado |
| Código | `dia_V.V_max_abs_kN` | `critical_one_way_shear(dia, d_bottom)` (`engine/analysis/beam_diagram.py`) |
| Naturaleza | criterio del programa, más estricto que E.060 (`docs/auditoria_cv_cortante_longitudinal_combinada.md`) | lectura de E.060 §15.5.2 + §11.1.3 con la zapata como viga ancha invertida |
| Origen | — | instrucción del usuario del 2026-09-29: «Mejor modificalo para que la cortante sea a d de la cara. Hazlo de forma rigurosa» |

El cambio de motor ya está en el commit inicial `b39b320` (rama `main`). Ese commit
**no** actualizó los baselines ni las pruebas que fijaban el criterio anterior: por eso la
suite tiene hoy **12 fallos** (8 pruebas + 4 casos de freeze). Este informe los documenta;
no los resuelve.

Lo que **no** cambia: φVc (E.060 §11.3.1.1 con `b_w` = ancho transversal y `d` inferior),
la regla de concreto solo (C-V, decisión 6), el cortante transversal (H2 de la auditoría
de paridad), la envolvente de combinaciones, el punzonamiento y la flexión.

## 2. Base normativa (texto literal de E.060, extracto `docs/normativa/texto/`)

Separado según CLAUDE.md §8.

**Requisito normativo.**

- §15.5.2: «La ubicación de la sección crítica para cortante de acuerdo con el Capítulo 11
  debe medirse desde las secciones indicadas en 15.4.2.» Para columna, la de 15.4.2 es la
  «Cara de la columna o pedestal».
- §11.12.1.1, comportamiento como viga: «la losa o la zapata deben diseñarse de acuerdo
  con 11.1 a 11.5.»
- §11.1.3: permite diseñar entre la cara del apoyo y la sección crítica «con la fuerza
  cortante Vu calculada en la sección critica» cuando se cumplen tres condiciones: (a)
  compresión en las zonas extremas por la reacción del apoyo; (b) «las cargas están
  aplicadas en o cerca de la cara superior del elemento»; (c) «no existen cargas
  concentradas entre la cara del apoyo y la ubicación de la sección crítica».
- §11.1.3.1: para elementos no preesforzados, la sección crítica está «a la distancia d de
  la cara del apoyo».

**Interpretación (no es texto de la norma).**

- §15.4.2 está escrito «Para una zapata aislada». Aplicarlo a la combinada es extensión por
  analogía: la columna es el apoyo de la viga invertida y su cara es la sección de 15.4.2.
- Condición (a): en la viga invertida la columna empuja la zapata hacia abajo y el suelo
  hacia arriba; la zona junto a la cara queda comprimida en la dirección del cortante. Se
  admite cumplida. Es la misma lectura que usa la aislada y la de Wight/ACI para la
  combinada (Wight 15-5, StructurePoint).
- Condición (b): la carga distribuida (presión del suelo) actúa en la cara inferior, que en
  la viga invertida es la «cara superior». Se admite cumplida por la misma inversión.
- Condición (c): **se verifica geométricamente**, columna a columna (§3).

**Hipótesis del modelo (declaradas en la traza).** Presión lineal en la dirección
longitudinal, fijada por equilibrio de la resultante (la misma de la flexión); la zapata es
rígida en esa dirección.

**Decisión de implementación.** Las reglas de §3.2–3.4 sobre voladizos cortos, presión
negativa y la elección del máximo entre secciones.

## 3. Fórmula y algoritmo

### 3.1 Diagrama (sin cambios)

```text
w(x) = w0 + (w1 − w0)·x/L          ∫₀ᴸ w dx = ΣPi       ∫₀ᴸ x·w dx = Σ(Pi·xi + Mi)
V(x) = ∫₀ˣ w dξ − Σ_{xi ≤ x} Pi
```

### 3.2 Sección crítica

Para cada columna i (posición `xi`, ancho longitudinal `bi`) y cada lado s = ±1:

```text
cara  = xi + s·bi/2
x_d   = cara + s·d                     (d = d inferior)
si otra columna j ocupa algún punto de (cara, x_d)  →  sección = cara     [§11.1.3 (c)]
si x_d cae fuera de [0, L]                          →  ese lado no tiene sección
en otro caso                                        →  sección = x_d
Vu = máx_i,s |V(sección)|
```

### 3.3 Por qué basta mirar esas secciones: monotonía

Con `w ≥ 0` en toda la longitud, `V` es no decreciente entre cargas puntuales y salta
`−Pi` en cada columna. Fuera de las franjas `[cara − d, cara + d]` el |V| crece al
acercarse a una columna, de modo que el máximo de esas zonas está en el borde de la franja,
que es exactamente la sección a d. La prueba
`tests/test_cortante_a_d_combinada.py::test_ningun_punto_fuera_de_las_zonas_supera_el_cortante_de_diseno`
lo comprueba en 2001 puntos por caso (40 semillas, 21 efectivas).

### 3.4 Excepción: presión negativa

Si `min(w0, w1) < 0` (resultante fuera del tercio central en la dirección longitudinal) el
diagrama deja de ser monótono entre columnas y el argumento de §3.3 no vale. El motor
conserva entonces **el criterio anterior** (`method = "maximo_del_diagrama"`), que es el
conservador. Es decisión de implementación, no texto normativo.

## 4. Verificación

| Evidencia | Resultado |
|---|---|
| Reconstrucción independiente, solo stdlib (`docs/analisis_claude/cortante_d_reconstruccion.py`) | K1–K4, B y Aragón (5 combinaciones) **coinciden con el motor** en todos los dígitos impresos |
| Wight 15-5 a mano (prueba `test_wight_15_5_a_mano`) | 307,5 k = 1367,9 kN; motor 1363,75 kN con la `d` del motor (h = 40 in) |
| Casos de borde (voladizo < d, columna entre cara y sección, presión negativa) | 3 pruebas en `tests/test_cortante_a_d_combinada.py`, pasan |
| Propiedad de monotonía | 40 semillas, pasan |
| Mutación «2d» en lugar de «d» | 14 fallos: las pruebas detectan la sección mal ubicada |
| Análisis paralelo de Codex (`D:/zapata-codex/docs/decision_c1_cortante_longitudinal.md`) | **mismos números** en K1–K4, barridos A/B/C y Aragón |

## 5. Resultados anteriores y nuevos

### 5.1 Casos congelados K1–K4 (`tests/freeze/baseline.json`)

| Caso | Vu anterior (máx |V|) | Vu a d | Sección | Ratio anterior | Ratio a d | Estado |
|---|---:|---:|---|---:|---:|---|
| K1 dos columnas simétricas | 945,000 | 640,395 | C1 derecha, x = 1,967 m | 0,552882 | 0,374670 | PASS → PASS |
| K2 columna en límite de propiedad | 1636,886 | 1185,025 | C2 izquierda, x = 4,283 m | 0,907273 | 0,656821 | PASS → PASS |
| K3 tres columnas desiguales | 927,500 | 592,766 | C2 derecha, x = 7,017 m | 0,570678 | 0,364721 | PASS → PASS |
| K4 voladizos largos | 630,000 | 325,395 | C1 izquierda, x = 1,033 m | 0,368588 | 0,190376 | PASS → PASS |

kN. Por caso cambian **3 claves numéricas** (`Vu_kN`, `ratio` y el `result_value` de la
entrada de traza `shear_longitudinal`): **12 claves, ningún estado, ninguna referencia**.
Ningún caso aislado ni conectado cambia.

### 5.2 Wight 15-5 (`docs/practica/`)

| h | Vu anterior | Vu a d | φVc (E.060) | Estado anterior | Estado a d |
|---|---:|---:|---:|---|---|
| 40 in | 2008,72 | 1363,75 | 1495,11 | FAIL | PASS |
| 36 in | — | 1433,98 | 1332,30 | FAIL | FAIL |

### 5.3 Aragón §3.5, geometría 7,20 × 4,20 × 0,75 m (d = 0,667 m)

| Combinación | Máx |V| anterior | Vu a d | Sección |
|---|---:|---:|---|
| U1 | **1730,217** (gobernaba) | 1285,781 | C2 izquierda |
| U2 | 1439,543 | 806,709 | C1 derecha |
| U3 | 1705,606 | **1378,378** (gobierna) | C2 izquierda |
| U4 | 916,636 | 517,315 | C2 derecha |
| U5 | 1010,826 | 862,254 | C2 izquierda |

φVc = 1837,016 kN. Aprovechamiento: 0,942 → 0,750. La combinación que gobierna el cortante
pasa de U1 a U3: del máximo del diagrama a la sección a d, U1 baja 444 kN y U3 solo 327 kN.
Las dos combinaciones tienen distinta distribución de presión (U3 lleva el sismo invertido);
no he desglosado más la causa.

### 5.4 Barridos de la auditoría C-V (`tests/test_combined_shear_concrete_only_cv.py`)

| Barrido | Esperado: evaluadas, descartadas, FAIL de cortante, aceptadas | Medido con `b39b320` |
|---|---|---|
| A (q 147,1; h 0,40:0,10) | 118, 117, 94, [(7,2, 4,2, 0,70)] | 118, 117, **57**, [(7,2, 4,2, 0,70)] |
| B (q 147,1; h 0,30:0,05) | 256, 255, 214, [(7,2, 4,2, 0,70)] | **255, 254, 145**, [(7,2, 4,2, **0,65**)] |
| C (q 60,0; h 0,15:0,10) | 160, 160, 140, [] | 160, 160, **108**, [] |

En B la planta 7,2 × 4,2 queda aceptada con h = 0,65; el generador se detiene en el primer
peralte aceptado de cada planta (`combined_generator.py:448`) y por eso evalúa una
geometría menos (h = 0,70).

## 6. Las ocho pruebas pendientes

**Ninguna se ha modificado.** Hoy fallan con `b39b320`. Hay dos grupos.

### 6.1 Pruebas que verifican el criterio anterior (6)

Estas pruebas fijaban el **criterio** (máx |V|) o números que solo salían de él. No
protegen una fuente externa.

| # | Prueba | Qué afirma hoy | Qué mide el motor | Propuesta (no aplicada) |
|---|---|---|---|---|
| 1 | `test_combined_footing_phase2.py::test_el_cortante_sale_del_diagrama_y_no_de_una_formula_de_voladizo` | `Vu == diagram.V_max_abs_kN` (945,0) y la hipótesis «no es monótono» | 640,395 | Afirmar `Vu` igual a la reconstrucción independiente (640,395) y que `Vu` sale del diagrama, no de una fórmula de voladizo, que es el propósito del nombre |
| 2 | `test_combined_shear_concrete_only_cv.py::test_la_verificacion_es_vu_contra_phi_vc_del_concreto_a_mano` | `Vu == V_max_abs` en cada geometría | p. ej. 1558,64 frente a 1886,33 | Conservar la comprobación de φVc a mano; contrastar `Vu` con la reconstrucción a d escrita en la propia prueba |
| 3 | `…::test_recuentos_y_aceptadas_iguales_a_los_previos[A]` | FAIL de cortante = 94 | 57 | Fijar (118, 117, 57, [(7,2, 4,2, 0,70)]) |
| 4 | `…[B]` | (256, 255, 214, [… 0,70]) | (255, 254, 145, [… 0,65]) | Fijar lo medido |
| 5 | `…[C]` | FAIL de cortante = 140 | 108 | Fijar (160, 160, 108, []) |
| 6 | `…::test_la_geometria_que_solo_falla_por_cortante_sigue_descartada` | 7,2 × 4,2 × 0,65: solo falla el cortante (1634,39 > 1576,92) | **PASS** con 1277,55; nada degrada | **Hace falta otro caso** (ver abajo) |

Sobre la prueba 6: su propósito —demostrar que un Vs no rescata una geometría que solo
falla por cortante de concreto— **sigue siendo válido**, pero el caso ya no lo ejerce.
Busqué un sustituto en las 260 geometrías del barrido B: **ninguna** falla solo por cortante
longitudinal con el criterio a d. El sustituto hay que construirlo (más carga, menos ancho
u otra separación) y fijarlo con reconstrucción a mano. No lo he construido.

### 6.2 Pruebas de la referencia protegida Aragón §3.5 (2)

Archivo `tests/test_validacion_aragon_3_5_combinada.py`. Es una **referencia histórica**
(CLAUDE.md §11): no se toca sin autorización.

| # | Prueba | Qué afirma | Qué mide el motor | Lectura |
|---|---|---|---|---|
| 7 | `test_la_geometria_recomendada_esta_aceptada` | (7,2, 4,2, 0,75) está en `top` | `top` trae geometrías de h = 0,65; resuelta sola, 0,75 sigue en **PASS** (0,750) | 0,75 **no es valor del libro** (el libro adopta 7,20 × 3,80 × 0,80); es la recomendación del **programa**, cuyo peralte gobernaba el cortante anterior (`docs/validacion_aragon_3_5_combinada.md` §3: «gobierna h») |
| 8 | `test_cada_efecto_lo_gobierna_su_propia_combinacion` | flexión superior U3, cortante **U1** con 176,43 t | cortante **U3**, 1378,378 kN = 140,555 t | El valor 176,43 t estaba reconstruido a mano para la **cara** de C2; con el criterio a d la sección es otra |

Sobre la prueba 8: su propósito es proteger la **envolvente** (cada efecto con su
combinación). En 7,20 × 4,20 × 0,75 la envolvente sigue actuando —flexión inferior **U2**,
flexión superior U3, cortante U3, franjas y punzonamiento U1—, pero el par flexión superior /
cortante ya no la demuestra. Busqué en 36 geometrías de Aragón (L 6,8–7,6; B 3,8–4,6;
h 0,60–0,90) una donde flexión superior y cortante los gobiernen combinaciones distintas:
**ninguna**. Propuestas para decidir:

- (a) proteger la envolvente con el par **flexión inferior (U2) / flexión superior (U3)**,
  que sí difiere en la misma geometría;
- (b) conservar además el cortante a d con su valor a mano para U3 (1378,378 kN; la
  reconstrucción está en el script);
- (c) mantener el caso, pero declarar en el docstring que con el criterio a d la
  combinación del cortante coincide con la de la flexión superior.

Las dos pruebas de Aragón son **discrepancias que se documentan, no números que se
fuerzan** (CLAUDE.md §1).

### 6.3 Freeze

`tests/freeze/test_freeze_isolated.py::test_numeros_congelados[K1…K4]`: §5.1. Regeneración
**dirigida** de esos cuatro casos, con 12 claves, solo con aprobación.

## 7. Qué no se hizo y por qué

- No se modificó ninguna prueba, baseline ni referencia: instrucción del usuario del
  2026-10-14, a la espera de la conclusión de Codex.
- No se construyó el caso sustituto de la prueba 6 ni el de la prueba 8: elegir el caso es
  parte de la decisión.
- No se revisó si la condición (c) de §11.1.3 debería tratar también como «carga
  concentrada» una columna con momento cuyo par no produce cortante. El motor la trata
  igual: es conservador.
- No se tocó `docs/practica/README.md`: Codex lo tiene modificado en su worktree.

## 8. Archivos de este análisis

- `docs/analisis_claude/cortante_d_reconstruccion.py` y `cortante_d_resultados.json`.
- Prueba ejecutada (solo lectura) sobre `claude/tarea` @ `5c7cf75`, con el motor de
  `b39b320` sin cambios: 12 fallos, 330 pasan, 2 omitidas en los archivos afectados.
