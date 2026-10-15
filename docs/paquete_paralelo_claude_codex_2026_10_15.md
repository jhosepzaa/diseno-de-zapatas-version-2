# Paquete paralelo Codex / Claude — posterior a la conciliación C1/H2

2026-10-15. Estado de partida `codex/tarea@19d788b`; revisión técnica y entregas
de este ciclo en [`conciliacion_c1_h2_2026_10_15.md`](conciliacion_c1_h2_2026_10_15.md).
Commits de implementación: rendimiento `956767e`, memoria/pruebas C1 `8d13e5f`.
Este paquete asigna trabajo
en los worktrees propios: no autoriza un nuevo merge, push ni edición del árbol ajeno.

## Verificación previa de lo que ya existe

Se consultaron los documentos de coordinación solicitados y, únicamente para
delimitar estos trabajos, `ui/src/lib/api.ts`, `components/LoadCasesEditor.tsx`
y `components/Inicio.tsx` de Claude. Hay botones/clientes de memoria y apertura de
ventana; no se vuelve a encargar su creación. Hay editor manual de casos y
definiciones. No hay consumo de `/api/load-templates` ni `/api/documentation`
en esos archivos; `ui/src/lib/productivityApi.ts` no existe allí.
Las pruebas actuales de memoria del comparador usan un callback simulado: no
demuestran que la ventana real imprima la alternativa correcta.

Codex no cambia ningún archivo de `ui/src` en este ciclo y libera esos módulos
para Claude. Claude conserva su worktree; al iniciar su HEAD era `5c7cf75`.
Durante esta ejecución avanzó externamente a `75d5786`, solo documentación/análisis;
no cambió ninguno de esos módulos UI según la lista Git de archivos. Sus cuatro
documentos de C1/H2 conservan los hashes examinados. Su hoja de ruta es una
propuesta, sin implementación de plantillas/manuales, y se contrastó con el
candidato integrado: no se vuelve a encargar D9 ni code-splitting ya implementados.
Los informes técnicos de Claude no se copian encima de los expedientes aprobados:
su versión numérica de referencia es `b39b320`, como explica el acta de conciliación.

## Contratos estables que puede consumir Claude

- Diseño, informes, selección por `alternative_id`, petición calculada, unidades,
  errores 422 por campo y claves de traza `(scope,id)` permanecen.
- C1 conserva secciones aprobadas, concreto solo y excepciones. H2 conserva
  `ratio` directo por compatibilidad y `governing_ratio` / campos aditivos de
  aprovechamiento incluyendo momento. La UI muestra el gobernante resuelto por
  el motor; no recalcula `Vu*g` ni declara reservas nuevas por su cuenta.
- UI-D1–D4 y D7–D9 mantienen su cierre en la rama integrada; D6 sigue como módulo
  auxiliar. D5 tiene HTTP disponible, enlaces UI pendientes. Las diferencias que
  existan en el consumidor de la rama antigua de Claude se contrastan contra las
  capturas del candidato integrado antes de afirmar cierre visual.
- Productividad v1: rutas reales, esquema y capturas en
  [`contratos/ciclo1/README.md`](contratos/ciclo1/README.md). Entrada de preview:
  `{template_id,cases:[{name,kind,level?}],bindings,name_prefix}`. Salida:
  `definitions`, casos no usados/ausencias expresas, `requires_confirmation=true`
  y `complete_design_set=false`. Factores adimensionales; todas las propuestas
  son factorizadas; servicio para suelo sigue siendo declaración del proyectista.
- Documentación: catálogo de id/título/MIME/url/disponibilidad; cuatro ids
  permitidos, HTML/PDF inline, 404 al faltar. No incorporar rutas de disco al cliente.
- La mejora de rendimiento no añade ni cambia campos. No requiere regenerar
  fixtures técnicas, reinterpretar `truncated` ni cambiar recuentos esperados.

## Asignación inmediata a Claude

**P1 · UI-PROD.** Crear `ui/src/lib/productivityApi.ts` con cliente tipado para
las cuatro rutas y reutilizar el normalizador de errores existente. Conectar el
selector de plantillas en `LoadCasesEditor.tsx`, sin copiar coeficientes al TS.
Mostrar fuente, nivel, condición de aplicación, casos vinculados/no usados y
ambos signos. Confirmar expresamente antes de añadir; cancelar no muta el
proyecto, no sobrescribir definiciones, detectar colisiones de nombres y conservar
la petición ya calculada cuando se edita el formulario. Reutilizar la estructura
común de casos entre columnas y la actualización conjunta existente. No aplicar
plantillas al modo de cargas ya combinadas. Conectar los cuatro enlaces de
documentación en Inicio, con disponibilidad y aviso histórico veraces.

Entrega: commit de Claude, tests Vitest y recorrido real API/frontend, teclado y
390 px. Casos mínimos: servicio frente a resistencia, ambos sentidos, CV ausente,
CV existente que no puede ocultarse, dirección no vinculada, colisión, 422 con
campo y cancelación. Fuente del contrato: commit funcional `aa1c39d`, paquete de
evidencia `19d788b`; leerlo como referencia, sin merge automático.

**P1 · UI-MEM.** Añadir pruebas reales de ventana/impresión para aislada,
combinada, conectada y módulo viga. Archivos: clientes de memoria en
`ui/src/lib/api.ts`, `ui/src/lib/memoria.ts`, comparadores/vistas y pruebas nuevas.
Reutilizar los botones existentes. Entrada: petición calculada e id solicitado;
salida: HTML de la misma alternativa, estado y trazas fieles. Comprobar segunda
alternativa, formulario editado después de calcular, 422 para id inexistente,
bloqueo de ventana, consola, unidades, salto de páginas y móvil. Validar que el
cortante longitudinal ya no diga siempre "en la cara". No convertir el cambio
local de Z11 en conformidad global ni ocultar C11. La inspección de impresión/PDF
se registra como nueva evidencia; no se presume realizada por pasar Vitest.

Ambas tareas pueden empezar ya. Ninguna depende de un nuevo modelo de cálculo.

## Dos ciclos siguientes

| Prioridad / ciclo | Agente | Tarea concreta | Dependencias | Archivos/módulos | Criterios de aceptación | Pruebas | Inicio inmediato | Decisión del usuario |
|---|---|---|---|---|---|---|---|---|
| P1 · C3 | Codex | Formular e implementar verificador explícito de transmisión columna–zapata en obra; primer alcance bien delimitado | Fuentes §§15.8, 10.14, 12 y 11.7; declaración de materiales/armado/anclaje | Nuevo `engine/foundation/column_transfer.py`; schemas/API aditivos; traza e informe propios | Comprobar ambas superficies y cuantía mínima; tratar compresión excedente, tracción, M y H solo con modelo sustentado; datos faltantes/alcances no cubiertos nunca dan PASS; no inferir dowels | Ejemplos independientes, límites geométricos, unidades, falta de datos, 422 y API; freeze sin escritura | Sí: contrato y formulación; cálculo tras sustentar cada rama | Solo si surge interpretación material; integración que cambie aceptación/freeze se presenta por caso |
| P1 · C3 | Claude | UI-PROD: selector y confirmación de plantillas, enlaces a manuales | Productividad v1 implementada, capturas de ciclo 1 | `productivityApi.ts`, `LoadCasesEditor.tsx`, `Inicio.tsx`, pruebas | Cancelación sin mutar, confirmación explícita, tipos/errores por campo, enlaces disponibles | Vitest, HTTP real, consola, teclado y 390 px | Sí | Ninguna para este alcance |
| P1 · C3 | Claude | UI-MEM: probar ventanas e impresión de cuatro capacidades | Informes actuales, id y petición calculada | `api.ts`, `memoria.ts`, comparadores/vistas, tests de navegador | Misma alternativa y estados, unidades y trazas; impresión legible; id incorrecto no sustituido | Automatización de navegador y verificación visual de impresión | Sí | Ninguna |
| P1 · C4 | Codex | Disposición comercial de viga, una capa por cara, y DTO geométrico versionado | Catálogo y verificaciones existentes; fuente §§3.3/7.6/21.12 y dimensiones declaradas | Nuevo `engine/reinforcement/beam_layout.py`; `connecting_beam.py`, `axial_flexure.py`, DTO | As suficiente, barras compatibles, espacio libre y d real; capacidad recalculada para esa disposición; declarar anclaje/detallado pendiente | Cálculos independientes, no caben barras, flexión/axial y regresión/API | Formulación puede comenzar ya; implementación tras fijar geometría | Solo ambigüedad normativa o efecto en referencias protegidas |
| P1 · C4 | Claude | Mostrar transferencia y geometría de viga desde contratos del motor | Entregas tipadas C3/C4 identificadas por commit | Vista de resultados, tabla de barras y visor 3D, fixtures/tests | Mostrar comprobado/no verificado y alcance; posiciones del DTO; sin inventar barras, ganchos o capacidades | Fixture contractual, componentes, API real, 2D/3D y móvil | Estructura de componentes ahora; datos finales tras contrato | Ninguna para representar datos ya definidos |

## Datos y límites de la siguiente verificación §15.8

El contrato actual no contiene el armado de columna o dowels ni demuestra su
desarrollo a ambos lados de la junta. El nuevo contrato debe declarar construcción
y tipo de elemento, dimensiones/posición, fc del elemento soportado y del soporte,
cargas factorizadas N/M/H, barras que cruzan la junta, fy/diámetros y longitud
disponible/terminación por lado. El área ampliada A2 requiere geometría y condición
de aplicación verificadas; no se copia un factor 2 por omisión. Para columnas y
pedestales en obra, §15.8.2.1 fija 0,005 Ag; la cuantía de muros es distinta.
Momentos remiten a §12.18 y fuerzas laterales a §11.7: un comprobador parcial no
puede presentarse como verificación completa de la junta.

Este contrato es **provisional**, sin endpoint de transferencia ni de disposición
de viga implementado todavía. No se declara que §15.8 haya quedado resuelto.
La implementación puede avanzar sin aprobación de cada detalle sustentado; las
ramas ambiguas se separan. Incorporar verificaciones nuevas al estado global de
alternativas congeladas exige mostrar su impacto y obtener aprobación dirigida.

Codex reserva `engine/`, `api/` y pruebas Python. Claude reserva los archivos UI
indicados. Antes de cada punto de integración: commits/estado identificados,
tests nuevos/afectados, freeze, Python completa cuando cambie contrato compartido,
Vitest, tipos/build/lint y navegador. No se hace otro merge por efecto de este plan.
