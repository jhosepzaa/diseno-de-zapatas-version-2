# Nota H2 — punzonamiento en columnas de borde y esquina: excentricidad del cortante

Fecha: 2026-10-14. Autor: Claude Code, rama `claude/tarea`. **Nota técnica, sin cambios en
el motor.** El usuario ordenó el 2026-10-14 conservar el criterio actual mientras no apruebe
otro. Esta nota da el análisis caso por caso que pidió para decidir.

## 1. Criterio actual del motor (se conserva)

`engine/foundation/punching_shear.py` aplica la transferencia de momento de E.060 §11.12.7
**solo cuando la columna trae momento** (`has_moment`), y refiere ese momento al eje de la
columna. Sin momento de columna verifica solo el cortante directo `Vu / (φ·Vc)`, aunque la
sección crítica tenga 3 lados (borde) o 2 (esquina) y su centroide no coincida con el eje
de la columna.

## 2. Corrección de mi diagnóstico anterior

En `docs/practica/README.md` (sección H2) escribí que E.060 §11.12.7.1 no dice si la carga
axial excéntrica respecto del centroide genera por sí sola un momento no balanceado.
**Era incompleto.** Lo comprobé en el PDF de la fuente
(`docs/normativa/fuentes/e.060-concreto-armado-sencico.pdf`, página 96; las ecuaciones de la
figura son imágenes y el extracto de texto no las tiene). La Fig. 11.12.7(b), «Columna de
borde», da:

```text
vu(AB) = Vu/Ac + γv·(Mu − Vu·g)·c_AB / Jc          g = (c1 + d)/2 − c_AB
```

Es decir, en columna de borde el momento que se transfiere es el de la columna **corregido
por la excentricidad del cortante respecto del centroide de la sección crítica**. La
evidencia la encontró Codex
(`D:/zapata-codex/docs/decision_h2_punzonamiento_centroides.md`); yo la he confirmado en el
PDF. No corrijo `docs/practica/README.md` porque Codex lo tiene modificado en su worktree:
esta nota es la corrección desde mi rama.

Separación (CLAUDE.md §8):

- **Requisito normativo:** §11.12.7.1, el momento se transfiere «alrededor del centroide de
  la sección crítica»; la Fig. 11.12.7(b) lo concreta para borde de losa.
- **Interpretación:** la figura es de una conexión **losa–columna**. Llevarla a una zapata
  —donde la «losa» recibe la presión del suelo dentro y fuera de la sección— es analogía.
- **Hipótesis del modelo** (la de este análisis y la de Codex): cuerpo libre de la porción
  encerrada por la sección crítica con el campo real de presión de diseño.
- **Decisión de implementación:** pendiente. Es del usuario.

## 3. Cuerpo libre usado

Coordenadas del motor, origen en el centro de la zapata. `C` = eje de la columna; `S` =
centroide de la sección crítica (de sus caras resistentes); `A` = área encerrada;
`q` = campo de contacto unilateral de diseño (`unilateral_contact.py`, única fuente).

```text
F = ∫_A q dA        J = ∫_A x·q dA
M_S = M_col + P·(C − S) − (J − S·F)          (por eje; análogo en y)
```

Con `g = S − C`: si la descarga del suelo dentro de A tiene su centroide en el eje de la
columna (`J = F·C`), queda `M_S = M_col − (P − F)·g = M_col − Vu·g`, que es la expresión de
la figura; si lo tiene en S (`J = F·S`), queda `M_S = M_col − P·g`. El cuerpo libre no
elige entre las dos: integra el campo real, cuyo centroide sobre A cae en general entre
C y S. Con sección cerrada y campo simétrico,
`M_S = M_col`. La verificación usa la función del motor
`check_punching_with_moment_transfer` (γf/γv de la ec. 13-1, Jc de la sección) **sin
modificarla**.

Contraste con la fuente publicada: en Wight 15-5 (h = 36 in) el cuerpo libre da
`M_S = −789,2 kN·m = 582,1 k·ft`; Wight / StructurePoint dan `Munb = 579 k·ft` (0,5 %).

## 4. Resultados caso por caso

Script: `docs/analisis_claude/h2_punzonamiento_casos.py` (instrumenta en memoria
`check_punching_shear`, no cambia nada); datos completos en
`h2_punzonamiento_resultados.json`. 55 verificaciones de punzonamiento; 3 casos que el motor
rechaza antes de punzonar (Z4, Z9, Z10). «Ratio actual» es el que gobierna hoy:
`moment_transfer.ratio` si existe, si no el cortante directo.

### 4.1 Columnas de borde y esquina sin momento de columna — el criterio actual es INSEGURO

| Caso | Sección | Vu (kN) | g (m) | M_col | M_S (kN·m) | Ratio actual | Ratio al centroide | Estado |
|---|---|---:|---:|---:|---:|---:|---:|---|
| aislada 16 columna de borde | 3 lados | 645,2 | −0,310 | 0 | 200,3 | 0,315 | **0,543** | PASS → PASS |
| aislada 17 columna de esquina | 2 lados | 14,8 | (−0,345; 0,345) | 0 | (2,2; −2,2) | 0,012 | 0,023 | PASS → PASS |
| Wight 15-5, h = 36 in | 3 lados | 1799,3 | 0,400 | 0 | −789,2 | 0,550 | **1,024** | **PASS → FAIL** |
| Wight 15-5, h = 40 in | 3 lados | 1753,4 | 0,438 | 0 | −857,0 | 0,448 | 0,840 | PASS → PASS |

### 4.2 Columnas de borde con momento de columna del mismo signo que la excentricidad — INSEGURO

| Caso | Vu | g | M_col | M_S | Actual | Al centroide | Estado |
|---|---:|---:|---:|---:|---:|---:|---|
| aislada 18 borde con momento | 585,3 | −0,329 | 182,0 | 309,5 | 0,431 | **0,554** | PASS → PASS |
| combinada K2 (columna en el límite) | 1339,0 | 0,357 | 116,2 | −393,2 | 0,584 | **0,795** | PASS → PASS |

### 4.3 Zapata exterior de la conectada — el criterio actual es CONSERVADOR

La viga introduce en la zapata exterior un momento de columna grande (el par del sistema),
de signo **contrario** al término `−Vu·g`: el momento al centroide es menor que el de la
columna.

| Caso | Vu | g | M_col | M_S | Actual | Al centroide | Estado |
|---|---:|---:|---:|---:|---:|---:|---|
| Z1 articulado, equilibrio | 1028,0 | 0,389 | 1020,0 | 553,5 | 0,930 | 0,652 | PASS → PASS |
| Z1b (sin FS de volcamiento) | 1028,0 | 0,389 | 1020,0 | 553,5 | 0,930 | 0,652 | PASS → PASS |
| Z2 articulado, par puro | 899,5 | 0,389 | 892,5 | 484,3 | 0,814 | 0,570 | PASS → PASS |
| Z3 cuerpo rígido | 1028,0 | 0,389 | 1020,1 | 553,5 | 0,930 | 0,652 | PASS → PASS |
| Z5 eje longitudinal Y | 1028,0 | 0,389 | 1020,0 | 553,5 | 0,930 | 0,652 | PASS → PASS |
| Z6 holgura al lindero | 945,7 | 0,326 | 793,3 | 437,7 | 0,667 | 0,489 | PASS → PASS |
| Z8 peso de viga explícito | 1040,9 | 0,389 | 1032,8 | 560,4 | 0,942 | 0,660 | PASS → PASS |
| Z13 con momento de columna | 967,5 | 0,389 | 960,0 | 520,9 | 0,875 | 0,614 | PASS → PASS |
| Z14 cuerpo rígido con momento | 966,7 | 0,389 | 953,5 | 514,2 | 0,871 | 0,609 | PASS → PASS |
| Z15 par puro, peso explícito | 910,9 | 0,389 | 903,8 | 490,4 | 0,824 | 0,578 | PASS → PASS |
| **Z11 Aragón P1, articulado** | 996,8 | 0,277 | 525,1 | 227,9 | **1,443** | **0,973** | **FAIL → PASS** |
| Z12 Aragón P2, cuerpo rígido | 1271,5 | 0,212 | 1063,7 | 787,3 | 2,031 | 1,685 | FAIL → FAIL |

Las zapatas interiores de la conectada no cambian (sección cerrada, campo simétrico).

### 4.4 Columnas interiores — cambio menor del 2 %

Con sección cerrada `g = 0`; solo cambia la descarga del suelo cuando el campo es
asimétrico, y siempre hacia abajo (el criterio actual es levemente conservador):

| Caso | Actual | Al centroide |
|---|---:|---:|
| aislada 02 momento uniaxial | 0,363 | 0,361 |
| aislada 03 momento biaxial | 0,368 | 0,367 |
| aislada 04 límite del núcleo | 1,521 | 1,496 (FAIL → FAIL) |
| aislada 13 descentrada un eje | 0,431 | 0,428 |
| resto de interiores sin momento | sin cambio | — |

## 5. Conclusión precisa

1. **El efecto no tiene un solo signo.** El término `−Vu·g` se suma al momento de columna o
   se le resta según su sentido.
2. **Lado inseguro** cuando la columna de borde o esquina no trae momento, o lo trae del
   mismo signo que `−Vu·g`: aislada 16 y 18, combinada K2 y el ejercicio de Wight. El
   aprovechamiento real es entre **1,3 y 1,9 veces** el que reporta el motor, y en Wight
   (h = 36 in) cambia el estado: **un PASS que la fuente publicada declara FAIL.**
3. **Lado conservador** en la zapata exterior de la conectada, donde el momento de la viga
   tiene sentido contrario: Z11 (Aragón P1) pasa de FAIL a PASS con 0,973.
4. **Despreciable** en columnas interiores.

La decisión del 2026-09-29 («vete del lado inseguro ya que no será demasiado la diferencia»)
partía de que la diferencia sería pequeña. **Los números dicen que no siempre lo es:** en
columnas de borde sin momento, la diferencia llega a un factor de 1,86 (Wight 0,550 →
1,024). Lo señalo para que la decisión se tome con el dato; no cambio el criterio.

## 6. Limitaciones del análisis

- Solo se analiza la combinación que el motor elige para punzonamiento. Con el criterio al
  centroide podría gobernar otra; en los congelados hay una sola combinación factorizada
  salvo donde el caso dice lo contrario.
- No se recorre la búsqueda: no se sabe cuántas alternativas de un barrido cambiarían de
  estado, ni si cambia la alternativa recomendada.
- La analogía losa → zapata (§2) es interpretación.
- La comparación con Codex coincide donde ambos calculamos: Wight h = 36 in, 1,023845 frente
  a 1,024; Z11, 1,443099 → 0,973212 frente a 1,443 → 0,973.

## 7. Qué no se hizo

- No se cambió el motor, ni ningún baseline o prueba.
- Los documentos de Codex declaran H2 «aprobado y aplicado» con freeze en su worktree. El
  usuario dice que **no** está aprobado. Lo señalo en
  `docs/coordinacion_claude_codex_cortante_h1_h2.md`; no lo resuelvo.
