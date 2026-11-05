# Fase 13 · Revisión del modelo de la edificación dual (F2K y plano)

Fecha: 2026-11-05. Sesión principal. Tipo de tarea: **revisión de datos de entrada**. No cambia el
motor.

## Archivos revisados

Entregados por el proyectista en `D:\Modelo para el programa\`:

| Archivo | Qué es |
|---|---|
| `ARCHIVO EXPORTACIÓN.F2K` | Exportación de ETABS a SAFE 12.2.0, texto, unidades N y mm, guardado el 21/04/2023 desde `MODELO EDIFICIO 4 PISOS.EDB` |
| `ESTRUCTURACIÓN FINAL-EDIFICIO 4 NIVELES.dwg` | AutoCAD 2018 (AC1032), unidades en metros. Se convirtió a DXF en el directorio temporal con la consola de AutoCAD 2021 (`accoreconsole.exe`, comando `DXFOUT`) y se leyó como texto |
| `MODELO EDIFICIO 4 PISOS.EDB` | Modelo de ETABS. No se usó |

La lámina del DWG contiene la arquitectura de las cuatro plantas, un corte y tres plantas
estructurales:
- «ESTRUCTURACIÓN & PREDIMENSIONAMIENTO»: 24 columnas, vigas VP y VS;
- una planta de muros, con ejes A–E y 1–8 y los rótulos MY-1 a MY-5: 18 columnas;
- «ESTRUCTURACIÓN PRELIMINAR»: 24 columnas, otra versión.

## Lo que trae el F2K

| Contenido | Detalle |
|---|---|
| Ejes | X: A = 0, B = 2,30, C = 3,45, D = 4,60, E = 6,90 m. Y: 1 = 0, 2 = 4,40, 3 = 5,65, 4 = 7,90, 5 = 10,25, 6 = 14,05, 7 = 15,85, 8 = 18,25 m |
| Columnas | 24 puntos de carga con sección (XDIM × YDIM): 12 de 0,40 × 0,25 m en los ejes A y E; 6 de 0,30 × 0,25 m (pórtico interior); 6 de 0,24 × 0,25 m (confinamiento de muros interiores) |
| Muros | Todos de **albañilería** y todos en la **dirección Y**. Vienen como vigas de SAFE de 2,80 m de peralte, con las propiedades «M-Soga e=13» y «M-Cabeza e=24». En los ejes A y E corren de 0 a 18,25 m; en B y D, de 5,65 a 7,90 m; en C, de 15,85 a 18,25 m |
| Cargas de los muros | Cargas puntuales en los nudos del muro, cada 0,70 a 0,76 m, de unos 20 a 47 kN de CM por nudo |
| Componentes | FX, FY, FZ, MX, MY y MZ en cada punto: las cortantes horizontales sí vienen |
| Casos de carga | **Solo CM_ABOVE y CV_ABOVE** (cargas de los pisos superiores). ΣFZ: CM = 4846,5 kN y CV = 866,9 kN. ΣFX = ΣFY = 0, como corresponde a la gravedad |
| Muros de concreto (placas) | Ninguno |

El sistema es de pórticos de concreto armado en X y de albañilería en Y.

## Contraste con el plano (planta de muros, ejes A–E)

| Aspecto | Resultado |
|---|---|
| Ejes | Coinciden: B = 2,302 m, C = 3,450 m, D = 4,597 m, E = 6,900 m; 1–8 iguales |
| Columnas interiores de 0,24 × 0,25 m | En el plano son de 0,25 × 0,25 m y están centradas en su eje |
| **Columnas de los ejes A y E** | **No están centradas en el eje.** En el plano la cara exterior está 0,05 m fuera del eje y el centro de la columna 0,15 m hacia adentro. En ETABS la carga está en el eje |
| Muros laterales | En el plano tienen 0,15 m entre líneas, con la cara exterior en la de la columna; en ETABS, 0,13 m (soga) |
| Ancho exterior | 7,00 m entre las caras exteriores de los muros laterales; largo exterior 18,50 m |
| Columnas de 0,30 × 0,25 m (A–E/1–2 a 2,80 y 4,10 m; eje C en 5 y 6) | Están en el F2K y en «ESTRUCTURACIÓN & PREDIMENSIONAMIENTO», con las mismas posiciones al centímetro. **No aparecen** en la planta de muros, que solo dibuja muros y sus columnas |
| Eje 6 | En «PREDIMENSIONAMIENTO» está a 14,10 m; en el F2K y en la planta de muros, a 14,05 m |

## Lo que falta o hay que aclarar

1. **No hay sismo en el F2K.** *(Cubierto el 2026-11-05 por el Excel de corrección de
   signos; ver la última sección.)* Hay que volver a exportar con los casos sísmicos X e Y, o
   entregar la tabla de reacciones en la base de ETABS por caso de carga. Si el sismo es
   espectral, las reacciones salen sin signo: el programa arma CM ± S y eso alcanza para las
   combinaciones, pero hay que saberlo.
2. **Lindero del terreno.** No está dibujado. Hipótesis a confirmar: rectángulo de 7,00 × 18,50 m
   en las caras exteriores de los muros, con los muros laterales como medianeras. Falta además
   saber qué lado da a la calle (en la arquitectura, las tiendas están en el eje 1).
3. **Excentricidad de las columnas de los ejes A y E.** La carga de ETABS está en el eje y la
   columna real está corrida 0,15 m. Al llevar la carga al centro real de la columna, el momento
   cambia en P·e = 0,15·P. Hay que decidir qué geometría manda: la del plano o la de ETABS.
4. **Punto (3,45; 5,65) m.** Lleva 32,3 kN de CM y 6,7 kN de CV, sin sección. No es columna ni
   cae sobre un muro; en el plano está sobre la viga del eje 3, entre B y D. Hay que saber qué
   es: ¿una columna que nace en la viga, una reacción de escalera…?
5. **Datos del suelo y de los materiales.** Faltan qa, γ, Df, μ y lo demás del estudio de suelos,
   f'c y fy, y, si se usa concreto ciclópeo en los cimientos corridos, su f'c.
6. **E.070 Albañilería.** No está en `docs/normativa/fuentes/`.

## Qué cimentaciones aparecen en este edificio

Es una lectura preliminar para orientar las decisiones de la fase 13, **sin diseño**:
- **Corridas excéntricas** bajo los muros laterales A y E, de 18,25 m, en el lindero, con seis
  columnas de 0,40 × 0,25 m dentro de cada una. Exige decidir cómo se reparte en la corrida la
  carga concentrada de esas columnas. El F2K modela el muro sobre la cimentación como una viga de
  2,80 m de peralte, es decir, como un elemento rígido.
- Muros interiores cortos (B y D entre 3 y 4; C entre 7 y 8), con sus columnas de confinamiento.
- Columnas de pórtico interiores:
  - en los ejes 1 y 2, las de 2,80 y 4,10 m están a 1,30 m entre ejes: probablemente combinada;
  - en el eje C, en 5 y 6: aisladas o conectadas.

## Respuestas del proyectista y datos del proyecto (2026-11-05)

| Pendiente | Respuesta |
|---|---|
| Columnas de A y E | **Tienen punto de inserción** en ETABS. La excentricidad de 0,15 m ya está en el momento del F2K y del Excel: **no se suma 0,15·P** |
| Punto 125 (3,45; 5,65) | **Es la escalera** (apoyo de la escalera en la base) |
| Lindero | Lo dibuja la sesión de planta (encargado por el proyectista a Codex) |
| E.070 | Entregada: `docs/normativa/fuentes/e.070-albanileria-sencico.pdf` (propuesta 2019) |

Datos declarados por el proyectista. El motor los recibe en SI; la conversión es la de
`engine/units/unit_registry.py`:

| Dato | Valor declarado | En SI |
|---|---|---|
| Capacidad portante admisible qa | 2,5 kgf/cm² | 245,166 kPa |
| Profundidad de cimentación Df | 1,70 m | 1,70 m |
| f'c del concreto armado | 210 kgf/cm² | 20,594 MPa |
| fy | 4200 kgf/cm² | 411,879 MPa |
| f'c del concreto ciclópeo | 100 kgf/cm² | 9,807 MPa (≤ 10 MPa, el tope de diseño de E.060 §22.10.2.3) |

**Datos que falten:** el proyectista autoriza a ASUMIRLOS (2026-11-05), «solamente eso». Asumir
un dato no autoriza a cerrar una decisión de ingeniería. Cada dato asumido se declara como
SUPUESTO, con su valor, en este documento y en la memoria del proyecto, para que el
proyectista lo revise. Nunca se presenta como dato del estudio de suelos.

Observación para el análisis de la fase 13: E.060 §22.2.5 fija 14 MPa como resistencia
mínima del concreto simple estructural, y §22.10.2.3 limita a 10 MPa el f'c de DISEÑO del
ciclópeo. Cómo se articulan los dos con un ciclópeo de 9,8 MPa es una pregunta del análisis,
no un dato.

## Sismo: Excel de corrección de signos (2026-11-05)

Entregado por el proyectista:
`D:\Usuarios\Documents\etabs\S17_MATERIAL UTILIZADO\S17_MATERIAL UTILIZADO\CORRECCIÓN SIGNOS X-Y.xlsx`
(creado y modificado el 21/04/2023, el mismo día que el F2K). Se leyó como XML, sin
modificarlo.

### Qué contiene

Dos hojas, «SIGNO X» y «SIGNO Y», con 71 filas cada una. Cada fila trae:

- la tabla *Joint Reactions* de ETABS en la base, en tonf y tonf·m, para la combinación de
  diseño (`SXDISEÑO` / `SYDISEÑO`, envolvente CQC, paso `Max`, todo positivo);
- la misma tabla para la combinación del modo dominante (`MODO X` / `MODO Y`);
- el signo de cada componente del modo, `IF(modo<0,-1,1)`;
- el resultado, que es el valor de diseño por ese signo.

El método es el que describe el proyectista: el valor del sismo de diseño, con el signo del
modo dominante. Es **criterio del proyectista**, no del programa. El motor lo recibe como dato.

### Comprobaciones

| Comprobación | Resultado |
|---|---|
| Correspondencia con el F2K | Los 71 *Unique Name* son exactamente los 71 puntos cargados del F2K: no falta ni sobra ninguno |
| Alineación fila a fila del sismo y del modo | Correcta en las 142 filas: el signo de cada punto viene de su propio modo |
| Fórmulas | Las 852 celdas de resultado son el valor de diseño por el signo del modo, sin excepción |
| Componentes del modo iguales a cero (signo +1 por defecto) | 30 en X y 19 en Y, todas de MZ y todas con valor de diseño también cero: no afectan |
| Equilibrio global con los signos corregidos | ΣFZ ≈ 0 (0,11 y −0,08 tonf). Altura equivalente de la fuerza lateral, de la ecuación de momentos: 7,90 m en X y 7,79 m en Y, la misma que da el modo puro (7,98 y 7,81 m). La corrección conserva el equilibrio |
| Cortante basal | SX: ΣFX = 59,88 tonf = 587 kN. SY: ΣFY = −165,86 tonf = 1627 kN (el signo es arbitrario, se combina con ±) |
| ¿Representa el modo cada componente? | Sí en las principales (FX, FZ, MY en X; FY, FZ, MX en Y): la razón diseño/modo es casi constante. Excepciones de poco peso: MY de las columnas de las esquinas del eje 1 en SX (puntos 56 y 61, 0,63 tonf·m) y FX de la columna 115 en SY (1,69 tonf, componente secundaria). Su signo es menos seguro |

### Convención de signos: el Excel y el F2K NO están en la misma

- **El Excel son reacciones de ETABS:** la acción del apoyo SOBRE la estructura. Su conversión a
  la carga del motor ya existe y está confirmada por la DI-10, en una sola implementación:
  `etabs/conversion.py::reaccion_a_carga`, con `P = F3`, `Mx = −M2`, `My = +M1`, `Hx = −F1` y
  `Hy = −F2`. Antes hay que pasar de tonf a kN con la tabla única de unidades.
- **El F2K son cargas SOBRE la cimentación**, con FZ positivo hacia abajo. Hay dos indicios:
  - en las columnas de los pórticos, la FX de CM apunta hacia afuera del pórtico, la acción
    sobre la cimentación que se espera de un pórtico bajo gravedad;
  - en las 12 columnas de A y E, MY/FZ vale +0,10 a +0,11 m en A y −0,10 a −0,11 m en E, con la
    resultante corrida hacia el INTERIOR. Es el signo de una carga sobre la cimentación,
    aplicada en una columna corrida hacia adentro.
- Si se confirma, la carga del motor desde el F2K es `P = FZ`, `Mx = +MY`, `My = −MX`,
  `Hx = FX` y `Hy = FY`. **Es hipótesis.** La sesión de planta tampoco la da por confirmada
  (`signos_para_motor_confirmados: false`, en su revisión del 2026-11-05).
- **Por qué importa:** las dos convenciones difieren en el signo de FZ RELATIVO a los
  momentos. Combinar CM del F2K con S del Excel sin convertir cada uno con su regla empareja
  el aumento de compresión con el momento del sentido contrario. Invertir el sismo entero no
  importa, porque se combina con ±; invertir solo una componente sí.
- **Confirmación definitiva:** exportar del mismo modelo la tabla *Joint Reactions* de CM y de
  CV y compararla punto por punto con `CM_ABOVE` y `CV_ABOVE` del F2K. Debe salir
  `F2K = (−F1, −F2, +F3, −M1, −M2, −M3)`.

### Convención CONFIRMADA (2026-11-05, hoja «SERVICIO»)

El proyectista añadió al mismo Excel la hoja «SERVICIO»: *Joint Reactions* en la base de la
combinación `Pm=CM+CV`, en tonf y tonf·m, para los 71 puntos.

- **Comparación:** se pasó a kN con g = 9,80665, el mismo valor de `engine/units/unit_registry.py`,
  y se comparó con `CM_ABOVE + CV_ABOVE` del F2K.
- **Hipótesis `F2K = (−F1, −F2, +F3, −M1, −M2, −M3)`:** la mayor diferencia es menor que
  0,001 kN y 0,001 kN·m en las seis componentes de los 71 puntos. Es solo el redondeo de las
  cuatro cifras del Excel.
- **Hipótesis contraria, `F2K = reacción`:** falla. La diferencia es el doble del valor, por
  ejemplo 58 kN en FY.

Queda confirmado:

| Fuente | Qué es | A la carga del motor (E.050 art. 28.1) |
|---|---|---|
| Excel (sismo y servicio) | Reacción de ETABS | `etabs/conversion.py::reaccion_a_carga`: `P = F3`, `Mx = −M2`, `My = +M1`, `Hx = −F1`, `Hy = −F2` (antes, tonf → kN) |
| F2K (`CM_ABOVE`, `CV_ABOVE`) | Carga sobre la cimentación, FZ positivo hacia abajo | `P = FZ`, `Mx = +MY`, `My = −MX`, `Hx = FX`, `Hy = FY` |

Las dos filas dan la misma carga en el motor para el mismo estado. Lo que sigue siendo del
proyectista es el método de signos del sismo, la sección anterior; no hay más dudas de
convención.

### Consecuencias para los pendientes

- **Punto 1, el sismo:** queda cubierto por el Excel, a nivel de RESISTENCIA. Va al modo de
  combinaciones del programa como CS por dirección, y la reducción al 80 % para el suelo la
  aplica el motor. Falta solo la confirmación de signos.
- **Punto 3, columnas de A y E:**
  - MY/FZ ≈ 0,10 m en CM sugiere que en ETABS la columna YA está corrida hacia adentro, con
    punto de inserción;
  - los 0,15 m del plano, menos el momento de pórtico, dan ese orden;
  - si es así, sumar 0,15·P contaría la excentricidad DOS veces;
  - hay que confirmar en ETABS el punto de inserción de esas columnas.
- **Punto 4, el punto 125 (3,45; 5,65):** en ETABS es un APOYO, porque tiene reacción.
  - En SX toma FX = 7,34 tonf, el 12 % del cortante basal en X, y además FY = 17,68 tonf,
    FZ = 20,78 tonf y MZ = −2,44 tonf·m.
  - En CM tiene FY = −24 kN horizontal.
  - Se comporta como un elemento inclinado o arriostrante, posiblemente una escalera.
  - No es una carga menor: hay que saber qué es y cómo se cimenta.
