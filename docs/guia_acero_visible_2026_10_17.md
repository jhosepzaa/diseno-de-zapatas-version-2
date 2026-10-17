# Cómo ver propuestas y detalle de acero en CIMA

Versión local del 17-10-2026. Abra la instancia actualizada, recargue y calcule un proyecto. Las propuestas geométricas se mantienen separadas de los resultados de diseño.

## Parrillas de cimentaciones

1. Calcule aislada, combinada o conectada con sus datos.
2. Pulse **Propuestas y detalle de acero** en el visor, o abra la pestaña **Acero** y amplíe el dock con **Completo**.
3. Seleccione explícitamente la alternativa del proyecto calculado. El programa conserva su id y estado; no toma otra en silencio.
4. En combinada declare el orden de la parrilla inferior. Sin declararlo, esa parrilla no recibe una cota ficticia; los grupos con datos suficientes permanecen visibles.
5. Pulse **Generar propuesta de acero**. Consulte cantidad/diámetro, separación nominal del cálculo frente a separación física propuesta, longitudes por eje y diferencia de d.
6. Cambie entre **Planta XY**, **Alzado XZ**, **Corte YZ** y **Acero 3D**. En 3D puede orbitar, usar vistas predefinidas y exportar el modelo. Las casillas permiten aislar grupos.
7. Si el motor ofrece opciones comerciales para una dirección, el selector usa su clave real. La vista cambia a esa opción; el resultado estructural histórico no cambia ni se revalida automáticamente.
8. En una franja combinada de borde que no cabe, lea el intervalo geométrico. Puede declarar otro centro numéricamente o aceptar **Declarar centro propuesto por cabida** y volver a generar. Es una declaración de disposición: requiere revisar resistencia/desarrollo con esa posición; no mueve la columna ni cambia la franja analítica del cálculo.
9. Abra **Trayectorias y medidas por barra** para consultar coordenadas, longitudes y terminaciones. **Descargar vista SVG**, **Descargar propuesta y origen** y **Memoria de la propuesta** conservan el detalle calculado.

Si cambia datos o selección después, la vista y memoria siguen mostrando la propuesta anterior, identificada con un aviso. Genere de nuevo para actualizarla. La sesión permanece al cambiar pestañas; conserve la descarga antes de recargar/cerrar.

## Anclajes C3 y sección comercial C4

1. Abra **C3 / C4**. Declare el detalle real o utilice un ejemplo claramente sintético para conocer la herramienta.
2. C3 local ofrece ejemplos de ganchos de 90° y 180°. Cada lado distingue la cimentación y el elemento soportado; para asociarlo a un proyecto, use el modo de asociación y la selección del servidor.
3. Pulse **Verificar detalle** y después **Ver disposición y anclajes**. Se muestran proyecciones y 3D de los datos calculados, junto con los resultados de los mecanismos.
4. Para la viga, declare barras comerciales, recubrimientos, agregado, estribos y acciones en C4. Si su geometría no es válida, no aparecerá una jaula dibujable. Si es válida, se dibujan los longitudinales sobre el vano libre declarado.
5. **Memoria gráfica del acero** abre las tres proyecciones de la misma petición verificada. Si editó después, la memoria conserva los datos calculados anteriores.

## Cómo interpretar el alcance

- La separación nominal histórica puede no caber con el n y el recubrimiento. La propuesta A aprobada conserva cantidad y diámetro y publica el espaciamiento físico separado. No es una corrección silenciosa del cálculo.
- Se dibujan solo los grupos cuya geometría puede representarse. Un grupo no dibujado incluye explicación; null significa desconocido, no cero.
- El estado visible pertenece al cálculo de origen. Una propuesta geométrica no acredita conformidad ni es un plano listo para construcción.
- Parrillas: ganchos declarados sin dimensiones de extremo no se inventan ni se incluyen en sus longitudes. C3 representa anclajes de transmisión, no sustituye los ganchos de la parrilla.
- C3: una recta representa la longitud disponible declarada; confirmar longitud colocada. Los dos lados no son automáticamente dos barras de fabricación.
- C4: los longitudinales terminan en las caras del vano y no acreditan anclaje en apoyos. Sin cierre/codos/posiciones de extremos no se dibujan estribos inventados ni se atribuye una cantidad ficticia.
- Longitudes por eje y sumas parciales no son metrados completos de fabricación: quedan fuera dobleces no representados, empalmes, desperdicio y elementos todavía sin geometría.
- C3/C4 conservan pendientes de anclaje, confinamiento, continuidad y demás límites aplicables. Las propuestas nuevas requieren revisar sus d y verificaciones resistentes antes de usarlas como detalle definitivo.
