# Fase 14: propuesta de toda la cimentación · 2026-11-13

Entrega de planta **5533952**, en `claude/agente`, recibida la sesión principal hasta `711662c`
mediante el merge `7c0fae5`. Se conservan `a296c1a` y `a9b0e22`: paños entre
caras, columnas al ras del lindero, `CLAVE_APOYO` y traslado de los momentos.

## Uso

En **03 Cimentaciones**, pulsar **Proponer toda la cimentación**. El cálculo empieza
con las plantillas y declaraciones del proyecto; no usa el chat ni Anthropic.
Muestra progreso, huellas y vigas, estado real del motor y del conjunto, regla de
cada grupo, supuestos autorizados, pendientes y elementos sin propuesta.

**Aplicar como grupos pendientes** incorpora los grupos nuevos. No aprueba ninguno,
no reemplaza grupos activos y no sustituye la alternativa elegida de un grupo existente.
Guardar el proyecto conserva miembros, petición efectiva, regla y justificación.
**Descartar** deja el proyecto intacto; una llamada al motor ya iniciada termina antes
de que la tarea se detenga entre evaluaciones. Cambiar el proyecto invalida la propuesta.

Si la importación procede de EDB, abrir **Preparar muros y apoyos de una importación EDB**:

1. Leer el modelo y revisar CM, CV, SX y SY. La selección no confirma por sí sola que
   un modo aislado tenga la magnitud final del sismo de diseño.
2. Declarar cuáles placas rectangulares son muros de albañilería y su confinamiento.
   El programa no deduce el material del nombre del pier. Las barras/terminaciones
   explícitas se conservan; se revisan en 02 Columnas y Placas.
3. Revisar apoyos sin elemento y marcar los que deben entrar sin sección. En la lectura
   archivada de Proyecto final.EDB, la escalera corresponde al apoyo **216**.
4. Previsualizar y, si una columna pertenece a varias líneas, declarar su pertenencia
   y actualizar la vista previa. No se elige una línea por ser más larga o más próxima.
5. Guardar declaraciones y nudos en el proyecto y volver a calcular la propuesta total.
   La preparación requiere retirar previamente los grupos activos: cambia la representación.

La lectura nodal original queda en SI en el registro del proyecto. Las corridas recuperan
sus apoyos una sola vez, incluyendo las columnas físicas, y no suman además las cargas
agregadas de los paños. Una edición posterior de geometría o cargas impide reutilizar
silenciosamente el archivo nodal. Cambiar unidades o declarar barras no lo invalida.
El contexto del agente recibe un resumen del archivo, sin retransmitir cientos de kB
de nudos en cada consulta; el detalle se conserva en el proyecto.

## Reglas y alcance

- T1: aislada para columna interior, con la primera alternativa del motor que cabe.
- R1: vecindad; comparación local de dos aisladas frente a su combinada, usando la
  contención/interferencia existentes y el orden del motor: volumen, acero y desempate.
  La selección por parejas es secuencial; no es una búsqueda exhaustiva de agrupaciones.
- T3: columnas y muros del lindero, con el doble lindero de corridas armadas disponible.
  Se reserva completa la línea nodal antes de evaluar aisladas para no partir sus cargas.
- T4: líneas de muros interiores completas, con corrida armada.
- Lo que falta o no se puede representar queda **sin propuesta**, con motivo.

El conjunto aplica contención e interferencias mediante las herramientas existentes.
Los apoyos con varios propietarios se informan y bloquean una conformidad global.
Un archivo EDB sin preparar no acredita que sus nudos sin elemento estén cubiertos.
Los totales completos solo aparecen si hay alternativa para todos los elementos y no
quedan apoyos pendientes; en otro caso se rotulan cantidades parciales.

El motor mantiene su estado y su rótulo. Los pendientes de sus trazas usan la tabla
común `api/pendientes.py`. NO VERIFICADO, una interferencia rechazada o un elemento
sin propuesta impiden presentar el conjunto como CONFORME. Ordenar no aprueba.

**E1/E2 no implementadas en el motor al recibir el encargo.** La alternativa actual de
corridas armadas no reproduce la solución de SAFE. Está preparada la detección de
ejes de columnas alineadas y de paños físicos de muro entre caras. La separación de
tramos frente a futuras huellas de zapatas y su derivación al motor esperan la geometría
y el contrato definitivo. No se inventaron DTO ni rutas para el eje de zapatas conectadas
o para el concreto ciclópeo/simple. Siguen pendientes de la sesión principal, junto con
el peso EXPLÍCITO y la búsqueda del peralte en ejes vía.

## Contratos aditivos y archivos compartidos

- `POST /api/planta/proponer-todo`: `{proyecto}` → propuesta determinista.
- `POST /api/planta/proponer-todo/aplicar`: `{proyecto, propuesta_id, aceptar:true}`.
  Usa la propuesta conservada en el servidor; comprueba la revisión del proyecto.
- `POST /api/planta/proponer-todo/tareas`: cálculo secuencial con progreso.
- `GET` y `DELETE /api/planta/proponer-todo/tareas/{id}`: consultar o descartar.
- `POST /api/planta/etabs/preparar-planta`: vista de declaraciones y archivo nodal.

Las magnitudes de salida de propuesta son SI: huellas/lote en m, volumen en m³, acero
en kg; los recuentos e índices son adimensionales. La petición efectiva conserva las
unidades declaradas del proyecto, como los contratos actuales. Las conversiones usan
el registro del motor. No se añadieron factores de conversión.

`api/server.py` solo monta el router nuevo. `ProyectoCimentaciones.tsx` solo importa
y monta el componente propio. `planta/modelo.py` admite la procedencia T1/T3/T4 en
el grupo, además de R1/R2/R3. Sin cambios en `engine/`, los DTO existentes o los baselines.

## Validación

Los resultados finales y commits se registran en
`docs/coordinacion_claude_codex_agente.md`. No se han usado credenciales ni llamadas
pagadas. La prueba de navegador usa una columna de ensayo y rangos manuales estrechos;
la reconstrucción del edificio usa las lecturas reales archivadas, no una cimentación
del edificio declarada conforme.

Comprobaciones focales finales: 24 pruebas aprobadas de propuesta, EDB y conocimiento del agente.
Se reconstruyeron independientemente P, Mx y My de cada línea desde los 71 nudos fuente,
además de la resultante global, conservando los signos y los brazos reales. Hay cinco
líneas con 26, 26, 4, 4 y 4 apoyos; las columnas restantes y la escalera completan el edificio.
El archivo EDB conserva la geometría de main y funciona también tras cambiar a cm/tonf.
La prueba de cobertura total usa el edificio de 38 elementos de F2K y el preparado del
EDB; en esas dos pruebas se sustituye el barrido para comprobar cobertura, no ingeniería.
El motor real se ejerce con aisladas, comparación R1 e interferencias de una planta pequeña.

Seis mutaciones en memoria detectadas por sus pruebas, sin editar fuentes en disco:
omitir un nudo (25/25/3/3/3 en vez de 26/26/4/4/4), eliminar el traslado de momentos
(diferencia de 28,411825 kN·m en la primera línea), reenviar el archivo nodal al agente,
omitir la protección de revisión, generar un ID aleatorio en cada cálculo y aprobar
automáticamente un grupo con una fecha válida (la prueba detecta aprobado en vez de pendiente).

La interfaz pasó 212 pruebas de Vitest con un solo proceso, lint y build. Se revisó la
captura del plano y el recorrido con navegador real: calcular, ver una huella, aplicar
pendiente, descargar el JSON y reabrir conservando pendiente y regla T1. La batería
Python completa pasó 3408 pruebas, con 4 omitidas, en 1328,90 s; incluye los congelamientos.
La focal posterior de 24 pruebas valida también el rechazo 422 sin lote y los rótulos
legibles de los supuestos. No se modificaron ecuaciones, criterios o datos de ingeniería
tras la batería completa. Repetición final del navegador aprobada (1 prueba, 58,7 s),
con capturas claro/oscuro revisadas y sin POST al agente. Se ajustó el contraste de las
huellas en oscuro sin cambiar su estado o geometría.

Sondeo adicional con el proyecto F2K importado, motor real y rangos de ensayo de una
geometría por búsqueda: 38 elementos y 71 fuentes conservados; 1 aislada propuesta,
37 elementos sin propuesta, estado NO VERIFICADA. No es el diseño del edificio.
26 miembros del doble lindero esperan el modo de peso propio de los ejes vía; 6 miembros
esperan recubrimiento superior en sus plantillas; 3 quedan en una línea de lindero sin
sistema representable; la escalera requiere agrupación declarada y una columna no pasó
la geometría ensayada. No se completaron declaraciones para forzar un resultado favorable.
El archivo original del proyecto se comprobó intacto.
