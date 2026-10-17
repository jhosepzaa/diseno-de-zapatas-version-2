# Acceso de detalle C3/C4 desde CIMA — contrato del consumidor Codex

2026-10-16. Complementa `contratos_c3_c4_codex_ciclo2.md`. No modifica el contrato compartido de Claude.

La pestaña **C3 / C4** del dock consume las siete rutas de verificación, asociación y memoria existentes. El formulario se exporta desde los modelos Pydantic mediante `ui/scripts/generar_detalle.py`; `test_ui_detail_contract.py` detecta divergencias. No contiene ecuaciones ni conversiones físicas propias. Las entradas de detalle se declaran en SI y se guardan en archivo `CIMA-detalle-1`, separado del archivo de proyecto existente.

- C3 local: geometría, materiales, acciones, superficie, barras y anclajes bilaterales, incluida la geometría de ganchos. Datos desconocidos conservan null; listas vacías son declaraciones explícitas. Los ejemplos se cargan solo mediante un botón y se identifican como sintéticos.
- C3 asociado: obtiene contexto de la petición CALCULADA del proyecto. Selecciona alternativa, elemento y apoyo mediante las cuatro claves del motor; las listas no se preseleccionan. La copia de geometría/acciones requiere un clic y conserva los datos adicionales de anclaje y columna. La API reconstruye y valida la asociación; la interfaz no le envía un estado ni un contexto confiable por sí mismo.
- Si cambia el proyecto calculado se exige actualizar el contexto. Abrir un archivo local de detalle elimina la selección previa; nunca restaura una asociación implícita.
- C4: sección comercial con armado y estribos declarados, acciones y condiciones físicas del contrato vigente. La UI conserva `complete_beam_design=false` y explica los pendientes de anclajes y continuidad.
- Resultado: estado/rótulo literal, demanda/capacidad o ausencia explícita, mecanismos por combinación, referencias, ecuaciones recibidas, hipótesis, datos faltantes, pendientes y procedencia. La traza completa y el resultado con petición calculada pueden descargarse. No se presenta conforme una comprobación local como si demostrase la cimentación completa.
- Editar entradas no cambia el resultado previo ni su memoria: se avisa del desfase y la memoria usa una instantánea de la petición calculada. La pestaña de memoria se abre dentro del clic; los errores del motor se muestran en la pantalla y en la pestaña.

El editor de detalle utiliza campos del DTO y ayudas del modelo. No sustituye todavía un editor gráfico de despiece ni una trayectoria 3D de barras. Las entradas y la selección C3 se conservan al alternar pestañas, ocultar el dock o volver al inicio durante la sesión; para conservarlas tras cerrar o recargar la aplicación debe guardarse el archivo de detalle. No se integran automáticamente las verificaciones locales dentro de la aceptación del optimizador.

No se corrigen el helper histórico Mn/phi ni otras decisiones pendientes. Se conserva C1/H2, NO_FAIL, tolerancias y referencias. La corrección de texto de la memoria combinada elimina una descripción anterior de la sección crítica en la cara; ahora describe la decisión C1 ya aprobada, sin modificar resultados.
