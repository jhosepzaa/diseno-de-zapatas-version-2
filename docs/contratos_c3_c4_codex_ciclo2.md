# Contrato C3/C4 · suplemento de Codex · ciclo 2

2026-10-16. Contrato implementado en `D:\zapata-codex`, rama `codex/tarea`,
commit funcional `cb2f759`.
Este suplemento pertenece a Codex. **No se sobrescribe ni se modifica
`docs/contratos_ui_codex.md`**, ni el worktree de Claude. Es la referencia nueva
para añadir asociación y detalle de ganchos a los consumidores C3/C4.
Las capturas del ciclo anterior se conservan como historia; las nuevas están en
[contratos/c3_c4_ciclo2](contratos/c3_c4_ciclo2/README.md).

## Rutas nuevas

| POST | Entrada | Salida |
|---|---|---|
| `/api/column-transfer/association-context` | `{foundation_type, design}` | `AssociationContext` calculado en servidor |
| `/api/column-transfer/associated/check` | `{source, selection, transfer}` | `AssociatedTransferResult` |
| `/api/column-transfer/associated/report` | La misma entrada completa | HTML de la misma asociación y verificación |

`design` es el DTO existente de la tipología declarada: `DesignRequest`,
`CombinedDesignRequest` o `ConnectedDesignRequest`. Sus unidades se interpretan
mediante el registro/mapeo vigente del motor. `transfer` sigue siendo el DTO C3
SI explícito; no hereda las unidades de presentación del proyecto.
Las cuatro rutas locales C3/C4 anteriores permanecen disponibles.

## Identidad y selección

`AssociationContext` contiene `calculation_key`, `foundation_type`, `units="SI"`,
`elements[]`, `alternatives[]` y limitaciones. `elements[]` publica key, label,
source_role, element_type y acciones factorizadas originales. Cada alternativa
contiene key, display_id, status y supports; cada apoyo incluye su key,
element_key, role, geometría SI, offsets y fc del concreto de cimentación.

`selection` exige **las cuatro claves**: calculation_key, alternative_key,
element_key y support_key. El servidor reconstruye el contexto desde `source`;
no acepta un contexto/estado/capacidad aportado por el cliente. Las claves SHA-256
usan contenido, no índice, posición en una lista, ranking ni id de barrido.
Cambiar el orden de columnas no cambia su asociación. display_id sirve únicamente
para presentación; no se debe seleccionar por él de manera aislada.

La clave de cálculo incluye la petición tipada completa, también sus unidades,
configuración y nombre de proyecto. Una edición exige contexto nuevo, aunque
sobreviva ALT-001. Las claves no son UUID BIM persistentes ni acreditan identidad
entre proyectos distintos que no tengan identidad propia en el modelo actual.
La identidad demostrada es la del elemento y apoyo dentro de esa petición calculada.
La UI debe mantener esa petición inmutable para evaluar y abrir la memoria.

El modelo actual representa columnas rectangulares/cuadradas:

- Aislada: una columna y un apoyo; se conserva su desplazamiento declarado.
- Combinada: cada columna tiene dimensiones, etiqueta, distancia longitudinal,
  offset transversal y cargas propias. El layout se reconstruye con la posición
  real de la alternativa, también en eje Y o con desplazamiento del terreno.
  Etiquetas nativas duplicadas producen 422: no se elige la primera.
- Conectada: exterior/interior son roles explícitos del modelo, no índices.
  Cada rol recibe su zapata real y su placement de lindero. Las acciones son de
  la columna original, sin sustituirlas por cargas corregidas de la zapata.

Muros y pedestales no tienen entidades propias en esos modelos de diseño. El
comprobador local conserva su entrada por tipo, pero la asociación no transforma
una columna en muro/pedestal por compartir dimensiones. Se rechaza esa discrepancia.

## Validación y estados asociados

Se comparan dimensiones/offsets y fc del apoyo con el cálculo real. La tolerancia
nueva de correspondencia es rel/abs 1e-10, para ruido aritmético de conversión;
no modifica tolerancias de regresión. fc de columna, fy de barras de columna,
armado y anclajes siguen siendo datos declarados: no se copian de la parrilla ni
se igualan al acero de cimentación sin evidencia.
Se exige el conjunto completo de factorizadas, por nombre único, con P/Mx/My/Hx/Hy
firmados y bandera sísmica. El modo por casos reutiliza su derivación existente;
no factoriza de nuevo. `transfer.alternative_id` admite null o la clave estable,
no un id de barrido. Un fc_support omitido queda pendiente, no se rellena.

- Claves inexistentes, contexto antiguo, geometría/acciones/tipo incompatible o
  alternativa rechazada: FAIL explícito, sin verificación local asociada.
- Elemento sin apoyo, identidades ambiguas o múltiples apoyos sin modelo de reparto:
  NO VERIFICADO, sin capacidad asociada. No se divide N entre apoyos por suposición.
- Asociación demostrada: association_status=PASS y verificación C3 independiente.
  interface_id sigue siendo el rótulo local declarado; la identidad estructural se
  demuestra por las cuatro claves y provenance, no por ese rótulo.
  El resultado overall_status conserva el peor estado de asociación, interfaz y
  alternativa de origen. Un pendiente del origen no desaparece por un PASS local.
- foundation_compliance_assessed=false siempre. No se muta la aceptación, ranking,
  conjunto de alternativas ni baselines.

La respuesta contiene selection, association_checks, verification (nullable),
provenance, trace conjunta, estados y limitaciones. provenance vincula claves,
etiqueta/rol, id mostrado y estado de origen; combinations relaciona cada nombre
con su clave de acciones. La traza de asociación conserva las cuatro claves y se
concatena con los mecanismos C3. En un rechazo verification=null: no dibujar un
resultado conforme sustituto.

## Ganchos: extensión aditiva del DTO C3

Cada `supported_anchor` o `support_anchor` puede incorporar `hook` cuando
termination es GANCHO_90 o GANCHO_180. Campos obligatorios del detalle:

| Campo | Significado |
|---|---|
| bend_axis / bend_sign | Plano vertical X-z/Y-z y dirección horizontal +/− |
| inside_bend_diameter_mm | Diámetro interior real del doblado |
| straight_before_bend_m | Interfaz hasta tangencia inicial, por eje de barra |
| tail_length_m | Cola recta después de tangencia final, por eje |
| exposure | CONTRA_SUELO o PROTEGIDO; otras exposiciones fuera del componente |
| clear_cover_m | Recubrimiento exigido por el detalle a las caras exteriores |

`available_m` conserva la longitud/proyección disponible en ese lado. El desarrollo
con gancho usa la **proyección real** recta+(D_interior+db)/2+db/2, no todo el
concreto disponible ni la longitud de arco. Se comprueban cola, doblado, recubrimiento,
retorno de 180 sin cruzar interfaz y cabida. No hay reducciones por recubrimiento,
confinamiento o acero en exceso. Si falta hook, queda NO VERIFICADO por datos
faltantes (ya no por ausencia del mecanismo). Un detalle de gancho sobre una
terminación recta/empalme se rechaza por contrato.

Ante compresión, el doblez no aporta desarrollo: se comprueba la recta previa
según §12.3. Con inversión de acciones se comprueban ambos requisitos. Envolventes
que no garantizan separación suficiente producen NO VERIFICADO; no equivalen a
choque demostrado ni a un detalle 3D conforme. Cada lado usa su concreto y su
alojamiento real. Esta comprobación del acero que cruza la junta no reemplaza
el desarrollo horizontal de parrillas de cimentación (§15.6).

## C4: compresión y cortante

Pu positivo ya tiene Vc de §11.3.1.2, con límite de la misma ecuación; Vu y Pu son
de la misma combinación. Pu negativo conserva V_axial NO VERIFICADO. Los checks
V publican Pu, Vc, Av, d y s, además de ecuación sustituida y capacidad. Se limita
sqrt(fc) a 8,3 en el componente no preesforzado (§11.1.2). El espaciamiento se
comprueba con Vs realmente provisto, incluso si Vu es pequeño. No se modifica el
helper legado ni los solvers históricos. El informe presenta exactamente el check.

`section_status` y `overall_status` siguen separados. Compresión conserva pendiente
de confinamiento; anclajes/continuidad/empalmes mantienen complete_beam_design=false.
No convertir una sección con capacidad suficiente en armado completo de viga.

## Consumo por Claude

Usar OpenAPI y capturas nuevas para tipos/cliente, selectores por clave y tabla de
mecanismos. Reutilizar normalizador 422 y petición calculada. Mostrar alcance,
pendientes y rechazos sin recalcular ecuaciones, identidad por hash, d ni capacidades
en TS: todas las claves y posiciones proceden del motor. Consultar
[paquete del ciclo siguiente](paquete_c3_c4_ciclo3.md) para archivos y aceptación.
No se presupone otro merge ni incorporación del trabajo externo de Claude.
