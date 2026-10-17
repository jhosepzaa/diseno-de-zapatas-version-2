# Contrato propio Codex — propuestas y detalle visible de acero

2026-10-17. Cambio aditivo sobre el candidato `a4b2f06`. No se edita el worktree Claude ni su contrato compartido. Se aplica la opción A aprobada expresamente en `decision_armado_visual_2026_10_17.md`. Sin merge, push, cambios de baseline ni de estados/cálculos históricos.

## Rutas

La geometría y las propuestas se construyen en `engine/visualization/steel_detail.py`; las memorias, en `engine/reports/steel_detail_report.py`. La API selecciona/reconstruye el cálculo y transforma contratos. La extracción mecánica final conserva exactamente JSON y HTML en siete casos de control, registrados en `docs/analisis/armado_visual_2026_10_17/equivalencia_refactor.json`.

- `POST /api/reinforcement/proposal`: `ProposalRequest` con `source` tipada por `foundation_type` (las mismas peticiones estrictas C3), `alternative_id` explícita, `calculation_key` opcional para rechazar contextos antiguos, `choices` por id de grupo/clave de opción, `combined_bottom_order` y `strip_centers_m` declarados. Devuelve `SteelScene` en SI.
- `POST /api/reinforcement/report`: el mismo cuerpo; memoria HTML gráfica con tabla y tres SVG, sin alterar su petición calculada.
- `POST /api/column-transfer/scene`, `/api/beam-layout/scene`: entradas locales existentes, verificación en el motor y proyección de su geometría. No se modifica `/check` ni su resultado histórico.
- `POST /api/column-transfer/associated/scene`: cuerpo asociado existente; reconstruye la selección en servidor. Si no hay verificación asociada, devuelve escena sin barras y el estado real.
- Sufijo `/detail-report` en las tres rutas de detalle: misma petición; HTML gráfico de la geometría calculada.

Una alternativa inexistente/rechazada, grupo u opción ajenos, o clave antigua produce 422. Nunca se sustituye por la primera alternativa. Aislada permite las alternativas Top-N que tienen el DTO completo; combinada reconstruye el layout por la identidad devuelta en comparison y vuelve a resolver esa geometría; conectada selecciona exactamente del conjunto aceptado. La reconstrucción usa los mismos helpers/solvers del reporte, sin un segundo algoritmo de ingeniería.

## SteelScene y semántica

`source_key`, `alternative_id`, `source_status`, `scope`, `complete_detail=false`, `groups`, `paths`, `solids`, `notes`.

- `source_status` es el estado del cálculo original. No certifica la propuesta. El alcance siempre dice propuesta geométrica, no plano de construcción. Ni `drawable` ni la presencia de barras son un PASS estructural.
- `SteelGroup` conserva identidad, opciones por clave, opción seleccionada, cantidad, diámetro, separación nominal/física, longitud por eje, longitud total del grupo y d original/propuesto. Cantidad/longitud desconocidas son null, no cero.
- `SteelPath` identifica barra, grupo, diámetro, designación, puntos SI, longitud analítica por eje y terminación representada. Las curvas se aproximan para dibujar, pero su longitud se calcula con el arco analítico, no sumando cuerdas.
- `SteelSolid` contiene cajas de referencia y sus centros/dimensiones. Los tramos convencionales de columna se identifican como presentación; no se infiere armado de ellos.
- Los formatos de proyecto y `CIMA-detalle-1` no cambian. La descarga de propuestas guarda petición y respuesta juntas. La sesión de Acero persiste al ocultar/cambiar pestaña; recargar requiere conservar la descarga.

## Distribución A autorizada

Conservar el n y diámetro de la selección de origen o de una opción comercial ya generada por el motor. Repartir centros entre recubrimientos libres: `(ancho - 2c - db)/(n-1)`. Longitud recta geométrica: dimensión menos dos recubrimientos de extremo. Publicar ambos espaciamientos sin comprimir silenciosamente ni modificar el nominal histórico. No reducir n ni cambiar diámetro para hacer caber la jaula.

Si no caben las barras, se superponen o falta el orden de capas, el grupo no entrega trayectorias; conserva explicación. Los otros grupos demostrables pueden verse. Toda propuesta conserva pendientes de agregado, reparto, anclajes y comprobación estructural con su d real; no se reutiliza PASS del diseño como aprobación del nuevo detallado.

En aislada/conectada se conserva el orden de capas del modelo de parrilla existente; un diámetro alternativo recompone cotas geométricas y publica diferencia de d. Las opciones son del motor; seleccionar otra no recalcula la resistencia del candidato en silencio.

En combinada `LONGITUDINAL_ABAJO` o `TRANSVERSAL_ABAJO` es declaración explícita. La cara superior sigue la selección de esa cara. No se rellena refuerzo transversal entre franjas ni superior que el modelo no entrega. Una franja que rebasa el borde se omite. El motor publica centro mínimo/máximo y centro propuesto por cabida; solo se usa al declararlo en `strip_centers_m` y regenerar. Desplazar la franja de barras no desplaza la columna ni la franja analítica: exige revisar resistencia/desarrollo de esa propuesta y no cambia el resultado original.

Conectada usa coordenadas locales: X a lo largo de la viga desde el lindero. La dirección X/Y del grupo conserva la del proyecto, transformando las coordenadas si el eje es Y. Se dibujan parrillas, no una viga inventada desde As. Sus áreas históricas se muestran con detalle comercial pendiente.

## C3 y C4

C3 usa origen en la interfaz del elemento: columna en Z positivo; apoyo en Z negativo y con offset real. Cada lado del gancho tiene radio por eje `(D_interior+db)/2`, recta previa y cola declaradas. Un gancho que falla las comprobaciones geométricas existentes no se dibuja como válido. TRASLAPE/MECANICO o falta de geometría no generan curvas supuestas. La recta muestra longitud disponible declarada: confirmar longitud colocada, no tratarla como longitud de corte. Ambos lados no son automáticamente dos barras de fabricación.

C4 reutiliza exactamente `BeamLayoutResult.bars` y solo publica trayectorias con `geometry_valid=true`. X recorre el vano libre, Y es transversal y Z parte de la base. Barras terminadas en las caras del vano: no implican anclaje en los apoyos. No se inventan forma, colas ni primera/última posición de estribos. Su diámetro/separación declarados se muestran como grupo de geometría pendiente. C4 sigue siendo sección/tramo local, sin asociación automática a la viga del proyecto.

## Consumidor y aceptación

Pestaña Acero y acceso desde visor. Planta/alzado/corte por proyección de coordenadas y 3D por adaptación al visor existente; sin ecuaciones resistentes en TypeScript. Las barras normales al plano se ven como secciones circulares. La lista por barra conserva coordenadas, terminación y longitud. SVG exportable y memoria de la petición calculada, incluso si se edita luego.

Pruebas independientes: reparto y recubrimiento, conservación de n/diámetro, límites y falta de orden, 90/180 bilateral por longitud/arco/extremos, geometría inválida C4, contextos/ids desconocidos, reordenación, ejes X/Y y memoria sin inyección HTML. UI verifica consumo y desfase. Navegador real comprueba 3D, memorias, datos recibidos y ancho móvil. Las pruebas no acreditan un despiece final ni cierran TBD-C14/C15.
