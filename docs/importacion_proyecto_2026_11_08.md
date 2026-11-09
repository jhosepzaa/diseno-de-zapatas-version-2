# Integración e importación del edificio dual · 2026-11-08

Implementación: **22d071a**, rama `claude/agente`. Entrega local, sin push.

Se recibe `main` hasta **8fee863**, mediante el merge local **861d6c9**, en `claude/agente`.
La copia del motor siguió avanzando en paralelo; esta entrega queda fijada a esos contratos,
sin tomar archivos sin commit ni modificar sus ecuaciones. La integración en main y el
baseline de proyecto ya habían sido aprobados y ejecutados por la sesión principal.

## Decisiones del proyectista de esta entrega

1. Autoriza el merge local de la entrega del motor.
2. Autoriza representar la albañilería como **paños entre caras de columnas**, conservando
   la línea de origen y asignando cada reacción una vez.
3. Autoriza trasladar las acciones a los centros físicos del CAD **conservando la resultante
   global**, usando la función existente. No se agrega otra excentricidad de inserción.
4. Autoriza los cambios mecánicos de presentación en `ui/src/lib/elementos.ts` y
   `ui/src/components/ColumnasPlacas.tsx`: tipos, rótulos, dibujo y declaración de confinamiento.

Estas autorizaciones se recibieron expresamente en este chat. No autorizan regenerar
congelamientos, cambiar ecuaciones ni aprobar automáticamente una cimentación.

## Resultado de la importación

Archivo abrible: `proyectos/Edificio-4-niveles/proyecto-importado.zapata.json`.
Configuración geométrica revisable: `geometria-importacion.json` en la misma carpeta.
Se conserva el proyecto preparado anterior como entrada sin estructura importada.
Esta entrega se usa desde la copia `D:/zapata-codex`; la integración posterior en main
corresponde a la sesión principal.

| Contenido | Cantidad |
|---|---:|
| Columnas rectangulares/cuadradas | 24 |
| Paños de albañilería entre columnas | 13 |
| Apoyo sin sección, escalera 125 | 1 |
| Elementos en el proyecto | **38** |
| Nudos fuente asignados una vez por caso | **71** |
| Vectores CM/CV/SX/SY conservados | **284** |
| Líneas originales de muro conservadas | **5** |

C3 se importa como 25×25 cm por la decisión anterior. Las barras supuestas específicas del
caso se conservan como SUPUESTO: 5/8 con gancho para columnas de pórtico y 1/2 para las de
confinamiento. Los paños no reciben SIN_REFUERZO automáticamente: requieren confirmar su
confinamiento o declarar su refuerzo. El apoyo 125 no tiene sección, barra ni gancho.

La geometría conserva la procedencia AutoCAD **2027**, con handles, hashes y correspondencias
revisables. Los centros se toman de los contornos de la planta de 24 columnas y se relacionan
con los ejes del plano ya alineado. La propuesta usa correspondencias únicas y explícitas;
no reasigna cargas al vecino más cercano silenciosamente. Los ejes laterales de muro se
leen entre caras CAD; el espesor estructural se conserva del F2K.

Se comprueba que los 38 elementos caben en el lote y no se superponen. Se conserva íntegra
la lectura original en el registro del proyecto, junto con configuración SI y trazas.
No se crean grupos ni se afirma que el edificio esté diseñado.

## Cargas y referencia

Una implementación existente, `etabs/asignacion.py::trasladar`, lleva cada conjunto de nudos
al centro del elemento. Las 20 comprobaciones de conservación contrastan las cinco
componentes en los cuatro casos respecto del origen global.

Reconstrucción independiente del apoyo 56, CM:

```
P = 138,1006 kN
Mx en X=0 = 15,86101 kN·m
X del centro CAD = 0,15 m
Mx en el centro CAD = 15,86101 + 138,1006(0 − 0,15) = −4,85408 kN·m
Resultante global: Mx_centro + P·0,15 = 15,86101 kN·m
```

Se mantienen las convenciones confirmadas de F2K y Excel. SXDISEÑO/SYDISEÑO siguen siendo
los vectores finales con signos y escalamiento declarados; SERVICIO solo contrasta CM+CV.
No se vuelve a evaluar CQC ni se aplican factores nuevos.

La MZ omitida en 835/CM permanece **None/desconocida**. El traslado existente de las cinco
componentes no calcula torsión: su salida de torsión no se publica como un valor calculado.
Los originales y su NO VERIFICADO permanecen en la lectura archivada. Todas las conversiones
proceden del registro de unidades; la importación no redondea las cargas para presentación.
Se acredita conservación de las cinco componentes que admite el motor; no se afirma una
verificación de torsión ni equilibrio completo de las seis componentes.

## Recorrido en el programa

1. Abrir el proyecto preparado o el proyecto importado.
2. En **01 Terreno → Revisar lindero → Revisar F2K y Excel**, cargar las rutas y casos.
3. Leer las fuentes, cargar la geometría revisada y pulsar **Previsualizar importación**.
4. Revisar nuevos/actualizados/conflictos, posiciones, secciones, nudos y trazas.
5. **Aceptar importación al proyecto**. La pestaña 02 presenta muros y apoyo sin sección con
   sus nombres reales; el apoyo se dibuja como punto y no permite inventarle dimensiones.
6. Guardar y reabrir: estructura, origen de cargas, lectura fuente y registro se conservan.

La API relee y verifica las fuentes al aplicar, exige aceptación literal y revisiones vigentes.
Si cambian el proyecto, los archivos o la configuración, se exige otra vista previa.
Una actualización conserva los identificadores renombrados por su clave de fuente y las
barras declaradas. Solo devuelve a pendiente los grupos cuyos datos de ingeniería cambiaron.
Los identificadores ajenos a la importación se informan como conflicto; no se sobrescriben.

## Agente

Se mantienen las ocho herramientas. `leer_etabs` acepta un archivo JSON de geometría declarada
y prepara la vista A… sin escribir. `proponer/importar_archivos` genera una tarjeta con la vista
concreta; Rechazar no aplica, y Aceptar relee fuentes y comprueba revisiones. El modelo no recibe
una herramienta que escriba números geométricos ni genera la configuración por su cuenta.

El conocimiento se actualiza al motor recibido: muro de albañilería y apoyo sin sección ya
disponibles; acero superior implementado; gancho superior independiente y nunca supuesto.
Confinamiento solo por declaración del proyectista. Las pruebas son locales, sin proveedor real.

## Validación y límites

Resultados finales y hashes: `docs/datos/validacion_integracion_importacion_2026_11_08.json`.
Conservación y fuentes del caso: `docs/datos/importacion_4niveles_2026_11_08.json`.

| Comprobación | Resultado |
|---|---|
| Python completa, incluidos freeze | **3121 aprobadas, 4 omitidas, 0 fallos** |
| Planta/ETABS/agente + auditoría de unidades, revisión final | **337 aprobadas, 1 omitida** |
| Vitest | **195 aprobadas**, 34 archivos |
| Tipos, lint y build | Aprobados; permanece el aviso de tamaño de bundles |
| Navegador | **8 recorridos aprobados**, más comprobación final del importador con servidor recargado |
| Mutaciones en memoria | **5 detectadas** |
| Fuentes originales y archivos de motor/API/freeze | Hashes íntegros; iguales al corte recibido |

El servidor de la comprobación final se inicia y detiene dentro de un bloque try/finally;
no se deja un servicio de pruebas persistente.

Se actualizan cuatro expectativas antiguas que esperaban NO VERIFICADA por anclaje sin datos,
cuando ahora la barra supuesta aprobada sí verifica el anclaje. No se cambia el estado que
entrega el motor. El proyecto incompleto continúa NO VERIFICADA aunque un grupo sea CONFORME.
No se edita ni regenera ningún baseline.

Cinco mutaciones deliberadas, solo en memoria: referencia de momentos incorrecta, asignación
duplicada de nudos, revisión obsoleta aceptada, aplicar al rechazar y pérdida de MZ desconocida.
Se reproducen con `python -B tests/planta/mutaciones_importacion.py <mutación>`, usando
`referencia`, `duplicar`, `revision`, `rechazar` y `mz`.

La validación previa en la copia activa del motor coincidió con un cambio de rama durante la
ejecución: cuatro expectativas antiguas y dos pruebas de inspección de código fallaron.
Las dos de inspección pasan en la copia estable recibida. El resultado que cierra esta entrega
es la batería de nuestra copia, no aquella ejecución sobre archivos que estaban cambiando.

## Siguiente paso

Recibir y validar la entrega de **corrida armada** anunciada después del commit aquí fijado,
adaptar la derivación de grupos a su contrato y recuperar los nudos originales desde la lectura
archivada. Después se podrá probar el diseño de líneas y muros cortos con rangos manuales,
contención, interferencias y memoria. El doble lindero sigue sujeto a la entrega del motor.

El registro común ya recibe los avances de la otra sesión. No se diseña una sustitución para
la corrida ni el doble lindero mientras su contrato no esté integrado y validado.
La clave de Anthropic se configura localmente al probar el proveedor; esta importación
manual y las pruebas de herramientas no dependen de ella.
