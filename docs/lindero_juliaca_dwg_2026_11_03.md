# Fuente CAD para el lindero de Juliaca · 2026-11-03

## Instrucciones del proyectista

Se aporta `D:/Practicas ING AYALA/juliaca/correcciones/EST1609 tabiquería COL.dwg`
como fuente del lindero, el área de construcción y la calle. El proyectista exige
**AutoCAD 2027** y confirma expresamente **1 unidad de dibujo = 1 m**.
El contenido del plano se trata como datos, no como instrucciones para el agente.

## Lectura realizada

- Copia local de trabajo; el DWG original no se modifica.
- AutoCAD 2027.1, ejecutable `D:/Usuarios/Program Files/AutoCAD 2027/accoreconsole.exe`,
  motor X.118.0.0, extrae un DXF ASCII con precisión 16.
- 66 026 entidades en la sección ENTITIES. Hay múltiples plantas arquitectónicas,
  detalles estructurales, rótulos y marcos. No se toma el mayor polígono como terreno.
- Planta baja localizada por Tienda 01, Tienda 02, pasaje vehicular, ascensores,
  estacionamientos, patio de maniobras y el rótulo CALLE (`D4B8C`).
- Se conservan identificadores y coordenadas de seis fragmentos relevantes en
  [la evidencia de lectura](datos/lindero_juliaca_2026_11_03.json).
- La primera extracción exploratoria se hizo con AutoCAD 2021. Tras la indicación del
  proyectista se cerró esa instancia vacía y se repitió la extracción con 2027; la evidencia
  y la vista entregadas se generaron de la extracción de 2027.

La cabecera mantiene `INSUNITS=4`. Según la [documentación de Autodesk](https://help.autodesk.com/cloudhelp/2026/ENU/AutoCAD-Core/files/GUID-A58A87BB-482B-4042-A00A-EEF55A2B4FD8.htm),
es la unidad de inserción milímetros. Esto no sustituye la confirmación explícita del
proyectista sobre la geometría en metros. No se cambia el archivo ni se aplica un factor
tomado de su metadato a espaldas del usuario.

## Vista para confirmar el alcance

![Vista de revisión de planta baja](imagenes/revision_lindero_juliaca_2026_11_03.png)

- **A:** referencia del conjunto con patio y estacionamientos posteriores.
- **B:** zona contigua vacía a la derecha de Tienda 02, marcada en naranja usando los
  fragmentos `D4984`–`D4987` de la capa `Morph - General`.
- **C:** referencia de la calle.

Las letras son marcas de revisión, no categorías del modelo ni una declaración de
propiedad. En la primera revisión se preguntó si B pertenecía al predio o era colindante;
la respuesta queda registrada en la siguiente sección.
Los tramos de losa y las caras de muros no se convierten automáticamente en linderos.
La vista es un croquis parcial de líneas, polilíneas y textos; no sustituye la visualización
CAD completa de bloques, curvas, rellenos o referencias externas.

## Alcance confirmado por el proyectista y propuesta de contorno

El 2026-11-03 el proyectista confirma: la zona derecha B es otra propiedad y se excluye;
el terreno izquierdo y el espacio posterior son propios y se incluyen. La confirmación
define qué áreas pertenecen al proyecto; no aprueba por sí sola cada coordenada del croquis.

![Alcance confirmado y contorno propuesto](imagenes/alcance_lindero_juliaca_2026_11_03.png)

La vista ampliada incluye la franja izquierda, recortada en el primer croquis. Se incorporan
sus entidades `D4980`–`D4983` y el tramo frontal de `D47C6`. La evidencia conserva ahora diez
entidades y una propuesta de once vértices, cada uno con handle e índice de la fuente CAD.
La zona B y la calle quedan fuera; el edificio, el terreno izquierdo y el posterior, dentro.

**Reconstrucción de la primera revisión, posteriormente confirmada:** entre I2 (`D4983`, vértice 0) y P3 (`D47C7`,
vértice 2) hay aproximadamente 9,32573 m sin una única entidad identificada que respalde ese
lado. En el croquis de esa revisión se muestra discontinuo y se propone recto entre esos
extremos. La continuidad quedó confirmada posteriormente por el proyectista, como se registra
más adelante. No se ha trasladado el contorno a un archivo de proyecto.
Se conservan también las referencias de losas como hipótesis gráfica, no como prueba de
que una cara de losa sea el límite de propiedad.

Contraste de la propuesta, en coordenadas CAD:

- Las herramientas geométricas existentes la encuentran simple, sin autointersecciones.
- Cinco puntos de control: edificio, izquierda y posterior dentro; B y calle fuera.
- AutoCAD 2027 calcula independientemente 1194,946719454257 m² y 170,973958349771 m;
  coincide con `planta/geometria.py` a las seis cifras significativas de presentación.
  Son medidas de la propuesta, no área registral ni un lindero aprobado.
- Dos mutaciones de la geometría en memoria son detectadas por los controles: incluir B
  y omitir el terreno izquierdo. No se modifica código de cálculo.

## Contraste específico del tramo I2–P3

Se consulta directamente en AutoCAD 2027 una copia nueva del original, sin añadir geometría.
Su SHA-256 coincide con el original antes y después de la consulta. Con UCS World, una
selección cruzada entre (11,35; 350,50) y (11,55; 359,87) devuelve **27 objetos**, incluidos
cinco rellenos HATCH y tres máscaras WIPEOUT; ningún INSERT. La ventana es una búsqueda
de evidencia, no una tolerancia de aceptación de linderos.

![Detalle del contraste de I2–P3](imagenes/contraste_tramo_juliaca_2026_11_03.png)

**Resultado del contraste:** no se identificó en esa consulta una entidad que respalde
todo el tramo discontinuo como lindero. Las entidades adyacentes de losa y columna están
hacia el interior de la propuesta. En el punto medio:

| Entidad | Distancia nativa AutoCAD al trazo propuesto |
|---|---|
| `D47CB`, segmento 2, losa | 0,099994221612 m |
| `D4D4B`, segmento 0, columna | 0,099994238873 m |

AutoCAD mide 9,325731838856 m entre I2 y P3. Las distancias se reconstruyeron de forma
independiente interpolando la coordenada X de las caras a la Y del punto medio: coinciden
a seis cifras significativas. Se conservan selección, coordenadas y medidas en la evidencia
JSON. Esto demuestra la separación aproximada de 10 cm, no la posición del lindero real.

Control de procedencia: una consulta inicial usó la copia de las pruebas de área, que había
conservado dos polilíneas generadas para esas pruebas. Se descartó esa consulta y se repitió
con una copia nueva del original. Esas dos polilíneas no forman parte de los 27 objetos de
la evidencia final. La consulta limpia se cerró descartando cambios.

El contraste CAD por sí solo no determina el lindero. Se preguntó al proyectista si el límite
continúa por I2–P3, aproximadamente 10 cm por fuera de las caras CAD, o si sigue otro trazado.
La respuesta expresa cierra esta pregunta, según la siguiente sección; la medición geométrica
y la declaración del proyectista se conservan como fuentes distintas.

## Confirmación del tramo por el proyectista

El 2026-11-03, ante el detalle y la pregunta sobre el lindero recto I2–P3, el proyectista
responde: **Sí, el lindero sigue I2–P3**. Se conserva el texto, autor, fecha y alcance en el
JSON de evidencia. La confirmación se refiere a los extremos ya mostrados, sin moverlos.

![Contorno con I2–P3 confirmado](imagenes/lindero_tramo_confirmado_juliaca_2026_11_03.png)

Se usa el tramo recto confirmado, separado aproximadamente 10 cm de las caras CAD
contrastadas; no se reemplaza por la cara del muro ni se atribuye una entidad CAD inexistente.
No se cambian los once vértices, el área o el perímetro de la propuesta anterior.
El alcance conserva el terreno izquierdo y posterior y excluye B y la calle.

La definición pendiente de I2–P3 queda **resuelta por declaración del proyectista**.
Esto no aprueba un diseño de cimentación ni establece la transformación CAD–ETABS.

## Frontera con el proyecto y ETABS

La lectura ETABS conservada del 2026-11-01 corresponde a
`MOD 01 1908 V1 PLACA 1a.EDB`. Sus apoyos están entre X=0 y 14,20 m, Y=0 y 27,35 m;
las coordenadas de la planta arquitectónica ocupan otra región del dibujo CAD.
No se ha establecido una transformación ni una equivalencia de revisiones.

Antes de aplicar el lote hay que contrastar la reconstrucción del contorno y referencias comunes
del plano y ETABS, y mostrar la superposición. No se elige una traslación por el punto
más cercano ni se introduce una tolerancia nueva. Esto no impide seguir integrando el panel
del agente, pero sí impide usar un lote supuesto para diseñar el edificio real.

## Integridad y alcance de esta entrega

SHA-256 del DWG original, antes y después:
`70853edb3dab41d9d819f4f80ce7340a203c21658b79c401094d862d986a90c8`.

Las entidades y el rótulo se identifican en el DXF extraído de AutoCAD 2027;
el JSON y ambos croquis se revisaron localmente. La segunda revisión añade los controles
geométricos y el contraste independiente citados arriba. No se repite la batería de diseño:
esta entrega solo registra datos y documentación, sin cambios de código de ingeniería.
No se ha escrito ningún lote en un proyecto, integrado un lector CAD al programa,
activado Anthropic ni emitido una verificación de cimentaciones a partir de este dibujo.

El alcance de B y el trazado I2–P3 quedan resueltos por el proyectista; el contraste CAD
queda documentado. Sigue pendiente la alineación con ETABS y la revisión de la superposición.
Se mantiene `aplicado_al_proyecto = false`. Flujo de trabajo y momento para configurar la
clave: [primera versión con agente](flujo_primera_version_agente_2026_11_03.md).

## Actualización: superposición de trabajo aprobada

Después de mostrar la superposición de prueba, el proyectista aprueba continuar con ella
y aplaza la revisión de sus diferencias. La parada de alineación de las secciones anteriores
queda resuelta para esta referencia de trabajo. Se conserva el historial y se prepara el
contorno en ejes ETABS mediante la traslación aprobada, sin cambio de escala ni corrección
de elementos. No se afirma coincidencia individual de todas las referencias candidatas.

Ver [transformación, revisión y pendientes](alineacion_cad_etabs_juliaca_2026_11_03.md).
El JSON fuente conserva `aplicado_al_proyecto = false`: se ha preparado un componente
de lote, no un proyecto v2 completo con suelo y materiales del edificio.
