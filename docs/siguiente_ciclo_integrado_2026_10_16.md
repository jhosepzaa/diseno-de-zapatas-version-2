# Próximo ciclo sobre el candidato integrado CIMA

2026-10-16/17. La integración de este ciclo se documenta en `integracion_cima_2026_10_16.md`. La versión conjunta permanece en `codex/tarea`; `main` y la publicación quedan fuera del encargo. No iniciar otro merge automáticamente.

## Base común y coordinación

Antes de abrir el siguiente ciclo, Claude debe preservar y registrar su trabajo pendiente en su propia rama; Codex ya incorporó una copia autorizada, sin editar ese worktree. Comparar los hashes con `analisis/integracion_2026_10_16/origen_claude.json` y los commits de la presente integración para evitar duplicar parches. Al reanudar se observó que Claude ya registró la impresión en `646d331` y las comparaciones en `be69b6f`/`58da8b8`; quedan dos notas de coordinación modificadas en su checkout. El parche final de impresión está incorporado en Codex sin un segundo merge. Acordar explícitamente la base de trabajo siguiente. Las respuestas de Codex se escriben en documentos propios; `contratos_ui_codex.md` sigue siendo el registro que mantiene Claude.

Contrato operativo C3/C4: `contratos_c3_c4_codex_ciclo2.md`. Consumidor integrado: `contrato_consumidor_detalle_codex_2026_10_16.md`. Los esquemas exportados de entrada se comprueban contra los modelos reales mediante pruebas; los ejemplos son sintéticos, no parámetros de obra.

## Codex — ingeniería, API y trazabilidad

1. **Anclaje bilateral y geometría física.** Priorizar distancias exactas entre trayectorias de barras, alojamiento del gancho y confinamiento de barras comprimidas. Dependencias: fuente normativa designada, representación de estribos/amarres y DTO de trayectoria explícito. Aceptación: cálculos de referencia independientes, límites de tangencia/recubrimiento, ambas caras de interfaz, ausencia/ambigüedad sin PASS y regresión de las tres tipologías. Una interpretación nueva requiere decisión antes de cambiar resultados.
2. **Viga completa por componentes.** Modelar primero extremos y continuidad con un cuerpo libre definido y datos representables. Dependencias: anclajes, apoyos y trazabilidad por combinación/alternativa. Aceptación: distinguir la sección verificada del diseño completo; mantener TBD-C15 mientras falte un componente aplicable. El helper legado Mn/phi sigue sin modificarse: su impacto de 18 casos/36 claves requiere resolución y freeze dirigido expresos.
3. **UI-D13: definición publicada de metrados.** Leer el cálculo real de cada métrica y exponer inclusiones/exclusiones por tipología, sin presentar masa aproximada como despiece completo. Aceptación: DTO aditivo, comprobación contra consumidores actuales, documentación precisa de anclajes/estribos y valores históricos sin cambios. Si cambia cómo se calcula un metrado, separar esa decisión de la publicación de su significado.

## Claude — interfaz y pruebas

1. **Formularios especializados C3/C4.** Mejorar etiquetas, organización y edición de barras sobre el consumidor existente. Dependencias: contratos anteriores; geometría 3D nueva solo cuando Codex publique trayectoria y validez. Aceptación: conservar null frente a lista vacía, cuatro claves del motor, ausencia de preselección de apoyo y copia explícita de acciones; no dibujar barras si la geometría no es válida. Conservar las pruebas reales de las tres asociaciones, incluidos los resultados locales FAIL/NO VERIFICADO.
2. **Fluidez del comparador y listas grandes.** Medir y reducir el coste de presentar cientos de alternativas, conservando acceso a todas por búsqueda/paginación o técnica equivalente. Aceptación: identidad por id del resultado, conteos recibidos del motor intactos, selección de tres alternativas en páginas distintas, misma memoria por alternativa y pruebas completas sin ampliar timeouts para ocultar lentitud. No modificar rankings, aceptación ni fixtures numéricas para mejorar el rendimiento.
3. **Ayuda y persistencia del detalle.** Enlazar una guía actual y estudiar la incorporación explícita de entradas de detalle al archivo de proyecto con versión de formato. Dependencia: acordar migración aditiva y conservación de proyecto calculado frente a formulario editado. Aceptación: ningún dato de anclaje perdido al abrir/guardar, asociación siempre reconstruida por el servidor y datos antiguos insuficientes claramente señalados. Los proyectos actuales no se migran silenciosamente.

## Criterios comunes

Suite Python, freeze de las tres tipologías, API/contratos, UI/tipos/build/lint, auditoría de dependencias y navegador real. Registrar recuentos de la ejecución propia, incidencias y pruebas omitidas. Mantener C1/H2, tolerancias, NO_FAIL y referencias congeladas. Revisar diff y crear commits locales coherentes. Las validaciones locales no acreditan conformidad global de una cimentación ni diseño completo de una viga.
