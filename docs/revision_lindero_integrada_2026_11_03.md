# Revisión del lindero en el programa · 2026-11-03

## Adaptación al flujo integrado de F11

Esta revisión se conserva en **01 Terreno** al incorporar el `main` aprobado `a4b464e`.
Se adapta al borrador único (`materiales` y `resto`); ya no depende de la antigua pantalla
«04 Proyecto completo». `revision_lindero` se propaga al abrir, guardar y convertir unidades,
tanto en proyectos completos como en archivos de trabajo incompletos. Fuente y traza
archivadas siguen en SI; los vértices aplicados siguen la unidad del proyecto.

La API de archivo recibe un campo opcional de revisión ya definido por el proyecto.
No se crean datos del suelo para permitir guardar el contorno. La conversión de unidades
bloquea las acciones de revisión y una respuesta antigua no sustituye una edición posterior.
Validación de esta adaptación: `cierre_f11_agente_2026_11_03.md`. Los resultados del
apartado «Validación» inferior corresponden a la entrega original y se conservan como historial.

Petición del proyectista: iniciar la integración de la revisión del lindero y precisar los
datos necesarios. Para esta entrega ya se dispone del DWG, declaración de metros, alcance
de propiedad, tramo I2–P3 y superposición de trabajo aprobados. No se necesitan datos del
suelo ni una clave de IA para revisar y aplicar el contorno al borrador.

## Uso

1. Abrir **01 Terreno → Revisar lindero**.
2. Seleccionar [Juliaca-lindero-revisado.lindero.json](../proyectos/Juliaca-lindero-revisado.lindero.json).
3. Revisar el contorno propuesto, el actual, las fuentes, confirmaciones y pendientes.
4. Pulsar **Aceptar y aplicar lindero** para incorporarlo al dibujo y registrar la acción.
   Volver al editor sin aceptar conserva el contorno anterior.
5. Guardar el archivo v2 desde el flujo habitual cuando los datos del proyecto estén
   completos. Mientras tanto, el borrador y su revisión se conservan en el navegador.

El contorno propuesto aparece verde, el actual gris discontinuo, los elementos actuales
azules y las referencias documentales naranjas. Las referencias pueden ocultarse y no
se importan como columnas, placas, cargas ni grupos. Se conservan las discrepancias
aplazadas por el proyectista. No se evalúan cimentaciones a partir de estas secciones.

## Contratos y trazabilidad

Se añade el documento estricto `zapata-lindero`, versión 1, con coordenadas CAD en metros,
fuente y SHA-256 de CAD/ETABS, fecha de preparación, identificador y handle por vértice,
traslación ETABS→CAD, confirmaciones, pendientes y referencias gráficas opcionales. En esta
entrega solo se admite la traslación declarada, con giro cero y escala uno. Un campo de
giro o escala adicional, otra unidad o un contorno autointersectado se rechazan con 422.
La fuente y su hash se archivan como procedencia; estas rutas no reabren los archivos
originales para comprobar si han cambiado.

Rutas manuales aditivas en `api/planta_proyecto.py`:

- `POST /api/planta/lindero/vista-previa`: documento, lote actual, elementos y unidades.
  No requiere el proyecto completo ni datos geotécnicos.
- `POST /api/planta/lindero/aplicar`: mismos datos y `aceptar: true` obligatorio. Recalcula
  y devuelve un parche de lote/revisión y una entrada de registro; no persiste una sesión,
  no importa elementos ni modifica suelo, materiales o grupos.

Campo opcional aditivo `Proyecto.revision_lindero`: documento original, fecha de aplicación,
autor, vértices aplicados y trazas. El archivo v2 conserva la última revisión; el registro
de decisiones conserva la acción y procedencia de cada aplicación. Las trazas de traslación
y contención de las secciones actuales usan `CalculationTraceEntry`, ámbito `proyecto`,
ecuación, sustitución SI, resultado/unidad, estado, hipótesis y referencia. Los PASS de
estas trazas solo describen su comprobación geométrica, no conformidad de cimentaciones.

Al cambiar las unidades, los vértices aplicados se convierten junto al lote con el registro
único del motor. Documento fuente y trazas permanecen en SI, clasificados como exentos en
`api/unit_fields.py`. Todos los campos numéricos quedan auditados. El servidor decide la
contención; la interfaz dibuja la geometría y presenta los resultados.

Una edición posterior conserva la revisión archivada y muestra que el contorno actual es
distinto. No se prolonga su aprobación a la geometría editada. Deshacer restaura ambos
dentro del historial habitual. Antes de aplicar se comprueba que la vista corresponde al
borrador actual; una respuesta tardía no reemplaza cambios posteriores. Aplicar a un
borrador no exime la validación completa C0 al guardar el proyecto.

El agente puede leer la revisión y su vigencia documental mediante `leer_proyecto`.
`revision_lindero*` queda prohibido en sus cambios propuestos: la procedencia se crea con
la operación manual. No se amplía el catálogo de herramientas del agente.

## Validación

- Suite de planta y ETABS: **181 aprobadas, 1 omitida**.
- Suite focalizada de revisión, unidades, agente y auditoría API: **80 aprobadas**; incluye
  casos que también están en la suite anterior. Tras añadir las trazas de secciones, las
  **13 pruebas finales de revisión y clasificación de unidades** vuelven a pasar.
- Agente y auditoría de campos de API tras precisar la guía de vigencia documental:
  **67 aprobadas**, sin proveedor real.
- Vitest completo: **175 aprobadas**, incluidos cinco casos nuevos de interacción.
- TypeScript, ESLint de los archivos de interfaz modificados y build aprobados.
- Dos recorridos de navegador con API real, sin activar el agente: cancelación/aplicación,
  archivo y edición posterior; preparación sin suelo y sin importar referencias.
- Cuatro mutaciones detectadas: signo incorrecto de traslación; campo de unidad sin
  clasificar; pérdida de la revisión al guardar; aplicación de una respuesta antigua en
  la interfaz. Las mutaciones no se guardan en el código de trabajo.

La reconstrucción manual de prueba usa un rectángulo CAD de (10,20) a (30,35) y traslación
(10,20): resultado (0,0) a (20,15), área 300 m² y perímetro 70 m. La misma salida en cm es
(0,0) a (2000,1500). El paquete de Juliaca reproduce exactamente los once vértices ya
aprobados y las 29 referencias representables del documento anterior.

El navegador guarda una fixture de prueba con datos de Aragón; esos datos no se presentan
como EMS de Juliaca. Las capturas y archivos de prueba quedan en `ui/e2e/salida/`, ignorado.
El servidor de prueba sirve API real y `ui/dist` en 127.0.0.1:8025. Reproducción de los dos
recorridos, con esos servicios disponibles:

```powershell
$env:E2E_BASE_URL='http://127.0.0.1:8025'
$env:E2E_CHANNEL='chrome'
npx playwright test e2e/lindero_revision.e2e.ts
```

## Alcance pendiente

La lectura directa de DWG y selección de entidades dentro de AutoCAD 2027 siguen pendientes.
Esta entrega importa la revisión previamente preparada; no es un lector CAD general. También
siguen pendientes las discrepancias CAD–ETABS aplazadas, placas/columnas de borde y C2/C6/P3,
los datos y decisiones necesarios para diseñar el edificio y C4 con Claude real.

No se modifican `engine/`, DTOs de diseño ni baselines. La batería Python completa con freeze
sigue siendo requisito antes de integrar en main; esta entrega queda en la rama de planta.
