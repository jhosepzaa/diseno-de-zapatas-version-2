# Informe · lindero confirmado, escala inferida y revisión en el programa

Fecha: 2026-11-05. Rama de planta: `claude/agente`. Caso: edificio de cuatro niveles.

## 1. Decisiones recibidas y alcance de la entrega

El proyectista confirma que las cuatro líneas exteriores mostradas son **todo el lindero
del terreno** y que **la calle está junto al eje 1**. Autoriza proponer las dimensiones y
la escala del DWG contrastándolo con los apoyos del modelo, con corrección posterior asistida.
No se vuelve a exigir una declaración de INSUNITS para preparar esta propuesta.

La escala se obtiene mediante una herramienta determinista. El agente conduce esa
herramienta, explica los residuos y propone aplicar el documento; no inventa dimensiones
para forzar una coincidencia ni modifica parámetros geotécnicos. Confirmar este terreno
no confirma la propiedad de ningún otro archivo o edificio.

Se entrega la fase de **lindero revisable e integración CAD–modelo**. No es el diseño de
las cimentaciones del edificio ni la implementación de la zapata corrida.

## 2. Fuentes y correspondencias del caso

Se reutiliza la extracción de **AutoCAD 2027**; no se usa otra versión ni se modifica el DWG.

| Fuente | SHA-256 |
|---|---|
| ESTRUCTURACIÓN FINAL-EDIFICIO 4 NIVELES.dwg | `7220dc12dc291b8b8ba41939dca7309c4b69a4c66dbe149d9e036c5ea8dc6afa` |
| ARCHIVO EXPORTACIÓN.F2K | `88cd4981104ff2953e3eaa1148ab74083f53252b20fe26efcb68b743e565e84e` |

Los extremos de las cotas CAD `67C12` y `67C13` identifican X de A y E; `67C11`
identifica Y de 1 y 8. Se combinan esas referencias para identificar cuatro intersecciones:

| Intersección CAD | POINT del F2K | X modelo (m) | Y modelo (m) |
|---|---:|---:|---:|
| A–1 | 56 | 0 | 0 |
| E–1 | 61 | 6,90 | 0 |
| E–8 | 11 | 6,90 | 18,25 |
| A–8 | 6 | 0 | 18,25 |

Las coordenadas del F2K están en mm y se convierten exclusivamente con
`engine/units/unit_registry.py`. Las fuerzas del Excel **no proporcionan distancias**:
sus identificadores permiten relacionar reacciones y apoyos; la geometría viene del F2K.

El ajuste utiliza esas cuatro intersecciones exteriores identificadas. No es una búsqueda
automática de correspondencia entre todas las columnas del CAD y los 71 puntos del modelo.
El resto de los puntos se muestra como referencia documental, sin asignaciones silenciosas.

## 3. Método y resultado

Se estima una similitud orientada: `q = q0 + s R(θ)(p − p0)`, sin reflexión ni escalas
diferentes por dirección. Con coordenadas centradas `u`, `v`:

`A = Σ(u·v); B = Σ(u×v); D = Σ||u||²; s = hypot(A,B)/D; θ = atan2(B,A)`.

Se publican todos los residuos por referencia, RMS y error máximo; no se eliminan puntos
discrepantes ni se introduce una tolerancia de aceptación física. Dos referencias bastan
para estimar, pero se avisa que falta un control redundante. Referencias degeneradas o
repetidas por identificador, valores no finitos y escalas no positivas se rechazan con 422.

Resultado de este caso: **s ≈ 1 m/unidad CAD, θ = 0°**, RMS ≈ 1,62×10⁻¹⁴ m.
Ese residuo corresponde únicamente a las cuatro intersecciones empleadas y a redondeo;
no acredita que las secciones de columna o todos los ejes interiores coincidan.

Las caras exteriores `67BAE` y `67BB0` producen el siguiente contorno respecto de A–1:

| Vértice | X (m) | Y (m) |
|---|---:|---:|
| L1 | −0,050 | −0,125 |
| L2 | 6,950 | −0,125 |
| L3 | 6,950 | 18,375 |
| L4 | −0,050 | 18,375 |

**Dimensiones: 7,00×18,50 m; área: 129,50 m²; perímetro: 51,00 m.**
Calle: L1–L2, eje 1. La escala es una estimación documentada, no una lectura de INSUNITS.
La propiedad y el frente sí quedan confirmados por el proyectista.

La evidencia completa, con referencias, parámetros, residuos y trazas, está en
`docs/datos/alineacion_4niveles_2026_11_05.json`.

## 4. Qué cambió en el programa

- `planta/alineacion.py`: estimación y transformación deterministas. No mueve cargas.
- El documento de lindero admite alineación, referencias puntuales y lado de calle;
  los documentos anteriores de traslación siguen admitidos.
- `POST /api/planta/lindero/estimar-alineacion`: propuesta de parámetros y diagnóstico.
- **01 Terreno → Revisar lindero** permite corregir escala, giro, orígenes y referencias,
  volver a estimar, previsualizar y aplicar. Una corrección sin previsualizar bloquea Aceptar.
- Se conservan la fuente, hash, confirmaciones, discrepancias, parámetros y trazas al guardar,
  abrir y cambiar unidades. La fuente documental conserva unidades CAD originales y destino SI;
  solo el contorno aplicado se convierte a las unidades del proyecto.
- Se muestran los **71 apoyos** del F2K como puntos, sin importarlos como columnas ni inventar
  secciones. El lado de calle se destaca en la superposición.
- Las trazas usan `CalculationTraceEntry`, scope `proyecto`, ecuación, sustitución, resultado,
  unidad, hipótesis y referencia. INFO del ajuste no es conformidad estructural.

La lectura directa genérica de un DWG dentro del programa sigue pendiente. Esta fase usa
un documento de revisión preparado con geometría previamente extraída con AutoCAD 2027.

## 5. Qué puede hacer el agente cuando se active

Se mantienen las **ocho herramientas** del encargo. `leer_proyecto` puede revisar un
documento y pedir la estimación; devuelve una revisión R… con geometría y errores.
`proponer`, acción `aplicar_lindero`, solo admite una revisión que la sesión haya
previsualizado. La tarjeta muestra el documento, contorno y diagnóstico para revisión.
Aceptar aplica y registra; Rechazar conserva el terreno; una revisión anterior a una
edición queda bloqueada. La regeneración de peticiones deriva los linderos del nuevo lote.

El agente recibe instrucciones para ayudar a corregir correspondencias y escala. Se mantiene
prohibida la edición directa de la revisión archivada y de qa, μ, FS, barras, ganchos y
declaraciones del proyectista. El conocimiento general explica el flujo, mientras propiedad
y frente se guardan en el documento del caso, sin trasladarlos a otros proyectos.

No se llamó a Anthropic, no se usó una clave y no se evaluó un modelo real. Las pruebas
de tarjetas y herramientas son locales y deterministas; tampoco hay entrenamiento continuo.

## 6. Archivos entregados y uso

1. **Abrir directamente el borrador**
   `proyectos/Edificio-4-niveles/lindero.zapata.json`: entrar en **01 Terreno** y usar «Abrir proyecto».
   Lleva el lindero confirmado aplicado y su registro. Suelo y materiales quedan vacíos;
   está marcado como borrador y no contiene elementos ni grupos de cimentación ficticios.
2. Para revisar antes de aplicar en otro borrador, cargar
   `proyectos/Edificio-4-niveles-lindero.lindero.json` en **01 Terreno → Revisar lindero**.
3. Abrir «Escala, alineación y correcciones», modificar referencias o parámetros y
   previsualizar. Revisar residuos y superposición antes de «Aceptar y aplicar lindero».
4. Guardar el proyecto para conservar las correcciones y su procedencia.

El borrador es un archivo nuevo: no sobrescribe un proyecto del usuario ni su almacenamiento
del navegador. La confirmación de aplicar proviene del mensaje del proyectista de esta fase.

## 7. Validación

Se contrasta a mano un rectángulo CAD 2×4 con escala 2 y giro +90°: debe resultar 4×8,
área 32 m² y perímetro 24 m. Los valores esperados están escritos independientemente del
código del ajuste. Se comprueban también coordenadas CAD en mm, error de referencias,
corrección manual, compatibilidad anterior, unidades y persistencia.

Validación focalizada final: **307 pruebas Python aprobadas y una omitida** (planta,
ETABS, contratos locales del agente y clasificación de unidades). Vitest completo:
**188 aprobadas**; después del ajuste de presentación, las **15 pruebas** de los dos
componentes afectados vuelven a pasar. Build y ESLint aprobados. **Cuatro recorridos de
navegador aprobados** contra API y UI reales: corrección/estimación/guardado/reapertura,
apertura del borrador entregado, compatibilidad de Juliaca y revisión sin suelo.

![Revisión del lindero y sus apoyos en el programa](imagenes/lindero_4niveles_programa_2026_11_05.png)

La batería Python completa inicial dio **2907 aprobadas, 150 fallos y cuatro omitidas**.
Dos fallos eran expectativas de las pruebas de contexto al añadir una ficha; se corrigieron
y se repitieron con éxito. Los **148 restantes se reproducen exactamente en una copia
aislada del commit anterior `1d0d5db`**, sin ninguno de los cambios de esta fase:
112 de freeze y 36 de otras pruebas del motor/presentación. La copia solo se usa para
comparar, no se regenera ningún baseline. Son un bloqueo previo para integrar en main;
no se presenta la batería completa como verde. La comparación no equivale a una nueva
ejecución completa después de corregir esas dos expectativas.

Evidencia de los 148 nodos reproducidos:
`docs/datos/validacion_lindero_4niveles_2026_11_05.json`.
Cuatro mutaciones en memoria detectadas por las pruebas: signo del giro, escala estimada,
escala usada al transformar y aplicación indebida de una tarjeta rechazada. Se ejecutan
con `PYTHONDONTWRITEBYTECODE=1` y `-B`, sin alterar fuentes del motor ni sus baselines.

## 8. Siguiente paso y datos que siguen pendientes

Flujo vigente:

`lindero confirmado y corregible → importación F2K/Excel → correspondencia física de apoyos
→ datos del suelo/materiales/detalle → grupos y comparación → motor → contención e
interferencias → memoria → evaluación del agente con API`.

Las consultas de importación se actualizan con las respuestas del proyectista:

- **C3 resuelta: 25×25 cm**, declarada por el proyectista para los seis apoyos 95, 96,
  105, 106, 115 y 116. Se conserva la discrepancia original del F2K como procedencia;
  la declaración se registra para la importación, todavía no se crean elementos.
- **Apoyo 125 identificado: apoyo de la escalera**, X=3,45 m, Y=5,65 m. No es una columna
  sin sección que pueda completarse por defecto. Sus cargas son relevantes: CM 32,2803 kN,
  CV 6,722768 kN y reacción FZ de SXDISEÑO 20,7805 tonf. No se omite ni se reasigna.
  Opciones y recomendación pendientes de decisión:
  `docs/apoyo_escalera_125_opciones_2026_11_05.md`.

También sigue pendiente el contraste entre centros CAD de columnas laterales y posiciones
de acciones del F2K: no se desplazan cargas ni se añade automáticamente P·e.
Las pequeñas discrepancias de ejes interiores no se corrigen deformando el dibujo.

La siguiente fase de importación debe leer de producción el F2K y las tablas finales del
Excel, preservando CM/CV separados, SXDISEÑO/SYDISEÑO ya escalados y SERVICIO como control,
sin duplicar reacciones de columnas y muros. La revisión numérica del Excel ya está
documentada; esta fase no convierte esa revisión en un importador de cargas habilitado.

Antes de diseñar hacen falta los datos declarados del suelo, materiales, barras verticales,
ganchos y las declaraciones propias de cada tipología. La **corrida** requiere contrato y
motor por la sesión principal; no se sustituye por aisladas ni por una placa irregular.
La integración en main sigue pendiente del cierre de congelamiento de P12; no se aprueban
ni regeneran baselines. No se modifica `engine/` ni contratos existentes de cálculo.
