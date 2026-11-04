# Contraste · Oviedo, Ejemplo 02 (Fig. 10.15) · zapata combinada de lindero · 2026-10-29

Pedido del proyectista: verificar por qué los resultados de la combinada no se acercan a los
del ejemplo, «sobre todo en el ancho».

Fuente del ejemplo: R. Oviedo Sarmiento, *Diseño Sismorresistente de Edificaciones de
Concreto Armado*, págs. 273-276, entregadas como imágenes por el proyectista. Es
**benchmark, no autoridad** (CLAUDE.md §1): las diferencias se explican y el motor no se
fuerza.

Tipo de tarea: **auditoría** (CLAUDE.md §17). No se cambió el motor.

Archivos:
- scripts reproducibles en `docs/analisis/oviedo_ej02/`;
- el ejemplo listo para abrir en el programa: `proyectos/Oviedo-Ej02-combinada.zapata.json`.

## 1. Datos del ejemplo y cómo se cargan

| Dato | Ejemplo | En el programa |
|---|---|---|
| C1 | 0,50 (a lo largo) × 0,35 m, al límite de propiedad; PD 90 t, PL 25 t | `bx = 0,50`, `by = 0,35`; CM 90, CV 25; **borde de la zapata a 0,25 m del eje de C1** |
| C2 | 0,80 × 0,35 m; PD 160 t, PL 40 t | `bx = 0,80`, `by = 0,35`; CM 160, CV 40 |
| Separación | **4,50 m es la luz libre entre caras** | **Entre ejes: 0,25 + 4,50 + 0,40 = 5,15 m**, la misma que usa el libro en M₂ = … 168,5 × 5,15 |
| Suelo | σt = 2,00 kg/cm² a Df = 1,20 m, γs = 1,80 t/m³ | qa = 2,0 kgf/cm², base **bruta**, Df = 1,20, γ = 1,8 |
| Sobrecarga | s/c = 200 kg/m² | **No hay campo en el motor** (§4) |
| Materiales | f'c = 210, fy = 4200 kg/cm² | Iguales |

## 2. Resultado

| | Libro | Motor, búsqueda automática |
|---|---|---|
| Largo L | 7,04 → **7,00** m | **7,05** m |
| Ancho B | **2,60** m | **2,60** m |
| Peralte h | **0,65** m | **0,80** m |
| Estado | — | CONFORME (54 aceptadas) |

**Con los datos cargados así, el ancho coincide.**

## 3. Por qué el ancho puede salir distinto: la entrada

Se probaron las entradas que con más facilidad se cargan distinto
(`docs/analisis/oviedo_ej02/oviedo_variantes.py`):

| Entrada | Recomendada |
|---|---|
| Como en §1 | 7,05 × **2,60** × 0,80 |
| **Separación de 4,50 m** (la luz libre) en lugar de 5,15 entre ejes | 6,20 × **2,95** × 0,80 |
| Posición de C1 elegida por el programa (sin lindero) | 7,40 × 2,60 × 0,75, con C1 a 0,43 m del borde |
| qa declarada como **neta** | 7,00 × **2,35** × 0,80 |
| bx y by intercambiados | 7,00 × 2,65 × 0,80 |

**La causa más probable es la separación.** La figura acota 4,50 m entre las caras de las
columnas, y el campo del programa es la separación **entre ejes**. Con 4,50 m la resultante
queda más cerca del lindero, la zapata sale más corta (6,20 m) y, para la misma área, más
ancha (2,95 m).

## 4. Por qué el peralte sale 0,80 y no 0,65

Barrido de h con la planta del libro (`docs/analisis/oviedo_ej02/oviedo_h.py`):

| h (m) | Presión | Cortante longitudinal | Franja C2 | Punzonamiento C1 (razón) |
|---|---|---|---|---|
| 0,65 | FAIL con L = 7,00 · PASS con L = 7,05 | FAIL | FAIL | FAIL (1,42) |
| 0,70 | íd. | FAIL | FAIL | FAIL (1,25) |
| 0,75 | íd. | PASS | PASS | FAIL (1,11) |
| 0,80 | íd. | PASS | PASS | **PASS (0,99)** |

**Gobierna el punzonamiento de C1, por E.060 §11.12.7:**
- C1 es columna de borde, con una sección crítica de tres lados, y el motor verifica la
  **transferencia de momento** (ec. 11-45, 11-46 y 13-1).
- Con solo el cortante directo la razón es 0,823. El libro calcula 150,54 t frente a 180,50 t,
  es decir 0,83: el mismo número. La transferencia de momento lo amplifica un 73 %, hasta
  1,425.
- **El libro no verifica §11.12.7.** Es la misma diferencia de método que se encontró en los
  ejemplos de Aragón (`docs/aragon_ejemplos_2026_10_27.md` §2.1).

**Las otras tres diferencias, que a h = 0,80 m ya no gobiernan:**
1. **Cortante longitudinal.**
   - El libro tiene Vud = 123,6 t > φVc = 95,1 t y pone estribos de Ø1/2" @ 0,175 m
     (Vn = Vc + Vs).
   - El motor usa el **criterio de concreto solo** (decisión 6, cerrada, CLAUDE.md §13), más
     estricto que E.060: Vu = 121,7 t > φVc = 98,6 t es FAIL.
   - Con h = 0,75 m ya pasa sin estribos.
2. **Presión de contacto con L = 7,00 m.**
   - El libro redondea 7,04 hacia abajo, y la resultante de las columnas queda a 3,52 m del
     lindero, 0,02 m fuera del centro.
   - Su verificación (σneto = 17,28 t/m²) no mira esa excentricidad. Con el peso real del
     concreto y del relleno, el motor obtiene qmax = 20,15 t/m² frente a 20,00 t/m².
   - Con L = 7,05 m pasa.
3. **Franja transversal de C2** (ver §5): a h ≤ 0,70 m la longitud de desarrollo no alcanza,
   109,8 cm frente a 105 cm.

**La franja transversal también se calcula distinto:**
- El libro toma Mu = qu·m·Lv²/2 = 21,77 t·m, solo la presión bajo el ancho de la franja. Eso
  equilibra unas 89 de las 292 t de la columna.
- El motor hace que la franja reciba **toda la carga de su columna** (decisión D-1, cerrada):
  Mu = P·c²/(2W) = 71,1 t·m.

## 5. Hallazgos

| # | Hallazgo | Evidencia | Severidad | Estado |
|---|---|---|---|---|
| OV-1 | **Ancho de la franja transversal con columnas rectangulares.** El motor toma `c + d` con c = la dimensión de la columna **en la dirección de la franja** (`column_width_along(col, transversal)`, `engine/foundation/combined_solver.py`). Geométricamente, el ancho de una franja transversal se mide a lo largo del eje longitudinal: para C2 sería 0,80 + d = 1,37 m, no 0,35 + d = 0,92 m. D-1a dice «c + d» sin precisar qué c | C2: franja de 0,917 m. As = 36,1 cm² concentrada en ese ancho exige barras más gruesas y la longitud de desarrollo no alcanza a h = 0,65 y 0,70 m | **media**: Mu no cambia, pero sí el acero mínimo, el armado y el estado de la franja; con columnas cuadradas no influye | **Corregido el 2026-10-29** (aprobado por el proyectista): el ancho usa el lado de la columna paralelo al eje longitudinal y se limita al largo de la zapata. Los casos congelados K1–K4, de columnas cuadradas, no cambian |
| OV-2 | **Sobrecarga sobre el terreno (s/c) sin campo en el motor.** El libro resta s/c = 0,2 t/m² de la presión disponible | Aquí, 1 % del área | baja-media: el motor queda del lado menos conservador cuando el proyecto tiene sobrecarga | **Implementado el 2026-10-29** (aprobado por el proyectista): campo `soil.surcharge_kPa` (ver §6) |
| OV-3 | **La separación se confunde fácilmente con la luz libre** | §3 | media (de uso) | Propuesta: que la pantalla muestre también la luz libre entre caras, calculada por el motor, junto a la separación entre ejes |

## 6. OV-1 y OV-2 implementados · 2026-10-29

**OV-1 · ancho de la franja transversal** (`engine/foundation/combined_solver.py`):
- `ancho = lado de la columna paralelo al eje longitudinal + d`, sin pasar del largo de la
  zapata. Es la misma dirección en que D-1c ya medía la longitud cubierta por las franjas.
- El voladizo se sigue midiendo con el lado transversal.
- El momento de la franja no cambia: recibe toda la carga de su columna. Cambian el acero
  mínimo y cuántas barras caben.
- Con columnas cuadradas nada se mueve.

**OV-2 · sobrecarga sobre el terreno.** Campo nuevo `soil.surcharge_kPa`, en la unidad de
presión de la petición. El valor 0 significa «sin sobrecarga», que es el comportamiento de
siempre. Una sola implementación: `engine/foundation/self_weight.py::surface_surcharge_kN`.
- **Entra** como carga uniforme y centrada sobre toda la huella, en la presión de contacto de
  las combinaciones de servicio de las tres tipologías: aislada, combinada y cada zapata de la
  conectada. Desde el 2026-10-31, **solo en las que no llevan sismo ni viento** (§7). Es la forma en que la restan los textos (σneto = σt − γm·Df − s/c).
  También descuenta la presión disponible de la búsqueda automática.
- **No entra:**
  - en la estabilidad, porque es carga viva y la estabilizante es solo carga muerta (E.020
    art. 20.1);
  - en el diseño factorizado, porque la equilibra su propia reacción, como el relleno;
  - en el despegue del sistema conectado, donde omitirla es conservador.
- **Traza:** la entrada `surcharge` aparece solo cuando se declara s/c > 0, con estas
  hipótesis. Sin sobrecarga, las trazas y los congelamientos no se mueven.
- **Interfaz:** campo «Sobrecarga sobre el terreno s/c» en el formulario de suelo de las cuatro
  pantallas y de la pestaña Terreno.

**El ejemplo, con su s/c de 200 kg/m² (0,02 kgf/cm²)**, ya cargada en
`proyectos/Oviedo-Ej02-combinada.zapata.json`: la recomendada pasa a **7,05 × 2,65 × 0,80 m**,
CONFORME. El libro obtiene B = 18,23 / 7,00 = 2,604 m y lo redondea hacia abajo a 2,60, con un
peso del relleno promediado. Con el peso real y la malla de 0,05 m sale 2,65.

**Pruebas:** `tests/test_ov1_ov2_franja_y_sobrecarga.py`:
- reconstrucción a mano del ancho y del voladizo, y presión + s en las tres tipologías;
- el diseño factorizado no cambia;
- una mutación de cada cambio se detecta.

## 7. La s/c solo en combinaciones sin sismo ni viento · 2026-10-31

**Decisión del proyectista.** La sobrecarga sobre el terreno se evalúa solo con las cargas de
servicio de gravedad. En las combinaciones con sismo no se suma: el sismo aporta un momento
eventual, y diseñar el área para s/c más sismo la agrandaría sin necesidad. Es **criterio del
programa**, no exigencia normativa.

- **Implementación:** `self_weight.surcharge_applies(includes_seismic_loads)`, una sola
  función. La usan la aislada y cada zapata de la conectada (`depth_solver`), y la combinada,
  donde una combinación tiene sismo si alguna de sus columnas lo declara.
- **Viento:** primero se dejó con s/c, porque la decisión hablaba del sismo. El mismo día el
  proyectista la extendió al viento, «ya que son cargas momentáneas»: las combinaciones con
  viento tampoco llevan s/c. `surcharge_applies(sismo, viento)`.
- **Qué cambia:** solo los proyectos con s/c > 0 y combinaciones de servicio con sismo o
  viento, cuya presión en esas combinaciones baja en s/c. Los congelamientos tienen s/c = 0 y no se
  mueven. El Oviedo Ej. 02 tampoco, porque gobierna CM + CV.
- **Pruebas:** `tests/test_ov1_ov2_franja_y_sobrecarga.py`, dos nuevas. En la aislada, la
  combinación con sismo y la de viento dan la misma presión con y sin s/c, y la de gravedad
  la sube en s. En
  la combinada, una s/c grande hace gobernar la combinación sin sismo. Una mutación que
  devuelve la regla anterior hace fallar las dos.
