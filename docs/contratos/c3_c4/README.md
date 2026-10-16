# Contrato C3/C4 v1 — motor, API y memorias locales

> Registro del primer ciclo. Ampliación vigente de asociación, ganchos y cortante:
> [suplemento propio de Codex](../../contratos_c3_c4_codex_ciclo2.md).
> Las capturas de esta carpeta se conservan como evidencia de aquel ciclo.

2026-10-15/16. Implementado en `codex/tarea`, commit funcional `4cb8c82`. Rutas aditivas; no requiere editar UI ni
modificar los contratos de diseño existentes. Estos documentos y capturas se
leen desde este worktree; no autorizan merge ni cambios en el worktree de Claude.

## Rutas

| Método/ruta | Entrada | Salida |
|---|---|---|
| POST `/api/column-transfer/check` | `ColumnTransferRequest` | `ColumnTransferResult` |
| POST `/api/column-transfer/report` | La misma entrada completa | HTML de esa misma evaluación |
| POST `/api/beam-layout/check` | `BeamLayoutRequest` | `BeamLayoutResult` |
| POST `/api/beam-layout/report` | La misma entrada completa | HTML con comprobaciones y coordenadas |

Esquema exacto: [openapi.json](openapi.json). Capturas generadas por
`docs/analisis/c3_c4/reproducir.py`, incluidas respuestas de error 422. No hay
resolución implícita de `alternative_id`: en C3 es identificación DECLARADA,
no consulta al optimizador. El módulo verifica una entrada local completa. No
certifica que sus datos coincidan con una alternativa previa; esa asociación
requiere el adaptador previsto en el siguiente ciclo. No presenta la conformidad
local como conformidad de la cimentación.

## Unidades y entradas

`schema_version="1"`, `units="SI"`. Estos módulos reciben exclusivamente unidades
explícitas de los campos: m, mm, mm², MPa, kN, kN·m. No admiten la reescritura
histórica de unidades ni un objeto `UnitsInput`. La UI debe rotular SI; no debe
copiar factores ni convertir silenciosamente una petición histórica.

C3 exige geometría del elemento y del apoyo prismático, altura/espesor, offsets,
recubrimiento inferior, construcción, tipo de elemento, condición de base y
acciones **factorizadas**. P positiva en compresión; Mx desplaza la resultante
hacia X, My hacia Y, como en el proyecto. Hx/Hy conservan signos. Acciones en el
centro del contacto real; no sumar el offset de la columna otra vez ni usar las
reacciones redistribuidas del sistema conectado en lugar de cargas de columna.
Los cinco componentes y la bandera sísmica se declaran por combinación.

`materials` existe, pero sus propiedades desconocidas pueden omitirse/quedar
null: producen NO VERIFICADO con la ruta del dato. No se rellenan valores.
`bars=null` significa desconocido; `bars=[]` ausencia declarada y fallo del mínimo.
Cada barra tiene id único, designación del catálogo, posición respecto del centro
del elemento, tratamiento explícito sin recubrimiento, función exclusiva
LONGITUDINAL o FRICCION y longitud/terminación por cada lado. Las posiciones no
pueden solaparse ni salir de la columna; la longitud disponible inferior no
puede superar el espesor menos recubrimiento. Barras rectas continuas tienen
verificación; ganchos, traslapes y dispositivos mecánicos quedan pendientes.
No se supone fy de columna ni armado de columna a partir de parrillas de zapata.

La superficie declara monolítica/rugosa/no rugosa, limpieza, especificación en
planos y, si es rugosa, amplitud. Cada condición faltante o negativa se identifica.
El coeficiente proviene de §11.7.4.3; no es el coeficiente suelo-concreto.

C4 exige dimensiones, vano libre, materiales, exposición admitida, recubrimientos
por cara y lateral (al exterior del estribo), tamaño de agregado, cantidad y
designación comercial por cara, estribo/espaciamiento/cierre y acciones P-M-V ya
formadas. `deep_beam_effects` y pertenencia al sistema lateral se declaran.
No recibe `d_m`: lo calcula a partir del armado. Una capa por cara, dos ramas de
estribo; no optimiza barras ni crea ganchos ficticios.

Errores estructurales de contrato: 422 por campo, sin defaults técnicos.
Errores geométricos en C3: 422; disposición comercial C4 que no cabe: resultado
FAIL, `geometry_valid=false`, `bars=[]`, `section=null`. No dibujar refuerzo en
este caso. Los NaN/Infinity de entrada se rechazan. Una capacidad nula tiene
`ratio=null`, nunca infinito JSON.

## Semántica de salida

No se crea un sistema de estados alternativo: PASS/INFO/WARNING/NO VERIFICADO/FAIL
siguen `CheckStatus`, y los rótulos siguen `engine/results/vocabulary.py`.

Cada `checks[]` contiene id, scope, mecanismo, combinación, aplicabilidad,
calculado/verificado/conforme, demanda, capacidad, unidad, razón, entradas,
ecuación, sustitución, referencia, hipótesis, causa, datos faltantes y TBD.
`applicable=false` con INFO es una no aplicación justificada; no es PASS.
`verified=true` puede acompañar FAIL: se pudo comprobar y falló.
`compliant=true` solo acompaña PASS. Un pendiente obligatorio bloquea PASS global;
un FAIL prevalece aunque otros mecanismos estén pendientes.

`trace.entries[]` conserva las mismas ecuaciones y estados, clave `(scope,id)`.
El contrato histórico exige resultado numérico incluso para un pendiente; en ese
caso la unidad indica explícitamente que el número es un indicador/contador,
nunca una capacidad estructural. Los campos numéricos de capacidad en `checks`
quedan null si no se obtuvo cálculo resistente.

C3: `scope="INTERFAZ_LOCAL"`, `foundation_compliance_assessed=false` siempre.
C4: `scope="SECCION_VIGA_UNA_CAPA_POR_CARA"`, `section_status` es el resultado de
las comprobaciones locales; `overall_status` añade pendientes, y
`complete_beam_design=false` siempre en v1. No utilizar `section_status=PASS`
para ocultar anclajes, continuidad, empalmes o detallado pendientes.

## Capturas para Claude

- [Compresión](compresion_entrada.json) → [resultado](compresion_salida.json) → [memoria](compresion_memoria.html).
- [Tracción + cortante](traccion_cortante_entrada.json) → [resultado](traccion_cortante_salida.json).
- [Momento pendiente](momento_pendiente_salida.json), con demanda y signos conservados.
- [Anclaje insuficiente](anclaje_falla_salida.json), con FAIL independiente de resistencia axial.
- [Viga comercial](viga_comercial_entrada.json) → [resultado](viga_comercial_salida.json) → [memoria](viga_comercial_memoria.html).
- [422 por campo](error_422.json).

Las memorias son generadas por el motor desde la misma petición. La UI solicita
la petición calculada, no el formulario editado. Renderiza la geometría recibida:
`x_m` desde el centro del ancho y `z_from_top_m` desde la cara superior; no calcula
d, separación, áreas ni capacidad. Cada geometría/tabla es local a una sección;
no representa longitud de barras, ganchos, anclajes ni metrados de una viga completa.

Límites y fundamento: [acta C3/C4](../../c3_c4_2026_10_15.md).
