# Ruta de Codex para el primer entregable

Fecha: 2026-10-13. Estado: propuesta de ejecución; no autoriza decisiones de
ingeniería ni regeneraciones de referencias. Rama: `codex/tarea`.

**Ejecución posterior autorizada:** C1, implementación y freeze H2, y D9 A fueron
aprobados por el usuario y completados. C0–C5 técnicos y regresión de Codex cerrados
(2292 pasan, 2 omisiones, 0 fallos). La ruta original se conserva abajo; el estado
final técnico está en `acta_codex_primer_entregable.md`. La ruta de Claude y HEAD
`5c7cf75` fueron revisados de solo lectura. C6 y el cierre visual integrado de C7
esperan el encargo de integración, por la prohibición original de merge.

## Producto que propongo entregar

Una versión local integrada que permita completar el recorrido
**crear/abrir proyecto → elegir tipología → introducir datos y unidades → analizar
→ comparar alternativas → inspeccionar resultados y alcance → generar memoria
→ guardar/reabrir** para aislada, combinada y conectada.

La versión reutiliza el motor y los contratos existentes. Cada resultado muestra
su estado real, restricciones, razones y verificaciones disponibles. El entregable
incluye aplicación compilada, ejemplos reproducibles, guía breve, contratos de
integración y evidencia de validación. Su alcance es el implementado y declarado;
no constituye certificación de todos los modelos ni de proyectos particulares.

Propongo este alcance porque las tres tipologías ya están construidas: el trabajo
prioritario es resolver la discrepancia de regresión y completar el recorrido del
producto. No añadir modelos físicos ni optimización de sección de viga, apoyo de
viga en suelo, estribos de combinada u otras ampliaciones para este hito.

## Mi responsabilidad

Codex se concentra en integridad del motor, contratos, trazabilidad, integración,
regresión y documentación técnica en `D:\zapata-codex`. Claude elaborará su propia
ruta; el reparto de UI descrito aquí es una propuesta, no una asignación aceptada.
No modificar su worktree ni dar por incorporados sus cambios.

## Secuencia y resultados revisables

| Paso | Trabajo de Codex | Salida y criterio de cierre |
|---|---|---|
| C0. Punto de partida | Conservar auditoría, commit de origen, hashes y clasificación de los 12 fallos actuales | Evidencia existente en `auditoria_arquitectura_contratos_2026_10_13.md`; ningún baseline modificado |
| C1. Conciliar cortante longitudinal | Reconstruir independientemente la demanda en secciones críticas y la anterior; localizar evidencia de aprobación del cambio ya en HEAD; contrastar alcance con fuentes locales; medir números, estados, aceptación y ranking | Dossier con alternativas, diff por caso K1–K4, barridos A/B/C y Aragón, combinaciones gobernantes e invariantes; decisión explícita antes de modificar cálculo o referencias |
| C2. Resolver prioridad H2 y tratar H1 | Preparar análisis de punzonamiento borde/esquina y umbral fy con las fuentes adoptadas; enumerar casos afectados en las tres tipologías | Decisiones registradas. H2, por posible lado inseguro, bloquea declarar lista para uso de diseño la versión mientras no se resuelva o se apruebe una restricción efectiva del alcance. H1 puede conservar el comportamiento literal con alcance documentado; no introducir equivalencias de grado por cuenta propia |
| C3. Fijar contrato de integración | Reutilizar catálogo y DTO actuales; publicar matriz de entrada/salida, unidades, estados, errores y pertenencia de escenas/trazas a alternativa | Claude puede implementar su recorrido con ejemplos reales y sin deducir datos ni fórmulas; campos compartidos y pendientes acordados |
| C4. Completar huecos técnicos necesarios | Revisar el recorrido propuesto por Claude; implementar solo adaptaciones aditivas de transporte necesarias. Si el inspector necesita detalle JSON por id, diseñarlo desde los resultados existentes y revisar tamaño/coste e identidad de alternativa | Cada adaptación tiene consumidor identificado, pruebas de integración y compatibilidad con las peticiones actuales; memoria HTML existente reutilizada donde sea suficiente |
| C5. Demostración por tipología | Preparar proyectos de ejemplo reproducibles y evidencia API de datos, unidades, estados, comparación y memoria; incluir errores, observaciones y NO VERIFICADO | Una demostración completa por tipología y casos negativos que prueben que no se ocultan incertidumbres ni se sustituye un id solicitado |
| C6. Integración secuencial | Comparar ambas propuestas y diffs; acordar archivos compartidos; validar la UI de Claude contra los contratos reales en un checkout de integración acordado | Resultados y memoria corresponden a la misma petición/alternativa; archivos de proyecto conservan datos/unidades al reabrir; cambios revisados antes de integrar |
| C7. Cierre del entregable | Suite, freeze, comprobación de tipos/build, hashes y revisión funcional de los recorridos | Acta con comandos, resultados, versiones/commit, límites conocidos, artefactos de entrega y pendientes explícitos |

C1 y C2 son el camino crítico de integridad. Preparar contratos, ejemplos y revisar
el recorrido puede avanzar mientras esperan decisiones. La implementación que
depende de una decisión espera esa decisión; no se transforma el paso del tiempo
en aprobación.

## Coordinación propuesta con Claude

Primer intercambio: comparar ambas rutas y fijar el mismo recorrido de aceptación,
las necesidades reales de detalle/armado y los archivos que tocará cada uno.
Segundo intercambio: ejemplos API y contratos estables antes de conectar controles
y vistas. Tercer intercambio: revisión de resultados y errores con casos reales.
Último intercambio: candidato integrado y evidencia de validación.

| Área | Propuesta de responsabilidad | Regla de coordinación |
|---|---|---|
| `engine/`, pruebas del motor, referencias y decisiones | Codex | Cambios de ingeniería sujetos a `CLAUDE.md` §§3 y 11 |
| `api/schemas.py`, `mapping.py`, `server.py`, `unit_fields.py` | Codex | Claude comunica necesidades; acordar cambios aditivos antes de consumo |
| Componentes, estilos, navegación y visores UI | Propuesta para Claude | Consumir DTO y unidades del motor; no reproducir cálculo estructural |
| `ui/src/lib/api.ts`, proyectos y unidades de UI | Compartida, con un autor por cambio | Reservar archivos por etapa; evitar modificaciones simultáneas y reconciliar con OpenAPI |
| Documentación | Cada uno redacta su documento | Integrar estado vivo y guía en secuencia, conservando decisiones históricas |

La auditoría anterior ya modifica comentarios en `ui/src/lib/api.ts` y descripciones
en API: incluir ese diff en el primer intercambio. La comunicación entre trabajos
la facilita el usuario hasta que autorice otro mecanismo; no se envían mensajes a
Claude ni se presume acceso a su conversación.

## Criterios para aceptar el primer entregable

1. Las tres tipologías completan el recorrido definido con ejemplos reproducibles.
2. Las entradas mantienen su valor físico al convertir unidades y guardar/reabrir;
   resultados, escena y memoria corresponden a la alternativa seleccionada.
3. Estados, TBD, limitaciones y razones de rechazo son visibles y fieles al motor.
   Pareto, ranking y aceptación no se presentan como demostración de conformidad.
4. Las 12 discrepancias actuales están resueltas mediante decisiones y evidencia;
   no se debilitan pruebas ni se alteran referencias para ocultarlas.
5. H2 cuenta con resolución aprobada o una restricción de alcance aprobada y
   comprobada. Una advertencia sola no neutraliza un posible falso PASS.
6. Suite y freeze sin fallos, omisiones justificadas, tipos y build correctos.
   Toda actualización de baseline tiene aprobación por caso y diff revisado.
7. Se entrega una versión identificable, guía de arranque/uso, tres proyectos de
   ejemplo y acta de validación. El merge y cualquier publicación requieren el
   encargo correspondiente; esta ruta no los ejecuta.

## Primera unidad de trabajo

Preparar el dossier C1: historia disponible del cambio longitudinal, reconstrucción
independiente de K1–K4 y Aragón, diferencias en demanda/combinación gobernante y
aceptación, y propuesta concreta de resolución para el proyectista. No empezar
regenerando los baselines. Mientras tanto, Claude puede preparar su recorrido
visual usando los contratos documentados y manteniendo visibles sus limitaciones.

No fijo una fecha de entrega: C1/H2 dependen de revisión de ingeniería y la
integración depende del alcance que proponga Claude. Estimar después de comparar
ambas rutas y cerrar esas dependencias.
