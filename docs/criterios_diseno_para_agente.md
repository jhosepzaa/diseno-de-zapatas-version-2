# Criterios de diseño de la cimentación, para el agente · 2026-11-14

Este documento recoge lo aprendido diseñando la cimentación del edificio de 4 niveles (Fase 14) para que el agente
de proyecto y el botón «Proponer toda la cimentación» lo apliquen en edificios parecidos. Cada criterio dice **en
qué situación** se aplica, **qué solución** se usa, **con qué ruta del motor** se calcula y **de dónde viene**:
una decisión del proyectista, una regla del programa o una lección de un ensayo.

No es norma. No autoriza a declarar μ, FS, k_s, rigidez ni ningún dato del proyecto: esos los da el proyectista. Un
criterio dice qué probar primero; el resultado lo decide el motor, y lo que el motor dice manda.

## 1. Cómo leer la planta antes de proponer

| Señal en los datos | Qué significa | Fuente |
|---|---|---|
| Columna con P de sismo (SX o SY) mayor que su carga muerta, y de signo opuesto en otra columna del mismo muro | Es el ala de un muro: el volteo del muro aparece como un par de fuerzas en sus extremos | Ensayo del eje 8, §7 de `docs/fase14_cimentacion_como_sesion17.md` |
| Muro que en ETABS llega al eje de una columna | Empieza en la cara de la columna | Decisión 2026-11-12, `docs/etabs_muros_entre_caras.md` |
| Elemento de ETABS con el eje sobre el lindero | Se importa al ras del lindero; la carga se traslada con M + P·Δ | Decisión 2026-11-13, mismo documento |
| Dos columnas a menos de unos 1,5 m | Sus zapatas se superponen: van en una combinada | Ensayo (79-84, 89-94, 66-95) |

Para encontrar los pares de un muro: las dos columnas de sus extremos tienen la P sísmica de la dirección del muro
con signos opuestos y de magnitud parecida (en el edificio: 6 con SY = +226,8 y 56 con SY = −221,6, extremos de la
línea 1; 95 con −140 y 96 con +154,7, extremos de MY3).

## 2. Qué solución usar

### 2.1 Columna interior, sin vecinas cercanas
Zapata aislada (`/api/design`).

### 2.2 Columnas de un eje contra un lindero (E1, E2)
Una zapata por columna, al ras del lindero, unidas por una viga de cimentación a lo largo del eje. Se calcula el eje
entero como un cuerpo rígido con una recta de presión, sin balasto: `/api/design-footing-axis`. Con dos columnas es la
conectada `CUERPO_RIGIDO` con `EQUILIBRIO_EN_CIMENTACION`.

- **E4:** en la dirección perpendicular al eje, cada zapata resiste sola su excentricidad, como una aislada de
  lindero; la viga no tiene rigidez a torsión.
- Pide la declaración de rigidez de E.060 §15.2.6. Sin ella el resultado queda NO VERIFICADO (TBD-C1); el agente
  pide la declaración, no la supone.

### 2.3 Muro entre zapatas (E5)
Cimiento corrido de concreto simple o ciclópeo bajo el tramo de muro, aunque L/B ≤ 10 (E.060 §22.10.2.1 lo admite en
cimientos corridos): `/api/design-plain-strip`. Solo bajo muros sin columnas de pórtico (§22.2.3 c). Con levantamiento
sísmico, el corrido simple es FAIL (C1). El f'c de diseño del ciclópeo es ≤ 10 MPa y el de la matriz ≥ 14 MPa.

### 2.4 Columna en tracción (E6)
Zapata de contrapeso: el peso de la zapata y del relleno, como carga muerta con el factor de la combinación (0,9 en
la ec. 9-5), equilibra la tracción con el suelo en contacto. El motor lo hace solo dentro de cualquier zapata de una
columna; la cara superior la diseña el acero superior (§21.12.2.4). Si el peso no alcanza, la zapata se arranca y se
rechaza; el anclaje (E.050 art. 31.3) no se diseña.

Lección del ensayo: el contrapeso pide peralte, y el peralte sube el acero mínimo de la cara superior, que pide
barras mayores con más longitud de desarrollo. Más peralte no siempre ayuda.

### 2.5 Esquina o lindero con el ala de un muro en tracción (E7)
Es el caso del eje 8. El eje rígido de E2 no basta: la zapata del ala tiene que resistir sola, en la dirección del
muro, una excentricidad que no le cabe. La solución es un **grupo de zapatas con vigas en X y en Y**
(`/api/design-footing-group`): una viga a lo largo del muro hasta la zapata de la siguiente columna del muro, que
equilibra el volteo con el par de las dos zapatas.

Cómo armar el grupo, de lo aprendido en el ensayo:
1. Las vigas del eje en X, como en 2.2.
2. Una viga en Y bajo cada muro que termina en una columna del eje, hasta la siguiente columna de ese muro (16-6,
   21-11).
3. Un muro corto con sus dos alas (MY3: 95-96) se une a una columna pesada más (66-95). Si no, el par cuelga de una
   sola zapata y se levanta con el sismo contrario.
4. **No cerrar mallas largas.** Con las vigas rígidas, una malla cerrada se comporta como una sola placa: en el
   ensayo con las líneas 1 y 2 completas (20 zapatas) despegaron las zapatas del extremo opuesto incluso con
   gravedad. Mejor grupos compactos alrededor del problema.
5. Columnas demasiado cercanas (≈ 1,5 m) no caben como zapatas separadas: hacen falta combinadas, que el grupo
   todavía no admite.
6. Revisar la sección de las vigas: en el ensayo, con 0,25 × 0,50 el momento de las vigas del eje 8 llegó a 580 kN·m.
   Hizo falta 0,30 × 0,90. Con E8 la viga recibe además el momento de la cara de cada zapata en su dirección.
7. Resultado del ensayo con E8 y E9: 6 y 11 de 2,50 × 2,50 × 1,20 m, 96 de 1,90 × 1,90 × 1,20, 16 y 21 de 2,00 × 2,00
   × 0,60, 66 de 2,20, 95 de 1,20; sin FAIL. Queda NO VERIFICADO el punzonamiento de las columnas en tracción hasta que
   el proyectista lo declare (L9). Son dimensiones de un ensayo con supuestos, no del proyecto.

### 2.6 Zapata atada por vigas (E8, E9)
- **E8:** en la dirección en que llega una viga, la viga toma la flexión de la zapata y se diseña con el momento de la
  cara de la columna; la zapata se diseña solo en la otra dirección. Así se resuelve el desarrollo de la barra
  perpendicular al lindero con columnas de 0,25 m, que de otro modo no alcanza.
- **E9:** en las zapatas atadas por vigas no se verifican deslizamiento ni volteo (cimentación enterrada; el suelo
  restringe el movimiento lateral). Es declaración del proyectista y vale para el eje y el grupo; en la aislada, la
  combinada y la conectada la estabilidad se sigue verificando.
- **Vigas:** cuantía máxima de E.060 §21.5.2.1 (εt ≥ 0,005, ρ ≤ 0,025).

## 3. Lo que todavía no se resuelve (no prometerlo)

- **Desarrollo perpendicular al lindero sin viga en esa dirección.** Con la columna de 0,25 m al ras y SIN viga en
  esa dirección (E4), la barra no alcanza su ld (E.060 §15.6.2): hay que poner la viga (E8) o agrandar la columna.
- **Punzonamiento con la columna en tracción:** NO VERIFICADO hasta que el proyectista lo declare (L9).

Sin implementar: combinadas dentro de un eje o de un grupo, búsqueda de la sección de las vigas del grupo, peso
propio EXPLÍCITO de las vigas del grupo.

Decidido el 2026-11-14: la sección crítica del cortante del corrido simple va a h − 50 mm de la cara del muro (C3).

## 4. Reglas que no cambian

- El motor calcula; la planta y el agente proponen y explican. Ningún criterio de este documento levanta un FAIL o un
  NO VERIFICADO.
- Ordenar alternativas no las aprueba; «aceptada» no es «conforme».
- Un supuesto se rotula como supuesto, con su procedencia, y el proyectista puede cambiarlo.
- El PDF de la sesión 17 es referencia de comparación, no fuente normativa.

## 5. Lo aprendido el 2026-11-15 (toda la edificación)

- **El lindero sale del modelo.** El contorno de los ejes de las columnas y muros exteriores es el lote de partida;
  con él, todo lo que ETABS dibuja sobre el lindero queda al ras en los cuatro lados. El agente lo propone; el
  proyectista lo confirma en Terreno.
- **Un edificio de muros portantes se resuelve como UN sistema**, no por piezas: si se parte, cada pieza recibe el par
  sísmico de sus muros sin el contrapeso del resto y despega. El botón lo arma con las reglas D13-1, R-A, R-M, R-L y
  R-T (`docs/fase14_cimentacion_como_sesion17.md` §9.2).
- **Muro corto con sus dos columnas → zapata bajo muro.** Muro largo de varios paños → descansa en las vigas entre sus
  columnas. Escalera (apoyo sin sección) → descansa en una viga entre sus vecinas.
- **Los ejes entre dos linderos opuestos se unen enteros** (E1, «viga por eje»): el par del sismo lo resiste todo el
  ancho.
- **Si el sistema despega en resistencia**, la salida práctica es exigir contacto total en servicio y admitir el
  despegue parcial en resistencia con acero superior (E10, confirmada el 2026-11-16). Sigue siendo una DECLARACIÓN
  del proyectista en cada proyecto: el agente la explica y la propone, no la marca por él.
- **E11 a E13** (2026-11-16): la zapata atada no transfiere por punzonamiento el momento que toma la viga; se juzga
  como contrapeso cuando su peso mantiene el contacto; en la viga que carga un muro se suman las dos flexiones.
- **La sección de las vigas la busca el motor**; la poda quita lo que la búsqueda infló.
- **Lo que el proyectista declara** (panel del botón): rigidez de las vigas (§15.2.6), punzonamiento con columna en
  tracción (L9), despegue en resistencia, supuestos constructivos. Sin declarar, el resultado se calcula igual y queda
  NO VERIFICADO.
- **Resultado del edificio de 4 niveles**: 21 zapatas, 28 vigas, 56,4 m³; todos los elementos cubiertos.

## 6. Lo aprendido el 2026-11-17 (proyecto «16-11», importado de un EDB)

El proyectista pidió que estas decisiones las aprenda el agente: valen para TODOS los proyectos, no solo para este.

- **Qué es cada muro lo dice el material de ETABS.** Albañilería («Masonry») → muro de albañilería (MURO_ALBANILERIA:
  sección crítica entre el eje y la cara, E.060 §15.4.2); concreto → placa. El lector lo hace solo; el agente no lo
  vuelve a preguntar. Si el modelo no tiene material legible, lo dice y propone placa.
- **Ningún apoyo de ETABS se queda fuera.** Un nudo con restricción y sin columna ni muro (la escalera, típicamente)
  lleva carga: se incorpora como apoyo sin sección. Señal para el agente: en un caso lateral (SX, SY) las reacciones
  verticales de todos los apoyos suman casi cero; si la suma de los elementos del proyecto no se anula, falta un apoyo.
  En el 16-11 el sismo SX sumaba 20,9 tonf: faltaba el nudo 125 de la escalera.
- **Un núcleo lleva una sola zapata combinada** (decisión A del proyectista). Dos muros cortos paralelos con columnas
  en sus extremos (caja de ascensor o escalera) no se cimientan con dos zapatas bajo muro unidas por vigas: el sismo los
  pone en tracción alternada y, unidas por un solo extremo, cabecean y despegan; unidas por dos vigas rígidas, el
  reparto del momento entre ellas no tiene solución única. Regla del programa: dos zapatas bajo muro que las reglas
  unirían por dos pares de columnas distintos se funden en una zapata bajo todo el núcleo.
- **La losa entre los muros del núcleo se verifica** (TBD-C18, cerrado el 2026-11-18): planos interiores con E.060
  §15.4.1 (flexión abajo y arriba, cortante a d) y punzonamiento de cada muro con sus columnas. Lo que suele gobernar
  es el acero SUPERIOR entre muros: las vigas que llegan al núcleo le entregan momentos opuestos que la losa pasa de un
  lado al otro (en el 16-11, unos 885 kN·m con el sismo en Y).
- **No corregir error por error: revisar la entrada primero.** Antes de proponer, el agente comprueba que las cargas
  cuadren (sismo ≈ 0, ningún apoyo sin elemento), que cada muro tenga su tipo y que las declaraciones del panel estén
  marcadas; los problemas de datos se explican en lenguaje llano antes de calcular.

## 7. Lo aprendido el 2026-11-19 (lote ampliado más allá del edificio)

Decisión del proyectista para todos los proyectos:

- **Ampliar el lote no debe cambiar las vigas del sistema.** La viga que la regla R-L pone desde una columna de lindero
  hacia la fila siguiente no sirve solo al lindero: también ata esa fila a la parrilla. Por eso la columna de la FILA
  EXTERIOR del edificio la conserva aunque el lote se haya ampliado y ya no la toque, siempre que su zapata ya
  pertenezca a un sistema por otra regla (lindero, muro o tracción). Un edificio con terreno libre alrededor y sin
  sistema no gana vigas por esto.
- **Esa zapata se evalúa en dos posiciones:** centrada en su columna, y al ras del lote con la columna retirada. Queda
  la de menor volumen. Con poco terreno extra, la centrada no tiene sitio para crecer y suele quedar sin solución.
- **Resultado en el 16-11** (lote ampliado arriba y abajo): con 1 m, centradas 55,2 m³ y al ras del lote 47,7 m³; con
  0,30 m, centradas sin solución y al ras del lote 61,4 m³; con el lote original, 63,0 m³. Antes de la regla, las dos
  ampliaciones quedaban sin solución por el despegue de C3 y C9 bajo el sismo en X.
- **Cuando el sistema no tiene solución**, cada elemento muestra la causa real («El sistema de zapatas y vigas que lo
  incluye no tuvo solución: …»), no «no existe una agrupación representable». El agente explica esa causa.

## 8. Lo aprendido el 2026-11-20 (diseño de acero del sistema de zapatas y vigas)

Decisiones del proyectista para todos los proyectos (`docs/fase15_acero_sistema_zapatas.md`):

- **El sistema sismorresistente de E.030 se declara por dirección** (Terreno: sistema en X y en Y). Decide si las vigas
  rígidas de cimentación siguen §21.4 (muros estructurales) o §21.5 (pórticos, dual), por E.060 §21.12.3.3. En
  albañilería, solo §21.12.3.2. Sin declararlo, el confinamiento y el cortante por capacidad quedan NO VERIFICADOS.
  El agente lo pide antes de dar el acero por bueno: es un dato del proyectista y no se supone.
- **Barras de las vigas:** 5/8", 3/4" y 1"; una capa y dos si los momentos lo exigen. Se prefiere una capa, luego la
  menor área.
- **Viga demasiado corta:** si en una dirección de §21.4 o §21.5 una viga queda con ℓn < 4h (§21.5.1.2), sus dos
  zapatas se funden en una combinada. Con zapatas casi pegadas, la viga no puede ser un elemento de 21.5.
- **Planilla:** cada barra con su largo total. Los empalmes no los diseña el programa: están fuera de su alcance y
  el agente no los presenta como pendiente (precisado por el proyectista el 2026-11-22).
- **Lo que el agente debe explicar:** el acero sale del motor (barras, estribos, anclaje, planilla, 3D). Si el sistema
  en X es de pórticos en un edificio angosto, casi todas las vigas en X serán cortas y la fusión convierte las filas
  en combinadas; si eso despega, la cimentación en esa dirección necesita otra solución, que decide el proyectista.

## 9. Lo aprendido el 2026-11-23 (evaluación con expedientes externos, mejoras M1 a M10)

Decisiones del proyectista para todos los proyectos (`docs/evaluacion_documentos_externos_2026_11_23.md`,
`docs/mejoras_evaluacion_externa_m1_m10.md`, `docs/analisis_m3_m4_seccion_T_y_winkler.md`):

- **Comparar con una memoria ajena.** Las memorias peruanas suelen: comparar P/A con la admisible sin el peso de la
  zapata ni del relleno; usar la «presión neta» σn = σt − γm·hf − s/c; tomar el As mínimo con d y no con h; escribir
  fy = 4200 kgf/cm². El agente explica estas diferencias antes de concluir que un resultado del programa está mal: la
  memoria del programa trae el desglose de la presión de servicio (M10) y la flexión por metro (M8) para comparar.
- **Base NETA (M6).** El programa entiende q_neta = q_bruta − γ·Df. Si el estudio da la σn de la práctica peruana, el
  agente pide declarar σt con base BRUTA; no cambia la base por su cuenta.
- **Grado del acero (M1).** Con «Grado 60» declarado, un fy escrito como 4200 kgf/cm² recibe ρ mínimo 0,0018; sin
  declararlo, 0,0020. El agente pregunta el grado; no lo supone. El cálculo sigue con el fy escrito.
- **Ganchos (M5).** Si el proyecto no declara el gancho de la parrilla inferior, la planta supone 90° y lo rotula
  SUPUESTO; lo declarado prevalece, incluida la barra recta. El motor directo nunca supone ganchos. El gancho de la
  barra superior no se supone.
- **Tabla de cargas (M9).** En Columnas y Placas se puede pegar una tabla por columna (id, PD, PL, PSx, MSx…). Los
  momentos van en la convención del programa (el componente x desplaza la carga a lo largo de X); el sismo, por
  dirección y a nivel de resistencia, y quien importa lo confirma. El agente no convierte signos ni niveles de sismo.
- **Corrida que no cabe (M2).** Si ninguna corrida sobrevive por L ≤ 10B, el motor verifica el mismo modelo bajo el
  muro como zapata combinada y lo dice (`designed_as`, `strip_fallback_note`). El agente explica ese rótulo.
- **Armado declarado (M7).** En la aislada (parrilla X e Y) y en la combinada y la corrida (inferior y superior
  longitudinal, transversal) el proyectista puede declarar barra y separación: el motor las verifica y no elige otras.
  Si no cumplen, la alternativa se rechaza con «el armado declarado no cumple». El agente no cambia el armado
  declarado para que pase.
- **Sección T invertida (M3)**, combinada y corrida, opcional: ala B×hf y alma bw×h. §15.7 se aplica al ala;
  punzonamiento con el peralte total solo si bw ≥ c + d; cortante del alma con estribos (§11.5 y mínimo de §11.5.6,
  estribo de 3/8" de dos ramas como supuesto editable); el ala, por metro desde la cara del alma. Ahorra concreto
  cuando el momento longitudinal manda. Los elementos deben estar alineados sobre el alma.
- **Winkler (M4)**, disponible en la combinada y la corrida desde el 2026-11-23: opcional, solo con el k_s del EMS
  declarado por el proyectista (E.050 art. 14.3), con Ig y Ec de E.060 §8.5.2; presión admisible con la MAYOR de
  Winkler y cuerpo rígido; si se declara, responde §15.2.6 y el diseño longitudinal usa su diagrama. El agente nunca
  propone un k_s: lo pide.

## 10. Lo aprendido el 2026-11-24 (vigas cortas en todo el sistema: platea)

Decisión del proyectista (solución A, `docs/propuesta_platea_solucion_b.md`):

- **Si la fusión AC-7 uniría todas las zapatas en una**, el programa no funde. Entrega el sistema de zapatas y vigas
  con las vigas cortas NO VERIFICADAS y sin la exigencia sísmica de §21.12.3.3, que no les corresponde, y una entrada
  `ac7_platea` con cuántas vigas son cortas y qué parte del lote cubren las zapatas.
- **Lo que el agente explica:** con las zapatas casi tocándose, la cimentación trabaja como una losa. La solución que
  corresponde es probablemente una platea, que el programa todavía no modela (solución B, planteada y pendiente de
  decisiones). El agente no presenta ese sistema como conforme ni propone una platea con números.
- **Fusión parcial que despega** (por ejemplo, muros estructurales en X y albañilería en Y): A no actúa y la planta
  vuelve a las aisladas. El agente lo dice y remite al proyectista; no cambia el sistema declarado para que pase.
