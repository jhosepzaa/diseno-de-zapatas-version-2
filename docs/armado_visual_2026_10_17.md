# CIMA — propuestas y detalle visible de acero

Ciclo del 17-10-2026 sobre `a4b2f06`, en `D:\zapata-codex`, rama `codex/tarea`. El objetivo es una versión donde el usuario pueda ver propuestas y detalle de los aceros, conservando los límites estructurales del motor. No es cierre del diseño constructivo completo.

## Resultado funcional

- Pestaña **Acero**, con acceso directo **Propuestas y detalle de acero** desde el visor general. Selección explícita de alternativa del proyecto calculado.
- Propuestas de parrilla de aislada, combinada y las dos zapatas de la conectada. Opciones comerciales existentes del motor por dirección donde están disponibles; no se inventa una opción ni se sustituye un id desconocido.
- Comparación de n/diámetro, separación nominal frente a física, longitud por eje, suma parcial por grupo y d de origen/propuesto. Coordenadas y terminaciones por barra, capas visibles/ocultas y descarga de origen+respuesta.
- Planta XY, alzado XZ, corte YZ y acero 3D. Las barras normales al plano aparecen como círculos en las proyecciones. SVG exportable; el 3D mantiene diámetros y geometría recibida.
- C3: rectas disponibles y curvas de gancho de 90°/180° por cada lado, vinculadas a la petición verificada. Ejemplos sintéticos explícitos para conocer la herramienta. Un gancho geométricamente rechazado o sin datos no se dibuja como válido.
- C4: barras longitudinales de la sección comercial válida sobre el vano libre declarado. No se deduce una jaula de las áreas de la viga histórica. Estribos con forma/posiciones desconocidas permanecen como grupo sin cantidad/trayectoria supuesta.
- Memorias gráficas con tabla y tres vistas para cimentaciones, C3/C4 locales y asociados. Conservan la petición calculada aunque se edite el formulario. El popup se abre dentro del clic y se explican sus errores.

[Guía para utilizarlo](guia_acero_visible_2026_10_17.md), [contrato propio Codex](contrato_acero_visual_codex_2026_10_17.md).

## Decisión A y datos que no se ocultan

Se detectó que ALT-001 del ejemplo histórico seleccionaba 21 barras X @ 0,10 m, que requieren 2,00 m entre centros, cuando hay 1,8405 m útiles descontando recubrimiento libre y diámetro. El visor histórico comprimía el reparto sin mostrar la diferencia. Se documentó en `decision_armado_visual_2026_10_17.md` y el usuario aprobó expresamente **A: propuestas geométricas separadas**.

El módulo conserva el n/diámetro de la selección o de la opción comercial elegida, distribuye los centros dentro de los recubrimientos y publica la separación física independiente de la nominal. No cambia capacidades, As, d, métricas ni estados del cálculo histórico. Si cambia el d de la propuesta, se exige revisar esa disposición antes de usarla. Los grupos mantienen pendientes de agregado, reparto, anclaje y demás verificaciones no representadas. `complete_detail` solo puede ser false.

La combinada exige declarar orden inferior; no inventa una cota para las transversales. En el ejemplo COMB-001, la franja C1 al borde rebasa la zapata cuando se centra en la columna. Se omite su dibujo hasta una declaración de disposición que quepa. El módulo publica límites geométricos y centro propuesto; el usuario debe aceptarlo explícitamente y regenerar. Ese desplazamiento no mueve columna/franja analítica ni aprueba la resistencia del nuevo reparto.

Conectada: las parrillas son propuestas locales de sus zapatas, transformadas al sistema del eje de la viga; X/Y de los grupos conservan las direcciones del proyecto. La caja de la viga conserva la convención vertical del esquema original y su armado se señala pendiente. Los ganchos de parrilla declarados sin dimensiones de extremo no se inventan ni se incluyen en las longitudes. C3 representa barras de transmisión distintas, no suple esos extremos.

## Implementación y correcciones de validación

Motor aditivo `engine/visualization/steel_detail.py`: DTO, reparto geométrico aprobado y proyección de C3/C4; `engine/reports/steel_detail_report.py` genera las memorias. API `api/reinforcement_detail.py`: selección exacta y reconstrucción con los helpers/solvers existentes, transporte y entradas estrictas. La geometría de las tres propuestas vive en el motor. UI modular `ui/src/steel/`, conectada con cambios acotados en App, C3/C4 y el visor.

La extracción final desde API al motor es mecánica: siete respuestas JSON y sus siete memorias HTML se comparan con igualdad estricta antes/después (`equivalencia_refactor.json`). Se vuelven a ejecutar suite Python, dirigidas, contratos, freeze y navegador sobre el código extraído.

El navegador encontró un desborde móvil de 12 px tras añadir la sexta pestaña. Se permite distribuir las pestañas en varias líneas, manteniendo la exigencia de cero desborde. Una nueva señal de listo inicialmente esperaba una notificación que el primer modelo no enviaba; se usa el estado real de geometría/revelado del visor. No se sustituyó por una espera fija.

El renderizador descartaba segmentos menores de 5 mm, lo que podía ocultar cuerdas de ganchos pequeños. Ahora solo descarta longitud nula numérica; la prueba real de gancho 3/8 comprueba la cantidad efectiva de segmentos 3D contra las trayectorias del motor. Es umbral de dibujo, no una tolerancia de ingeniería. Se conservaron todos los segmentos positivos representables.

La primera memoria gráfica cabía en A4 pero partía palabras/cifras en columnas estrechas. La revisión PNG lo detectó. Se asignaron anchos explícitos a las ocho columnas y se impide partir estados/cantidades. La prueba real ahora comprueba palabras y números completos, además de desborde cero. Se revisan de nuevo los PDF finales.

## Validación ejecutada

| Validación | Resultado | Tiempo registrado |
|---|---|---|
| Python completa | 2555 aprobadas, 2 omitidas | 388.58 s |
| Detalle nuevo (subconjunto) | 34 aprobadas | 3.14 s |
| API y contratos (subconjunto) | 178 aprobadas | 117.78 s |
| Freeze y regresiones (subconjunto) | 309 aprobadas, 2 omitidas | 6.44 s |
| UI unitaria | 91 aprobadas, 16 archivos | 28,96 s |
| Node | 5 aprobadas | 0,40 s |
| Navegador real completo | 25 aprobadas; cero fallidas, omitidas o inestables | 357.50 s |
| Tipos, lint y build UI | aprobados, código de salida 0 | logs conservados |

Las dos omisiones son regeneraciones de freeze deshabilitadas. Los subconjuntos no se suman al total Python. La extracción final no cambia archivos de aplicación UI ni dependencias; sus 91 pruebas y su build corresponden a la misma fuente UI. Lint y tipos se comprueban nuevamente tras el último cambio de pruebas. El build conserva el aviso de tamaño del paquete three. No se detectaron regresiones en las verificaciones ejecutadas.

Comandos, XML/JSON, imágenes de revisión e intentos anteriores: [evidencia de este ciclo](analisis/armado_visual_2026_10_17/README.md). Las ejecuciones históricas no sustituyen a estas. No se suman pruebas dirigidas al total de la suite ni se declaran completas las pasadas interrumpidas.

## Integridad de ingeniería y coordinación

C1/H2, NO_FAIL, vocabulario y tolerancias de cálculo se conservan. No se alteraron solvers, módulos resistentes, optimizadores ni referencias congeladas. La auditoría reconstruye exactamente las 12 claves C1, 338 H2 y 49 dispensas históricas aprobadas; las tres referencias mantienen sus hashes. El filtro de 5 mm y los umbrales visuales del navegador son presentación, no tolerancias de esos cálculos.

Base: `a4b2f06378b0543050ddfb0dc5b31432035254b9`. Código final: `08a55e6717939e48e8e733d206dcb29d9fc32730`. Commits de producto: `1da3c0b` (funcionalidad y decisión), `8f48362` (límites de ganchos/viga), `abe9336` (lint de navegador), `db49d76` (primer revelado), `2062162` (segmentos cortos), `5a3d9da` (impresión), `d7492f1` (legibilidad), `08a55e6` (geometría y reportes en motor). El cierre posterior agrega documentación y evidencia.

No se hizo otro merge, push ni publicación. `main` continúa en `b39b320483903fe64b97ed0fee5ed6818dd97df3`. El worktree Claude y el contrato compartido no se editan; el contrato de este ciclo está en documento propio. Las dependencias del proyecto no cambian.

Observación de coordinación al cierre: Claude está en `58da8b8` y conserva dos notas modificadas (`docs/contratos_ui_codex.md` y `docs/coordinacion_claude_codex_cortante_h1_h2.md`). Se registran en `cierre_integridad.json`; este ciclo no hace una nueva integración de su rama ni sobrescribe esas notas.

## Límites y próximo ciclo

Esta entrega hace visibles propuestas, no acredita un plano de fabricación completo. Permanecen:

- Recálculo estructural integrado de cada propuesta con sus d/repartos reales, antes de promoverla a detalle definitivo. No se usa el PASS histórico para aprobarla.
- Posiciones/longitudes de empalmes, continuidad, anclajes en extremos y confinamiento aplicables. TBD-C14/C15 siguen abiertos según cada verificación.
- Forma de estribos, colas, radios y posiciones inicial/final donde aún no están declarados; muros/pedestales no representados en el modelo de origen.
- Armado completo de la viga conectada y su asociación real con una sección C4. La sección C4 local no se enlaza automáticamente por igualdad de dimensiones.
- Metrado contractual completo/despiece: longitudes de ejes y sumas parciales no incluyen lo no modelado. UI-D13 sigue pendiente de definición completa.
- Revisión separada del helper histórico Mn sin phi, que impactaría 18 casos/36 claves; no se aplica sin decisión/freeze dirigido.

Siguiente ciclo propuesto, sin iniciar otro merge ni modificar ahora ingeniería:

| Responsable | Tarea | Dependencia | Criterio de aceptación |
|---|---|---|---|
| Codex | Vincular la propuesta a un recálculo estructural explícito; representar extremos que dispongan de datos verificables | Documentar y aprobar las decisiones nuevas; datos de recubrimiento, disposición y anclaje | Oráculos independientes de d/acciones/resistencia; estados separados de origen y propuesta; ausencia de datos nunca produce PASS; freeze intacto salvo decisión dirigida |
| Claude | Especializar formularios y lectura visual del DTO, diferencias de d, grupos omitidos y reservas | Contrato propio de este ciclo y base de trabajo acordada, preservando sus cambios pendientes | No calcular ingeniería en UI; cada barra visible corresponde a una trayectoria del motor; identidad/snapshot conservados; móvil e impresión con pruebas reales |
| Ambos | Revisar contrato de despiece y asociación C4 con viga del proyecto | Definir geometría de estribos, extremos y continuidad; decisión separada Mn/phi si procede | No inferir asociación por dimensiones/índice; longitudes parciales distintas del metrado completo; límites pendientes visibles |
