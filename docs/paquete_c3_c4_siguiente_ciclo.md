# C3/C4 — siguiente ciclo paralelo

2026-10-16. Contrato implementado en `codex/tarea`:
[contratos/c3_c4/README.md](contratos/c3_c4/README.md).
[Alcance y validación](c3_c4_2026_10_15.md).
No se edita el worktree ajeno, no se hace merge ni push. Leer contrato/evidencia
como referencia no modifica la rama de Claude. Sus avances externos de impresión
(commit observado `52f9dca`) no se presumen incorporados ni comprobados aquí.
Estas tareas se refieren a los módulos C3/C4 nuevos; no vuelven a encargar trabajos
históricos que Claude ya haya completado.

## Codex · P1 · C3-ADAPTADOR

**Objetivo:** asociar una comprobación local con la columna y alternativa realmente
seleccionadas, conservando la procedencia de cada dato.
**Dependencias:** C3 v1; DTO de proyecto/alternativas y acciones originales de las
tres tipologías. Armado, materiales ausentes y anclajes siguen siendo declaración
explícita; no se deducen de la parrilla ni de las reacciones redistribuidas.
**Archivos:** nuevo `engine/foundation/column_transfer_adapter.py`, contratos
aditivos en `api/column_transfer.py`, pruebas nuevas y `docs/contratos/c3_c4/`.
**Aceptación:** resolver id/columna/tipología inequívocamente, detectar identidad
inexistente o geometría incompatible, registrar procedencia y petición calculada,
conservar unidades/signos, no mutar ranking/estado global ni rellenar datos técnicos.
La entrada local actual mantiene compatibilidad. No se promueve un PASS local a
conformidad del sistema.
**Pruebas:** tres tipologías, segunda alternativa, varias columnas, id desconocido,
proyecto editado después del cálculo, excentricidad sin duplicar, signos de acciones,
unidades explícitas, 422 y regresión de las rutas existentes/freeze.
**Primera acción segura:** preparar fixtures de correspondencia columna–alternativa
y una tabla de mapeo con huecos explícitos, antes de conectar el cálculo.

## Codex · P1 · C3-DETALLE y seguimiento de mínimo de viga

**Objetivo principal:** ampliar la comprobación bilateral con geometría de detalle
verificable, empezando por ganchos estándar a tracción; distinguir longitud recta,
proyección, radio/diámetro de doblado, recubrimiento y confinamiento. Mantener la
rama de compresión separada: no atribuir resistencia a un gancho comprimido.
**Dependencias:** PDF designado §§7.1/12.5 y reglas de §15.8/21.12; contrato v1 de
anclajes. Antes de programar, matriz de aplicabilidad con páginas completas y
oráculo de casos analíticos. Consultar solo ambigüedades materiales.
**Archivos:** `engine/domain/column_transfer.py`, nuevo helper de detalle en
`engine/foundation/`, `tests/test_column_transfer.py`, memoria/contrato aditivos.
**Aceptación:** una terminación solo deja de estar pendiente si se demuestra cada
condición aplicable a ambos lados; la longitud se comprueba contra la geometría
real del soporte. Prefabricados, N–M, empalmes y sismo no se cierran por ese avance.
**Pruebas:** gancho que cabe/no cabe, recubrimiento y doblado límite, desarrollo
insuficiente en cada lado, tracción frente a compresión, falta de datos y API.
**Primera acción segura:** leer disposiciones completas y elaborar el oráculo sin
tocar resultados existentes. En paralelo, documentar un diff de impacto del mínimo
legado §10.5.1 (Mn frente a phi Mn); no cambiar sus consumidores/baselines sin la
decisión dirigida que exija ese diff. No mezclar su corrección con los ganchos.

## Claude · P1 · UI-C3C4-CONTRATO

**Objetivo:** cliente y formularios explícitos para comprobaciones locales, con
tabla común de mecanismos/estados y datos faltantes.
**Dependencias:** cuatro rutas y OpenAPI v1; cinco capturas reales disponibles.
No depende del futuro adaptador: rotular entrada local y alternative_id declarado.
**Archivos:** nuevo `ui/src/lib/localChecksApi.ts`, tipos de C3/C4, componentes de
formularios/resultados y pruebas bajo `ui/src`. Coordinar nombres según su árbol.
**Aceptación:** SI explícito; datos ausentes se preservan como ausentes; bars=null
frente a [] no se confunden; 422 por campo; petición calculada inmutable al editar;
FAIL verificado distinto de conforme; estado local distinto del global; pendientes
y TBD visibles. No duplicar ecuaciones, áreas, factores o capacidades en TS.
**Pruebas:** Vitest con capturas, null/[]/422, PASS local, NO VERIFICADO por momento,
FAIL por anclaje, section_status frente a overall_status; tipos/build/lint;
API/frontend reales, consola, teclado y ancho 390 px cuando exista la pantalla.
**Primera acción segura:** tipos y cliente usando OpenAPI/capturas, más tabla de
resultados que preserve exactamente los estados y las unidades.

## Claude · P1 · UI-C4-GEOMETRIA y memorias C3/C4

**Objetivo:** representar la sección comercial y abrir las memorias nuevas con la
misma petición calculada; comprobar visualmente su impresión.
**Dependencias:** DTO de posiciones/geometry_valid/section y rutas report v1;
cliente anterior. Reutilizar su infraestructura de ventanas/impresión existente.
**Archivos:** tabla de barras, vista de sección 2D/3D, cliente de memoria y pruebas
de navegador en su árbol `ui/**`; no editar cálculos del motor.
**Aceptación:** x desde centro del ancho, z desde cara superior; geometry_valid=false
no dibuja barras; capa superior/inferior y diámetro corresponden al DTO; no inventar
ganchos, longitudes completas ni metrados. Mostrar complete_beam_design=false y
pendientes junto a la sección. Memoria de la petición evaluada, aunque el formulario
se haya editado; rótulos/traza/inputs coinciden y errores no abren un informe vacío.
**Pruebas:** geometría asimétrica, caso que no cabe, pendiente y fallo, edición tras
cálculo, ventana bloqueada, consola, vista 390 px e impresión con saltos de página.
Registrar evidencia real de navegador/impresión de C3/C4, separada de pruebas
anteriores de aislada/combinada/conectada/viga auxiliar.
**Primera acción segura:** tabla y vista con las coordenadas de la captura comercial;
ninguna decisión de ingeniería pendiente impide esa representación.

## Punto de integración futuro

Identificar hashes, estado de ambos worktrees, diff de contratos y resultados reales.
Ejecutar suites afectadas, Python/freeze, Vitest/Node, tipos/build/lint y navegador.
Toda actualización de una referencia protegida sigue requiriendo diff y aprobación
por caso. La autorización de esta misión permite commits locales; no otro merge.
