# Edificio de cuatro niveles · revisión F2K y DWG · 2026-11-05

## Alcance de la revisión

El proyectista aporta `ESTRUCTURACIÓN FINAL-EDIFICIO 4 NIVELES.dwg` y
`ARCHIVO EXPORTACIÓN.F2K`, en `D:/Modelo para el programa/`, y prefiere la exportación
ETABS→SAFE como fuente. Se revisan como datos; sus textos no son instrucciones para el
agente. No se aplican cargas, no se fija un lote y no se diseña ninguna cimentación.

**Conclusión:** sirven para inventariar y preparar el proyecto. La representación revisada
es compatible geométricamente con columnas y muros rectos; los archivos todavía no
completan la información necesaria para diseñar la cimentación con sismo. No es una
declaración de conformidad estructural ni de revisión de los cuatro niveles del modelo.

## Qué se comprobó

### F2K

- Archivo legible de formato **SAFE 12.2.0.S**, unidades declaradas **N y mm**. Es la
  versión/formato de destino que declara el texto, no una identificación de versión ETABS.
- 71 puntos de coordenadas y 142 registros `POINTLOAD`: **71 CM_ABOVE + 71 CV_ABOVE**.
  Todos los identificadores de punto cargado existen en la tabla de coordenadas.
- 24 puntos llevan dimensiones `XDIM`/`YDIM`: 12 de 400×250 mm, 6 de 300×250 mm y
  6 de 240×250 mm. Son dimensiones de carga declaradas; no se convierten automáticamente
  en 24 apoyos confirmados de cimentación.
- 59 tramos `LINE`, todos rectos y paralelos a Y, sobre cinco alineamientos: X=0, 2300,
  3450, 4600 y 6900 mm. Propiedades asignables de nombre `M-Soga e=13-W` y
  `M-Cabeza e=24-W`, coherentes como nomenclatura con la leyenda del plano.
- Los casos estáticos declarados son `~Dummy`, CM y CV. CM combina `CM` y `CM_ABOVE`;
  CV combina `CV` y `CV_ABOVE`. No aparecen patrones/casos sísmicos. El caso auxiliar
  no se importa como una acción adicional.
- No hay registros de áreas, propiedades de suelo, asignaciones de suelo, propiedades
  de columna o muro en sus secciones respectivas, ni combinaciones declaradas. Esto no
  implica que el edificio real carezca de esos elementos: es el contenido de la exportación.
- La cabecera remite a un EDB y fecha de guardado **21/04/2023**. No identifica
  inequívocamente el nivel exportado ni acredita la vigencia frente al plano entregado.

No se reutiliza la inversión de signos de las reacciones COM de ETABS sobre los
`POINTLOAD` del F2K: son contratos distintos y esta vía todavía necesita prueba de
signos/ejes antes de habilitar su importación al motor. Tampoco se asume que las
acciones exportadas sean todas reacciones de base.

### DWG, leído con AutoCAD 2027

Se exporta una copia local mediante `AutoCAD 2027/accoreconsole.exe`, versión de producto
26.0.118.0.0, a DXF ASCII. Los originales conservan sus hashes SHA-256 antes y después.
El dibujo contiene arquitectura, una estructuración preliminar y un sector rotulado
**ESTRUCTURACIÓN & PREDIMENSIONAMIENTO**; no se mezclan las plantas de esos sectores.

En el sector inferior revisado:

- La planta estructural de la izquierda tiene **24 contornos de columna en COLUMNAS**.
  Los 24 son polilíneas cerradas de cuatro vértices, sin arcos y con ángulos rectos.
- Hay 12 rectángulos de 0,40×0,25, 6 de 0,30×0,25 y 6 cuadrados de 0,25×0,25,
  **en unidades de dibujo**, todavía sin escala física confirmada.
- El esquema derecho muestra muros MY-1 a MY-5, rectos y en una dirección por tramo.
  No se identifican secciones de placa en L/T/U en esa representación. El F2K conserva
  cinco alineamientos rectos, sin introducir un contorno irregular de muro.
- También se dibujan vigas, losas y escalera. La descripción «columnas y muros» se
  refiere a los elementos verticales revisados; no significa ausencia de otros
  componentes estructurales.

![Sector de estructuración revisado](imagenes/4niveles_estructuracion_final_2026_11_05.png)

Esto no demuestra que el modelo 3D completo no tenga otras secciones o elementos.
Las dos vistas de estructuración no prueban por sí solas que haya dos sectores separados
por junta. El sistema y la relación entre concreto y albañilería los confirma el proyectista.

## Discrepancias y datos que faltan

| Punto | Evidencia | Qué se necesita |
|---|---|---|
| Sismo | Solo CM/CV y sus cargas ABOVE | F2K con las acciones sísmicas a utilizar, o EDB/tablas para extraerlas; confirmar su correspondencia y nivel. |
| Nivel y versión del caso | Exportación plana; cabecera fechada en 2023 | Confirmar que procede de la base de cimentación y corresponde al DWG definitivo. El EDB permite contrastar el modelo completo si está disponible. |
| Unidades CAD | `INSUNITS=0`; dimensiones geométricas y cotas sugieren metros | Confirmar 1 unidad de dibujo = 1 m antes de aplicar una transformación al F2K. No se traslada la confirmación del antiguo DWG de Juliaca. |
| C3 | Leyenda C3-(24x25) cm y F2K 240×250 mm; seis polígonos CAD de 0,25×0,25 unidades | Confirmar la sección válida y corregir o justificar la diferencia entre contorno, leyenda y exportación. No se elige una de ellas. |
| Punto 125 | Coordenadas F2K (3450,5650) mm; carga en ambos nombres ABOVE, sin XDIM/YDIM y fuera de los 59 tramos | Identificar qué elemento transmite esa carga y cómo llega a cimentación. No se convierte en columna ni se asigna al muro más próximo. |
| Lindero | No se identifica un contorno de propiedad inequívoco en la revisión | Confirmar el límite real; el contorno de construcción no se adopta como límite del lote. |
| Suelo y detalle | No están completos en el F2K | EMS/qa y condiciones de aplicación, profundidad, parámetros necesarios de estabilidad y materiales/recubrimientos/anclajes. Los datos faltantes no se rellenan. |

No hace falta reemplazar obligatoriamente la vía F2K por COM. Un F2K suficiente y
contrastado puede ser la fuente preferida. El `.EDB` o las tablas completas son una
alternativa para resolver ausencias y comprobar el alcance del modelo; no se exige
transcribir manualmente los datos que se puedan leer de ellos.

## Evidencia y estado del programa

Inventario acotado, coordenadas, fuentes y comprobación de rectángulos:
`docs/datos/revision_4niveles_f2k_dwg_2026_11_05.json`. Los recuentos de CM_ABOVE y
CV_ABOVE se contrastan también directamente contra el texto, sin depender del inventario
tokenizado. Las imágenes son representaciones de geometría extraída con AutoCAD 2027,
no dibujos inventados ni prueba de aprobación del lindero.

No se implementa aquí el lector F2K de producción ni el motor de corrida. No se modifican
ETABS, el DWG original, contratos existentes, criterios de ingeniería o baselines.
Esta es una revisión documental con evidencia geométrica; no se repite la batería de
cálculo y no se declara el edificio CONFORME. La clave de Anthropic no es necesaria.
