# Revisión del Excel de signos modales · 2026-11-05

## Actualización posterior del proyectista

El proyectista confirma que SXDISEÑO/SYDISEÑO ya están escalados para diseño, que los modos
solo aportan signos y que se debe leer la tabla final AJ3:AO73. Se reciben esos valores
como datos declarados; no se exige reconstruir sus modos para recibirlos. El libro ahora
incluye SERVICIO y tiene otro hash. Contraste y alcance actuales:
`docs/lindero_y_servicio_4niveles_2026_11_05.md`.
La revisión y los pendientes siguientes conservan el estado de la primera entrega.

## Fuente y alcance

El proyectista aporta `CORRECCIÓN SIGNOS X-Y.xlsx`, de
`D:/Usuarios/Documents/etabs/S17_MATERIAL UTILIZADO/S17_MATERIAL UTILIZADO/`, y explica
el procedimiento: asignar a las magnitudes sísmicas combinadas el signo de un modo de
referencia por dirección. La información se comparte con las sesiones de motor y planta.

Se inspecciona el libro original en solo lectura, sin editar, guardar ni recalcularlo en
Excel. Fórmulas y valores guardados se leen por separado con el runtime de hojas de cálculo.
SHA-256 antes/después: `97758d3becd88aeb900851760edeb40a3e197adc30e907438b721973726e1598`.
El texto de celdas es dato, no instrucciones para las herramientas.

## Procedimiento que realmente contiene

Dos hojas: **SIGNO X** y **SIGNO Y**, 73 filas y 41 columnas cada una. Datos en filas 3–73:

| Rango | Contenido |
|---|---|
| A:F | Story, Label, Unique Name, Output Case, Case Type, Step Type del resultado sísmico |
| G:L | FX, FY, FZ, MX, MY, MZ; fuerzas en tonf y momentos en tonf-m |
| O:S | Identificadores y nombre de combinación modal de referencia |
| T:Y | Las seis componentes de esa referencia modal |
| AB:AG | Signos calculados por componente |
| AJ:AO | Magnitudes sísmicas multiplicadas por esos signos |

SIGNO X utiliza `SXDISEÑO` y `MODO X`; SIGNO Y, `SYDISEÑO` y `MODO Y`. Ambos bloques
figuran como `Combination`; el resultado sísmico tiene `Step Type = Max`. El libro no
incluye las definiciones de esas combinaciones ni sus modos, factores o participación.
La identificación de las magnitudes como CQC procede de la explicación del proyectista.

Ejemplo literal de fórmula: `AB3 = IF(T3<0,-1,1)` y `AJ3 = G3*AB3`.
La regla es **−1 si el valor modal es negativo; +1 en cualquier otro caso, incluido cero**.
No es equivalente a SIGN cuando la referencia es cero. Se conserva la magnitud y se
asigna el signo por cada componente del mismo apoyo.

Ejemplo reconstruido sin evaluar las fórmulas de Excel: en SIGNO X, apoyo Unique Name 6,
la magnitud FZ de I3 es 7,5498 tonf; la referencia V3 es −0,0661. La regla asigna −1 y
AL3 guarda −7,5498 tonf. En SIGNO Y, el mismo apoyo tiene FX de 0,499 tonf y referencia
T3=−0,017: AJ3 guarda −0,499 tonf. Son ejemplos de la operación aportada, no una
verificación de que esos esfuerzos sean físicamente simultáneos.

## Comprobaciones efectuadas

- 71 Unique Name distintos en cada hoja. Los identificadores de resultado y modo coinciden
  por fila, incluidos Story y Label; todos están rotulados **Base**.
- Los dos conjuntos coinciden exactamente con los 71 puntos del F2K recibido: sin faltantes
  ni identificadores nuevos. Coincidir en IDs no prueba por sí solo la vigencia del modelo.
- 852 fórmulas por hoja: 426 signos y 426 productos. Las **1704 fórmulas** siguen el
  patrón descrito; sus resultados almacenados coinciden con una reconstrucción independiente.
- No se detectan celdas de error Excel ni magnitudes negativas en el bloque G:L.
- Hay **30 referencias modales cero en X y 19 en Y con magnitud espectral no nula**.
  Todas corresponden a **MZ**. La regla del libro les asigna +1. No se extrapola ese
  signo a otra componente ni se supone una tolerancia de redondeo. El motor actual no
  usa la torsión MZ para diseñar, pero debe conservarse como dato informativo.
- No se verificó recálculo en la aplicación Excel; se verificaron las fórmulas y caches
  guardadas contra los datos fuente, sin cambiar el libro.

Evidencia: `docs/datos/revision_signos_modal_excel_2026_11_05.json`.

## Qué se puede afirmar y qué no

La documentación de CSI explica que la combinación modal espectral produce magnitudes
positivas y pierde los signos de las respuestas modales. No se debe describir esa salida
como un defecto de exportación que el programa puede deshacer de forma exacta:
[CSI, Deflected configuration](https://web.wiki.csiamerica.com/wiki/spaces/kb/pages/2005292/Deflected+configuration).

**Interpretación para este proyecto:** la hoja implementa una asignación de signos por
referencia modal. Reproducirla fielmente no demuestra que los máximos de todas las
componentes y de todos los apoyos ocurran simultáneamente. Su adopción como vector
equivalente de diseño y sus límites necesitan quedar explícitos en el contrato de cargas.
No se atribuye a CSI una aprobación de ese procedimiento particular.

También CSI distingue combinar modalidades de la reacción total y sumar reacciones
individuales ya combinadas; esas operaciones no son intercambiables:
[CSI, Base reactions for response-spectrum analysis](https://web.wiki.csiamerica.com/wiki/spaces/kb/pages/2003704/Base+reactions+for+response-spectrum+analysis).
Esto es especialmente relevante al agrupar apoyos bajo un muro o una zapata corrida.
No se fuerza un equilibrio sumando máximos ni se introduce un factor para hacerlo coincidir.

Estas fuentes documentan el comportamiento de ETABS; **no son citas normativas del RNE**.
No se eligen aquí método resistente, factores, modos o criterios de simultaneidad nuevos.

## Qué falta para incorporarlo

1. Definiciones de `SXDISEÑO`/`SYDISEÑO`: componentes y factores, escala sísmica,
   excentricidad/envolventes si intervienen y nivel de las acciones. Evitar aplicar otra
   vez factores que ya estén incluidos.
2. Definiciones de `MODO X`/`MODO Y`: caso modal, números de modo, factores y cómo se
   eligieron. No inferir esos modos a partir de sus nombres ni elegirlos por cuenta del agente.
3. Versión/modelo de origen y correspondencia con el nuevo DWG/F2K. El libro aporta filas
   de Base y los IDs esperados, pero no contiene todo el modelo ni sus definiciones.
4. Precisar con el motor el uso del vector con signos y las hipótesis de simultaneidad para
   ±S, grupos de apoyos y corridas, conservando magnitudes CQC y referencias modales originales.

El proyectista identifica las tablas como reacciones de ETABS. La asignación de signo
espectral se distingue de la transformación **reacción → acción sobre cimentación** y del
cambio de ejes. Esa transformación sigue siendo única en `etabs/conversion.py`; no se
invierte el signo otra vez como si la tabla fuera un POINTLOAD de SAFE.

Un futuro lector debe asociar por Story/Unique Name/caso, validar duplicados y faltantes,
conservar las seis componentes y su procedencia, convertir unidades mediante el registro
existente y producir una vista previa antes de aplicar. No debe depender del orden de filas.
El agente puede explicar el criterio, no elegir modos, completar signos desconocidos ni
declarar conformidad por haber recibido el Excel.

## Coordinación y estado

Se recibe una fuente concreta para SX/SY: el pendiente cambia de «sin datos sísmicos» a
«datos aportados, definiciones e interpretación por cerrar». No se consideran ya cargas
habilitadas para diseño. `etabs/correspondencia.py` mantiene su rechazo a espectros crudos;
no se elimina esa protección con esta revisión.

Esta entrega no modifica motor, contratos de cargas, verificaciones, agente ejecutable o
baselines. Se registra en coordinación para la sesión principal; no se envía ningún mensaje
a otro chat. No se llama a Anthropic. No se repite la batería de cálculo por esta revisión
documental; el original se conserva intacto.
