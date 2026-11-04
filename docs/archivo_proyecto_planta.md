# Archivo del proyecto en planta · 2026-11-02

Decisiones del proyectista (2026-11-02), las tres recomendadas:
1. **El proyecto se guarda siempre.** Si está completo y es válido, como proyecto v2; si no,
   como **borrador v2**, con lo que falta.
2. **Un archivo de una sola cimentación (v1)** se abre en el diseño individual, como siempre, y
   se puede **convertir en proyecto en planta** con un botón.
3. **Guardado manual**, con aviso de cambios sin guardar. La memoria del navegador sigue de
   respaldo.

Tipo de tarea: implementación. No cambia el motor, ni el modelo del proyecto
(`planta/modelo.py`), ni ningún resultado.

## 1. Qué hay

**En la cabecera de las pestañas del proyecto (01 a 04):**
- «Guardar proyecto» y «Abrir proyecto»;
- la marca «● Sin guardar» cuando el proyecto difiere del último archivo guardado o abierto.

**Guardar.** Descarga `Nombre-planta.zapata.json`, o `Nombre-planta-borrador.zapata.json` si
está incompleto, y dice lo que pasó:
- «Proyecto guardado»;
- o «Guardado como BORRADOR: falta qa, fy…», con lo que falta y lo que no casa (por ejemplo,
  una columna fuera del lote).

**Abrir:**
- reemplaza el proyecto actual, y pregunta antes si hay cambios sin guardar;
- valida el archivo entero en la API y no carga nada a medias;
- va al Terreno si falta algo, o a las cimentaciones si está completo.

**Inicio:**
- «Abrir archivo» reconoce el tipo: un proyecto en planta va a sus pestañas; una cimentación
  suelta, al diseño individual;
- «Recientes» muestra los proyectos en planta con su estado (borrador o completo), sus
  elementos y sus grupos.

**Diseño individual.** «Convertir en proyecto» lleva la cimentación activa al proyecto en planta
como un grupo, con la conversión de la planta (`modelo.migrar_v1`). Como un v1 no tiene lote,
pide dibujarlo. No vale para la viga, que no es una cimentación del proyecto.

**Terreno › Suelo › Proyecto:**
- el nombre del proyecto;
- las unidades del proyecto entero: elementos, lote, suelo, materiales, grupos y plantillas.
  Se convierten también con el proyecto a medias, y el valor físico no cambia (§9 bis). Era el
  pendiente de la fase 4.

## 2. El formato

| Archivo | Cuándo | Cómo se valida al abrir |
|---|---|---|
| Proyecto v2 | Completo y válido | Entero, con `planta.modelo.abrir`: lote simple, elementos dentro y sin superponerse, grupos que casan con sus columnas |
| Borrador v2 (`borrador: true`, `faltantes`, `problemas`) | Falta algún dato, o algo no casa | Como borrador (`ArchivoBorrador` en `api/proyecto_planta.py`): cada elemento con el `Elemento` de la planta, unidades con su contrato, y vacíos solo donde el proyectista aún no dio el dato. Lo que falta se vuelve a contar, por si el archivo se editó a mano |
| v1 de una cimentación | Archivos anteriores | Se abre en el diseño individual; convertido, con `migrar_v1` |

**El archivo no lleva resultados.** Al abrirlo se vuelve a diseñar con el motor de ese momento,
y un archivo viejo nunca muestra números de otra versión.

**Lo que falta, para el programa:** el límite del lote, qa, γ, Df, f'c y fy (el tipo de suelo y
la zona solo informan). Una columna fuera del lote o dos superpuestas no son datos que falten:
son **problemas** del proyecto, y también dejan el archivo como borrador.

**El modelo del proyecto no cambia.** El borrador se define en la API de la sesión principal y
reutiliza las piezas de la planta. Anotado en la coordinación.

## 3. Rutas (`api/proyecto_planta.py`)

| Ruta | Qué hace |
|---|---|
| `POST /api/proyecto-planta/archivo/preparar` | El contenido a guardar: v2 o borrador, con `faltantes` y `problemas`. Nunca rechaza un proyecto por estar a medias; sí uno con un elemento imposible (una sección en L sin alas) |
| `POST /api/proyecto-planta/archivo/abrir` | v2, borrador o v1 convertido. 422 con el motivo si no es un proyecto |
| `POST /api/proyecto-planta/archivo/unidades` | Completo: `planta.unidades.reescribir` (regenera las peticiones). A medias: la misma conversión con los mismos mapas auditados, sin regenerar; las peticiones se regeneran al diseñar |

## 4. Pruebas

| Suite | Qué cubre |
|---|---|
| `tests/test_archivo_proyecto_planta.py` (8) | Completo de ida y vuelta; a medias como borrador con lo que falta; completo con un elemento fuera del lote, que no se pierde; borrador editado a mano; v1 convertido; rechazos; cambio de unidades completo y a medias, con los vacíos intactos. Una mutación (no exigir fy) se detecta |
| `ui/src/lib/archivoPlanta.test.ts` (5) | Ida y vuelta sin pérdida; abrir reemplaza; cambios sin guardar; nombre del archivo; recientes |
| `ui/e2e/archivo_planta.e2e.ts` | Con los archivos que descarga el navegador: borrador, completarlo fuera del programa, abrirlo, guardarlo completo, recientes en Inicio y convertir un diseño individual. Sin errores de consola |

Comprobado en el navegador, también en el teléfono: la cabecera cabe a 375 px, con «Guardar» y
«Abrir» cortos.

## 5. Pendiente

- **El registro de cambios del archivo** (quién y cuándo). Hoy está la fecha de guardado y el
  registro de propuestas del agente.
- **La columna en el origen al convertir un v1:** un v1 no tiene planta. El proyectista dibuja
  el lote y mueve la columna a su sitio.
