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
propiedad. Se pregunta al proyectista si B pertenece al predio o es un colindante.
Los tramos de losa y las caras de muros no se convierten automáticamente en linderos.
La vista es un croquis parcial de líneas, polilíneas y textos; no sustituye la visualización
CAD completa de bloques, curvas, rellenos o referencias externas.

## Frontera con el proyecto y ETABS

La lectura ETABS conservada del 2026-11-01 corresponde a
`MOD 01 1908 V1 PLACA 1a.EDB`. Sus apoyos están entre X=0 y 14,20 m, Y=0 y 27,35 m;
las coordenadas de la planta arquitectónica ocupan otra región del dibujo CAD.
No se ha establecido una transformación ni una equivalencia de revisiones.

Antes de aplicar el lote hay que confirmar el contorno, contrastar referencias comunes
del plano y ETABS, y mostrar la superposición. No se elige una traslación por el punto
más cercano ni se introduce una tolerancia nueva. Esto no impide seguir integrando el panel
del agente, pero sí impide usar un lote supuesto para diseñar el edificio real.

## Integridad y alcance de esta entrega

SHA-256 del DWG original, antes y después:
`70853edb3dab41d9d819f4f80ce7340a203c21658b79c401094d862d986a90c8`.

Las seis entidades y el rótulo se identifican en el DXF extraído de AutoCAD 2027;
el JSON y el croquis se revisaron localmente. No se ejecutan pruebas de cálculo porque
esta entrega solo registra evidencia y documentación; no cambia código de ingeniería.
No se ha escrito ningún lote en un proyecto, integrado un lector CAD al programa,
activado Anthropic ni emitido una verificación de cimentaciones a partir de este dibujo.

Quedan pendientes el alcance de B, el contorno cerrado completo y la alineación con ETABS.
