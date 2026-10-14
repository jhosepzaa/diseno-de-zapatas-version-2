# Contratos y ejemplos para el primer entregable

2026-10-13. Fuente de transporte: `api/schemas.py` y OpenAPI de FastAPI. Matriz de
contratos y diferencias en `../auditoria_arquitectura_contratos_2026_10_13.md`.
No se introduce otro DTO general ni una tabla de conversiones en el frontend.
OpenAPI exportado: `openapi_primer_entregable.json`; cierre y coordinación en
`../acta_codex_primer_entregable.md` y `../integracion_codex_claude_c6.md`.

## Material de integración disponible

`ejemplos/manifest.json` enlaza los tres proyectos en formato
`zapata-proyecto`, versión 1, que ya consume `ui/src/lib/project.ts`.
Cada proyecto incluye unidades, materiales, suelo, geometría y cargas completas.
Sus datos provienen de fixtures existentes y están marcados como sintéticos; no
representan parámetros de un EMS ni valores recomendados para una obra.

| Proyecto | Qué permite recorrer | Particularidad que debe conservar la UI |
|---|---|---|
| `aislada.zapata.json` | Abrir, analizar una planta, leer detalle/traza y memoria | Escena y traza pertenecen a la alternativa del top |
| `combinada.zapata.json` | Dos columnas, acero inferior/superior, comparación, escena, traza y memoria | Cada alternativa del Top-N trae su propia traza; comparison conserva filas compactas |
| `conectada.zapata.json` | Sistema completo con viga y alternativas | Sin declaración de rigidez: aceptada y en Pareto, pero NO VERIFICADA; C1 visible |

Los archivos `*.respuesta.json` son ejemplos de respuestas reales, **no baselines**.
Su contenido puede evolucionar con decisiones aprobadas; `elapsed_seconds` es
diagnóstico y no expectativa estable. H2 está implementado con autorización y las
muestras se recalcularon. El freeze H2 fue aprobado y aplicado en sus 29 casos;
la referencia pre-5A conserva sus bytes. La regresión posterior se documenta en el
acta técnica; un PASS de una muestra no reemplaza esa comprobación.

Regenerar desde la raíz con `py -3 -B docs/contratos/generar_ejemplos.py`. Verificar
el recorrido con `py -3 -B -m pytest tests/test_contratos_primer_entregable.py -q`.

## Recorrido de transporte

1. Abrir el proyecto mediante `/api/units/rewrite`, con sus unidades como destino;
   guardar/reabrir conserva la petición. Ese endpoint valida DTO/unidades, mientras
   que el diseño aplica después las validaciones de dominio; abrir no demuestra
   que una hipótesis de ingeniería sea admisible.
2. Cambiar unidades mediante el mismo endpoint, conservando las unidades originales
   dentro de `request` y las nuevas en `units`.
3. Ejecutar el endpoint de diseño de la tipología según el manifest.
4. Usar el estado de cada fila y su identidad. La escena de nivel respuesta
   en combinada/conectada y la traza de nivel respuesta de conectada pertenecen
   a la primera alternativa. La combinada entrega `top[].trace`, de cada id;
   ninguno de esos datos se reutiliza para otra alternativa.
5. Pedir la memoria con la misma petición y `alternative_id`; el id inexistente
   devuelve un error (404 aislada, 422 combinada/conectada).

Los ids son locales a una búsqueda; volver a calcular una petición modificada exige
volver a seleccionarlos. No mantener un id previo sobre cargas/rangos diferentes.

## Dependencias para el flujo propio de Claude

H2 añade `punching_governing_ratio` a la aislada y `governing_ratio` al punzonamiento
por columna de la combinada. Los campos antiguos conservan el cortante directo.
La traza usa el aprovechamiento gobernante, que incorpora momento local cuando
aplica. Memoria y vistas lo consumen; no deducirlo con fórmulas en frontend.

El inspector de varias alternativas necesita definir si basta la memoria HTML o
si requiere un endpoint JSON aditivo de detalle por id. El segundo debe construirse
desde resultados existentes, con escena/traza de la alternativa elegida y un error
explícito para id inexistente. No dibujar posiciones de acero que el motor no entrega.

Los errores existentes usan `detail` como texto, objeto o lista de validación.
El cliente usa `lib/errores.ts` de Claude, copiado idéntico, y conserva mensaje/campo.
`/api/units/rewrite` devuelve errores con `loc=[body,request,...]`; abrir un proyecto
conserva ese error estructurado. No cambiar
la interpretación de cargas o los estados para uniformar su presentación.

D9 A fue aprobada: son obligatorios `soil`, `materials`, `soil.qadm_kPa`,
`soil.gamma_kNm3`, `soil.Df_m`, `materials.fc_MPa` y `materials.fy_MPa` en las
cuatro peticiones, también al abrir y generar memoria. La API devuelve 422 si
faltan; no los repone. Los ejemplos declaran esos datos y siguen siendo sintéticos.
Los archivos incompletos anteriores necesitan completarlos antes de abrirse.

`ui/src/lib/api.ts`, el contrato Python, la clasificación de unidades y el guardado
de proyectos requieren un autor por cambio y revisión secuencial. No se modificó
el worktree de Claude ni se presupone una integración realizada.

## Verificación efectuada

18 pruebas de integración pasan: contrato de salida real y serializado, apertura y
cambio de unidades, geometría/estado, pertenencia de escena/traza, incertidumbre de
conectada, aprovechamiento gobernante, memoria/id inexistente y rechazo de mezclar modos de cargas. Son pruebas
de transporte; no reemplazan freeze ni validación de ingeniería. Incluyen dos
alternativas de combinada contrastadas por `(scope,id)` contra su memoria, rótulos
del vocabulario único y errores de varios campos. D9 añade pruebas de omisión por
campo/bloque en diseño, memoria y apertura, y equivalencia exacta de respuestas completas.
