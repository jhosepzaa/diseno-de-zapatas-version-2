# Fase 14 · Cimentación de toda la edificación, como la sesión 17 · 2026-11-13

Pedido del proyectista: que el programa proponga con un botón la cimentación de toda la edificación,
la muestre en el plano y dé un resultado similar al del PDF «Sesión 17: Diseño de cimentaciones en
SAFE» (curso de sistemas mixtos, IBM Structure), que diseña el mismo edificio de 4 niveles del proyecto.

El PDF es **referencia de comparación, no fuente normativa** (CLAUDE.md §8): de él no se toma ningún
coeficiente ni criterio de cálculo. Los datos que declara (qa, Df, f'c…) son datos de proyecto.

## 1. Qué hace el PDF

### Datos

| Dato | Valor del PDF |
|---|---|
| Presión admisible | qa = 2,40 kg/cm² |
| Profundidad mínima de cimentación | 1,50 m |
| Concreto estructural / ciclópeo / acero | f'c = 210 kg/cm² / f'c = 100 kg/cm² / fy = 4200 kg/cm² |
| Peralte de zapatas | hz = 0,60 m (se aumenta si no cumple) |
| Peralte del cimiento corrido | hz = 0,70 m |
| Ancho mínimo del cimiento corrido | B = 0,50 m |
| Vigas de cimentación | VC 0,25 × 0,50 m, f'c = 210 kg/cm² |
| Relleno y concreto sobre la zapata | γ promedio 2,1 t/m³ × (Df − hz): 1,89 t/m² en zapatas y 1,05 t/m² en el corrido |
| Sobrecarga del primer piso | 0,20 t/m² |
| Recubrimiento | 10 cm al eje del acero (d = 0,50 m con hz = 0,60 m) |
| Coeficiente de balasto | 4,80 kg/cm³ (tabla según qa) |

### Cargas

- Reacciones de ETABS en la base: solo Fz, Mx y My. Las horizontales se suprimen.
- Sismo dinámico con los signos corregidos con los modos: modo 1 en X y modo 3 en Y.
- Servicio: CM + CV; CM + CV ± 0,8·SX; CM + CV ± 0,8·SY.
- Últimas: 1,4 CM + 1,7 CV; 1,25 (CM + CV) ± S; 0,9 CM ± S, en X y en Y; envolvente.

### Solución

Lectura de las plantas de las páginas 28, 29, 41 y 43:

- **Una zapata por columna.** Las de los ejes A y E van al ras del lindero. Predimensionadas con
  Az = Ps/qa: 1,20 × 1,20 m las principales y 1,00 × 1,00 m las demás, y se agrandan donde no cumplen.
- **Zapatas combinadas** en las columnas B y D de los ejes 1 y 2 (una combinada por eje, a lo largo de X).
- **Cimiento corrido** bajo los muros portantes y la tabiquería: a lo largo de A y E entre zapatas, y en
  los muros interiores.
- **Vigas de cimentación** en X, sobre los ejes 1, 2, 4, 5, 6 y 8, de A a E pasando por las zapatas
  interiores. Se añaden porque, sin ellas, las zapatas del lindero superan qa por la excentricidad.
- **Verificaciones:** presión ≤ qa en servicio; corte y punzonamiento con la razón demanda/capacidad
  de SAFE (≤ 1), con φ de corte 0,85; flexión por franjas en X e Y.
- **Ejemplo detallado, zapata A-5:** 1,20 × 1,20 m, H = 0,60 m, NFZ = −1,50 m, ∅3/8" @ 0,15 en X y en Y;
  Vu = 9,84 t en la franja B frente a φVc = 39,17 t.

## 2. Qué hace hoy el programa con ese edificio

- Ejes A y E: una **zapata corrida armada** a lo largo de toda la línea (columnas y muros juntos), unida a
  la otra línea por vigas eje por eje (doble lindero, decisión L2 A).
- Columnas 79, 84, 89 y 94 (B y D de los ejes 1 y 2): una combinada de cuatro columnas (V3-e A).
- Resto de columnas interiores: aisladas, o combinadas por vecindad.
- Ensayo real del 2026-11-11 (DL-001): corridas de 1,40 m y 1,20 m de ancho, combinada de
  4,85 × 1,80 × 0,60 m, 51,9 m³ de concreto armado.

## 3. Comparación

| Aspecto | PDF (SAFE) | Programa hoy | Qué se hace |
|---|---|---|---|
| Columnas del lindero | Zapata por columna al ras, con viga de cimentación | Corrida armada por línea | **E1:** tipología nueva, «eje de zapatas conectadas» |
| Muros | Cimiento corrido ciclópeo, B ≥ 0,50 m | Dentro de la corrida armada | **E1:** corrida de concreto ciclópeo (decisiones C1 a C3, ya tomadas el 2026-11-07, sin implementar) |
| Modelo del suelo | Balasto (Winkler) y losa flexible por elementos finitos | Equilibrio, sin k_s (D13) | **E2:** cuerpo rígido por eje. No se adopta el balasto |
| Combinaciones de servicio | CM + CV; CM + CV ± 0,8 S | Las mismas, más CM ± 0,8 S | Sin cambio |
| Combinaciones últimas | E.060 §9.2 | Las mismas | Sin cambio |
| Fuerzas horizontales | Suprimidas | Se usan: deslizamiento y volteo | Sin cambio: el programa verifica más |
| Peso de zapata y relleno | γ promedio 2,1 t/m³ | Concreto y relleno por separado | Sin cambio |
| Sobrecarga | 0,20 t/m² | `soil.surcharge_kPa`, solo sin sismo | Dato del proyectista |
| Peralte efectivo | h − 10 cm | h − recubrimiento − barra | Sin cambio |
| Importación desde el EDB | — | Los muros de albañilería entran como «placa» | Paridad con la importación F2K (sesión de planta) |

**Lo que NO será igual, y por qué.** SAFE reparte la presión con balasto y una losa flexible; el programa,
con equilibrio de cuerpo rígido. Las presiones, los momentos de las vigas y las dimensiones saldrán del
mismo orden, no idénticas. Una diferencia con el PDF se documenta; no se fuerza el motor para coincidir.

## 4. Decisiones del proyectista (2026-11-13)

| Decisión | Elegido |
|---|---|
| **E1 · Lindero** | Como el PDF: zapata por columna al ras + viga de cimentación por eje + cimiento corrido ciclópeo bajo los muros. La corrida armada (L2 A) queda como alternativa comparable |
| **E2 · Modelo del eje** | Cuerpo rígido por eje: una recta de presión sobre todas las zapatas del eje (extiende L1 A y V3-f A). Pide la declaración de rigidez de E.060 §15.2.6 |
| **E3 · Botón** | Reglas del programa, sin llamar a la API de Anthropic: mismo resultado en cada clic y cada elección explicada |
| **Al ras del lindero** | Lo que ETABS modela con el eje sobre el lindero se importa al ras (`docs/etabs_muros_entre_caras.md`) |
| **E4 · Dirección sin viga** (2026-11-13) | La zapata resiste sola su excentricidad perpendicular al eje, como una aislada de lindero. La viga no tiene rigidez a torsión y no la lleva a otra zapata (`TRANSVERSE_EDGE_NOTE`) |
| **E5 · Ciclópeo entre zapatas** (2026-11-13) | El tramo de muro entre zapatas va en cimiento corrido simple o ciclópeo aunque L/B ≤ 10: E.060 §22.10.2.1 lo admite en «cimientos corridos». La corrida ARMADA sigue con E.050 art. 23.3 (`E5_NOTE`) |
| **E6 · Columna en tracción** (2026-11-13) | «Investiga la solución que se usa e impleméntala»: **zapata de contrapeso**. Su peso y el del relleno, como carga muerta con el f_CM de la combinación, equilibran la tracción con el suelo en contacto (Pu + f_CM·W > 0, resultante dentro de la huella); la cara superior la diseña el acero superior (§21.12.2.4). Si no alcanza, la zapata se arranca y se rechaza; el anclaje (E.050 art. 31.3) no se diseña (`COUNTERWEIGHT_HYPOTHESES`) |
| **E8 · La viga toma la flexión** (2026-11-14) | En el eje y en el grupo, cuando llega una viga a la zapata en una dirección, la viga absorbe la flexión de la zapata en esa dirección (práctica de las conectadas) y se diseña con el momento de la cara de la columna; la zapata se diseña solo en la otra. Su acero en esa dirección queda de reparto y su desarrollo no se exige, como en L4 A (`tied_footing.py`) |
| **E9 · Estabilidad** (2026-11-14) | En las zapatas atadas por vigas no se verifican deslizamiento ni volteo: la cimentación está enterrada y el suelo restringe el movimiento lateral; se verifica la carga vertical. Declaración del proyectista que sustituye a E.020 art. 21 y 22 y E.030 art. 64.2 en ese sistema; el FS calculado queda como dato (INFO) |
| **Cuantía máxima de las vigas** (2026-11-14) | E.060 §21.5.2.1 en todas las vigas de conexión: εt ≥ 0,005 y ρ ≤ 0,025 (`check_max_tension_steel`). Antes el límite estaba declarado en el contrato y no se comprobaba |
| **C3 confirmada** (2026-11-14) | La sección crítica del cortante del corrido simple se ubica a h − 50 mm de la cara del muro |
| **E10 · Despegue del sistema** (2026-11-16) | Contacto total exigido en servicio; en resistencia se admite el despegue parcial de una zapata, resuelto con su campo unilateral y su acero superior. Es declaración del proyectista (`factored_uplift_declared`); sin ella, NO VERIFICADO |
| **E11 · Punzonamiento de la zapata atada** (2026-11-16) | En la dirección en que llega una viga la losa no transfiere momento alrededor de la columna (lo toma la viga, E8) |
| **E12 · Contrapeso de la zapata atada** (2026-11-16) | Resultante sin el peso fuera de la huella y con el peso factorizado dentro: se juzga como contrapeso (E6); L9 declarado la cubre |
| **E13 · Vigas que cargan muros** (2026-11-16) | La flexión local (simplemente apoyada) se suma a la de la parrilla, máximo con máximo |
| **E7 · Vigas en X y en Y** (2026-11-14) | «Busca la solución del eje 8 e impleméntala»: grupo de zapatas unidas por vigas en las dos direcciones, la «zapata esquinera con vigas en dos direcciones» de la práctica. Modelo en el §7 |

## 5. Plan

### Sesión principal (motor, API existente, resto de la interfaz)

1. **Eje de zapatas conectadas** (`engine/foundation/footing_axis.py`, nuevo):
   - estática con `engine/analysis/rigid_axis.py`, que ya resuelve N huellas con cada carga en su
     posición real;
   - por combinación: presión de servicio (con la reducción del 80 % y el incremento del 30 % por las
     reglas existentes), despegue (rechazo), cargas corregidas de cada zapata;
   - cada zapata, con sus cargas corregidas, por las verificaciones de la aislada (una columna) o de
     la combinada (dos columnas, ejes 1 y 2);
   - cada viga, con el diagrama del eje, por el diseño de viga existente (`engine/beam/`);
   - búsqueda de dimensiones, traza con hipótesis, paridad de verificaciones comunes;
   - ruta nueva, DTO, clasificación de unidades, memoria y pantalla.
2. **Corrida de concreto ciclópeo o simple** bajo muros, según C1 a C3.
3. **Pedidos abiertos de la planta:** peso propio EXPLÍCITO y búsqueda del peralte en los ejes vía.

Subdecisiones que aparecerán en el paso 1 y se consultarán con evidencia antes de implementarlas:
- cómo se trata el momento transversal de la columna del lindero (hoy, en la conectada, la zapata va
  centrada sobre su columna en esa dirección);
- la carga del muro que llega a la zapata de la columna cuando el corrido se interrumpe en ella;
- qué exige el programa cuando una combinación con sismo levanta una zapata del eje.

### Sesión de planta (Codex)

Encargo completo: `docs/prompt_codex_boton_cimentacion_total.md`.

1. Botón «Proponer toda la cimentación», con las tipologías que el motor ya tiene.
2. Paridad de la importación desde el EDB con la F2K (muros de albañilería, apoyo de la escalera).
3. Enlace del eje de zapatas y de la corrida ciclópea cuando el motor los entregue.

## 7. El eje 8 y el grupo de zapatas (E7, 2026-11-14)

### El problema

El eje 8 corre contra el lindero de fondo (y máx.). Sus columnas de esquina, 6 y 11, son el extremo de los muros de
albañilería de las líneas 1 y 2, que van de punta a punta del edificio en Y: el volteo sísmico del muro aparece como
un par de fuerzas en sus extremos, tracción en 6 (SY = +226,8 kN contra CM = 140) y compresión en 56 (SY = −221,6),
18,25 m más allá. Con el eje rígido de E2 y E4 la columna 6 no tiene nada que la sujete en Y: la zapata resiste sola
una excentricidad en Y que no le cabe (columna al ras del lindero), y se rechaza en todas las dimensiones.

### El modelo (`engine/analysis/footing_grid.py`)

- Zapatas rígidas sobre suelo de módulo uniforme: la presión de cada una es un plano `w + a·(x − xc) + b·(y − yc)`.
- Vigas paralelas a X o a Y, rígidas a flexión en su plano y sin rigidez a torsión (E4): una viga en X iguala la
  pendiente `a` de sus dos zapatas y pone los dos puntos de unión sobre una recta; no transmite `b`.
- Sistema KKT `[K Cᵀ; C 0]·[u; λ] = [F; 0]`, con K = diag(A, Iy, Ix) por zapata. k_s se cancela (la razón de
  TBD-C2). Admite mallas cerradas.
- Los multiplicadores son las fuerzas de unión: en el vano libre `M(s) = λ₁ − λ₂·(L − s)` y `V = λ₂`.
- **Evidencia:** con una sola fila de zapatas reproduce exactamente `rigid_axis` en X y en Y: presiones, cargas
  corregidas, momento y cortante del vano. Además, el equilibrio global y las restricciones de cada viga en una malla
  cerrada, y que la carga corregida conserva la total (`tests/test_fase14_grupo_zapatas.py`).

### La tipología (`engine/foundation/footing_group.py`, `/api/design-footing-group`)

- Zapatas de una columna en cualquier posición, contra los linderos que se declaren (`edge_x`, `edge_y`), y vigas
  entre pares de columnas alineadas, cada una con su sección.
- Por combinación: la parrilla, rechazo con despegue de cualquier zapata, cargas corregidas por superposición
  (respuestas unitarias en P, Mx y My por columna, más el peso propio), con la composición por casos, y lo horizontal
  de cada columna en su zapata.
- Cada zapata, con el motor de la aislada; cada viga, con el diseño de viga de conexión y el momento de su vano libre.
- Búsqueda iterativa (heurística declarada): crecen las zapatas que despegan; las que fallan, en peralte o en planta
  según lo que falla, sin superponerse. El desarrollo con la columna contra un borde no se persigue creciendo.
- Con una sola fila es el eje de zapatas: cada zapata sale idéntica, verificación por verificación.

### Ensayo sobre el edificio

SUPUESTOS del ensayo, no del proyecto: barra vertical 1/2" con gancho, ganchos de 90°, rigidez declarada, peso de la
viga en las cargas de columna, muros a su cimiento corrido sin sumarse al grupo.

| Configuración | Resultado |
|---|---|
| Ejes 6 y 8 + vigas en Y 16-6, 21-11, 95-96 | Despega: el par 95-96 (muro MY3) cuelga de 96 y se levanta con +SY |
| + viga 66-95 (línea x = 3,45) | **Sin despegue** con 6 y 11 de 2,6 × 2,6 × 1,2 m. Quedan los fallos de cada zapata (abajo) |
| Líneas 1 y 2 completas (20 zapatas, malla cerrada) | Despegan las del extremo sur incluso con gravedad: con las vigas rígidas la malla entera es una placa y las columnas del sur que van en combinadas (79, 84, 89, 94) no están en el grupo |

Con la viga de 0,25 × 0,50 del PDF el momento de las vigas 6-96 y 96-11 llega a 580 kN·m. El motor de vigas lo daba
CONFORME con As = NaN: **defecto real, corregido** (`connecting_beam.py`, `beam_trace.py`): sin raíz real del bloque
rectangular, la flexión es FAIL. Ningún caso congelado pasaba por ahí (`tests/freeze`: 226 pasan).

Con vigas de 0,30 × 0,90 las vigas cumplen, y lo que queda en 6, 96 y 11 es de cada zapata con su carga corregida:

1. **Desarrollo perpendicular al lindero.** Con la columna de 0,25 m al ras, la barra solo dispone de
   0,25 − 0,075 = 0,175 m del lado del lindero (§15.6.2, «a cada lado»), y la regla del proyecto pide la ld completa
   a fy: ni la de 3/8" con gancho (ldg ≈ 209 mm) alcanza. Afecta a TODA zapata al ras con la columna de 0,25 en esa
   dirección, con o sin grupo. Lo mismo con el acero superior.
2. **Estabilidad de cada zapata.** El volteo y el deslizamiento se verifican zapata por zapata con su carga
   corregida, como en la conectada: N = 46 kN en la 6 (carga muerta corregida + peso) contra H de su columna. En un
   grupo atado por vigas lo horizontal y el volteo los resiste el conjunto.
3. **Peralte contra acero mínimo.** El contrapeso pide peralte, y el peralte sube el mínimo de la cara superior
   (52,8 cm² con h = 1,2 m), que pide barras de 3/4" con más ld.

Se consultaron al proyectista, con la cuantía máxima de la viga, y se resolvieron el mismo día: 1 con **E8** (la viga
toma la flexión de la zapata en su dirección), 2 con **E9** (sin deslizamiento ni volteo por zapata en estos sistemas)
y la cuantía con **§21.5.2.1**. La 3 queda como lección para el agente.

### Con E8 y E9: solución del eje 8

Búsqueda del grupo de los ejes 6 y 8 con las vigas 16-6, 21-11, 95-96 y 66-95 de 0,30 × 0,90 (SUPUESTO del ensayo).
Para que encontrara la geometría hubo que ampliar la heurística: si las zapatas que despegan ya no pueden crecer,
crecen las demás, porque en un grupo rígido el despegue es un volteo del conjunto.

| Zapata | B × L × h (m) | Estado |
|---|---|---|
| 6, 11 | 2,50 × 2,50 × 1,20 | NO VERIFICADA: solo el punzonamiento con la columna en tracción (L9: falta la declaración del proyectista) |
| 96 | 1,90 × 1,90 × 1,20 | ídem |
| 16, 21 | 2,00 × 2,00 × 0,60 | CONFORME |
| 66 | 2,20 × 2,20 × 0,60 | CONFORME |
| 95 | 1,20 × 1,20 × 0,60 | CONFORME |

Vigas: todas CONFORMES; la mayor demanda, en 6-96 (Mu− = 597 kN·m, As− = 21,6 cm², ρ = 0,0087). Ninguna FAIL en el
grupo; 28,6 m³ de concreto. Con la viga de 0,25 × 0,50 del PDF no hay solución: la viga no resiste.

## 6. Estado al 2026-11-13

- Hecho: importación al ras del lindero (`a9b0e22`), integración de la rama de planta (`5475cdd`), este
  análisis y el encargo a la sesión de planta.
- Sin empezar: el eje de zapatas conectadas y la corrida ciclópea en el motor. Hasta entonces el botón
  propondrá el lindero con la corrida armada, y el resultado no se parecerá todavía al del PDF.

## 8. Estado al 2026-11-14

- Hecho: eje de zapatas (`b4336dd`, E1, E2, E4), cimiento corrido simple o ciclópeo (`c3cfea7`, E5, C1 a C3),
  contrapeso (`14b41e1`, E6), parrilla y grupo de zapatas con su ruta (E7), corrección de la viga con As = NaN.
- Rutas para la planta: `/api/design-footing-axis`, `/api/design-plain-strip`, `/api/design-footing-group`.
- Decididas y aplicadas el mismo día: E8, E9, cuantía máxima (§21.5.2.1) y C3.
- Congelamiento: la cuantía máxima añade dos entradas PASS a la traza de la viga en 18 casos (V1 a V6 y 12 de la
  conectada), sin cambiar ningún número ni estado existente. Regeneración pendiente de aprobación.
- Pendiente de implementación: combinadas dentro de un eje (ejes 1 y 2), búsqueda de la sección de las vigas del
  eje y del grupo (V2), pruebas propias del contrapeso. Con la cuantía máxima y E8, la viga de 0,25 × 0,50 del PDF ya
  no basta en el eje 4 (el par de los muros cortos MY4 y MY5 da Mu− ≈ 275 kN·m en 106-116): los ejes 5 y 6 siguen
  CONFORMES con ella.

## 9. Toda la edificación con un solo botón (2026-11-15)

Pedido del proyectista: los linderos de los cuatro lados al ras, que el programa reconozca el lindero desde el modelo,
y que «Proponer toda la cimentación» resuelva el edificio entero en vez de dejar elementos sin propuesta.

### 9.1 Lindero desde el modelo (`etabs/elementos.py::proponer_lote`, `/api/planta/etabs/lote/propuesta`)

- Contorno de los ejes de las columnas y muros exteriores del modelo: envolvente ortogonal convexa (una planta en L
  sale en L). Si ocupa al menos el 90 % de su caja se propone el rectángulo (falta una columna de esquina).
- Al leer el modelo de ETABS: si el proyecto no tiene lote, se toma ese contorno (aviso: revisar en Terreno); si ya
  tiene otro, se ofrece «Usar el contorno del modelo como lote».
- Con ese lote, la regla del 2026-11-13 lleva al ras lo que ETABS dibuja con el eje sobre el lindero, en los cuatro
  lados y en las esquinas en las dos direcciones (prueba `tests/etabs/test_lote_propuesta.py`).
- Es una propuesta de dibujo: el lindero real lo confirma el proyectista.

### 9.2 La regla T5: un sistema de zapatas y vigas (`planta/grupo_zapatas.py`)

Antes del 2026-11-15 el botón dejaba 36 de 38 elementos sin propuesta (faltaban declaraciones del doble lindero y el
recubrimiento superior de las corridas). Ahora arma un solo sistema con todo el edificio:

| Regla | Qué hace |
|---|---|
| D13-1 | Línea de muro de un solo paño con columna en cada extremo: zapata bajo muro (MY3, MY4, MY5) |
| R-A | Apoyo sin sección (escalera 125): descansa en una viga entre sus dos vecinas en línea |
| R-M | Paños de las líneas 1 y 2: descansan en la viga entre sus columnas (carga repartida) |
| R-L | Columna al ras de un lado: viga hacia la siguiente de su eje; si el eje llega al lindero opuesto, se une entero (E1, «viga por eje») |
| R-T | Columna en tracción (0,9·CM − \|S\| < 0): vigas a sus vecinas en línea, a los dos lados |

Supuestos que pone (rotulados en la traza de planta): viga de partida 0,25 × 0,50 que la búsqueda hace crecer, viga
sin apoyo en el suelo, peso propio EXPLÍCITO, ganchos de 90°, recubrimiento superior de 50 mm. NO pone las
declaraciones del proyectista: se marcan en el panel del botón (plantilla `grupo_zapatas` del proyecto).

### 9.3 Lo que se añadió al motor del grupo

- **Cargas que no llegan por una columna** (`extra_loads`): sobre una zapata (P y su momento de traslado, E.050 art.
  28.1) o sobre una viga (regla de la palanca, y la flexión local de viga simplemente apoyada sumada a la de la
  parrilla, lado seguro).
- **Vigas que solo cargan** (`rigid = False`): simplemente apoyadas, no atan las zapatas ni toman su flexión.
- **Peso propio EXPLÍCITO de las vigas**: el del vano libre, por palanca, con TBD-C13 (modo directo sin factor →
  NO VERIFICADO).
- **Uniones fuera del eje de la columna** (`joint_a/joint_b`): la viga llega al extremo de una zapata bajo muro.
- **Límites del lote** (`site_limits`): una zapata fuera de la caja es un conflicto de geometría.
- **Sección de las vigas buscada** (`grow_beams`): una viga que falla crece en peralte, o en ancho si falla §21.12.3.2.
- **Poda** (`prune`): hallada una geometría que no falla, se reduce zapata por zapata y viga por viga mientras nada
  falle ni despegue.
- **Búsqueda**: el despegue se corrige según la dirección de su giro (sin viga en esa dirección crece la propia
  zapata; con viga crecen las de su línea y la propia gana peso); lo que depende del peralte crece en peralte y, si
  ya no puede, la zapata se achica (en un grupo rígido una zapata mayor atrae más carga); la sección de punzonamiento
  que no cabe pide planta.
- **Rendimiento**: la matriz de la parrilla se factoriza una vez por geometría (LU) y sirve para todas las
  combinaciones y respuestas unitarias.
- **Geometría fijada**: la propuesta guarda las dimensiones halladas en el grupo; volver a evaluarlo es verificar, no
  buscar (4 s en vez de 5 min).

### 9.4 Lecturas del modelo, confirmadas por el proyectista el 2026-11-16 como E10 a E13

1. **E10 · Despegue en resistencia** (`uplift_rejection = SERVICIO`): con el criterio estricto (ninguna zapata despega en
   ninguna combinación) no hay solución para este edificio. La propuesta exige contacto total en servicio y admite
   el despegue parcial en las factorizadas, resuelto por el campo unilateral y el acero superior de cada zapata, como
   en la aislada. Sin la declaración queda NO VERIFICADA; con ella, la entrada de presiones queda en ADVERTENCIA.
2. **E11 · Punzonamiento de la zapata atada**: en la dirección en que llega una viga, la losa no transfiere momento
   alrededor de la columna (la viga lo toma, E8). En la dirección libre transfiere el de la columna.
3. **E12 · Contrapeso en la zapata atada**: si la resultante de la carga corregida sin el peso sale de la huella pero con
   el peso factorizado no, la combinación se juzga como contrapeso (E6).
4. **L9 en esas combinaciones** (parte de E12): la declaración del punzonamiento con columna en tracción las cubre también.
5. **E13 · Flexión de las vigas que cargan muros**: la local (simplemente apoyada) se suma a la de la parrilla.

### 9.5 Resultado sobre el edificio de 4 niveles

Un sistema: 21 zapatas (18 de columna y 3 bajo muro), 28 vigas, 17 cargas sobre vigas o zapatas; los 38 elementos
cubiertos, sin interferencias; 56,4 m³ de concreto y 1662 kg de acero de parrillas inferiores. Sin las declaraciones
queda NO VERIFICADA (rigidez, L9, despegue en resistencia, supuestos). Proponer tarda unos 5 minutos; aplicar,
rediseñar y la memoria, segundos.

### 9.6 Defecto del 2026-11-16: «MY1-1: la columna no cabe en la zapata 4.00 × 4.00 m»

**Causa.** Al leer el modelo de ETABS los muros entran como placas («MY1-1», «MY1-2»: el pier MY1 partido por las
columnas intermedias) y sin línea de origen; pasan a muros de albañilería solo con «Preparar EDB». La regla T5 trataba
toda placa como una columna con zapata propia: una placa de ~4 m recibía una zapata cuadrada y la búsqueda la topaba
en 4,00 m, de modo que la placa no cabía en su propia zapata.

**Corrección.**
- Una placa esbelta (largo ≥ 4 veces el espesor) que llega a columnas por sus dos extremos se trata como muro en T5:
  zapata bajo placa si su línea tiene un solo tramo, o apoyada en la viga entre sus columnas si tiene varios. Su tipo
  de elemento sigue siendo PLACA (sección crítica en la cara, P12-1). Una placa suelta sigue siendo una columna
  alargada con zapata propia.
- Sin línea de origen, los tramos de una misma recta forman la línea (MY1-1 … MY1-5).
- La zapata de partida y el tope de la búsqueda nunca son menores que su elemento con la holgura; un elemento alargado
  parte con una zapata alargada.
- Búsqueda: dos zapatas unidas por una viga pueden tocarse (la viga queda embebida); el ajuste inicial achica la
  zapata con más área de sobra respecto de la que pide su carga; una zapata que falla puede hacer ceder sitio a una
  vecina que no falla; el desarrollo de la barra en una dirección sin borde sí se persigue creciendo.

## 10. Proyecto «16-11» importado del EDB y núcleo con una sola zapata (2026-11-17)

Pedido: «cuando pongo proponer toda la cimentación aún no me cumple». Diagnóstico sobre el archivo del proyectista:

- **Faltaba el apoyo de la escalera** (nudo 125 de ETABS, sin columna ni muro): no se importó y su carga se perdió.
  Señal: el sismo SX de todos los elementos sumaba 20,9 tonf (en el proyecto anterior, 0,1). Ese apoyo era el que hacía
  poner la viga entre 105–115 (C20–C21 en el 16-11).
- **Los muros entraron como placas**: el lector no miraba el material.
- Sin esa viga, las zapatas bajo los muros MY4 y MY5 quedaban atadas solo por C19–C22: con el sismo en servicio C20 y C21
  quedan en tracción, la pieza cabecea (las vigas no toman torsión, E7) y despega; con E10 el sistema se rechazaba.
- Dos vigas rígidas entre las mismas dos piezas no sirven: el reparto del momento entre ellas no tiene solución única
  (la parrilla lo informa como mecanismo o vigas redundantes).

Decisión del proyectista, **A**: el núcleo lleva **una sola zapata combinada** bajo sus muros y columnas. Regla del
programa: dos zapatas bajo muro que las reglas unirían por dos pares de columnas distintos se funden
(`planta/grupo_zapatas.py`). La sección es la caja de muros y columnas; la carga del muro principal se traslada al
centro de la caja (E.050 art. 28.1) y lo demás llega como carga sobre la zapata. El tramo de losa entre los muros
(E.060 §15.4.1) quedó como **TBD-C18** y se cerró al día siguiente (§11).

Además: el lector lee el material de los muros (albañilería → muro, concreto → placa); «Preparar EDB» marca solos los
muros de albañilería y los apoyos sin elemento; la propuesta avisa si las cargas del sismo no suman casi cero.

Resultado del 16-11 con la regla: un sistema de 20 zapatas, núcleo de 3,60 × 3,70 m; 64,2 m³ tal como está el archivo
(sin escalera, 24 vigas) y 63,0 m³ con la escalera (26 vigas). Todos los elementos cubiertos. Las decisiones quedaron
para el agente en `docs/criterios_diseno_para_agente.md` §6.

## 11. Losa entre los muros del núcleo: TBD-C18 cerrado (2026-11-18)

`engine/foundation/inner_planes.py`, llamado por el grupo para cada zapata con `inner_elements`:

- **Fuerzas en su posición real**: las cargas de los elementos (la zapata del núcleo no lleva carga propia: su muro
  principal llega como carga sobre ella), las fuerzas de unión de las vigas en sus puntos de unión, sacadas de los
  multiplicadores de la parrilla (en a, P = λ₂ y M = λ₂·Δ − λ₁; en b, P = −λ₂ y M = λ₁), y el peso de las vigas. Su suma
  se comprueba contra la carga corregida; si no cierra, NO VERIFICADO.
- **Planos**: en las brechas entre las secciones críticas de §15.4.2 de los elementos (muro de albañilería: punto medio
  entre eje y cara), muestreados y a cada lado de cada carga; cortante a d de cada borde.
- **Campos**: cara inferior y cortante con el de diseño sin peso; cara superior con Pu + f_CM·W (P12-14 A).
- **Diseño**: inferior contra el acero inferior de la zapata en esa dirección (si no alcanza, FAIL y la búsqueda crece);
  superior diseñado (mínimo de P12-17) con su armado; cortante con el concreto solo; punzonamiento de cada elemento con
  su carga y el campo de toda la zapata (E11 en la dirección de una viga).
- Pruebas: `tests/test_tbd_c18_planos_interiores.py` (valores a mano, mutación del signo del momento de E.050).

Resultado en el 16-11 (zapata del núcleo 3,60 × 3,70 × 1,10 m): flexión inferior 78,6 kN·m frente a 85,2 cm² que ya
lleva; superior 1061,7 kN·m (U2 −SY, en el centro) → 81,4 cm², 30 ∅3/4" @ 0,12 m arriba, entre los muros; cortante
368,9 kN ≤ 2417 kN; punzonamiento 0,13. El momento superior lo producen las vigas de C3 y C9, que llegan al núcleo por
y = 7,90 con momentos opuestos de unos 885 kN·m: la losa los pasa de un muro al otro. Se reparte en el ancho total
(§15.4.3); concentrarlo en la línea de la viga (la viga «atravesando» el núcleo) sería un detalle a decidir.

## 12. Lote ampliado más allá del edificio: fila exterior (2026-11-19)

**Problema.** El proyectista amplió el lote del 16-11 arriba y abajo y «Proponer toda la cimentación» dejó de dar
solución, cuando con más terreno debería haber una mejor.

**Causa.** R-L ponía la viga perpendicular al lindero solo con la columna exactamente al ras del lote. Al ampliar el
lote, C25 y C26 dejaron de estarlo y el sistema perdió las vigas C25–C23 y C26–C24. Esas vigas ataban la fila de abajo
a la parrilla: sin ellas el sismo en X se repartía de otro modo y despegaban C3 y C9, en los extremos de los muros del
eje y = 7,90, hasta los topes de la búsqueda. Pruebas con el motor directamente:

| Caso | Resultado |
|---|---|
| Lote original | Resuelto |
| Lote ampliado 1 m, regla anterior | DESPEGUE en C3 y C9 (S3 ± SX), 62 iteraciones |
| Lote original sin C25–C23 ni C26–C24 | DESPEGUE en C25 y C26 desde S1 |
| Lote ampliado 1 m, con las vigas del original | Resuelto, 55,2 m³ |
| Lote ampliado 0,30 m, con las vigas del original | Sin solución: el punzonamiento no cabe en C1, C25 y C26 (zapata centrada sin sitio) |

**Decisión del proyectista** (2026-11-19), opción «viga y dos posiciones»:

- `fila_exterior(proyecto)`: por elemento, los lados RECTOS del lote frente a los que su cara está sobre el contorno de
  todos los elementos (a menos de `TOL_LINEA_M`) sin tocar el lote, con la holgura de su cara al lote.
- R-L se aplica también a esos lados, si la zapata de la columna ya pertenece a un sistema por las demás reglas
  (lindero al ras, muro, apoyo sin sección o tracción). La pertenencia se calcula antes, para que la viga entre en el
  mismo orden que si el lote llegara a la fila: entre dos zapatas queda la primera viga, y su columna de llegada no
  debe depender de la ampliación (la prueba lo encontró en `linea_3_P1`–66 del edificio de referencia).
- El eje entero (E1) de esas líneas se cierra con el lado opuesto al ras o también de fila exterior.
- Cada zapata con lados de fila exterior lleva `perimetro` en la base del sistema. `posicion_al_lote(base, al_lote)`
  marca la posición y `derivar` la traduce: centrada (`edge` None) o al ras del lote, con `edge` y `clearance` = la
  holgura de la cara de la columna (o de la caja de la zapata bajo muro) al lote. El motor ya admitía `clearance`.
- `total.proponer` evalúa las dos posiciones y `elegir_posicion` queda con la de menor volumen entre las que no fallan
  (criterio único de orden). La comparación va en `comparaciones` («T5 fila exterior») y en un aviso.
- Si el sistema no tiene solución, cada elemento sin propuesta muestra la causa del sistema (regla `T5`).
- Traza de planta `planta.grupo_zapatas.fila_exterior` (INFO): qué zapatas y en qué posición.

**Resultado en el 16-11** (20 zapatas y 27 vigas en los tres casos):

| Lote | Centradas | Al ras del lote | Propuesta |
|---|---|---|---|
| Original | — | — | 63,0 m³ (sin cambio) |
| Ampliado 1 m arriba y abajo | 55,2 m³ | 47,7 m³ | al ras del lote, 47,7 m³ |
| Ampliado 0,30 m | sin solución | 61,4 m³ | al ras del lote, 61,4 m³ |

Coste: con fila exterior la búsqueda del sistema se corre dos veces (en el 16-11, unos 4 a 5 minutos en total).
Pruebas: `tests/planta/test_grupo_zapatas_fila_exterior.py` (detección, topología igual a la del lote original, las
dos peticiones, la traza, un edificio sin sistema que no gana vigas y la elección); mutación verificada.
