# Uso del candidato integrado CIMA

2026-10-16/17. Esta guía complementa los manuales históricos que ofrece Inicio.

1. En la raíz del programa, abra `Abrir programa.bat`. Si necesita compilar la interfaz: entre en `ui`, instale con `npm ci` y ejecute `npm run build` con `NODE_OPTIONS=--max-old-space-size=4096`. Esta entrega se validó con Python 3.14 y Node 24.16; las herramientas actualizadas requieren una versión de Node compatible con Vite 7 y Vitest 4.
2. Elija aislada, combinada o conectada. Declare las condiciones requeridas en Datos o abra un proyecto `.zapata.json`. Los ejemplos se identifican como tales; deben reemplazarse por los datos del proyecto. La viga auxiliar verifica una sección con acciones declaradas.
3. Calcule, compare alternativas y consulte Resultados, Metrados y Traza. Los estados y valores provienen del motor. Una alternativa que sobrevive al barrido puede conservar observaciones o verificaciones pendientes.
4. Abra Memoria desde la alternativa que desea revisar. Se abre una pestaña con el informe de esa petición calculada. Si cambia los datos después, el aviso de desfase recuerda que resultados y memoria siguen correspondiendo al cálculo anterior.
5. En modo por casos puede pedir una propuesta de combinaciones. Vincule los casos explícitamente, revise y confirme antes de incorporarla. La propuesta no completa las combinaciones de servicio ni certifica el proyecto.

## Transmisión y sección comercial

En el dock, abra **C3 / C4** y, si necesita más espacio, elija **Completo**.

- **C3 · Interfaz local:** declare geometría, materiales, superficie, acciones, barras y anclajes a ambos lados. Los ganchos requieren sus dimensiones físicas. Los campos sin declarar se conservan como desconocidos; una lista vacía declara ausencia de elementos.
- **C3 · Asociación al diseño:** calcule primero una cimentación y obtenga su contexto del motor. Seleccione alternativa, elemento y apoyo. Puede copiar su geometría, concreto del apoyo y acciones; revise después los materiales de la columna, altura, recubrimiento y anclajes que aún deba declarar. La asociación se comprueba de nuevo en el servidor. Si cambia el proyecto calculado, obtenga un contexto nuevo.
- **C4 · Sección comercial:** declare sección, materiales, armados superior/inferior, estribos y combinaciones. El resultado sigue siendo de sección: no acredita anclajes, continuidad ni el diseño completo de la viga.

Pulse **Verificar detalle**. Cada mecanismo conserva combinación, estado, demanda/capacidad cuando existen, referencia, hipótesis y pendientes. Puede abrir la memoria de ese detalle o descargar la petición y resultado calculados. Si edita, el resultado previo permanece identificado mediante un aviso; vuelva a verificar para actualizarlo.

Los datos de detalle permanecen durante la sesión, incluso al alternar pestañas, ocultar el dock o volver a Inicio. **Guardar datos de detalle** permite conservarlos en un archivo independiente antes de cerrar o recargar. Al abrir ese archivo no se restaura una asociación implícita: debe obtener y seleccionar de nuevo el contexto del proyecto. El archivo de proyecto actual no incluye automáticamente el detalle C3/C4.

## Límites que debe leer junto con el resultado

C3 local no demuestra conformidad global de la cimentación. El modelo de origen actual representa columnas; no representa automáticamente muros, pedestales ni reparto entre múltiples apoyos. Los momentos generales, condiciones de confinamiento o detalles todavía no verificables conservan el estado pendiente que entrega el motor.

C4 no completa la viga mientras falten anclajes, continuidad u otras verificaciones aplicables. Los metrados se leen del contrato y no son un despiece completo. Cualquier NO VERIFICADO o advertencia conserva su significado; no debe interpretarse como cumplimiento.
