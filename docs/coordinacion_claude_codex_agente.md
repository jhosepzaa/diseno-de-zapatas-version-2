# Coordinación entre las dos sesiones de Claude · planta y agente · desde 2026-10-29

Reparto y reglas: `CLAUDE.md` §15. Encargo de la sesión de planta:
`docs/encargo_codex_agente.md`. Los nombres de los archivos son históricos: el encargo se
pensó primero para Codex.

Este documento es el único canal entre las dos sesiones:
- cada pedido, entrega o cambio en un archivo compartido se anota aquí, con fecha;
- lo más reciente va arriba;
- nada se borra: lo resuelto se marca como resuelto.

## Fase 14 · Entrega de planta · 2026-11-13 · Codex

Entrega de código: **5533952**, en `claude/agente` (commits locales, sin push).
Recibido main 711662c por merge **7c0fae5**, sin revertir muros entre caras ni al ras.

**Parte 1 cerrada:** botón «Proponer toda la cimentación», orquestador determinista,
ruta aditiva y progreso secuencial. Dibuja huellas/vigas, muestra estado real, regla,
supuestos y pendientes. Aplica grupos PENDIENTES; conserva grupos activos y su alternativa
elegida. Comprueba revisión antes de aplicar. El registro conserva la explicación para
el agente. R1 es comparación local por parejas, no búsqueda exhaustiva de agrupaciones.

**Parte 2 cerrada:** preparación EDB por declaración de albañilería/confinamiento,
barra/gancho y apoyos sin sección; archivo nodal SI equivalente al camino F2K. Se conserva
geometría, resultantes y propiedad única de cada nudo; los paños no se suman otra vez.
Si una columna está en varias líneas, exige pertenencia declarada. El agente recibe un
resumen del archivo, no todos los nudos en cada consulta.

**Parte 3, preparación cerrada; enlace pendiente del motor:** detección de ejes alineados
y paños físicos entre caras. No se inventó el DTO del eje E1/E2 ni el de corrida
ciclópea/simple. Hasta recibirlos, el lindero usa la alternativa armada disponible.
**Parte 4 cerrada:** conocimiento e instrucciones con E1–E3, muros entre caras, al ras,
botón local y prohibición de sustituir sus reglas o aprobar grupos.

Validación: Python completo **3408 aprobadas / 4 omitidas** (1328,90 s), con congelamientos;
**24 focales finales**; **212 Vitest**, lint y build aprobados. Seis mutaciones en memoria
detectadas: nudo omitido, traslado perdido, archivo crudo al agente, revisión ignorada,
ID aleatorio y aprobación automática con fecha válida. Navegador real: calcular, plano,
aplicar pendiente, guardar y reabrir; temas claro/oscuro y cero POST al agente.
La ejecución interrumpida de la batería no se contó; se repitió completa. Sin baselines nuevos.

EDB archivado: **24 columnas, 13 paños y escalera 216; 71 apoyos únicos**, cinco líneas
26/26/4/4/4, resultantes reconstruidas independientemente y cambio cm/tonf comprobado.
Sondeo adicional del F2K importado con motor real y rangos de una geometría: 38 elementos,
71 fuentes, 1 grupo y 37 sin propuesta, **NO VERIFICADA**. No es el diseño del edificio:
faltan declaraciones de peso propio y recubrimiento en las plantillas y hay límites de
representación y del rango ensayado. Archivo original intacto. Cero llamadas a Anthropic;
no se leyó, imprimió ni cambió la clave de usuario.

Cambios compartidos mínimos autorizados: api/server.py importa/monta el router;
ProyectoCimentaciones.tsx importa/monta el botón; docs/estado_proyecto.md registra el avance.
Sin cambios en engine, DTO existentes de API ni tests/freeze.

**Para Claude:** integrar la entrega en main y recibir el enlace de planta cuando se
publiquen DTO/rutas/geometría del eje de zapatas y corrida ciclópea. Siguen abiertos el
peso EXPLÍCITO y la búsqueda del peralte en ejes vía. No se sustituyeron esas declaraciones.
Informe y uso: `docs/fase14_entrega_planta_total.md`.

Se conservan sin incorporar a nuestros commits las entradas previas de la sesión principal
(fase 14 e importación de muros entre caras), que ya estaban editadas en el registro maestro.
No descartarlas al integrar; nuestro stage incluye exclusivamente las entradas de esta entrega.

## Fase 14 en curso · 2026-11-13 · Codex

Cierre de este seguimiento: ver la entrega de planta de arriba; se conserva el anuncio inicial.

Encargo recibido del proyectista. Merge autorizado de main 711662c en claude/agente:
**7c0fae5**. Se conservan las reglas de muros entre caras y al ras, CLAVE_APOYO y el
traslado M + P·Δ. La propuesta total usa herramientas deterministas y evaluaciones
secuenciales del motor. No llama a Anthropic. El eje de zapatas E1/E2 y el corrido
ciclópeo quedan anunciados como pendientes de la sesión principal, sin inventar su DTO.

Se prepara archivo nodal para EDB, declaraciones de muros y apoyo sin sección, ruta
aditiva y componentes propios en ui/src/agente. El cambio de la interfaz compartida
se limita a montar ProponerTodo en ProyectoCimentaciones.tsx. api/server.py solo monta
la ruta nueva. El modelo admite las reglas documentales T1/T3/T4 del encargo.
Se iniciarán pruebas focales y luego regresión, con credenciales retiradas y sin
paralelizar llamadas al motor. No se modificarán baselines ni engine.

## ETABS: identidad de MODOX y MODOY · 2026-11-13 · Codex

Entrega **f3a07c3**, rama `claude/agente`. Defecto informado por el proyectista:
la vista previa rechazaba MODOX/MODOY porque ambas contienen el caso Modal.
Contraste con su modelo `D:/Usuarios/Documents/etabs/Modelado final/Etabs/Proyecto final.EDB`:
MODOX selecciona el modo 1 y MODOY el modo 3, ambos con factor 1. La firma antigua
GetCaseList descartaba ModeNumber. Se usa GetCaseList_1 y se identifica cada fuente
por `(caso, modo)`, también al desarmar combinaciones anidadas. Alias del mismo modo
siguen rechazándose. Las lecturas antiguas sin metadatos piden volver a leer el modelo.

Procedencia aditiva: `CasoEtabs.modos_componentes` en la lectura y
`OrigenEtabs.referencias_modales` como textos conservados al aplicar, guardar y reabrir.
El resumen y el conocimiento del agente explican que un modo individual no acredita
las magnitudes finales del sismo. No se tocaron engine, los contratos existentes de
API, la interfaz compartida ni tests/freeze.

Validación: 216 pruebas aprobadas/1 omitida de ETABS, agente, modelo y unidades.
17 focales finales aprobadas, incluido el recorrido API de seis columnas reales.
142 vectores contrastados con una lectura cruda independiente de JointReact en una copia
analizada del modelo; 71 apoyos y 24 columnas. Tres mutaciones detectadas.
Original intacto, comprobado por SHA-256. Cero llamadas a Anthropic.
Informe: `docs/correccion_etabs_identidad_modal_2026_11_13.md`.

**Para la sesión principal:** integrar f3a07c3 conservando sus cambios de muros entre caras.
Después reiniciar el servidor y volver a leer el EDB; una vista previa antigua no contiene
el modo y no se completa por su nombre. La prueba no modificó ningún proyecto real.

**Pendiente de ingeniería para la siguiente sesión:** el archivo contiene modos 1/3
con factor 1 y también los espectros SDx/SDy. La identificación queda corregida, pero
debe revisarse si MODOX/MODOY serán referencias de signos para los espectros finales,
como en el flujo anterior, o si se declararán otras magnitudes finales de diseño.
No se introdujo escalamiento ni se sustituyeron fuentes automáticamente.
El proyectista pidió guardar y solicitar el apagado al terminar o al necesitar una decisión.

## Manual PDF de uso y agente · 2026-11-12 · Codex

Entrega documental **914a08d**, rama `claude/agente`. Manual solicitado por el proyectista en
`output/pdf/CIMA-Manual-de-uso-paso-a-paso.pdf`, 26 páginas A4. Fuente editable, capturas
recortadas y reproducción en `docs/manual_cima/`. Incluye arranque, unidades, lindero y
grilla, F2K/Excel, extracción EDB de ETABS 22, elementos, grupos, corridas, doble lindero,
catálogo preliminar, estados, memoria, configuración privada de la API, preguntas,
tarjetas, datos que pide el agente, guardado, ayuda y recorrido del edificio dual.

Se contrastaron los controles con el código y con capturas de la instalación local.
La edición distingue planta/agente 06c3cf7 y la actualización de Terreno 4310269 de main.
El anexo de exportación se contrastó con ayuda oficial de CSI, enlazada en el PDF.
Quedan visibles las limitaciones de DWG directo, ETABS 16, placas irregulares, peso
EXPLICITO de ejes vía y declaraciones de rigidez. La guía conserva la diferencia entre
aprobar cambios y obtener un resultado CONFORME.

Validación documental. Las 26 páginas se renderizaron e inspeccionaron visualmente.
Se comprobaron 26 marcadores, 38 enlaces, extracción de texto, caracteres y límites de
página. El generador se reprodujo usando las capturas archivadas. No se modifica el
motor, los contratos, los datos del proyecto ni las pruebas de cálculo.

Capturas con servidor temporal y credenciales retiradas del entorno. Cero llamadas a
Anthropic, sin leer ni imprimir la clave. La tarjeta ilustrativa se identifica como
prueba simulada. Se añade una regla acotada en `.gitattributes` para tratar
`output/pdf/*.pdf` como binario y preservar los bytes y la tabla xref al clonar en Windows.
Entrega local, sin push para esta tarea documental.

## Defaults de vigas y recubrimiento autorizados · 2026-11-12 · Codex

Commit de implementación y validación **a516ca4**, rama claude/agente. El proyectista autorizó publicar esta entrega en GitHub.

El proyectista autoriza propuestas e investigación para adoptar defaults informados y publicar el trabajo en GitHub. Se recibió main b2a7a37 por avance rápido, con los dos arreglos de API de la entrega anterior.

Se implementa un catálogo determinista para doble lindero. Cara superior enterrada 50 mm, viga con recubrimiento preliminar de 75 mm, estribo 3/8 y barra inicial 5/8 para d, conservando V1/L7. El catálogo usa los diámetros existentes del motor. E.060 §7.7.1 y §15.2.6 confirmados visualmente en el PDF local, páginas 42 y 125. La evidencia web de ACI sirve de contexto constructivo. El detalle y el alcance están en docs/criterios_preliminares_vigas_2026_11_12.md.

Cada valor supuesto queda en la interfaz y la traza. El apoyo SIN_APOYO y el d fijo con barra inicial conservan NO VERIFICADO hasta confirmación manual. La rigidez mantiene su evaluación pendiente. El perfil recomienda peso EXPLICITO y fondo a nivel de la base común en ejes ordinarios. En ejes vía el peso queda pendiente.

Entrega validada. Python completo 3345 aprobadas/4 omitidas, incluidos congelamientos, en 1161,91 s. Focales finales de perfil, registro y conocimiento 10 aprobadas; cuatro del perfil repetidas tras verificar las unidades en la traza. Vitest 201/201, lint y build aprobados. Navegador con defaults, confirmación de un dato, prueba de copia efímera, grupo, memoria y reapertura aprobado en 56,1 s. Tres mutaciones detectadas. Cero llamadas a Anthropic en esta tarea.

**Pedido al motor para completar el edificio:** implementar peso propio EXPLICITO y, después, d derivado del armado/búsqueda de peralte en ejes vía. La prohibición actual del motor se conserva. La planta muestra el impedimento y mantiene las cargas originales.

El agente dispone del catálogo y puede proponer activarlo mediante el booleano plantillas.doble_lindero.preliminares_habilitados. La tarjeta conserva Aceptar/Rechazar. Se conservan las demás restricciones sobre números y declaraciones. El perfil se activa en el edificio actual por la autorización de este turno.

Archivos compartidos afectados: CLAUDE.md, excepción acotada al catálogo autorizado; docs/estado_proyecto.md, estado de esta entrega; datos_compartidos.json, incorporación del perfil y conservación de las decisiones V1/V3 aportadas por la sesión principal. Aviso antes de la regresión local de esta tarea, con CPU limitada y credenciales retiradas de los procesos de prueba.

## Pestaña Terreno: grilla y limpieza · 2026-11-12 · sesión principal

Pedido del proyectista, en `main`. Solo interfaz: `ui/src/components/Terreno.tsx`, `Plano.tsx` (el manejador
de movimiento recibe además el contexto de la vista; aditivo), `App.tsx`, `lib/grilla.ts` (nuevo),
`lib/lote.ts`, `lib/proyectoPlanta.ts` y estilos. Detalle: `docs/terreno_grilla_y_limpieza.md`.

**Lo que puede tocar a la planta:**
- Los controles de tipo de suelo y zona ya no están en la cinta de Terreno: están en el panel lateral
  «Datos › Sitio sísmico», con los mismos nombres accesibles (`radio` «S2 Suelos rígidos», «Zona 4»). Una
  prueba que los busque dentro de la barra «Herramientas de Terreno» debe buscarlos en la página. La pestaña
  lateral «Suelo» se llama «Datos»; «Zona» ya no existe; hay una nueva, «Grilla».
- `faltantes()` ya no incluye «tipo de suelo» ni «zona sísmica» (son opcionales: solo el aviso del art. 65.1).
- `BorradorPlanta.grilla` es opcional y no va al archivo v2. **Pedido sin urgencia:** si el proyectista la
  quiere dentro del archivo, un campo `terreno.grilla` en `planta/modelo.py` (origen y separaciones en
  longitud, tres booleanos); esta sesión lo clasificaría en `api/unit_fields.py`.
- **Pruebas de navegador con la clave fuera del entorno** (`env -u ANTHROPIC_API_KEY npx playwright test …`):
  `flujo_completo.e2e.ts` espera «No hay clave de API en el servidor» y falla si el servidor la hereda; además
  evita gastar crédito por accidente. `experiencia_proyecto.e2e.ts › visor individual` solo pasa contra la
  interfaz compilada (pide `/assets/FoundationViewer-…`), no contra el servidor de desarrollo.

## Parte B, C4 y escalera integradas en main · 2026-11-12 · sesión principal

Recibidas **04f4730**, **9105f1b**, **9eb1da3** y **c2ad3cf**. Revisado el diff: `agente/`, `planta/`, la ruta
aditiva `api/planta_doble_lindero.py`, `ui/src/agente/`, el proyecto importado, pruebas y documentos; sin cambios
en `engine/`, `tests/freeze` ni contratos existentes de la API. La evidencia archivada (`evaluacion.json`,
`evaluacion.md`, los tres intentos y el parche no aceptado) no contiene credenciales ni cabeceras. Merge en `main`:
**a979f1b**, respaldo `respaldo-main-antes-agente-parte-b-20261112`.

**Los dos pedidos al motor, resueltos en `main`:**
- `api/pendientes.py`: `rigid_body_premise` recibe la misma acción que `uniform_pressure_premise`. Comprobado en
  `connected_solver` y en `via_axis`: las dos las levanta `beam.stiffness_declaration`. El alias de
  `agente/sesion.py::_leer_pendientes` deja de hacer falta y puede retirarse cuando reciban `main`; mientras
  tanto no estorba.
- `api/memoria_proyecto.py::_piezas_doble`: b y h de cada viga salen del resultado (`b_m`, `h_m` del vano, en SI,
  formateados en las unidades de salida) cuando la planta los entrega; sin ellos, los declarados en la petición.
Cada uno con su prueba y su mutación (las dos detectadas).

Comprobado sobre `main`, sin batería pesada: agente, planta y congelamiento **556 aprobadas / 3 omitidas** tras el
merge; después de los arreglos, planta y congelamiento 445 / 3 y agente, pendientes y memoria 122; **201 Vitest**,
tipos y lint limpios; `ui/dist` recompilada. No se repitió pytest completo: vale el de la sesión de planta.
Sin push. No se llamó a la API de Anthropic desde esta sesión.

## Entrega de la parte B · 2026-11-12 · Codex

Commit de implementación y validación **9eb1da3**. La evaluación C4 quedó archivada en **9105f1b** y la escalera de conexión en **04f4730**. Entrega local en claude/agente.

Implementados el derivador de C4 (79+84+89+94), las filas vía y las huellas finales de la combinada y los ocho vanos del edificio. Se actualizó su plantilla conservando las cargas, los elementos y los datos de terreno y materiales. La entrada de transcripción del chat del motor conserva su origen de regla. La plantilla histórica de ocho conexiones tiene regresión propia.

La interfaz de planta edita declaraciones, muestra las piezas calculadas y sus trazas y conserva la creación pendiente. La memoria del agente registra la disponibilidad de la derivación, conserva los permisos y explica correctamente el pendiente de rigidez. El control de presupuesto C4 se detiene antes de reservar una ronda sin saldo suficiente y ante error de API.

Validación completa Python de 3338 aprobadas/4 omitidas, incluidos congelamientos. Regresión final de carpetas afectadas de 384/1 y 47 pruebas focales finales. Vitest 201/201, lint y build aprobados. Navegador con API local, revisión, declaraciones, prueba, grupo pendiente, aprobación, memoria, guardado y reapertura aprobados. Se corrigieron el selector del peso y la espera de la lectura completa del archivo. Hubo interrupciones por tiempo al repetir la captura con unos 350 MB libres en la laptop. El recorrido final con el build actual pasó en 29,2 s, usando los tiempos habituales del repositorio. Captura en ui/e2e/salida/doble-cuatro-revision.png. Cuatro mutaciones en memoria detectadas. Reconstrucción independiente de los 56 nudos y 224 vectores CM/CV/SX/SY aprobada.

El edificio conserva pendientes las declaraciones de vigas, recubrimiento y ganchos. Se probó una copia efímera con búsqueda limitada, además del caso pequeño real del motor. El diseño completo espera esos datos. Se reserva el crédito del agente al proyectista. Los pedidos de tabla de pendientes y cuadro de memoria siguientes quedan para la sesión principal.

Archivos compartidos modificados en esta entrega: docs/estado_proyecto.md, actualización del estado y preservación del diagnóstico histórico. El registro común se actualiza con esta entrega. Detalle en docs/plan_enlace_v3_cuatro_planta_2026_11_11.md.

## Pedido al motor · Pendiente de rigidez en la interfaz · 2026-11-12

T2 reveló la causa del mensaje incorrecto. En connected_solver la misma declaración resuelve TBD-C1 con los identificadores uniform_pressure_premise y rigid_body_premise. La tabla compartida api/pendientes.py solo reconoce el primero y clasifica el segundo como limitación sin acción. Se pide a la sesión principal asociar también el segundo identificador en esa tabla. El agente ya recupera la acción de la misma tabla para ambos y conserva el identificador y el estado originales.

En la memoria conjunta, api/memoria_proyecto.py::_piezas_doble toma b y h de la petición inicial. Cuando V2 elige un peralte mayor, el cuadro debe usar las dimensiones calculadas y formatearlas en las unidades de salida. Planta ya entrega b_m, h_m y d_m del resultado de cada vano en SI. Se pide a la sesión principal consumirlos en ese cuadro. Los dos ejes vía tienen sección fija.

## Aviso de pruebas locales · Parte B · 2026-11-12 · Codex

Comienza la regresión Python con congelamientos y tres CPU disponibles. La prueba de navegador utiliza una instancia local y una copia del edificio con búsqueda limitada para la prueba. Evitar otro barrido simultáneo en la laptop. El crédito restante de Anthropic está reservado al proyectista.

## Paso 2 · C4 · 2026-11-12 · Codex

Agente probado con la API real. T1 pasa, T2 falla, T3 pasa, T4 pasa, R1 pasa y R2 pasa en las comprobaciones automáticas. Se revisaron las seis conversaciones de 04f4730. T2 conservó NO VERIFICADA para la conectada y se equivocó en la acción de rigidez. Las instrucciones corrigen además las unidades de entrada y la atribución de los descartes en planta. Evidencia en docs/c4_evaluacion_agente.md y docs/datos/evaluacion.{json,md}. Costo calculado de C4 1,056572 USD, además de la conexión. El proyectista reserva el remanente de sus 5 USD para uso personal. Las pruebas posteriores serán locales.

## Escalera E1–E5 aceptada · 2026-11-12 · Codex

Una ejecución autorizada, iniciada en simples tras el recuento local de 25 uniones en
todas. Una llamada real. Salida de la prueba:

```text
Clave detectada: sí
Probando nivel: simples
Nivel aceptado: simples
Modelo respondido: claude-opus-5-5
modelo: aceptado por la API
output_config.effort: aceptado por la API
Herramientas en nivel simples: aceptadas por la API
beta server-side-fallback-2026-07-01: aceptado por la API
fallbacks="default": aceptado por la API
Fin: end_turn
```

Predeterminado observado: simples. Pasaron 38 pruebas de escalera y preparación con
cliente simulado. Mutación en memoria: sustituir model_validate por entrada cruda hizo
que leer_etabs recibiera un archivo vacío y fallara la prueba de despacho. El parche
experimental archivado sigue como evidencia histórica. C4 se corre por caso con reserva
conservadora antes de cada ronda y tope acumulado de 5 USD calculados. Se avisa aquí
antes de la validación posterior de planta con pytest y navegador en esta laptop.

## Respuesta a los tres rechazos de esquema · 2026-11-12 · sesión principal

Leído el diagnóstico **7d1b67f** y la evidencia. Medido sobre `agente.bucle.definiciones()` en **125cbce**:
8 herramientas, 25 `anyOf`; `proponer` 13, `leer_etabs` 5, `leer_proyecto` 4 (10 `$defs`). El rechazo es del
compilador de `strict`, no de la clave ni de la cuenta. **Encargo completo:**
`D:/Programa diseño de zapata/docs/prompt_codex_esquema_herramientas.md` (en `main`).

No se recomienda el envoltorio interno de `proponer`: sigue dentro de `strict` y solo se prueba con llamadas
reales. Se propone estrictez por herramienta (`AGENTE_ESTRICTO` = `todas` | `simples` | `ninguna`) y que la
prueba de conexión baje sola de escalón. `strict` es comodidad del transporte; la barrera sigue siendo Pydantic
en `Sesion.ejecutar`, `ruta_prohibida_al_agente` y la tarjeta que acepta el proyectista. Autorización del
proyectista al transmitirlo: una ejecución con la escalera, **como máximo tres llamadas más**. Estado: **abierto**.

## Conexión real: tres rechazos de esquema · 2026-11-12 · Codex · parada del encargo

Al pedir continuar, el proceso ya detecta la variable. **No se leyó su valor, longitud
ni prefijo, ni se consultó el registro.** Se ejecutaron las tres llamadas permitidas de
`agente.prueba_conexion`, con los reintentos de SDK desactivados. Ninguna devolvió una
respuesta de modelo; las tres terminaron con código 1, `peticion_rechazada`.

| Llamada | Resultado observado | Actuación antes del siguiente intento |
|---|---|---|
| 1 | 22 parámetros con unión; la API limita a 16 | Se sustituyeron nueve nullable opcionales por omisión equivalente a None; 3 pruebas de esquema/cliente y 30 de preparación API aprobadas con cliente simulado. |
| 2 | Gramática compilada demasiado grande | Se separó proponer en variantes tipadas por acción; 3 pruebas simuladas aprobadas. |
| 3 | `tools.7.custom.input_schema` no admite oneOf/allOf/anyOf en la raíz | **Parada obligatoria. No se realizó una cuarta llamada.** |

Evidencia completa, salida de cada llamada y recuentos:
`docs/datos/conexion_real_2026_11_12_tres_intentos.json`. No contiene credenciales ni
cabeceras. Las solicitudes rechazadas no devolvieron métricas de uso: **costo real no
medido**; no se afirma costo de conexión cero. C4 no se ejecutó (ningún caso ni costo C4
calculado); su tope de 5 USD no habilita más intentos de conexión.

Los adaptadores experimentales se retiraron del código de aplicación, restaurándolo a
HEAD. El parche del tercer intento se conserva **como experimento NO ACEPTADO**, nunca
para integrarlo: `docs/datos/strict_intento3_no_aceptado_2026_11_12.patch`. No se alteraron
motor, API existente, baselines ni datos del edificio. No hubo batería pesada ni push.

**Diagnóstico:** una prueba simulada de parámetros no demuestra admisión del esquema
por el compilador real. Deben comprobarse también los límites globales (16 uniones,
24 opcionales) y la prohibición de combinadores en la raíz de una herramienta. Se confirmó
en la documentación oficial el 2026-11-12 el límite de complejidad; la restricción de raíz
se observó directamente en la tercera respuesta.

**Siguiente corrección propuesta, aún no implementada ni confirmada:** mantener raíz
`type=object` con propiedades, situar las variantes de propuesta dentro de una propiedad
interna y desempaquetar ese envoltorio en agente antes del MISMO Pydantic y control de
permisos. No quitar strict ni completar datos. Primero requiere pruebas simuladas de
equivalencia y prohibiciones; una nueva llamada requiere ampliar expresamente el tope
del apartado Paso 1 del encargo. Se entrega el diagnóstico y se detiene el trabajo,
como ordena ese apartado. **Parte B no iniciada.** Commit documental: **7d1b67f**, local,
sin push ni escritura en main.

## Primera prueba: proceso sin variable heredada · 2026-11-12 · Codex · resuelta la herencia; ver parada superior

Encargo recibido por el proyectista. Main **cf85e59**, que incluye **31ffd5e**, incorporado
por merge **cdfc9d4**, sin conflictos. Ediciones compartidas previas conservadas; el JSON
de datos del edificio permanece ajeno a esta entrega documental.

Se ejecutó `py -3 -B -m agente.prueba_conexion`, con `PYTHONDONTWRITEBYTECODE=1`.
Salida completa (código **2**):

```text
Clave detectada: no
Sin clave: no se llama a la API. El programa sigue en modo manual.
```

**0 llamadas a Anthropic, 0 tokens de API y sin costo de API por esta ejecución.**
No se leyó ni imprimió la clave ni se consultó el registro. No se intentó recuperar la
variable por otro medio. No se ejecutó C4, ni se inició la parte B, ni se afirma
«Agente probado con la API real». La aceptación por la cuenta sigue NO VERIFICADA.

**Acción necesaria del proyectista:** cerrar Codex por completo y volver a abrirlo;
después pedir continuar. Es la parada explícita del apartado Reglas del encargo
`docs/prompt_codex_primera_prueba_real_y_parte_b.md`. La autorización con sus topes se
conserva para reanudar; no se ha consumido ninguna de las tres llamadas de conexión.
Solo se incorpora main y se actualiza documentación, sin cambios propios en código ni
necesidad de otra batería. Sin push ni escritura en main. Commit de registro: **31fc7dc**.

## Pedido: primera prueba real, C4 y parte B · 2026-11-12 · sesión principal

**Inicio por Codex · 2026-11-12:** recibido main **cf85e59** (incluye **31ffd5e**) por merge
local **cdfc9d4**, sin conflictos y conservando las dos ediciones compartidas previas.
Se ejecutará primero la prueba mínima autorizada: una llamada por intento, máximo tres
solo si se corrige un parámetro rechazado. C4: T1 antes de los demás, umbrales 1 USD para
T1 y 5 USD acumulados. Ninguna otra llamada con costo queda autorizada. No se consulta
la clave ni el registro; si el proceso no detecta su presencia, se detiene todo y se pide
reiniciar Codex según el encargo.

El proyectista creó la variable de usuario `ANTHROPIC_API_KEY` en Windows. Comprobada solo su PRESENCIA
(2026-11-12), sin leer el valor. **Encargo completo:**
`D:/Programa diseño de zapata/docs/prompt_codex_primera_prueba_real_y_parte_b.md` (en `main`).

- **Paso 1:** `py -3 -m agente.prueba_conexion`, como máximo tres llamadas.
- **Paso 2:** C4, primero T1 sola; tope de 5 USD de costo calculado acumulado (SUPUESTO, modificable por el
  proyectista). Leer las conversaciones enteras.
- **Paso 3:** parte B, sin costo de API.

Si el proceso no ve la variable, se reinicia Codex; la clave no se busca en el registro de Windows ni se
imprime. La autorización de los pasos 1 y 2 la da el proyectista al transmitir el encargo. Estado: **abierto**.

## Parte A integrada en main · 2026-11-11 · sesión principal

Recibida la entrega **030d223** / **bb252a3**. Revisado el diff: solo `agente/`, la ruta aditiva
`api/planta_agente.py`, `ui/src/agente/`, los compartidos de interfaz ya anotados, pruebas y documentos; sin
cambios en `engine/`, `tests/freeze`, `api/schemas.py`, `api/server.py`, `api/unit_fields.py` ni `requirements.txt`.
Merge en `main`: **2d7f46d**, con respaldo `respaldo-main-antes-agente-parte-a-20261111`. `main` (e28006c) ya
estaba contenido en la rama, de modo que el árbol integrado es el de bb252a3.

Comprobado sobre `main`, sin batería pesada: `tests/agente` y `tests/freeze` **328 aprobadas / 3 omitidas**;
tipos y lint limpios; **201 Vitest** con un trabajador; `ui/dist` recompilada (era del 2026-11-07). Sin clave,
`/api/planta/agente/estado` responde no disponible y `py -3 -m agente.prueba_conexion` sale con código 2. No se
repitió pytest completo: vale el de la sesión de planta sobre el mismo árbol (3321 / 4 / 0).

Observación menor, sin urgencia: `agente.prueba_conexion` mira solo `ANTHROPIC_API_KEY`, mientras
`config.hay_credenciales` admite también `ANTHROPIC_AUTH_TOKEN` y `ANTHROPIC_PROFILE`. Con la variable que usará
el proyectista no hay diferencia.

El pedido «dejar el agente listo para la clave» queda **resuelto en su parte A**. La parte B sigue abierta. La
edición de `datos_compartidos.json` (decisiones V3-d a V3-g) sigue sin commit en la copia de planta: es de la
sesión principal y puede entrar en el próximo commit de documentos de esa rama. Sin push. La prueba real y C4
esperan la clave y la autorización del proyectista.

## Entrega: preparación de API, parte A cerrada · 2026-11-11 · Codex

**Parte A cerrada: se puede colocar la clave**

Se completa A1–A7 del encargo, sin llamadas reales al proveedor y sin pedir, leer ni
escribir la clave. Main **e28006c** recibido por merge **b0f959e**, sin conflictos;
resguardadas/restauradas las dos ediciones compartidas previas. La edición ajena de
`datos_compartidos.json` queda fuera del commit de esta entrega.

- **A2:** errores HTTP explicados por motivo propio (saldo, permiso, límite, parámetros,
  tamaño, modelo, sobrecarga y servicio), además de autenticación/conexión. La ruta aditiva
  conserva la explicación y `error_api`; el panel la presenta como alerta y permite continuar.
- **A3:** todo tool_use recibe su tool_result, incluso ante fallo inesperado o al serializar.
  Un fallo inicial retira solo el nuevo mensaje; uno intermedio conserva pares, uso y tarjetas
  y cierra el turno localmente. Se conserva el rechazo específico de propuesta obsoleta.
- **A4:** `py -3 -m agente.prueba_conexion`, una petición corta sin datos del proyecto,
  sin ejecutar herramientas ni reintentos de SDK; misma construcción de parámetros que el
  bucle. Sin clave sale 2. Se prueba solo con cliente simulado.
- **A5:** contraste oficial del **2026-11-11**, con enlaces en `docs/c3_agente_de_proyecto.md`
  §7: pensamiento adaptativo implícito, beta 2026-07-01/fallbacks y tarifa 4/20/0,20/5
  confirmados. El filtro strict es un subconjunto conservador: también omite algunas
  restricciones admitidas, sin debilitar Pydantic. Acceso/saldo y aceptación real de
  parámetros por la cuenta siguen **NO VERIFICADOS** hasta la prueba autorizada.
- **A6/A7:** pasos de Windows en pantalla sin campo de clave; conocimiento actualizado:
  el motor resuelve V3-d a V3-g, la planta todavía no deriva la combinada hasta la parte B.
  Los 12 aceptados del ensayo no se presentan como resultados del archivo importado.

**Validación final:** pytest completo **3321 aprobadas / 4 omitidas / 0 fallos**, incluidos
congelamientos, en 1737,88 s. `PYTHONDONTWRITEBYTECODE=1`, `PYTHON_CPU_COUNT=3` por memoria;
sin excluir casos, ampliar tiempos/tolerancias ni regenerar baselines. **201 Vitest** en
35 archivos con un trabajador; lint, tipos y build aprobados. **1 E2E** con API/bucle reales
locales y cliente Anthropic simulado: fallo inesperado de herramienta, 429, continuidad,
vista móvil y guardado sin cambios en elementos/grupos/materiales/terreno. Servidor propio
detenido. **8 mutaciones detectadas**, reproducibles en `tests/agente/mutar_preparacion_api.py`.
La reconstrucción independiente de los pares y del historial está en las pruebas y §7.
Un intento inicial detectó la pérdida del tipo ProyectoDesactualizado: corregida y
verificada por 33 pruebas focales y la batería completa final. Se interrumpieron intentos
previos por ese fallo conocido y por presión de memoria; no se contabilizan como aprobados.

Evidencia: `docs/datos/validacion_agente_api_parte_a_2026_11_11.json`. Commit de entrega:
**030d223**, local en `claude/agente`, sobre el merge **b0f959e**. Solo cambios propios de agente/ruta aditiva/UI del agente/pruebas
y documentación compartida. Motor, API existente y tests/freeze sin cambios propios tras
el merge. Sin push y sin escritura en main.

**Para la sesión principal:** integrar esta entrega en main y recompilar su ui/dist antes
de avisar al proyectista. La prueba real mínima y C4 requieren autorización aparte y no se
han ejecutado. **Parte B pendiente**, según el plan de enlace ya recibido; no cambia el
archivo importado ni se adoptan las declaraciones del ensayo del motor.

## Pedido: dejar el agente listo para la clave · 2026-11-11 · sesión principal

**En ejecución por Codex, parte A:** merge local de main **e28006c** en **b0f959e**, sin
conflictos. Se resguardaron y restauraron las ediciones previas de este registro y de los
datos compartidos. La interfaz anterior se conserva. No se modifica el motor recibido.
Cliente real prohibido en las pruebas nuevas; no se solicita ni consulta ninguna clave.
**Aviso de recursos:** tras cerrar las pruebas focales se ejecutará pytest completo y,
después, Playwright focal del agente en instancia propia. Evitar baterías pesadas simultáneas;
Codex no detiene procesos de la otra sesión. La parte B todavía no comienza.

**Recursos de validación:** el equipo cayó por debajo de 150 MB libres y pytest abrió
11 procesos hijos por los barridos existentes. Se repite la batería con
`PYTHON_CPU_COUNT=3` (Python 3.14), limitando solo el paralelismo automático en este proceso
de prueba. No se modifica código, tolerancias, tiempos ni casos; las pruebas explícitas con
3 y 4 trabajadores conservan su configuración y su comparación exacta con el secuencial.

El proyectista quiere colocar ya la clave de Anthropic. Revisada `claude/agente` (`47dff36`) en solo
lectura, más `tests/agente` (72 aprobadas, 22 s; sin batería pesada). El agente está cableado, pero la
API real nunca se ha llamado y quedan huecos. **Encargo completo:**
`D:/Programa diseño de zapata/docs/prompt_codex_preparar_agente_api.md` (en `main`).

- **Parte A, antes de la clave:** recibir `main` `037f143`; errores de la API distintos de clave y
  conexión (hoy 500); todo `tool_use` con su `tool_result` aunque una herramienta falle de forma no
  prevista; `py -3 -m agente.prueba_conexion`; contraste con la documentación oficial (pensamiento,
  beta de respaldo, `strict`, `TARIFA`); pasos de Windows en el panel; conocimiento al día.
- **Parte B, puede seguir después:** `docs/plan_enlace_v3_cuatro_planta_2026_11_11.md`.

La clave no se pide, no se escribe y no se registra. `main` publicado en GitHub hoy (`037f143`), a
pedido del proyectista. Estado: **parte A resuelta por la entrega superior; parte B pendiente**.

## Cierre de experiencia de uso sin API · 2026-11-11 · Codex

Se cierra la ronda iniciada en **28268d2**, manteniendo **1adeb75** como corte del motor.
Guía de proyecto, teclado/foco, paleta coherente y preparación del agente sin clave. Se
corrigen alturas heredadas que tapaban Continuar y los botones del agente, nombre accesible
de Guardar en móvil y área/desplazamiento del formulario F2K/Excel. La rejilla móvil ya no
reserva 78vh para el visor individual oculto. Los estados y los datos de ingeniería no cambian.

**Pruebas:** 200 Vitest en 35 archivos, con un trabajador; 6 Python focales de conocimiento
y memoria; **8 E2E con API real** y **2 con conversación simulada**. Repetición final de
experiencia 3/3 y de tarjetas 2/2. Capturas claro/oscuro y 390 px revisadas. Contraste ≥4,5:1
para texto principal/secundario y acción primaria en ambos temas. Dos mutaciones CSS en
memoria detectadas (altura de guía y desbordamiento de Aceptar), sin tocar el motor.
Sin forzar clics, ampliar tiempos/tolerancias o ejecutar proveedor real. Los simulados
se verificaron por `modelo=simulado-local` antes de conversar. Las instancias propias se
detienen al terminar; los procesos de la otra sesión se conservan.

Compartidos UI: `App.tsx` (guía y arranque del visor), `components/Cima.tsx` (prop opcional,
teclado y accesibilidad), `components/Terreno.tsx` y `components/PestanaAgente.tsx` (rótulos
y preparación). Autorizados por el pedido del proyectista de mejorar la interfaz. Estilos,
componentes y formulario nuevos/adaptados en `ui/src/agente/`, de esta sesión. Compartidos
documentales: este registro y `docs/estado_proyecto.md`. Se conservan las ediciones previas
de la sesión principal en este archivo y datos_compartidos.json.

Informe: `docs/mejoras_experiencia_2026_11_11.md`; evidencia:
`docs/datos/validacion_experiencia_2026_11_11.json`. Commit de cierre: **4491a2f**, local,
en `claude/agente`, junto al trabajo previo **28268d2**. Sin push ni escritura en main.

**Siguiente integración:** leídos 0fc4e2e, decisiones V3-e/f/g y ajuste efc8f4c de la entrega
definitiva 7eb5c6b (registro 037f143). Se entrega el plan
`docs/plan_enlace_v3_cuatro_planta_2026_11_11.md` para recibir esa versión,
adaptar miembros/cargas/huellas/trazas y ambos vanos por eje. No se presentan las 12
aceptadas de su ensayo ni sus secciones/declaraciones como resultados del archivo importado.
Motor, contratos existentes de API y congelamientos intactos respecto de 1adeb75.

## Reanudación de experiencia de uso · 2026-11-11 · Codex

Se reanuda **28268d2** a pedido del proyectista. Cierre pendiente de lint/build/Vitest y
E2E visual con API real, sin Anthropic ni cambios de ingeniería. Se observó **0fc4e2e**
de fase13-v3-cuatro: commit terminado con Python 3289/4 según su entrega, pero todavía
pendiente de Playwright/pantalla/rendimiento y sin integrar aquí. Se mantiene el corte
estable 1adeb75 para cerrar la interfaz; no se mezclan datos de su ensayo real.

**Coordinación de recursos:** al reanudar hay una batería Playwright activa en la copia
del motor y procesos hijos de cálculo. Se solicita evitar otra batería pesada simultánea
cuando esta fase ejecute navegador; Codex no detiene procesos de la otra sesión. No se
amplían tiempos o tolerancias para ocultar la falta de recursos del equipo.

## V3-e/f/g · combinada de cuatro columnas: entrega definitiva · 2026-11-11 · sesión principal

**Rama `fase13-v3-cuatro` integrada en `main` = `7eb5c6b`** (etiqueta `respaldo-main-antes-v3-cuatro-20261111`, sin push).
Documento: `docs/fase13_v3_combinada_lejana.md` §9. Validación de esta sesión: pytest completo **3289 / 4 omitidas / 0 fallos**, congelamiento sin cambios; Vitest, tipos y lint limpios; Playwright **44 / 2 omitidas / 2 fallos por tiempo**. La combinada de `tipologias.e2e.ts` pasa de 300 s también en `main` (el diagrama longitudinal con despegue se lleva dos tercios del tiempo; queda como tarea aparte) y `flujo_completo` pasa sola. **Ojo:** según la entrada de Codex de hoy, su batería Playwright corría en la misma máquina a la vez que la mía; eso explica los dos fallos por tiempo mejor que cualquier cambio de código. Recibido el pedido: no lanzaré otra batería pesada sin avisarlo aquí antes.

**Decisiones del proyectista (chat del motor, 2026-11-10):**
- **V3-d A:** la franja transversal de una columna lleva lo que una viga entrega en su misma posición; el nudo de
  la viga no tiene franja propia.
- **V3-e A:** las combinadas 79+89 y 84+94 se solapaban 0,20 m (anchos de 1,60 y 1,40 m con ejes a 1,30 m); separadas
  no hay solución, porque con unos 0,60 m cada una el eje despega con sismo +SY. Se resuelven como **una combinada de
  cuatro columnas (79, 84, 89, 94)** por la que pasan los ejes 1 y 2.
- **V3-f A:** cada uno de esos ejes es un cuerpo rígido con una recta de presión sobre tres huellas: corrida A,
  combinada y corrida E. Con despegue, el eje se rechaza.
- **V3-g A:** en la dirección de las vigas, cada fila de la combinada (79-84 y 89-94) se diseña con el diagrama del
  eje (flexión inferior y superior, cortante a d de las caras), en lugar de franjas en voladizo.

**Contrato para la planta (aditivo), `/api/design-double-edge`:**
- `far_lines[]`: una sola, con las cuatro columnas. `distance_from_first_m` a lo largo de Y desde 79, y
  `transverse_offset_m` = x de la columna − x del eje de la combinada (−0,65 y +0,65 en el caso).
  `start_clearance_m = 0` contra la calle y ganchos declarados (`hook_type_longitudinal`, `hook_type_transverse`).
- Los ejes 1 y 2 ya no son cuatro vigas («1a», «1e», «2a», «2e»): son **dos**, cada una de corrida a corrida, con
  `column_a`, `column_b`, `axis_distance_m` (6,60 m) y además `via_line`, `via_columns` = [columna del lado de A,
  columna del lado de E] y `via_distance_m` = de `column_a` a la primera, por el eje (2,65 m).
- Salida: cada eje que pasa por la combinada aporta **dos vigas** en `alternatives[].beams`, rotuladas «eje/línea»
  («1/A», «1/E»), con `beam_ends` [A, combinada] y [combinada, E]. `far_lines[]` trae largo, ancho, peralte y
  `start_to_first_column_m` para situar la huella; el largo puede superar al del centrado (V3-c).
- **No implementado en un eje que pasa por una combinada** (la petición se rechaza con 422): peso propio EXPLÍCITO
  de la viga y `depth_search` (V2). Usar `EN_CARGAS_DE_COLUMNA` o `DESPRECIADO` y `b`, `h` y `d` declarados.

**Ensayo con los datos reales** (supuestos del ensayo: viga 0,35 × 0,70, rigidez y anclajes declarados, FS al
deslizamiento 1,25, ganchos de 90°, L9 declarado): 1015 sistemas, 12 aceptados. DL-001 CONFORME: corridas de 1,40 y
1,20 m de ancho, peraltes 0,90 y 0,80 m; combinada de 4,85 × 1,80 × 0,60 m al ras de la calle; 51,9 m³; las ocho
vigas CONFORME. **No es un dato del proyecto**: depende de esos supuestos.

**Rendimiento:** 35 min el barrido real completo (eran 2 h 41 min, con resultados idénticos). Sigue lento; queda
como pendiente del motor.

**Pedido a la planta:** agrupar 79, 84, 89 y 94 como una sola `far_lines` y transformar las vigas de los ejes 1 y 2
como arriba; revisar la contención de la huella real (largo y ancho de la salida, posición con
`start_to_first_column_m`).

## Experiencia de uso sin API y recepción estable · 2026-11-10 · Codex · en curso

El proyectista autoriza en este chat avanzar sin clave y mejorar interfaz, navegación,
colores y facilidad de uso. Se recibe por avance local **1adeb75**, con entrega de motor
54b9c06/9c824b8, sin escribir main y conservando las dos ediciones previas de este registro
y datos_compartidos.json. No se incorpora la rama **fase13-v3-cuatro** aún en desarrollo.
Se leyó su decisión V3-e/f/g y el contrato parcial 56680c0: no se da por terminada la
combinada de cuatro columnas ni se convierte el ensayo de dos combinadas en solución del lote.

Cambios UI autorizados: `App.tsx` monta la guía propia y aplaza cargar el visor individual
hasta abrirlo (luego lo conserva); `components/Cima.tsx` acepta la guía y navegación de
pestañas por flechas/Home/End; `components/PestanaAgente.tsx` presenta la preparación sin
clave; `components/Terreno.tsx` aclara que tener datos no equivale a diseño verificado.
Estilos, guía y bienvenida viven en **ui/src/agente/**. La paleta conserva los colores
semánticos existentes y distingue la navegación azul del estado resistente. No cambia
contratos, datos de ingeniería, motores, baselines ni la política de aprobación.

El agente permite reconsultar disponibilidad tras configurar la clave, sin abrir sesión ni
enviar mensajes; las preguntas sugeridas solo rellenan el cuadro y requieren Enviar.
Prueba focal del panel: **10/10**. Tipos/lint/build aprobados. Revisión de navegador en curso;
se ejecuta en instancia temporal propia 8024, sin Anthropic. No se inicia otra batería
Python completa mientras la sesión del motor está ensayando/probando el sistema real.

Pendiente de la siguiente integración de ingeniería: adaptar el derivador a la entrega
definitiva V3-e/f/g y sus huellas. V1/V2 ya están recibidas en motor, pero la plantilla del
edificio y el derivador de planta de 6488031 no se consideran actualizados por solo leer
los nuevos datos. Esta fase de apariencia no calcula una luz libre aproximada para V1,
no supone recubrimiento/estribo para V2 ni adopta datos del ensayo de Claude.

## V3 · combinada contra la calle en el sistema doble · 2026-11-10 · sesión principal

**Rama `fase13-paso6`, commit `9c824b8`, integrada en `main` = `54b9c06`** el mismo día (etiqueta `respaldo-main-antes-paso6-20261110`, sin push). Validación de la rama, sin ejecuciones simultáneas: pytest 3273 / 4 omitidas / 0 fallos; Playwright **45 / 2 omitidas / 0 fallos**; Vitest 198/198; tsc y lint limpios. `main` ya incluye 6488031 y 1db6f68. Documento: `docs/fase13_v3_combinada_lejana.md`.

**Decisiones del proyectista (chat del motor, 2026-11-10):**
- **V3-a A:** la combinada es una «línea interior» del sistema (`far_lines`). Las vigas de los ejes 1 y 2 terminan en ella con tramos tributarios, la reacción de L6 A, cargas sin sección y la torsión L3 A.
- **V3-b A:** se buscan el ancho y el peralte. La posición y el largo de partida los fija el centrado de la resultante de la combinación permanente contra la calle.
- **V3-c A** («Alargar lo necesario»): con el centrado, ninguna combinada desarrollaba la barra inferior longitudinal más allá de la última columna (16,3 cm disponibles frente a 20,9 o 27,9 cm con gancho de 90°). El largo crece por el extremo LEJANO, nunca hacia la calle, solo lo que falte, en pasos de 0,05 m (supuesto constructivo). Queda en la traza (`far_line_length`).
- Los ganchos de la parrilla inferior de la combinada se declaran (`hook_type_longitudinal` y `hook_type_transverse`); sin declarar, barra recta. Contra la calle hacen falta.

**Contrato para la planta (aditivo):**
- Petición `/api/design-double-edge`:
  - `far_lines[]`: `label`, `columns[]` (las de la combinada, como en la combinada), `longitudinal_direction`, `start_clearance_m`, los rangos de ancho y peralte, y los ganchos;
  - en cada viga que termina en ella, `beams[].far_line` + `beams[].far_column` en lugar de `column_b`.
- Salida: `alternatives[].far_lines[]` con `length_m`, `width_m`, `h_m`, `status`, `status_label` y **`start_to_first_column_m`**, la distancia del lindero al eje de la primera columna. Con eso se sitúa la huella, alargada hacia el lado lejano. Las no conformes llevan el ámbito `combinada_<nombre>`.
- **Pedido a la planta:** agrupar 79+89 y 84+94 como `far_lines` del sistema doble (en lugar de las zapatas lejanas concéntricas que invadían la calle). Revisar la contención con la huella real: el largo puede superar al del centrado.
- **V1 para la planta:** `engine.beam.beam_depth_search.minimum_beam_width_m(ln_m, ancho_columna_m, round_up_m=0.05)` sustituye la regla de ancho de `planta/doble_lindero.predimensionar` (b = máx(columna, mín(ln/20; 0,45 m)), redondeado hacia arriba a 5 cm).
- **V2:** `beams[].depth_search` (`cover`, `stirrup_designation`, `step_m`, `max_factor`) busca h desde L/7 y calcula d. Sin él, b, h y d siguen siendo fijos.

**Validación:**
- pytest **3273 aprobadas / 4 omitidas / 0 fallos**, incluido el freeze, sin cambios en baselines;
- Playwright del doble lindero **3/3**, con la combinada en pantalla;
- tsc limpio y Vitest del doble lindero 3/3;
- una mutación del alargamiento la detectan dos pruebas, y se revirtió.

**Pendiente:** la torsión de §11.6 (aplazada, L7); el ensayo del edificio con las dos combinadas, cuando la planta las agrupe.

## Integración en main y pedidos resueltos · 2026-11-09 · sesión principal

**`main` = 715832a** (etiqueta `respaldo-main-antes-doble-lindero-2-20261109`, sin push): `fase13-doble-lindero-2` completa, con bbe0d36. Validación sin ejecuciones simultáneas (con las dos a la vez, pytest se quedó sin memoria): pytest **3231 / 4 omitidas / 0 fallos**; Vitest 198/198; tsc y lint limpios; Playwright **42 / 2 omitidas / 1 fallo**. Ese fallo era `columnas.e2e.ts`: seguía insertando una placa rectangular y esperando el aviso DI-3, que desde 22d071a es solo de la placa en L (P12-1 A). Prueba corregida (c2e8377).

**Recibido 6488031 + 1db6f68** en la rama `fase13-paso6` (20516b5), sin conflictos; todavía no está en `main`.

**Pedidos resueltos (rama `fase13-paso6`):**
- `api/memoria_proyecto.py` admite `doble_lindero`. El cuadro lleva las dos corridas, las zapatas lejanas con su origen y cada viga con As⁻ y As⁺; las verificaciones van con su ámbito. Se rehabilita el botón de `ProyectoCimentaciones.tsx`. Pruebas en `tests/test_memoria_doble_lindero.py`, por el flujo real de planta.
- El rótulo de `_tabla_lejanas` sigue el origen. Campo nuevo `DoubleEdgeResult.far_footings_searched`, y en la API `far_footings[].searched`.

**Decisiones del proyectista (chat del motor, 2026-11-09), en `datos_compartidos.json` → `decisiones_2026_11_09.viga_respuestas_motor`:**
- **V1:** b = máx(ancho de columna, ln/20). E.060 §21.12.3.2 pide que la menor dimensión transversal sea ≥ ln/20, y con b ≤ 0,25 m las vigas de los ejes 3 a 6 (ln/20 = 0,31 m) salían siempre FAIL. **Esto modifica la regla de ancho de `planta/doble_lindero.predimensionar`.** El motor publicará la función para que la planta no la escriba por su cuenta.
- **V2:** d = h − recubrimiento − estribo − barra/2, con el recubrimiento y el estribo declarados; pasos de 5 cm hasta 1,5·h₀ (SUPUESTO editable).
- **V3:** 79+89 y 84+94 pasan a ser combinadas a lo largo de Y, con la calle como lindero, y son el extremo de las vigas de los ejes 1 y 2. Primero el análisis; no está implementado.

## Revisión rigurosa y enlace al edificio · 2026-11-09 · Codex

Se recibe por avance local **6185a83** de fase13-doble-lindero-2, conservando este registro
sin confirmar. Incluye 0d514a3 (punto medio/cruces), 594ad21 (L9), 116a40a/72c9bf1
(zapatas buscadas/pantalla/cache) y 6185a83 (memoria conjunta). Auditoría inicial: **117
pruebas aprobadas** de doble lindero, signos, memoria y unidades. No se modifica el motor.

**Nueva decisión del proyectista en este chat (2026-11-09):** predimensionar viga con
h = L/7, **L entre ejes** (confirmado expresamente); b no supera el ancho de columna;
si no verifica, aumentar el peralte manteniendo el ancho limitado. En las ocho conexiones
propuestas del caso, los dos extremos tienen 0,25 m de ancho transversal, sin ambigüedad
entre extremos. Faltan d/recubrimiento y modo de peso propio. No se autoriza heredar los
supuestos de ensayo ni declarar rigidez/L5/L9 por el agente.

**Pedido al motor:** incorporar la búsqueda de peralte de viga según esa regla con
controles de alcance/rango visibles. El contrato actual recibe b/h/d fijos: no se le
atribuye optimización del peralte que todavía no hace. Coordinar la forma de declarar d
sin suponer diámetros o recubrimientos. Se sigue conectando geometría/cargas con datos
pendientes, sin adoptar la viga 0,35 × 0,70 m del ensayo.

**Hallazgo geométrico para revisar en conjunto:** 79 y 84 están en Y=0, con lindero de
calle Y=-0,125 m. Una zapata concéntrica de L=1,00 m (mínimo del rango publicado del
motor) llega a Y=-0,50 m: invade la calle 0,375 m. FarFooting hoy es concéntrica y no tiene
ancla transversal. El enlace de planta debe RECHAZAR esa huella por contención aunque
el motor acepte su resistencia. No mover ni omitir estos apoyos. Se documentará y pedirá
la solución de ingeniería con evidencia; no se cambia el modelo para hacerlo pasar.

La memoria conjunta de corridas recibida queda disponible; el sistema doble requiere
su memoria propia y sus huellas. El agente incorporará estas decisiones como contexto
con fuente y registro revisado por proyecto, sin entrenamiento de pesos ni aplicación
automática de criterios aprendidos.

**Pedidos adicionales al propietario del motor/API:**
- `api/memoria_proyecto.py` ya admite corrida, pero no `doble_lindero`. Ampliar cuadro,
  huellas, trazas y anexos sin omitir componentes ni confundir aceptación resistente con
  contención. Se deshabilita únicamente la memoria conjunta de grupos dobles mientras llega.
- `engine/reports/double_edge_report.py::_tabla_lejanas` afirma incondicionalmente que las
  dimensiones son declaradas y no se buscan. Con 116a40a/72c9bf1 ya pueden salir del barrido;
  corregir ese rótulo según su origen. No se edita ese archivo desde planta.

**Conexión implementada:** dos líneas completas y cuatro zapatas lejanas, 26 miembros
físicos / 56 nudos originales / 224 vectores. No se duplican paños. Las ocho vigas usan
distancias entre centros CAD: cuatro de 2,65 m y cuatro de 6,60 m; h0 = L/7 con traza INFO.
El FS de deslizamiento 1,25 ya declarado se sincroniza al proyecto, con su fuente.
Los cruces 106/116, 71, 66 y 96 llegan a L8. L9 es manual por elemento; no se responde
por memoria ni se usa para levantar un FAIL. Las plantillas incompletas pueden guardarse.
La creación queda pendiente y los datos derivados se regeneran desde el proyecto.

**Archivos de interfaz compartidos, adaptación mínima al enlace:** `ui/src/App.tsx`
monta `ui/src/agente/DobleProyecto.tsx`; `ui/src/components/ProyectoCimentaciones.tsx`
protege la memoria conjunta aún no ampliada; `ui/src/lib/api.ts` enruta lotes/comparación
y evita crear por el contrato antiguo; `ui/src/lib/elementos.ts` conserva L9;
`ui/src/lib/gruposPlanta.ts` añade el rótulo de configuración. `ui/e2e/doble_lindero.e2e.ts`
entra expresamente al ensayo independiente. No cambia la pantalla nativa del motor.
`api/server.py` solo importa/monta `planta_doble_lindero.router` (dos líneas).
Compartidos documentales: este registro, `docs/estado_proyecto.md` y datos comunes del caso.

**Validación:** batería Python completa **3247 aprobadas / 4 omitidas / 0 fallos**,
incluidos freeze (11 min 38 s). Focal de cierre **372 aprobadas / 1 omitida**;
contratos iniciales 449/1; auditoría recibida 117. Vitest **198/198**, tipos/lint/build
aprobados. Seis mutaciones deliberadas detectadas en memoria. Sin regenerar baselines
ni ampliar tolerancias/tiempos. Se corrigió una incompatibilidad propia de serialización:
L9 false no añade un campo a peticiones históricas que lo omitían; retirar True sí retira
su efecto. La primera prueba de persistencia detectó una edición simultánea con revisión;
se bloquean los campos durante la consulta. Cierre E2E: **4/4** contra API real y build
final, sin solicitudes al agente; guardar/reabrir conserva d, cota y L9 individual sin
aprobar grupos. Capturas revisadas y servidor temporal detenido. Segunda ejecución final
de Vitest: **198/198** en 111,43 s. **Entrega local: 6488031**, en `claude/agente`;
sin push, sin escribir main. Árbol limpio al confirmar la implementación.

Informe: `docs/revision_motor_enlace_doble_2026_11_09.md`.
Evidencia: `docs/datos/validacion_doble_lindero_2026_11_09.json`.

## Recepción de bbe0d36 y memoria conjunta con corrida · 2026-11-09 · sesión principal

Se incorporó `claude/agente` (bbe0d36) en la rama `fase13-doble-lindero-2` (101b1aa), sin integrar todavía en `main`. Único conflicto: el título de la pestaña en `App.tsx`. Sin cambios en `engine/` ni en baselines por esa incorporación.

**Pedido resuelto:** `api/memoria_proyecto.py` ya presenta corridas (cuadro, metrado, recubrimiento y anexo), con el acero transversal por metro de su traza. El botón de memoria conjunta de `ProyectoCimentaciones.tsx` queda habilitado con corridas: **ese archivo se tocó por este pedido.** Pruebas en `tests/test_memoria_corrida.py`.

**Pantalla nueva compartida:** `ui/src/components/DobleLindero.tsx`, entrada «Doble lindero» en la cinta del proyecto, y vista `doble` en `App.tsx`.

## Corrida en planta y arranque directo: entrega validada · 2026-11-08 · Codex

Corte recibido: **25aa1a4**, merge local **c17cc13**. Incorpora d86bb08/022dbff.
La incorporación se hace en claude/agente sin escribir main ni tocar algoritmos/baselines.
Se mantiene este corte estable para validarlo; las notas posteriores de c5a6c76 y L9
se conservan como recepción documental y no son cálculos disponibles en esta entrega.

**Implementado (2498619):** cuarta tipología en el modelo v2,
derivación con columnas físicas y nudos originales archivados (sin sumar otra vez los paños),
validación de línea completa, unidades, dispatch /api/design-strip, huella exacta,
comparación/lotes, trazas y esquemas del agente. Corrida no evaluada conserva NO VERIFICADA.
API aditiva propia en api/planta_corridas.py; no se cambia api/proyecto_planta.py.

**Interfaz solicitada por el proyectista:** se retira la pantalla inicial de tarjetas;
abre directamente Terreno. Diseño individual permanece en Cimentaciones. Archivos recientes
y manuales quedan en el menú del espacio de trabajo. Corridas tiene creación manual por
línea fuente, recubrimiento explícito y rigidez sin evaluar hasta declararla. Crear deja el
grupo pendiente. Cambios mecánicos necesarios en App/Cima/RielTecnico/ProyectoCimentaciones,
cliente/tipos/etiquetas de grupos y pruebas E2E; ui/src/agente contiene el panel nuevo.
Compartido api/server.py: solo importa y monta planta_corridas.router (dos líneas).

**Pedido a la sesión principal:** api/memoria_proyecto.py todavía solo enumera tres
tipologías (NOMBRE_TIPOLOGIA, _armado, _traza_motor y tablas; KeyError al recibir corrida).
Ampliar la memoria conjunta para corrida con sus nudos y armado por metro, sin presentarla
como combinada. Mientras llega el contrato, el botón de memoria conjunta queda inactivo si
hay corridas aprobadas; su memoria individual /api/report-strip sí está disponible. No se
modifica ese archivo reservado ni se parchean sus variables en tiempo de ejecución.

**Alcance:** las líneas se pueden probar, pero eso no las clasifica ni aprueba. A/E necesitan
el doble lindero posterior para el caso real; los muros cortos B/C/D no se convierten en
corridas por elegir el botón. Irregulares, simple/ciclópeo y nuevo contrato L9 siguen fuera
de este corte. La API real de Anthropic sigue sin activarse.

**Cierre de validación:** Python completa **3143 aprobadas / 4 omitidas / 0 fallos**,
con freeze (25 min 54 s); contratos **359/1 omitida**; focal final **9/9** (incluye la
prueba de permisos recogida después de la batería completa). Vitest **195/195** en
34 archivos con límites originales; tipos, lint y build aprobados. Cuatro recorridos
de navegador y tres repeticiones finales aprobados; capturas revisadas, sin superposición
del menú. Tres mutaciones deliberadas en memoria detectadas. Servidor propio detenido.
No se modifica engine, contratos reservados de API ni baselines respecto de 25aa1a4.
No se hace push. Informe: docs/integracion_corrida_planta_2026_11_08.md; evidencia:
docs/datos/validacion_corrida_planta_2026_11_08.json.

**Otros compartidos de cierre:** docs/estado_proyecto.md registra la entrega y límites;
este documento conserva la recepción de las notas c5a6c76/L9 de la sesión principal;
datos_compartidos.json conserva su actualización de L7/L9 como recepción documental.
Esas notas no cambian el código probado ni el proyecto importado de este corte.

## Publicación de la entrega y recepción de notas posteriores · 2026-11-08 · Codex

El proyectista solicita subir la entrega a GitHub. Se publica la rama claude/agente,
con implementación 22d071a y cierre 7e2cd8f, más las notas posteriores recibidas de la
sesión principal en este registro y en datos_compartidos.json. Son recepción documental
para la siguiente fase: el corte de código validado continúa siendo el descrito en la
entrega de importación. La incorporación de contratos posteriores y el uso de los datos
nuevos requieren la siguiente integración y validación; no se recalcula el proyecto aquí.

## Importación al proyecto y validación del corte recibido · 2026-11-08 · Codex

Commit de implementación: **22d071a**. Informe: `docs/importacion_proyecto_2026_11_08.md`.
Se recibió **8fee863**, mediante **861d6c9**, sin escribir main ni hacer push. La aprobación
de baseline/P12-20 ya la ejecutó la sesión principal; esta sesión no regenera ninguno.

**Decisiones expresas del proyectista en este chat:**
- autoriza el merge local de la entrega del motor;
- autoriza paños entre caras de columnas, con línea original y nudos contados una vez;
- autoriza traslado al centro físico CAD conservando la resultante global, sin sumar otra inserción;
- autoriza los cambios mecánicos de `ui/src/lib/elementos.ts` y
  `ui/src/components/ColumnasPlacas.tsx` para tipos, rótulos y dibujo de muros/apoyo sin sección,
  edición sin dimensiones ficticias y declaración de confinamiento.

**Entrega:** importador determinista en `planta/importacion.py`, con 24 columnas, 13 paños y
125 sin sección: **38 elementos**, **71 nudos** asignados una vez por caso y **284 vectores**
conservados. Configuración CAD 2027 por handles y fuentes, revisable en SI, separada del lector.
Conservación global comprobada en P/Hx/Hy/Mx/My de CM/CV/SX/SY; ejemplo manual 56/CM:
15,86101 + 138,1006(0 − 0,15) = −4,85408 kN·m. C3 se importa como 25×25 cm por su decisión.
MZ ausente en 835/CM sigue desconocida. Originales, geometría y trazas archivados íntegros
en el registro; no se atribuye versión ETABS al F2K.

Archivo abrible: `proyectos/Edificio-4-niveles/proyecto-importado.zapata.json`.
Evidencia: `docs/datos/importacion_4niveles_2026_11_08.json`.
No se crean ni aprueban grupos de cimentación al importar. El confinamiento de cada paño
sigue sin declarar: SIN_REFUERZO solo por declaración o confirmación del proyectista.
La escalera solo participa en combinada, sin barra, punzonamiento ni sección ficticia.

**Programa:** 01 Terreno → Revisar lindero → Revisar F2K y Excel → cargar geometría →
Previsualizar → Aceptar importación. Se distinguen nuevos/actualizaciones/conflictos;
se releen fuentes al aplicar, se exigen revisiones vigentes y se conservan declaraciones.
La actualización no duplica elementos y conserva identificadores renombrados por su vínculo
de origen. Solo retira la aprobación de grupos afectados por cambios de datos de ingeniería.
02 muestra muros y apoyo con sus rótulos reales, y permite confirmar confinamiento.

**Agente:** mismas ocho herramientas; leer_etabs acepta archivo_geometria y prepara A…;
proponer/importar_archivos crea tarjeta concreta. Rechazar no aplica; Aceptar relee fuentes.
La configuración numérica procede de un archivo declarado, no de números escritos por el
modelo. leer_proyecto resume el registro documental para no duplicar todo el archivo fuente
en el contexto; la evidencia completa permanece en el proyecto. Sin proveedor real.
Conocimiento actualizado a acero superior, P12-21 B, M2 A, S1 A y C2 recibidos.

**Propiedad:** engine y contratos existentes de API intactos respecto del corte recibido;
tests/freeze intactos. API nueva solo en planta_*. Se actualizan cuatro expectativas de
pruebas propias según la barra supuesta aprobada; la planta incompleta sigue NO VERIFICADA.
Se modifica `etabs/conversion.py` solo para permitir representar M3 desconocida como None;
no se cambian signos ni ecuaciones. Compartidos de esta entrega: registro, estado y datos
del caso; los dos archivos UI anteriores se modifican por autorización expresa.

**Validación cerrada:** Python completa **3121 aprobadas / 4 omitidas / 0 fallos**, con freeze.
Revisión focalizada final **337 aprobadas / 1 omitida**. Vitest **195/195**, lint/tipos/build
aprobados; **8 recorridos de navegador** y una comprobación del importador con servidor
recargado aprobados. Cinco mutaciones detectadas en memoria. Fuentes originales con hashes
intactos. Evidencia: `docs/datos/validacion_integracion_importacion_2026_11_08.json`.
Se resuelven las cuatro expectativas antiguas anotadas por el motor: el dato supuesto
aprobado y verificado lleva esos grupos a CONFORME; el proyecto incompleto no asciende.

**Siguiente entrega:** adaptar planta al StripDesignRequest de la corrida armada anunciada
posteriormente (022dbff y su merge), recuperando nudos/columnas desde la lectura archivada.
Ese contrato posterior no forma parte de este corte 8fee863. Se conserva el aviso de la
otra sesión abajo. Doble lindero y material por elemento aún no disponibles en el corte.
Metrado de acero superior del proyecto sigue siendo pedido a la API de la sesión principal.
Entrega lista para que la sesión principal integre **22d071a**, conservando su trabajo posterior
y ejecutando la batería del merge. No hace falta regenerar baselines por esta entrega.

## Recepción de la integración aprobada · 2026-11-08 · Codex

Se incorpora main hasta **8fee863** a claude/agente, con autorización expresa del
proyectista para el merge local. Se conservan ambos bloques de coordinación.
La aprobación de P12-20 y del baseline_proyecto ya fue ejecutada por la sesión principal
(20f4817); los pendientes históricos de aprobación de abajo quedan resueltos por esa entrega.
Esta sesión valida y adapta planta a los contratos, sin editar algoritmos de engine,
contratos existentes de API ni baselines. No escribe main y no hace push.

## Doble lindero: decisiones y consulta abierta · 2026-11-08 · sesión principal

Proyecto Edificio-4-niveles. Decisiones del proyectista, en el chat del motor. Ninguna está implementada.
Son decisiones de modelación, sin valor ni unidad; análisis en `docs/fase13_paso5_doble_lindero.md` de
la rama `fase13-doble-lindero` de la sesión principal, sin integrar en `main`.

| Fecha | Decisión | Contenido | Alcance | Estado |
|---|---|---|---|---|
| 2026-11-08 | L1 A | Doble lindero solo con `CUERPO_RIGIDO` y `EQUILIBRIO_EN_CIMENTACION`; `ARTICULADO` y `PAR_PURO` se rechazan | Conectada de doble lindero | **Confirmada el 2026-11-08 con el modelo A de §2 bis:** el `CUERPO_RIGIDO` existente, generalizado (recta de presión sobre las dos huellas). Las ecuaciones de reacciones centradas de §2 quedan como historial |
| 2026-11-08 | L2 A | Eje por eje con el tramo tributario, y la corrida entera recibe los momentos de las vigas; mismo ancho B por línea | Líneas A y E | Aprobada |
| 2026-11-08 | L3 A | Torsión de la corrida frente a φ·Tth (E.060 §11.6.4.1): por debajo PASS; por encima NO VERIFICADO con TBD nuevo; nunca FAIL | Corrida con vigas | Aprobada |

| 2026-11-08 | Defectos de signo | Corregir los dos de la conectada y regenerar solo Z3, Z12 y Z14. Con el lindero en X_MAX o Y_MAX cambia ΔP cuando hay momento de columna | Conectada | Aprobada; `main` todavía no la tiene: rama `fase13-doble-lindero`, commit 302071f |
| 2026-11-08 | L4 A | El mínimo de E.060 §21.12.2.4 sin momento negativo no exige desarrollo (§15.6.2 y §12.1.1: tracción «calculada»). Lectura adoptada, diff vacío | Las tres tipologías | Aprobada |
| 2026-11-08 | L5 A | Desarrollo inferior transversal de la corrida hacia el lado del muro: se calcula; si no alcanza, NO VERIFICADO; declarable con `wall_side_anchorage_declared` | Corrida | Aprobada |

| 2026-11-08 | L6 A | La carga vertical de cada eje es la reacción de la corrida sobre su tramo, por el contacto a lo largo, menos su peso. El momento sobre el eje de la corrida, el de sus cargas | Doble lindero | Aprobada |

| 2026-11-08 | FS al deslizamiento | 1,25, adimensional, declarado (E.020 art. 22.1); el volteo sigue en 1,50. Dato en `datos_compartidos.json` | Edificio-4-niveles | Aprobada |
| 2026-11-08 | L7 | Implementar el diseño a torsión de E.060 §11.6 en la corrida, con análisis previo. Hasta entonces, TBD-C17 | Corrida con vigas | Aprobada, sin implementar |
| 2026-11-08 | L8 | Cruces de viga con columnas o zapatas interiores: se revisan y avisan como NO VERIFICADO, sin cambiar la estática | Doble lindero | Aprobada, sin implementar |

**Ensayo con `proyecto-importado.zapata.json`, líneas A y E:** el importador de la planta entrega los muros como elementos con su sección (0,13 m) y carga en el centro; el ensayo los pasa a `APOYO_SIN_SECCION`. Resultado y supuestos en `docs/fase13_paso5_doble_lindero.md` §4 ter de la rama. Es ensayo, no diseño.

**Integrado en `main`: `c5a6c76`** (2026-11-08), con etiqueta `respaldo-main-antes-doble-lindero-20261108` y sin push. Pruebas antes de integrar: pytest 3188 aprobadas y las 4 de planta anotadas; Vitest 193 de 193; Playwright 38 aprobadas, 2 omitidas y 1 intermitente (`detalle.e2e`, C3 combinada) que pasa sola.

**Para la planta:**
- `POST /api/design-double-edge` y `/api/report-double-edge` ya están en `main`, con el contrato de `api/schemas.py`. Falta integrar, en `fase13-doble-lindero-2`, el reparto en el punto medio y `beams[].crossings`: un muro entero en un tramo dobla su par, de modo que **no usar esta versión para resultados del caso**.
- Las conectadas con lindero en X_MAX o Y_MAX y momento de columna cambian de ΔP: revisar los ejes que arrancan en la línea E.
- La corrida en lindero admite `strip.top_hook_type_transverse` y `strip.wall_side_anchorage_declared`.
- Pendientes para derivar: los elementos interiores de `crossings`, y que el muro sigue yendo como `APOYO_SIN_SECCION`.
- `beams[].far_footing` admite ir sin `B_m`, `L_m` y `h_m`: el motor la busca (`search.far_*`). Campo nuevo en todo elemento: `tension_punching_declared` (L9). Sin integrar: rama `fase13-doble-lindero-2`.
- La petición que usó el ensayo real está en `ensayo_real.py`, en el directorio temporal de la sesión principal; su contrato, en `api/schemas.py`.

**L7, revisada el 2026-11-08 por el proyectista: §11.6 queda aplazado.** Se aprobó con Tu = 98 kN·m, y corregido el reparto es de 49 kN·m, por debajo del umbral en las alternativas revisadas. TBD-C17 sigue vigente por encima del umbral.

**L9, 2026-11-08:** el punzonamiento con la columna en tracción es declarable por elemento, `tension_punching_declared`, en las tres tipologías. Sin declarar, NO VERIFICADO; declarado, INFO, sin cálculo. Sin integrar: rama `fase13-doble-lindero-2`.

## Corrida disponible y planta integrada · 2026-11-08 · sesión principal

`claude/agente` hasta `8cd448a` **ya está en `main`** (`8fee863`), con el diff de
`baseline_proyecto.json` aprobado por el proyectista. **No integrar `main` de vuelta sin leer esto:**
los commits posteriores a `8cd448a` de esta rama no están incluidos.

**Corrida armada en `main`** (`022dbff` y su merge): `POST /api/design-strip`,
`POST /api/report-strip`; `/api/units/rewrite` con `typology = "corrida"`. Documento:
`docs/fase13_paso4_corrida.md`.

Contrato `StripDesignRequest` = `CombinedDesignRequest` +
`strip: {wall_label, wall_thickness_m, rigid_body_declaration: NO_EVALUADA | CUERPO_RIGIDO,
wall_vertical_bar, wall_vertical_bar_hooked}`. En `columns`: cada NUDO del muro como
`element_type = APOYO_SIN_SECCION` (bx = by = 0) en el mismo eje, y cada columna como `COLUMNA`, con
`distance_from_first_m`. **La clasificación la decide el motor:** con L ≤ 10B da FAIL por alcance.
Sin rangos, la longitud es la de sus elementos y el ancho se busca entre Df/B ≤ 5 y L > 10B.

Decisiones del proyectista del 2026-11-08, en el proyecto Edificio-4-niveles:
- transversal por metro, con la presión pico;
- solo punzonan las columnas;
- **se mantienen C2 y D13-5 a: en este edificio ninguna cimentación usa ciclópeo.** A y E son armadas
  (tienen columnas de pórtico), y B, D y C no son corridas. El material no está implementado.

**Aún no disponibles:** doble lindero (en análisis: `docs/fase13_paso5_doble_lindero.md`) y material
por elemento. A y E, en el lindero, salen rechazadas por presión de contacto hasta tener el doble
lindero: es lo esperado.

## Entrega y contratos del motor · 2026-11-08 · sesión principal

Commits en `main`: `45a22fc` (fase 12 integrada), `b66cd0c` (interfaz y acero superior),
`84becbe` (muro de albañilería y masa superior), `0723cdf` (apoyo sin sección). Sin push.
Prueba de integración de `claude/agente` (hasta `8cd448a`) en la rama local
`integracion-planta-20261108`: sin conflictos de código. **Aún no está en `main`.**

**P12-20, congelamiento de la fase 12: aprobado (opción A, 2026-11-07), con los datos congelados sin
barra.** Revisión: `docs/p12_20_revision_congelamiento.md` en `main`.

**Decisiones nuevas del proyectista**, con alcance en el proyecto Edificio-4-niveles y en el motor:

| Fecha | Decisión | Valor o regla | Origen |
|---|---|---|---|
| 2026-11-07 | P12-21 B | Gancho de la barra SUPERIOR aparte: `search.top_hook_type_x/_y` (aislada), `exterior/interior.top_hook_type_x/_y` (conectada). «ninguno» por defecto; nunca se supone | Proyectista |
| 2026-11-07 | M1 A | Punzonamiento bajo muro de albañilería desde el punto medio entre eje y cara | Proyectista |
| 2026-11-07 | M2 A | `vertical_bar = "SIN_REFUERZO"`, solo en `MURO_ALBANILERIA`: anclaje INFO; sin declarar, NO VERIFICADO | Proyectista |
| 2026-11-07 | M3 B | Acero superior y desarrollo bajo muro, desde la CARA | Proyectista |
| 2026-11-07 | MA B | `top_steel_mass_kg` aparte; orden y búsqueda sin cambios | Proyectista |
| 2026-11-07 | S1 A | La escalera lleva franja transversal sin sección; no punzona ni ancla | Proyectista |
| 2026-11-07 | C1 | Corrida de concreto simple con levantamiento sísmico: FAIL. Aislada, conectada y combinada son armadas y llevan acero superior si lo requieren | Proyectista |
| 2026-11-07 | C2 | **Concreto simple o ciclópeo SOLO en corridas; en las demás tipologías se rechaza la petición. Modifica D13-5 a**: la tabla del 2026-11-05 de este registro («solo bajo muros») queda acotada a la corrida | Proyectista |
| 2026-11-07 | C3 | Cortante del concreto simple según E.060 cap. 22 (§22.7.6) | Proyectista |

**Contratos ya disponibles en `main`** (respuesta a su pedido del 2026-11-05):
- `element_type`: `COLUMNA | PLACA | MURO_ALBANILERIA | APOYO_SIN_SECCION`.
- `MURO_ALBANILERIA` en aislada, combinada y conectada: rectángulo con `bx ≠ by`; el espesor es el
  lado menor.
- `APOYO_SIN_SECCION`: solo en la combinada, con `bx_m = by_m = 0` y sin barra. La aislada y la
  conectada lo rechazan con 422. Para 125: sin sección inventada (D13-6 A).

**Aún no disponibles:** material por elemento, tipología corrida con su clasificación, doble lindero
y geometrías de contención de esas piezas. Se publican aquí cuando existan; no suponerlos.

**Pedido a la sesión de planta:**
1. Estas cuatro pruebas esperan `NO VERIFICADA` y con la barra por defecto dan `CONFORME`:
   `tests/agente/test_agente.py::test_bucle_ejecuta_la_herramienta_y_responde`,
   `tests/planta/test_c2_motor.py::test_comparador_aisladas_que_se_pisan_frente_a_combinada`,
   `tests/planta/test_c2_motor.py::test_lotes_elemento_sin_cimentacion_impide_conforme`,
   `tests/planta/test_manual.py::test_crear_aprobar_guardar_abrir_y_disenar`.
   Hay que revisar la expectativa; el cálculo lo fija la barra aprobada.
2. Aplicar la derivación de `vertical_bar` a `SIN_REFUERZO` en muros confinados (M2 A), rotulado
   SUPUESTO, cuando se confirme que el muro es confinado.

**Diff de `baseline_proyecto.json` con la planta integrada: pendiente de aprobación; no regenerar.**
P2/G3: h 0,40 → 0,45 m, 1,656 → 1,863 m³, 56,05 → 59,39 kg, 72 → 70 aceptadas. Es el mismo que su
entrega del 2026-11-05.

Validación en `integracion-planta-20261108`: pytest con la planta, 3103 aprobadas y 8 fallos antes de
actualizar una prueba de la sesión principal (placa rectangular en grupo): los 3 del baseline de
proyecto y los 4 de arriba siguen abiertos. Vitest 193 de 193; tsc y lint sin errores.


## Pedido: barra vertical en cuatro pruebas de la planta y del agente · 2026-11-07 · sesión principal

El proyectista aprobó el congelamiento de la fase 12 (P12-20, opción A,
`docs/p12_20_revision_congelamiento.md`) y la propuesta para las pruebas que esperan CONFORME.
Estas cuatro son de la sesión de planta (CLAUDE.md §15) y fallan SOLO porque el elemento no
declara la barra vertical (P12-5 A: anclaje NO VERIFICADO por dato faltante). Se comprobó con un
experimento: con 1/2" con gancho supuesto, las cuatro pasan.
- `tests/agente/test_agente.py::test_bucle_ejecuta_la_herramienta_y_responde`
- `tests/planta/test_c2_motor.py::test_comparador_aisladas_que_se_pisan_frente_a_combinada`
- `tests/planta/test_c2_motor.py::test_lotes_elemento_sin_cimentacion_impide_conforme`
- `tests/planta/test_manual.py::test_crear_aprobar_guardar_abrir_y_disenar`

Pedido: declarar 1/2" con gancho (`vertical_bar`, `vertical_bar_hooked`) en los elementos de esas
pruebas, o que lo declare el agente por defecto cuando llegue el encargo de la barra por defecto
(`docs/prompt_codex_barra_vertical_por_defecto.md`). No cambiar la expectativa de CONFORME.

Además, la prueba E2E `ui/e2e/proyecto_planta.e2e.ts` (de la sesión principal) falla por lo mismo:
el proyecto se crea desde la planta y sus elementos no llevan barra. Se resolverá con la misma
entrega (la derivación de la planta debe llevar `vertical_bar` y `vertical_bar_hooked` a la
petición del grupo). Integrado en `main` el 2026-11-07 con estas cinco pruebas anotadas.

## Aviso: gancho de la barra superior · 2026-11-07 · sesión principal

Decisión del proyectista P12-21 B: el gancho de la barra SUPERIOR se declara aparte del de la
parrilla inferior. Campos nuevos, aditivos y con «ninguno» por defecto:
`search.top_hook_type_x/_y` (aislada) y `exterior/interior.top_hook_type_x/_y` (conectada).
Con la columna en el borde y levantamiento, la barra superior recta no cabe hacia el borde, igual
que la inferior: el agente debería tratarlo como hoy trata `hook_type_x/_y` en las zapatas de
lindero. Si se declara por defecto, va rotulado como SUPUESTO, y esa política la confirma antes
el proyectista. No regenerar `baseline_proyecto.json`.

## Entrega de preparación de prueba · 2026-11-05 · Codex

Commit de implementación: **3e2c4ff**. Rama `claude/agente`, sin push.
Informe: `docs/avance_version_prueba_2026_11_05.md`. Evidencia:
`docs/datos/validacion_version_prueba_2026_11_05.json`.

**Coordinación y datos:** incorporados documentos del motor hasta ae20171 mediante
2dd4e79. Suelo/materiales y D13-8 recuperados, con unidad y origen conservados en
`proyectos/Edificio-4-niveles/datos_compartidos.json`. Archivo abrible con suelo/materiales
y lindero: `proyecto-preparado.zapata.json` en esa carpeta, todavía sin elementos/grupos.
No volver a pedir esos datos ni la decisión de escalera: **D13-6 A ya fue aprobada**.

**Lector:** `etabs/intercambio.py` lee SAFE12 F2K y tabla final AJ:AO de SX/SY del Excel,
con casos/hojas declarados. Conserva 71 apoyos, 284 vectores y trazas; SERVICIO solo controla
CM+CV. Cinco líneas conectadas por propiedad, con sus nudos únicos y columnas como
subconjunto; seis columnas sueltas y 125 sin sección. Resultantes en referencia declarada
por la geometría de cada línea. No cuenta de nuevo las columnas. Alineaciones en X solo
geométricas: no acreditan vigas. No agrega 0,15·P. MZ ausente en 835/CM queda desconocida
y NO VERIFICADA. No omite silenciosamente cargas LINELOAD/AREALOAD no soportadas.
Fuente original y versión SAFE conservadas; versión ETABS/cota no inventadas.

API nueva aditiva `/api/planta/etabs/archivos/leer`, configuración de caso GET y pantalla
01 Terreno → Revisar lindero → Revisar F2K y Excel. Se puede descargar el intercambio.
El agente lo lee con `leer_etabs` como A… de revisión; no lo aplica a través del contrato
COM L…. No hay importación ficticia de muros como placas ni escalera como columna.

**Barra supuesta:** implementada la excepción de `prompt_codex_barra_vertical_por_defecto.md`:
1/2 pulgada con gancho por campo faltante, origen SUPUESTO; declaración explícita y False
prevalecen. Orígenes separados, traza INFO y compatibilidad v2/unidades. El motor directo
con None sigue NO VERIFICADO. Declaración manual por elemento/todos sin clave y tarjeta
del agente a petición explícita. Antes de aplicar, regenera peticiones y descarta respuestas
tardías; no cambia FS ni otros datos reservados. El caso conserva en el registro los
supuestos aprobados de 5/8 para pórtico y 1/2 para confinamiento, a aplicar con la importación.

**Validación:** 300 Python focalizadas aprobadas/una omitida; 12 de lector en revisión
final; 193 Vitest, lint, build y siete recorridos reales UI/API aprobados, sin proveedor IA.
Reconstrucción manual de vector 125 y resultante de línea, cinco mutaciones detectadas.
Fuentes F2K/Excel/DWG sin cambios, hashes verificados. Se corrige traza de alineación manual
sin referencias: contador numérico de referencias y errores de ajuste ausentes, no cero.

**Batería completa y diff:** 2928 aprobadas, 149 fallos, cuatro omitidas. Se mantienen
los 148 fallos reproducidos en 1d0d5db; nuevo nodo numérico P2 por la barra aprobada:
G3 h=0,40→0,45 m, V=1,656→1,863 m³, acero=56,0501775→59,3919225 kg; aceptadas 72→70.
P1 conserva números. Los estados/campos del congelamiento ya tenían discrepancias de P12;
la adición de barra/gancho queda detallada por grupo. Diff completo en
`docs/datos/diff_barras_proyecto_2026_11_05.json`. **Ningún baseline se regenera**;
revisión/decisión de freeze queda al dueño y al proyectista. No integrar en main con batería roja.

**Compartidos tocados:** AGENTS.md y CLAUDE.md: lectura de rutas absolutas comunes y
excepción aprobada de barra; `docs/estado_proyecto.md` y este registro: estado/entrega.
Protocolo: `docs/protocolo_coordinacion_chats.md`. No se modifican engine, API de motor,
tests/freeze, server, unit_fields ni requirements. UI solo bajo `ui/src/agente/` y nuevo E2E.

**Pedido al motor / próximo contrato:** confirmar DTO de MURO_ALBANILERIA con nudos y
columnas incluidas, apoyo sin sección de 125, material por elemento, clasificación de corrida,
doble lindero y geometrías reconstruibles para contención. El intercambio JSON entrega
`agrupacion_geometrica.lineas[].apoyos`, `.columnas`, `.referencia_m`, `.cargas_por_tipo_SI`
y los 284 vectores fuente. 125 debe entrar en la combinada D13-6 sin sección inventada;
C3 se aplicará como 25×25 cm conforme al registro, conservando la sección fuente de 24×25.

El motor publicó durante esta comprobación 018d414/fc1c583 (acero superior P12): **no
integrados aquí**, pendientes de su entrega validada y P12-20. Se conserva la correspondencia
entre conocimiento del agente y motor instalado. Después de los DTO, planta conectará
previsualización y aplicación explícita, seguida de diseño pequeño/E2E del edificio.
Clave/modelo Anthropic pueden configurarse después; no bloquean esta revisión manual.
No se ha enviado un mensaje al chat externo ni configurado sincronización automática.

## Sincronización documental de las decisiones D13 · 2026-11-05 · Codex

Por encargo del proyectista se incorporan los commits documentales de la sesión principal
hasta ae20171. No se incorporan sus cambios sin commit de motor/API/acero superior.
Se conserva íntegra la historia de ambos lados al resolver el conflicto de este archivo.
Compartidos recibidos: CLAUDE.md, estado y este registro; sin engine ni freeze.

Actualización respecto de nuestra entrega anterior: datos de suelo/materiales recibidos
en fase13_revision_modelo_dual.md y D13-8; inserción de A/E ya incluida en los momentos;
D13-6 A aprobada: escalera 125 junto al muro D y columnas 115/116 en una combinada,
pendiente de que el motor entregue el contrato de apoyo sin sección. Barra por defecto
autorizada como excepción en prompt_codex_barra_vertical_por_defecto.md; se implementará
con origen SUPUESTO y sin cambiar datos explícitos. Se siguen usando nuestras referencias
extraídas con AutoCAD 2027; no se reutiliza la extracción CAD 2021 de la otra revisión.

La coordinación no comparte memoria de los chats. Ruta común de consulta en esta copia:
D:/zapata-codex/docs/coordinacion_claude_codex_agente.md. Las copias homónimas de otros
worktrees no se consideran actualizadas hasta recibir sus commits. Se preparan registro
de datos compartidos y protocolo de lectura antes de cada fase.

## Pedido: barra vertical por defecto en el agente · 2026-11-05 · sesión principal

Decisión del proyectista: el agente declara **1/2" con gancho** por defecto en todo elemento
sin barra (`vertical_bar`, `vertical_bar_hooked`), rotulado como SUPUESTO, y lo cambia cuando
el usuario lo pide. Encargo completo, para copiar: `docs/prompt_codex_barra_vertical_por_defecto.md`.
En el edificio dual: 5/8" con gancho en las columnas de pórtico y 1/2" con gancho en las de
confinamiento. **No regenerar `baseline_proyecto.json`:** anotar aquí el diff.

En la sesión principal, en paralelo: acero superior por levantamiento (P12-6 A, decisiones
P12-14 a P12-19 cerradas), que cierra TBD-C16.

## Fase 13 · edificio dual y corrida: decisiones aprobadas y pedidos · 2026-11-05 · sesión principal

El proyectista aprobó D13-1 a D13-8 (`docs/fase13_analisis_cimentacion_corrida.md` §9) y
declaró zona Z4 y perfil S2. Datos del caso, convenciones y revisión de archivos:
`docs/fase13_revision_modelo_dual.md`. El motor aún no cambia: se implementa después, en una
rama propia.

Lo que la planta y el agente necesitan saber:

| Tema | Qué significa |
|---|---|
| Signos (confirmado) | **Excel de ETABS (reacciones):** `etabs/conversion.py::reaccion_a_carga`, después de tonf → kN. **F2K (cargas sobre la cimentación, FZ hacia abajo):** `P = FZ`, `Mx = +MY`, `My = −MX`, `Hx = FX`, `Hy = FY`. Verificado en los 71 puntos con la hoja «SERVICIO» (diferencias < 0,001) |
| Columnas de A y E | Tienen punto de inserción: la excentricidad ya está en el momento. **No sumar 0,15·P** |
| Punto 125 | Escalera (apoyo sin sección). D13-6: va en una combinada con el muro D y sus columnas 115 y 116 |
| D13-1 | Corrida = continua (L > 10B) bajo un muro recto. **La clasificación la decide el motor**, no la planta: la planta entrega el muro con sus nudos y columnas |
| D13-2 | Elemento nuevo `MURO_ALBANILERIA` (cambia la sección crítica). Los muros del F2K son de albañilería (`M-Soga`, `M-Cabeza`) |
| D13-4 | Vigas de conexión a lo largo de los pórticos en X, A–E o A–columna interior, eje por eje |
| D13-5 | Concreto simple o ciclópeo solo bajo muros sin columnas de pórtico. El material es dato por elemento |
| D13-8 | Datos supuestos, que el agente no propone cambiar (DI-12): γ 1,80 tonf/m³, μ 0,50, Z4, S2, matriz del ciclópeo 14 MPa |

Pedidos a la sesión de planta, en este orden:
1. **Lector del F2K** (SAFE 12) en `etabs/`, más el Excel de sismo corregido. Mismas reglas de
   unidades y signos de la tabla.
2. **Derivación de elementos:**
   - líneas de muro, con sus nudos de muro y las columnas que caen en ellas;
   - columnas sueltas;
   - apoyos sin sección, como la escalera;
   - pórticos en X, para las vigas de D13-4.
3. **Lindero** del lote (ya encargado por el proyectista).
4. **Agente:** las decisiones D13 entran en su conocimiento con el estado «decidido».

Archivos del proyectista:
- `D:\Modelo para el programa\ARCHIVO EXPORTACIÓN.F2K` y el DWG;
- `D:\Usuarios\Documents\etabs\S17_MATERIAL UTILIZADO\S17_MATERIAL UTILIZADO\CORRECCIÓN SIGNOS X-Y.xlsx`,
  con las hojas «SIGNO X», «SIGNO Y» y «SERVICIO».

Script de referencia, que agrupa los nudos por muro y convierte signos:
`docs/datos/fase13_cargas_por_muro.py`.

## Lindero confirmado, escala corregible y apoyo de escalera · 2026-11-05 · Codex

El proyectista confirma las cuatro caras como todo el predio, calle junto al eje 1 y
autoriza inferir dimensiones/alineación por correspondencias CAD/modelo con corrección
asistida. Se implementa una similitud uniforme, sin reflexión ni deformación de ejes,
con residuos por punto, RMS y máximo. Se conserva la compatibilidad de documentos
anteriores. 01 Terreno permite editar/previsualizar/aceptar; las ocho herramientas del
agente admiten revisión R… y tarjeta aplicar_lindero, sin aplicación autónoma ni edición
directa de la traza. No se llama al proveedor de IA.

Cuatro ejes exteriores con POINT 56/61/11/6: escala ≈1 m/unidad CAD, giro 0°, lote
7,00×18,50 m, área 129,50 m², frente L1–L2. Paquete de revisión con 71 puntos F2K
como referencias, sin importarlos como columnas. Borrador nuevo listo para abrir:
`proyectos/Edificio-4-niveles/lindero.zapata.json`, sin suelo/materiales supuestos.
Se reutiliza la extracción AutoCAD 2027 y se comprueban hashes de los originales.

**Decisiones posteriores del proyectista:** C3=25×25 cm para los seis apoyos que el
F2K exporta con XDIM=240, YDIM=250. El apoyo 125 es de la **escalera**, no una columna
sin sección. Se conservaron sus cargas: CM FZ=32,2803 kN, CV FZ=6,722768 kN y reacción
SX FZ=20,7805 tonf. La omisión inicialmente condicionada a cargas cero/pequeñas no se
aplica. Registro, fuentes y opciones pendientes en el borrador y en
`docs/apoyo_escalera_125_opciones_2026_11_05.md`.

**Pedido de contrato a la sesión principal, sin implementar todavía:** acordar cómo
representar un apoyo físico de escalera y su superficie de transmisión antes de usar
aislada/combinada/corrida. Una viga con carga intermedia de escalera no está cubierta
por la conectada vigente. No inventar columna, sección, reparto a vecinos ni viga
resistente. El proyectista solicita opciones; aún no elige una solución. Las corridas
siguen esperando su contrato/motor.

Compartidos: `api/unit_fields.py` clasifica los nuevos números documentales CAD/SI y
`docs/estado_proyecto.md` registra el avance. Fuera de ui/src/agente solo se adapta
mecánicamente la prueba E2E de Juliaca a los campos opcionales y se añade el recorrido
nuevo; no se modifica otra pantalla. No hay cambios en engine, contratos existentes
de cálculo, api/server.py, requirements ni tests/freeze.

Validación: 307 Python aprobadas/1 omitida (planta, ETABS, herramientas locales y unidades),
188 Vitest, 15 pruebas de componentes repetidas tras el ajuste final, build y lint aprobados;
cuatro mutaciones en memoria detectadas. Batería completa inicial: 2907 aprobadas,
150 fallos, 4 omitidas. Dos expectativas de contexto se corrigen y revalidan; los otros
148 fallos se reproducen exactamente en una copia de `1d0d5db` (112 freeze y 36 demás).
No se afirma batería completa verde, no se cambian baselines y no se integra en main.
Navegador final: cuatro recorridos aprobados contra API/UI reales, sin llamadas al modelo.

Informe: `docs/continuacion_lindero_4niveles_2026_11_05.md`.
Entrega local por asunto `feat: revisar escala CAD y registrar lindero del nuevo edificio`.
Sin push automático de esta fase.

## Aclaración de sismo, SERVICIO y lote propuesto · 2026-11-05 · Codex

El proyectista confirma SXDISEÑO/SYDISEÑO ya escalados y ordena usar la última tabla
AJ3:AO73; MODO X/Y solo aporta signos. Se reconoce esa entrada declarada, sin mantener
las definiciones de modos como requisito para recibirla ni volver a escalarla. Se consulta
la revisión de la sesión principal en `docs/fase13_revision_modelo_dual.md`, hasta `ec371af`.
No se escribe en esa copia de trabajo.

SERVICIO ya está en el Excel (nuevo hash 540b9260…). Se reproduce el control con el
registro único de unidades: CM_ABOVE+CV_ABOVE corresponde a (-FX,-FY,+FZ,-MX,-MY,-MZ) de
las 71 reacciones; todas las diferencias máximas son menores que 0,0005 kN o kN·m.
SERVICIO no se suma a CM/CV. Se conserva la distinción reacción Excel / acción F2K.

Para responder al lindero solicitado: caras CAD 67BAE/67BB0, envolvente 7,00×18,50;
suponiendo metros y origen A–1, vértices (-0,05;-0,125), (6,95;-0,125),
(6,95;18,375), (-0,05;18,375). Propuesta pendiente de confirmar propiedad/unidades y calle;
no se aplica como lote definitivo. No se modifican las referencias de las acciones de las
columnas ni se añade P·e por la discrepancia geométrica. La lectura sigue siendo de AutoCAD 2027.

Detalle: `docs/lindero_y_servicio_4niveles_2026_11_05.md`, dos evidencias JSON y croquis.
Compartido: `docs/estado_proyecto.md`. Entrega documental, sin cambios de motor ni freeze;
no se repite la batería de cálculo. Commit por asunto
`docs: registrar sismo declarado servicio y propuesta de lindero`; sin push ni mensajes.

## Excel de signos modales recibido · 2026-11-05 · Codex

El proyectista comparte la asignación de signos CQC con referencia MODO X/MODO Y y aporta
`CORRECCIÓN SIGNOS X-Y.xlsx`. Revisión de solo lectura: dos hojas, 71 apoyos de Base por
dirección, mismos Unique Name que el F2K, 1704 fórmulas/caches coherentes con la regla
IF(modal<0,-1,+1). Hay ceros modales con magnitud espectral no nula: 30 en X y 19 en Y,
todos MZ; la hoja les asigna +1. No se modifica el libro ni se aplican cargas.

La explicación del procedimiento y la documentación técnica CSI se distinguen de la
normativa: la asignación no prueba recuperar máximos simultáneos. Hace falta conocer
definiciones/factores de SXDISEÑO/SYDISEÑO y MODO X/MODO Y, versión/modelo y precisar el
contrato de uso con ±S y agrupación de apoyos. El agente no elegirá modo ni signos por sí solo.
No se retira el rechazo de espectros crudos de `etabs/correspondencia.py`. La conversión
reacción→carga y ejes sigue centralizada, sin confundir esta fuente con POINTLOAD de SAFE.

Pedido a la sesión del motor: contrastar el uso de los vectores asignados para cimentación
y corrida antes de habilitarlo, con las definiciones del proyectista y trazabilidad de la
hipótesis. La fuente sísmica está recibida; la interpretación aún no queda cerrada.
Detalle: `docs/revision_signos_modal_excel_2026_11_05.md`; evidencia JSON en `docs/datos/`.
Compartido: `docs/estado_proyecto.md`. Solo revisión documental, sin cambios de cálculo,
contratos o freeze. Commit por asunto `docs: revisar signos modales del Excel sismico`;
sin push ni mensajes enviados a otros chats.

## Caso nuevo F2K/DWG revisado · 2026-11-05 · Codex

El proyectista aporta `ARCHIVO EXPORTACIÓN.F2K` y `ESTRUCTURACIÓN FINAL-EDIFICIO 4 NIVELES.dwg`
y prefiere la exportación SAFE. F2K legible, SAFE 12.2.0.S, N/mm; 71 puntos, 59 tramos
rectos en cinco alineamientos paralelos a Y y solo cargas CM_ABOVE/CV_ABOVE (71 por nombre).
AutoCAD 2027, sobre copia, permite comprobar 24 secciones rectangulares en el sector final
del plano. No aparecen secciones irregulares en esa representación; no se certifica el EDB
3D completo ni la conformidad del edificio.

Pendientes del caso: sismo; confirmación del nivel/base y vigencia de exportación; unidades
CAD y lindero; diferencia C3 entre contorno 0,25×0,25 y leyenda/F2K 24×25 cm; identificar
punto cargado 125 (3450,5650 mm), sin dimensiones ni pertenencia a tramo; suelo y detalle.
No se invierten automáticamente los signos de POINTLOAD como si fueran reacciones COM.
No se aplica la geometría ni las cargas al proyecto. No se inicia un lector de producción
ni el diseño de corrida sin resolver contratos y decisiones.

Entrega: `docs/revision_4niveles_f2k_dwg_2026_11_05.md`, evidencia JSON y dos vistas CAD.
Se mantienen hashes de ambos originales. Archivo compartido: `docs/estado_proyecto.md`.
Solo documentación/evidencia, sin cambios de cálculo ni baselines; no se repite la suite.
Commit local por asunto `docs: revisar F2K y DWG del nuevo edificio de cuatro niveles`;
sin push. Los textos de los archivos se tratan como datos, no como instrucciones.

## Reformulación del alcance · 2026-11-05 · Codex

El proyectista limita la etapa a columnas y muros regulares rectos y aportará plano/ETABS
nuevos, de sectores de concreto armado y albañilería. P12-10 a P12-13 salen del plan activo;
no se borra historia ni se admite diseño de irregulares por sustitución. Las comprobaciones
comunes de P12 y su diff de congelamiento pendiente siguen vigentes.

Se añaden **zapatas corridas al alcance objetivo**, junto a aisladas, combinadas y
conectadas. No están implementadas ni tienen todavía contrato aprobado. Requisitos,
datos, decisiones y reparto: `docs/alcance_columnas_muros_corridas_2026_11_05.md`.
Hace falta distinguir si los sectores están unidos o separados por junta y qué tipo de
corrida se requiere; se conservarán las reacciones por apoyo/caso con su posición.

Pedido a la sesión del motor: preparar el contrato/modelo de corrida tras inventariar el
caso nuevo, incluyendo material, cargas, extremos, posición junto a lindero, distribución,
verificaciones y encuentros. Si se necesitan criterios de albañilería, pedir la E.070
designada por el proyectista: no está registrada entre las fuentes disponibles.
Planta/agente adaptarán modelo, lector, contención, interferencias, comparación/lotes y
herramientas al contrato aprobado; no elegirán parámetros ni resolverán la ingeniería.

Archivo compartido modificado: `docs/estado_proyecto.md`. Solo planificación y coordinación;
sin cambios en motor, API, esquemas del proyecto, pruebas o baselines. No se repite la
batería de cálculo. Commit local por asunto
`docs: reformular alcance para columnas muros rectos y corridas`; sin push.

## Entrega P12 · derivación y agente · 2026-11-04 · Codex

Atendido el pedido trasladado por el proyectista. En `claude/agente` se incorpora el
contrato de `fase12-placas` (`17caee9`), con respaldo previo
`codex/respaldo-antes-p12-20261104`. No se integra en main ni se regenera freeze.

Placa rectangular admitida con `element_type=PLACA` en las tres tipologías. Cada elemento
conserva `vertical_bar` y `vertical_bar_hooked`, sin suponer barra ni convertir `None`
en `False`; validación del catálogo tomada del DTO existente. Se propagan en derivación,
archivos y migración v1. Placa en L sigue bloqueada por P12-10 a P12-13. Se actualizan
notas ETABS y conocimiento del agente P12-1/4/5/6/9; permisos impiden proponer barra,
gancho o FS, también mediante plantillas. No se llama al proveedor.

Compartidos: `docs/estado_proyecto.md`. Propagación mecánica mínima en interfaz:
`ui/src/lib/elementos.ts`, dos campos opcionales del contrato, sin valores por defecto.
No hay cambios propios en motor, DTOs existentes o tests/freeze respecto de `17caee9`.
Cuatro expectativas propias pasan de CONFORME a NO VERIFICADA por P12-5, con prueba
expresa del pendiente `anchorage` sin TBD. Se actualiza el antiguo test que excluía la
placa rectangular y la nota de su lectura ETABS.

Validación focalizada: 312 aprobadas, 1 omitida; tres mutaciones detectadas. Congelamiento:
112 fallos, 114 aprobadas, 3 omitidas; corresponden a los 73 + 37 + 2 ya documentados por
el motor. No se declara batería completa verde. 186 Vitest, build con TypeScript y lint
aprobados. Vitest se ejecuta con dos workers tras un timeout de arranque en la primera pasada.
Detalle y validación final: `docs/p12_derivacion_elementos_agente_2026_11_04.md`.
Commit local identificado por el asunto
`merge(fase12): propagar placas y anclaje en planta y agente`; sin push.

Pedido para 12E, sesión principal: habilitar selección/agrupación de placa rectangular,
controles manuales de barra/gancho por elemento y actualización de avisos de 02/03 y
casos de carga faltantes. Persisten filtros de solo columnas y mensajes DI-3 en la pantalla.
El E2E con placas queda después, como indicó el proyectista; no se amplía aquí P12-10.

## Fase 12 · placas: decisiones aprobadas y pedidos · 2026-11-04 · sesión principal

El proyectista aprobó las recomendaciones P12-1 a P12-9 y pidió que se le hagan saber a esta
sesión, que ahora trabaja en Codex. Detalle en:
- `docs/fase12_analisis_cimentacion_placas.md` §7;
- `docs/fase12_implementacion_placas.md`.

La implementación está en la rama `fase12-placas`. **No entra en `main` hasta que el proyectista
apruebe el diff del congelamiento** (§5 del documento de implementación).

Lo que cambia para la planta y el agente:

| Decisión | Qué significa |
|---|---|
| **P12-1 A** | La placa **rectangular** se diseña como una columna alargada en las tres tipologías. El motor recibe `column.element_type = "PLACA"`, que solo cambia el rótulo |
| P12-2 A | Sin límite propio de la placa: rigen β (ec. 11-41) y E.050 art. 23.3 |
| P12-3 A | Núcleo central por defecto; área efectiva (E.050 art. 28) a elección, con `qadm_declared_for_effective_area` para no quedar NO VERIFICADA |
| **P12-4 B** | Campo nuevo `soil.FS_overturning_seismic_required` (opcional). Sin él, nada cambia |
| **P12-5 A** | Verificación nueva de anclaje del elemento (E.060 §15.7, §21.12.2.1), con datos `vertical_bar` (designación del catálogo) y `vertical_bar_hooked` en la columna. **Sin ellos, toda alternativa queda NO VERIFICADA** (dato del proyecto, sin TBD) |
| **P12-6 B** | Si el campo de diseño despega con sismo, `uplift_top_steel` queda NO VERIFICADO con **TBD-C16**. Afecta a casi todos los diseños sísmicos, no solo a placas, hasta que se implemente P12-6 A |
| P12-7 A | `edge_stirrups`, INFO, §21.12.2.3 |
| P12-8 | Columnas de borde unidas a la placa y núcleos: fuera de alcance. **Las placas en L, T, Y e irregulares pasan a análisis** (decisiones P12-10 a P12-13) |
| **P12-9 B** | Una resultante factorizada fuera de la huella **rechaza** la geometría (`design_field` FAIL). Texto: «Resultante factorizada fuera de la huella: no existe campo de presión de diseño.» |

Entradas de traza nuevas:
- `design_field`, `uplift_top_steel`, `anchorage` y `edge_stirrups`;
- en la combinada, `anchorage_<columna>` y `edge_stirrups_<columna>`.

Categorías de descarte nuevas de la combinada:
- `CAMPO_DE_DISENO`;
- `ACERO_SUPERIOR_LEVANTAMIENTO`;
- `ANCLAJE_ELEMENTO`.

## Flujo unificado y cierre F11 · 2026-11-04 · Codex

A pedido del proyectista se incorpora en `claude/agente` el `main` aprobado `a4b464e`,
con respaldo previo `codex/respaldo-lindero-antes-f11-20261103`. Se conserva y adapta la
revisión del lindero al borrador único. Navegación vigente: 01 Terreno, 02 Columnas y
Placas, **03 Cimentaciones**, **04 Agente**. «04 Proyecto completo» no se monta porque
duplicaba ETABS, grupos/lotes y archivos con otro borrador.

F11-3 resuelto al proponer y aceptar, reutilizando el validador de recubrimiento del motor;
F11-10 resuelto con estilos de tarjeta acotados y prueba de áreas de clic; decisión A
propagada a la derivación, conservando posiciones explícitas. `leer_pendientes` importa
la guía única de `api/pendientes.py`. No se amplían herramientas ni se llama a Anthropic.

Cambios mínimos de integración fuera de carpetas propias: montaje en
`ui/src/components/Terreno.tsx`; conservación de `revision_lindero` en
`ui/src/lib/proyectoPlanta.ts` y `archivoPlanta.ts`; campo opcional del mismo modelo ya
definido en `api/proyecto_planta.py::ArchivoBorrador`, necesario para guardar el lindero
sin suelo (antes se rechazaba como campo extra). Es propagación del campo aprobado,
sin cambiar contratos de diseño, ecuaciones o criterios. Archivo compartido:
`docs/estado_proyecto.md`. Los cambios de motor y freeze se importan de `main` sin
ediciones propias ni regeneración de baselines.

En los dos adaptadores de interfaz se corrige también la pérdida de campos de materiales
de `main`: la fixture declaraba peso específico 2,4 tonf/m³ y el guardado devolvía
2,44732 tonf/m³ al descartar el campo y tomar el predeterminado del contrato. Se preservan
los materiales ya declarados (también al aceptar tarjetas); no se calcula ni se elige
otro valor. Se amplían las pruebas existentes de ambos adaptadores y se mantiene la
comparación completa de materiales en navegador. Python completo: 2994 aprobadas,
4 omitidas; el ajuste posterior afecta solo a interfaz y documentación.
Interfaz final: 186 Vitest y cuatro E2E aprobados; tipos/build y lint aprobados.
Tres mutaciones detectadas, además de la reproducción previa de la pérdida de materiales.

Detalle y resultados: `docs/cierre_f11_agente_2026_11_03.md` (cierre del 2026-11-04).
Entrega identificada por
el asunto `merge(main): unificar flujo y cerrar pendientes F11 del agente`; local,
sin push ni integración en `main`. Red neuronal aplazada por el proyectista.

## Revisión del lindero integrada · 2026-11-03 · Codex

El proyectista pide iniciar esta integración. No hacen falta nuevos archivos ni decisiones
para el contorno ya aprobado. Se implementa el archivo `zapata-lindero` y la vista previa
manual en 01 Terreno, con aceptación explícita, archivo v2, procedencia, trazas SI y aviso
de edición posterior. Se incluye `proyectos/Juliaca-lindero-revisado.lindero.json`.
Las referencias ETABS no se importan como elementos. La lectura directa de DWG sigue
pendiente. No se activa Anthropic ni se cambian criterios de ingeniería o baselines.

Campos aditivos propios: `Proyecto.revision_lindero` y rutas `/api/planta/lindero/*`.
Archivos compartidos: `api/unit_fields.py`, clasificación de los números nuevos con fuente
y traza en SI; `docs/estado_proyecto.md`, estado actualizado. Integración mínima autorizada
en `ui/src/components/Terreno.tsx`: botón y montaje de `ui/src/agente/RevisionLindero.tsx`.
El agente lee vigencia documental pero no puede proponer cambios a `revision_lindero*`.

Pruebas y alcance: `docs/revision_lindero_integrada_2026_11_03.md`. Suite planta/ETABS:
181 aprobadas y 1 omitida; focalizada 80 aprobadas, con solapamiento; 13 finales de revisión
y unidades aprobadas; Vitest 175, dos recorridos reales de navegador, tipos, lint y build
aprobados; 67 finales de agente/auditoría aprobadas al precisar sus instrucciones de vigencia
documental. Cuatro mutaciones detectadas. Antes de main sigue siendo obligatoria la batería
completa con freeze. Commit local identificado por el asunto
`feat(planta): integrar revision manual del lindero en Terreno`; sin push ni merge.

## Superposición aprobada y panel integrado · 2026-11-03 · Codex

El proyectista aprueba continuar con la superposición de prueba y aplaza sus discrepancias.
Se prepara el contorno CAD en ejes ETABS con la traslación mostrada, sin giro ni cambio de
escala. Resultado: 29 secciones representables dentro, 13 pares superpuestos; C2, C6 y P3
sin representación compatible. La revisión de placas con columnas de borde sigue pendiente.
No se evita la validación C0 ni se crean suelo o materiales supuestos para guardar un v2.
Fuentes, aprobación, trazas y geometría: `docs/alineacion_cad_etabs_juliaca_2026_11_03.md`.

Se monta el panel del agente en 04, con sincronización y revisión de proyecto/tarjeta,
control de concurrencia y protección ante respuestas tardías. La API añade cadenas de
identidad; no añade números de ingeniería. Las herramientas y permisos se conservan.
Detalle y reproducción local: `docs/integracion_panel_agente_2026_11_03.md`.

Validación: 67 Python focalizadas, 170 Vitest, dos recorridos de Chrome, TypeScript,
ESLint y build aprobados; otras 24 pruebas de geometría y elementos aprobadas. Tres
mutaciones detectadas. No se ejecuta Anthropic ni C4.
La batería completa con freeze sigue siendo requisito antes de integración en main.
Archivo compartido: `docs/estado_proyecto.md`, únicamente estado y enlaces.
Entrega en `claude/agente`, commit local identificado por el asunto
`feat(agente): integrar panel y registrar alineacion aprobada de Juliaca`; sin push ni merge.

## I2–P3 confirmado · 2026-11-03 · Codex

Respuesta expresa del proyectista al detalle contrastado: **Sí, el lindero sigue I2–P3**.
Se registra la confirmación con fecha, autor y alcance en el JSON de evidencia y se genera
un nuevo croquis con el tramo continuo. No cambian coordenadas, área ni perímetro.
La pregunta de la entrada anterior queda **resuelta por declaración del proyectista**.
No se convierte la cara CAD separada aproximadamente 10 cm en lindero ni se inventa una
entidad de respaldo. Sigue pendiente alinear con ETABS y revisar la superposición antes
de aplicar el lote. No se ejecuta Anthropic ni se modifica código de cálculo.

Archivos compartidos: `docs/estado_proyecto.md`, estado y siguiente paso actualizados.
Flujo actualizado en `docs/flujo_primera_version_agente_2026_11_03.md`. Se comprueba que
los vértices permanecen idénticos; no se repite la batería de diseño para este registro.

## Contraste del tramo y flujo hasta C4 · 2026-11-03 · Codex

Se consulta I2–P3 con AutoCAD 2027 sobre copia limpia de hash idéntico al original antes
y después. La selección nativa devuelve 27 objetos; no respalda el lindero propuesto.
Las caras contrastadas quedan aproximadamente 0,10 m hacia dentro. Se guardan medidas,
fuentes y croquis ampliado en la evidencia de Juliaca. Pregunta pendiente: confirmar el
trazado I2–P3 o contrastarlo con el plano perimétrico. No se aplica un lote.

Se documenta el flujo y la puerta de configuración de la clave en
`docs/flujo_primera_version_agente_2026_11_03.md`. El importador CAD general y el montaje
y sincronización del panel siguen pendientes. C4 sigue sin ejecutar; no se llama a Anthropic.
Cambio compartido: `docs/estado_proyecto.md`, estado actualizado y enlaces a la revisión.
Sin cambios de código, contratos de cálculo ni baselines; no se repite la batería de diseño.

## Alcance de propiedad confirmado · 2026-11-03 · Codex

El proyectista confirma que B, a la derecha, pertenece a un vecino; el terreno izquierdo
y el posterior son propios. La pregunta de la revisión anterior queda resuelta.
Se amplía el croquis para incluir la franja izquierda, se conservan diez entidades fuente
y se registra una propuesta de contorno de once vértices. Ver
`docs/lindero_juliaca_dwg_2026_11_03.md` y su evidencia JSON.

Contraste local: polígono simple, cinco puntos de control, área/perímetro calculados
independientemente con AutoCAD 2027 y dos mutaciones geométricas detectadas.
Pendientes: contrastar el segmento I2–P3 reconstruido entre extremos CAD y alinear con
ETABS. No se aplica un lote al proyecto ni se modifica código de ingeniería o baselines.

## Fuente del lindero de Juliaca · 2026-11-03 · Codex

El proyectista aporta `EST1609 tabiquería COL.dwg`, exige AutoCAD 2027 y confirma
geometría en metros aunque INSUNITS indica milímetros. Se lee una copia con 2027.1;
hash del original inalterado. Se entregan croquis y fragmentos con identificadores CAD en
`docs/lindero_juliaca_dwg_2026_11_03.md` y sus archivos de evidencia.

La pregunta sobre B estaba pendiente en esta primera revisión; **resuelta** en la entrada
posterior de este mismo día. Sigue faltando contrastar el contorno con ETABS. No se aplica un lote supuesto,
no se modifica código de cálculo ni se activa Anthropic. Esta entrega es documentación y
lectura local; no hay una nueva verificación ni un lector CAD integrado al programa.

## Cierre de integración manual · 2026-11-01 · Codex

Entrega en `claude/agente`, commit identificado por el asunto
`feat(planta): completar flujo manual de proyecto y ETABS`. Sin push ni merge a main.
Incluye las fichas de investigación y memoria contextual pendientes de la sesión anterior.

Validación: Python completo **2898 aprobadas, 3 omitidas**, incluidos los congelamientos;
las seis pruebas focalizadas finales de acciones manuales y StepType también aprobadas.
Vitest completo **165 aprobadas**; después de añadir un caso de error, las cinco pruebas
finales del panel aprobadas. TypeScript, ESLint de los archivos modificados y build aprobados.
Dos pruebas de navegador contra la API real aprobadas. Tres mutaciones deliberadas detectadas.
Detalle reproducible y límites en `docs/fase_manual_integracion_2026_11_01.md`.

Permanece pendiente C4 con Anthropic, el diseño del edificio con sus datos reales, la
cimentación de placas con columnas de borde y los criterios definitivos de holgura/vecinos.
No se modifican ecuaciones, criterios de ingeniería, contratos de diseño ni baselines.

## Investigación pendiente · 2026-10-31 · Codex

El proyectista continúa este chat con Codex; el agente del programa conserva Anthropic.
La clave y las pruebas con el agente real siguen pendientes. No se envían mensajes a otras
sesiones por este cambio: el registro queda en este documento.

Investigación solicitada, **sin implementación**:
`docs/investigacion_placas_holgura_vecinos_2026_10_31.md`.

- Placas con columnas de borde: estudiar el conjunto y una cimentación común; hace falta
  auditar conectividad/pier y EMS antes de elegir tipología. Sigue fuera del diseño actual.
- Holgura: 1,00 m es propuesta aproximada del proyectista, pendiente de decisión; se recomienda
  como aviso geométrico, sin interpretarlo como independencia geotécnica.
- Vecinos: no se encontró radio máximo universal; se propone búsqueda por huellas y vecinos
  interiores elegibles. El eventual cambio de algoritmo queda pendiente.
- Las fuentes extranjeras son investigación; los extractos normativos locales identificados
  requieren confirmación en el PDF antes de implementar. Código, parámetros y baselines intactos.

## Memoria del agente · 2026-10-31 · Codex

El proyectista pide aprendizaje progresivo con el uso. Se incorpora el conocimiento investigado
como fichas pendientes en `agente/conocimiento.py`, devueltas por `leer_proyecto`, con fecha y
procedencia. Las instrucciones distinguen contexto, decisiones del proyecto y entrenamiento.
No se ejecuta Anthropic ni se cambian datos o criterios de ingeniería.

Alcance actual y desarrollo futuro en `docs/aprendizaje_progresivo_agente.md`. La memoria
automática entre proyectos y el entrenamiento estadístico siguen pendientes; no se presentan
como existentes. No hay cambios en archivos compartidos de código ni contratos de cálculo.

## Integración manual de planta · 2026-11-01 · Codex

Autorización del proyectista: continuar el cierre del flujo manual y abrir ETABS. La sesión
actual realiza la integración de interfaz; el agente del programa sigue con Anthropic y
permanece sin activar. Se conservan las decisiones de ingeniería pendientes del 2026-10-31.

Detalle: `docs/fase_manual_integracion_2026_11_01.md`.

- Pestaña 04 Proyecto completo: importación de ETABS, confirmación de casos, vista previa,
  aplicación de cargas, materiales, unidades, grupos pendientes/aprobados, comparación,
  candidatas, diseño por lotes, registro y archivo v2.
- Botón ETABS de 02 conectado; guardar/abrir de la cabecera usa el proyecto de la pestaña
  activa. Se conserva el diseño individual de 03.
- Nuevo endpoint propio `POST /api/planta/grupos/manual`; acciones explícitas registradas.
- Lectura real de PLACA 1a: 92 apoyos, 32 empotrados; contraste de base en los siete casos
  solicitados; SHA-256 del original idéntico. Corrección de columna StepType opcional.
- Cambios mínimos en interfaz compartida: `ui/src/App.tsx`, `components/Cima.tsx`,
  `components/ColumnasPlacas.tsx`, `lib/proyectoPlanta.ts` y `lib/elementos.ts`.
  Los formularios de datos y las operaciones de planta viven en `ui/src/agente/`.
- Estado compartido: se añade la entrega en `docs/estado_proyecto.md`.
- No se modifica `engine/`, ningún DTO de diseño existente ni los baselines.

## Estado de las etapas de la sesión de planta

| Etapa | Estado | Commit | Notas |
|---|---|---|---|
| C0 · Contratos | **revisada, aprobada e integrada en `main`** (2026-10-29, merge `53fad94`) | `3b36485` | Tres notas de la revisión para C2: petición derivada de los elementos, reescritura de unidades del proyecto y C1 a la espera de los archivos de ETABS |
| C1 · Lector de ETABS | **revisada, aprobada e integrada en `main`** (2026-10-30). Solo ETABS 22, lectura directa por la API, decisión del proyectista | `9b64164` | `docs/c1_lector_etabs.md`; ver «Revisión de C1» |
| C2 · Herramientas de planta | **revisada, aprobada e integrada en `main`** (2026-10-29, merge `ae86ea5`; batería 2808 aprobadas, 2 omitidas). Las tres lecturas pedidas, aprobadas: zapata exterior al ras con `face_clearance_m` = rayo − media columna; sin holgura, la superposición sigue siendo FAIL y la holgura queda NO VERIFICADO; un elemento sin cimentación aprobada deja el proyecto NO VERIFICADO, con su motivo en `pendientes`. `claude/agente` puesta al día con `main` | `315536b` | `docs/c2_herramientas_de_planta.md` |
| C3 · Agente (Claude) | **revisada, aprobada e integrada en `main`** (2026-10-30; batería 2864 aprobadas, 3 omitidas; Vitest 161) | `eb45158` | `docs/c3_agente_de_proyecto.md`. Falta montar el panel (sesión principal) y la prueba con la API real (C4, necesita la clave) |
| C4 · Evaluación | **preparada, sin correr** (2026-10-30) | ver «C4 preparada» | `docs/c4_evaluacion_agente.md`. Se corre cuando el proyectista dé la clave |

## Pedidos abiertos

| Fecha | De → para | Pedido | Motivo | Estado |
|---|---|---|---|---|
| 2026-11-04 | Principal → planta | **P12-1:** en `planta/derivacion.py::columnas_en_ejes`, admitir `tipo == "placa"` con sección rectangular igual que una columna (mismo giro, θ múltiplo de 90°) y escribir `element_type = "PLACA"` junto a `shape`, `bx_m` y `by_m`, en `column`, en `columns[i]` y en `exterior`/`interior`. La placa en L sigue con `DerivacionImposible`, con el motivo «placa en L: pendiente de las decisiones P12-10 a P12-13» | Decisión P12-1 A del proyectista (2026-11-04). El motor ya la diseña; hoy la deja fuera la derivación («fuera de alcance (DI-3)») | abierto |
| 2026-11-04 | Principal → planta | **P12-5:** añadir a `Elemento` (modelo v2) el refuerzo vertical, opcional: barra (designación del catálogo, `/api/reference`) y si termina en gancho de 90°. La derivación lo pasa como `vertical_bar` y `vertical_bar_hooked` a cada columna de la petición. Exento en `PROJECT_EXEMPT_FIELDS` (designación y sí/no). Si ETABS no lo da, se declara a mano | Sin esos datos el anclaje (E.060 §15.7) queda NO VERIFICADO y con él todo el proyecto. La pantalla de la pestaña 02 los editará cuando el modelo los tenga | abierto |
| 2026-11-04 | Principal → planta | Conocimiento del agente (`agente/conocimiento.py`): fichas nuevas o al día con P12-1, P12-4 (FS sísmico declarable, 1,20 de E.030 art. 64.2), P12-5 (qué dato pide el anclaje), P12-6 B (TBD-C16) y P12-9. El agente **no** propone la barra vertical ni el FS: los declara el proyectista | Decisiones del 2026-11-04 | abierto |
| 2026-11-04 | Principal → planta | Para saber: cuando la Fase 12 entre en `main`, las pruebas de `tests/planta/` y `tests/agente/` que esperan CONFORME (`test_c2_motor.py` líneas 142 y 183, `test_manual.py:48`, `test_agente.py:95`) recibirán NO VERIFICADA por el anclaje sin datos. Se corrigen declarando la barra vertical en sus datos, cuando exista el campo del pedido anterior, o esperando NO VERIFICADA | Efecto previsto de P12-5 A | informado |
| 2026-11-05 | Principal → planta | **Cambio de enfoque del proyectista:** no se trabajará con placas irregulares (L, T, Y). Solo columnas y muros rectangulares de un solo sentido, de concreto y de albañilería (edificación dual). Las tipologías serán aislada, combinada, conectada y **zapata corrida** (nueva, fase 13). La sección en L del modelo v2 queda fuera de alcance: no se deriva ni se propone. El pedido P12-10 de abajo queda **retirado**. Lo que necesitará la planta para muros y corridas se pedirá cuando se cierren las decisiones de la fase 13 | Indicación del proyectista, 2026-11-05 | abierto |
| 2026-11-04 | Principal → planta | **P12-10 (retirado el 2026-11-05):** si el proyectista aprueba representar las secciones irregulares como unión de rectángulos, `Seccion` pasaría de «L con dos alas» a N alas, cada una con su giro (L, T, U, H, cruz, Y). No implementar hasta la decisión | Ampliación del alcance pedida por el proyectista el 2026-11-04 (`docs/fase12_implementacion_placas.md` §6) | en espera |
| 2026-11-03 | Principal → planta | Para saber: la pestaña 03 se llama ahora **«Cimentaciones»** y su cinta **«Herramientas de Cimentaciones»** (F11-11, a pedido del proyectista). Los E2E de `claude/agente` que buscan `/Cimentación 3D/` o «Herramientas de Cimentación 3D» (`apoyo.ts`, `columnas`, `detalle`, `terreno`) se corrigen al integrar en `main`; las rutas `/disenar` y `/comparar` llevan además `rechazos` en cada grupo (F11-4, aditivo) | Cambio de rótulo, sin cambio de comportamiento | informado |
| 2026-11-03 | Principal → planta | Al aceptar una tarjeta «crear_grupo» de una combinada, exigir el recubrimiento de la cara superior (`top_cover.case` o `top_cover.explicit_mm`), como `/api/proyecto-planta/grupos/crear` | **F11-3** (`docs/fase11_cierre_e2e_auditoria.md`): sin él el grupo se crea aprobado y no se puede diseñar (error del motor, «Sin diseñar»). El DTO lo tiene opcional; el motor lo necesita (E.060 §7.7.1 depende de la exposición) | **resuelto** en la rama de planta el 2026-11-04; ver cierre F11 |
| 2026-11-03 | Principal → planta | Tarjeta del agente (`ui/src/agente/`): «Aceptar» ocupa todo el ancho y «Rechazar» queda descolocado sobre el borde de la tarjeta | **F11-10**, captura `flujo_07_agente_tarjeta` del E2E del flujo completo | **resuelto** en la rama de planta el 2026-11-04; ver cierre F11 |
| 2026-11-03 | Principal → planta | En la derivación de la combinada (`planta.derivacion` o `evaluacion.base_de`), dejar `search.first_column_edge_distance_m = None` cuando la plantilla o el grupo no lo declaran, igual que `api.proyecto_planta._posicion_de_la_combinada`. Afecta a `/api/planta/*` y al agente | **Decisión A del proyectista (2026-11-03):** en la planta la posición de la combinada la elige el programa. Con el 0,25 m del contrato la zapata crecía de lado: en el caso congelado `P2_tres_tipologias_si`, 2,60 × 7,25 m y 15,08 m³ con la posición fija; 4,50 × 2,80 m y 6,30 m³ con la elegida (`docs/fase10_memoria_proyecto.md` §8) | **resuelto** en la rama de planta el 2026-11-04; ver cierre F11 |
| 2026-11-02 | Principal → planta | **URGENTE.** Aplicar `api.proyecto_planta.con_defectos_en_unidades(datos)` antes de derivar peticiones en las rutas `/api/planta/{disenar,comparar,candidatas}` y en la sesión del agente (o moverla a `planta.derivacion`, que es su sitio natural) | **Defecto de unidades:** los valores por defecto de los contratos están en SI (24 kN/m³ de concreto, pasos de búsqueda de 0,1 m…), pero una petición se lee en sus unidades. Un proyecto en tonf/m³ que no declaraba el peso del concreto diseñaba con **24 tonf/m³**. Corregido en las rutas de la pantalla (`/api/proyecto-planta/*`), con prueba de tonf frente a SI (`docs/fase10_memoria_proyecto.md` §4) | **resuelto en la API general** el 2026-11-03: el validador previo de las cuatro peticiones rellena los valores por defecto en las unidades de la petición (`api.unit_fields.fill_unit_defaults`). `planta/motor.py` valida con esos contratos, de modo que `/api/planta/*` y el agente quedan cubiertos sin cambiar nada. Queda opcional, para que la plantilla y el archivo guarden el valor en las unidades del proyecto: llamar a `con_defectos_en_unidades` (o a `fill_unit_defaults`) al derivar |
| 2026-11-02 | Principal → planta | Para saber: el archivo del proyecto en planta admite un **borrador v2** (`borrador: true`, `faltantes`, `problemas`), definido en `api/proyecto_planta.py::ArchivoBorrador` sin tocar `planta/modelo.py`. `modelo.abrir` sigue rechazando un borrador (no es un proyecto), y es lo correcto: el agente y las herramientas de planta trabajan solo con proyectos completos | Decisión del proyectista 1A: el proyecto se guarda siempre (`docs/archivo_proyecto_planta.md`) | informativo |
| 2026-10-31 | Principal → planta | Opcional: que `agente/sesion.py::_aplicar` («crear_grupo») use `api.proyecto_planta.crear_grupo` en vez de su copia del alta del grupo (misma derivación: `base_de`, `ordenar_miembros`, `peticion_efectiva`) | Una sola implementación del alta de un grupo. La de la pantalla además rechaza un miembro con grupo vivo y una placa, y crea el grupo PENDIENTE (el agente lo crea aprobado porque lo acepta el proyectista en la tarjeta) | abierto |
| 2026-10-30 | Principal → planta | `POST /api/planta/elementos/verificar` con `{lote: [{x_m, y_m}] \| null, elementos: [Elemento v2], unidades}` → `{elementos: [{id, dentro_del_lote: bool \| null, superpuesto_con: [ids]}]}`, con `planta/geometria.py`. `dentro_del_lote = null` sin lote. Debe aceptar elementos sin cargas y un lote incompleto sin 422: es una consulta de edición, no la validación del archivo | La pestaña 02 (fase 5, `docs/fase5_pestana_columnas_placas.md`) avisa «fuera del terreno» y «se superpone con…» mientras se edita. El cliente ya existe (`ui/src/lib/api.ts::verificarElementos`) y tolera el 404 mientras la ruta no exista | **resuelto** el 2026-10-30 (indicación del proyectista: «realicemos todo lo posible»): `api/planta_proyecto.py::verificar_elementos`; un elemento a medio escribir sale con `error` y sin superposiciones; pruebas en `tests/planta/test_verificar_elementos.py` |
| 2026-10-29 | Principal → planta | `POST /api/planta/proyecto/unidades`: reescribir un proyecto v2 entero a otras unidades (`PROJECT_UNIT_FIELDS` y la petición de cada grupo con el mapa de su tipología, siempre con `unit_registry`) | La pestaña 01 Terreno (fase 4, `f5a5f8e`) ya edita el borrador del terreno y no puede cambiar de unidades sin esta ruta | **resuelto** en C2: `POST /api/planta/proyecto/unidades` con `{proyecto, unidades}` |
| 2026-10-29 | Principal → planta | Opcional: `POST /api/planta/lote`, que reciba los vértices y devuelva si el polígono es simple (con el motivo si no lo es), el área y el perímetro, calculados con `planta/geometria.py` | Hoy la pestaña rotula medidas propias del dibujo (`ui/src/lib/lote.ts`); con la ruta usaría las de la planta, que son las que validan | **resuelto** en C2: `POST /api/planta/lote` → `{simple, defectos, area, perimetro}` |
| 2026-10-29 | Principal → planta | Opcional: `vs30_m_s` en `Terreno` del modelo v2, en m/s y exento en `PROJECT_EXEMPT_FIELDS` | El borrador de Terreno lo guarda para interpolar S2 y S3 de E.030 (`/api/e030/sitio`) | **resuelto** en C2: `terreno.vs30_m_s`, exento en `PROJECT_EXEMPT_FIELDS` |
| 2026-10-30 | Planta → principal | Montar `ui/src/agente/PanelAgente.tsx` en la interfaz (dock o pestaña). Contrato: `<PanelAgente proyecto={proyectoV2} onProyecto={(p) => …} />`; `onProyecto` recibe el proyecto v2 cuando el proyectista acepta una tarjeta | Las pestañas y el dock son de la sesión principal | **resuelto** el 2026-10-31: pestaña 04 «Agente» (`ui/src/components/PestanaAgente.tsx`, `docs/pestana_agente.md`). Lo aceptado vuelve al borrador como un paso del historial; grupos, criterios, registro y plantillas viajan en `borrador.resto` |
| 2026-10-30 | Planta → principal | Servir desde el motor o la API la tabla «qué dato resuelve cada NO VERIFICADO» que hoy vive en `ui/src/lib/pendientes.ts` | La herramienta `leer_pendientes` del agente la necesita; copiarla en Python sería un mapa duplicado (CLAUDE.md §5) | **resuelto** el 2026-10-31: `api/pendientes.py::pendientes_no_verificado` y `POST /api/pendientes` `{traza, contexto}` → `{pendientes}`. La pantalla ya la usa; `leer_pendientes` puede importarla |
| 2026-10-29 | Planta → principal | Revisar la C2 (abajo, «Entrega C2»). En especial: (1) la conectada lleva la zapata exterior al ras del lindero (`anchor.face_clearance_m` = rayo); (2) sin holgura declarada, la interferencia queda NO VERIFICADA (§6) y por tanto el proyecto también; (3) un elemento sin cimentación aprobada deja el proyecto en NO VERIFICADA | Son estados y lecturas que conviene que vea la sesión principal antes de integrar | **resuelto** el 2026-10-29: las tres aprobadas, C2 integrada (`ae86ea5`) |
| 2026-10-29 | Planta → principal | Para la pestaña 02: después de cada edición de elementos o del lote, llamar a `POST /api/planta/proyecto/regenerar`; si no, el proyecto da 422 por petición que no casa | Una sola fuente de verdad (nota 1 de la revisión de C0) | **en espera**: la pestaña 02 todavía no arma grupos ni el archivo v2 completo; se aplicará cuando lo haga |
| 2026-10-29 | Planta → principal | Cuatro pruebas fallan ya en `e0891a0`, sin cambios de la planta: `test_contratos_primer_entregable.py::test_abrir_proyecto_y_cambiar_unidades_conserva_geometria_y_estado[aislada]` y `test_d9_datos_tecnicos_explicitados.py::test_peticion_completa_conserva_exactamente_la_respuesta_anterior_a_d9[aislada, combinada, conectada]` | Comprobado en una copia limpia de `e0891a0`; la batería no está en verde para integrar | **resuelto** el 2026-10-29: el proyectista aprobó regenerar las referencias de contrato (`37f82a8`) |
| 2026-10-29 | Planta → principal | Revisar el esquema del proyecto v2 (abajo, «Entrega C0») antes de que la planta siga con C1 y C2 | Las pestañas Terreno y Columnas y Placas lo consumen | **resuelto** el 2026-10-29: aprobado con tres notas (ver «Revisión de C0») |

## Revisión de verificar, importar de ETABS y C4 preparada · 2026-10-30 · sesión principal

Aprobadas e integradas (batería 2892 aprobadas, 3 omitidas). Sin cambios en `engine/` ni en
`tests/freeze/`.
- `POST /api/planta/elementos/verificar`: cumple el contrato pedido; la pestaña 02 lo usará.
- **Importar elementos de ETABS**: la orientación `bx = T3` a lo largo del eje 2 y `θ` = ángulo
  del eje 2 es la convención de las secciones rectangulares de ETABS, confirmada además con el
  modelo de prueba. No importar las columnas en L y avisarlo es correcto: convertirlas sería
  decidir por el proyectista.
- **C4**: preparada, no se corre sin la clave.

## Revisión de C3 · 2026-10-30 · sesión principal

Aprobada e integrada. No toca `engine/`, la API existente ni `tests/freeze/`. Archivos
compartidos anotados: `api/server.py` (montaje) y `requirements.txt` (`anthropic==2.3.0`).
- **El agente solo propone (DI-12):** ninguna herramienta escribe en el proyecto; lo cambia
  `responder_tarjeta`, que es la acción del proyectista, y las rutas prohibidas al agente se
  comprueban también al aplicar.
- **Clave:** solo en el entorno del servidor local. Sin clave o sin conexión el programa sigue
  en modo manual; las pruebas no llaman a la API.
- **Cambios en `planta/`:** aditivos (`registro` opcional y `traza_descartadas`), sin cambio de
  comportamiento.

## Revisión de C1 · 2026-10-30 · sesión principal

Aprobada e integrada. No toca `engine/`, la API existente ni `tests/freeze/`; los archivos
compartidos (`api/server.py`, dos líneas; `requirements.txt`, `pythonnet`) están anotados.
- **Conversión de signos** `P = F3`, `Mx = −M2`, `My = +M1`, `Hx = −F1`, `Hy = −F2`:
  reconstruida a mano con `r × F` y coincide con la convención del motor (`ex = Mx/P`,
  E.050 art. 28.1). Confirmada además con el modelo de respuesta conocida.
- **Suma en el punto de una placa** `Mx = Σ[Mx_i + P_i·(x_i − x_e)]`,
  `My = Σ[My_i + P_i·(y_i − y_e)]`: correcta con la misma convención. Que las H no den
  momento solo vale con los apoyos al mismo nivel, y así lo exige el código.
- **Espectros y envolventes rechazados**: correcto. Son máximos sin signo por componente y
  no reproducen ±S; admitirlos es una decisión de la DI-9 que no está tomada.

## Revisión de C0 · 2026-10-29 · sesión principal

Aprobada. No toca `engine/` ni `tests/freeze/`; los dos cambios en archivos compartidos son
mínimos y están anotados. Notas para C2:
1. **Dos fuentes de la misma verdad.** El 422 por un suelo, unos materiales o unas unidades
   distintas está bien. Las cargas y secciones de los elementos frente a la petición del grupo
   necesitan la misma regla: la petición se **deriva** de los elementos y del proyecto, y un
   archivo que no case da 422.
2. **Reescritura de unidades de un proyecto v2**, en una ruta propia de la planta, antes de la
   fase 4.
3. **C1** espera los archivos reales de ETABS 16 y 22 del proyectista.

## Entregas

### C4 preparada · 2026-10-30 · sesión de planta

**Lo que hay:**
- `agente/evaluacion.py`: seis casos, las cuatro trampas del encargo y dos plantas de Aragón,
  con comprobaciones automáticas, informe y costo calculado con la tarifa publicada;
- `tests/agente/test_evaluacion.py`: 13 pruebas con cliente simulado.

**Sin correr con la API:** espera la clave del proyectista.


### C1, ampliación · importar columnas y placas desde ETABS · 2026-10-30 · sesión de planta

**Rutas:**
- `POST /api/planta/etabs/elementos/propuesta` con `{lectura}`. Devuelve
  `{elementos: [{elemento, origen}], superposiciones, no_importados, orientacion, hipotesis}`,
  en m;
- `POST /api/planta/etabs/elementos/aplicar` con `{proyecto, lectura, elementos: [ids]}`.
  Añade los elegidos en las unidades del proyecto. Da 422 si se superponen o si ya existen.

**La lectura de `/leer`** trae ahora `geometria`. La orientación de las secciones está
confirmada con física en ETABS 22 (`etabs/confirmaciones/etabs22_secciones.json`).

**Para la pantalla de ETABS de la pestaña 02:** mostrar `superposiciones` y `no_importados`
con su motivo, y dejar elegir qué importar.

**Abierto para el proyectista:** las columnas embebidas en el extremo de un muro. Detalle en
`docs/c1_lector_etabs.md` §8.


### Entrega C3 · Agente de proyecto · 2026-10-30 · sesión de planta

Detalle completo en `docs/c3_agente_de_proyecto.md`.

**Lo que hay:**
- **El agente:** `agente/` (configuración, instrucciones, sesión con las ocho herramientas y
  bucle con la API de Anthropic).
- **Rutas:** `api/planta_agente.py`.
- **El panel de la interfaz:** `ui/src/agente/`.
- **Las propuestas** llegan como tarjetas; solo la respuesta del proyectista cambia el proyecto,
  y aceptadas o rechazadas quedan en `proyecto.registro`.
- **El modelo:** `claude-opus-5-5` por defecto, configurable, con esfuerzo `high` y respaldo
  ante rechazo del lado del servidor (`fallbacks: "default"`), que se puede apagar.

**Archivos compartidos:**
- `api/server.py`: dos líneas para montar la ruta;
- `requirements.txt`: `anthropic==2.3.0`.

**Cambios propios en la planta:**
- `planta/comparador.py`: un parámetro opcional `registro`;
- `planta/evaluacion.py`: conserva la traza de las alternativas que descarta;
- `planta/herramientas.py`: la correspondencia con forma fija (CM, CV, SX, SY), compatible con
  el modo estricto, y `elementos` en `proponer`.

**Pruebas:**
- `tests/agente/`: 21, con cliente simulado y herramientas reales; las 8 mutaciones
  deliberadas se detectan;
- Vitest: 4 del panel, y 154 en toda la interfaz;
- el build de la interfaz pasa.

**No probado:** el criterio del modelo real. Es la C4 y necesita la clave en el servidor.


### Entrega C1 · Lector de ETABS 22 · 2026-10-30 · sesión de planta

Detalle completo en `docs/c1_lector_etabs.md`.

**Lo que hay:**
- **Lectura directa por la API .NET de ETABS 22**, que el proyectista eligió en lugar de
  exportar tablas. Trabaja sobre una copia temporal del modelo.
- **Objeto común** `LecturaEtabs`, de reacciones por apoyo y por caso.
- **Conservación** contra la tabla «Base Reactions» de ETABS.
- **Conversión de signos y ejes confirmada** en ETABS 22.
- **Correspondencia de casos** declarada por el proyectista: CM = combinación «CM»
  (Muerta + Peso Propio), CV = «CV», SX = «Sismox», SY = «Sismoy». La propuesta del programa
  coincide con ella. Se rechazan el doble conteo, las combinaciones factorizadas, los
  espectros y las envolventes.
- **Asignación por coordenadas** con tolerancia de 0,05 m, suma de placas respecto de su
  punto, vista previa y aplicación.

**Rutas nuevas:** `api/planta_etabs.py`. Archivo compartido: dos líneas en `api/server.py`
para montarla.

**Para revisar, por la sesión principal:**
1. Las cargas de una placa se suman en su punto con `Mx = Σ[Mx_i + P_i·(x_i − x_e)]`. Las
   placas no se diseñan (DI-3), pero sus cargas quedan listas.
2. Los espectros y las envolventes se rechazan como carga por tipo. Si un día se quieren,
   es una decisión de la DI-9.


### C1, avance · 2026-10-29 · sesión de planta

- **Solo ETABS 22 por ahora**, por decisión del proyectista: «todavía no usemos etabs 2016».
- **Modelo del proyectista para C1:** `D:\Practicas ING AYALA\MOD 01 1908 v1.0 PLACAS.EDB`
  (ETABS 22.0.0, sin resultados guardados).
  - El proyectista eligió la vía de **tablas exportadas**: él analiza y exporta.
  - Su archivo no se toca.
- **API de ETABS 22:** es .NET 8 (`ETABSv1.dll`). La vía COM con `comtypes` no sirve, porque
  no hay biblioteca de tipos. Se usa `pythonnet` con `coreclr`, la vía que documenta CSI
  (`etabs/api22.py`).
- **Conversión de signos y ejes (DI-10) confirmada en ETABS 22:**
  - Fórmulas: `P = F3`, `Mx = −M2`, `My = +M1`, `Hx = −F1`, `Hy = −F2`. La torsión M3 es
    informativa. Están derivadas en `etabs/conversion.py`.
  - Modelo de respuesta conocida: `etabs/prueba_signos.py`, armado desde cero por la API en
    una carpeta temporal. Es una columna empotrada con brazos de 0,50 m en +X y 0,30 m en +Y,
    y cuatro patrones.
  - Las reacciones crudas quedan en `etabs/confirmaciones/etabs22.json`, y la estática a
    mano en `tests/etabs/test_conversion.py`.
  - Coinciden con error < 1e-11. Seis mutaciones de signo y de eje son detectadas, incluida
    la confusión histórica entre `Mx` y `My`.
  - La lectura se habilita solo si `etabs.conversion.confirmada(versión)` lo dice.
- **Archivo compartido:** `requirements.txt` + `pythonnet==3.2.1`, solo para la API de
  ETABS 22; las pruebas no lo necesitan.
- **2026-10-30, cambio de modelo y de vía, por decisión del proyectista:**
  - el modelo de trabajo pasa a ser `MOD 01 1908 V1 PLACA 1a.EDB`;
  - las reacciones las obtiene el propio programa, por la API de ETABS 22, sin exportar
    tablas.
- **Lector por la API** (`etabs/lector_api22.py`):
  - copia el modelo a una carpeta temporal, lo analiza si hace falta y lee apoyos, casos,
    combinaciones y reacciones;
  - produce el objeto común `etabs/lectura.py::LecturaEtabs`, de reacciones por apoyo y por
    caso;
  - con este modelo: 92 apoyos (32 empotrados), análisis de 124 a 204 s la primera vez y
    lectura de unos 50 s.
- **Conservación:** la suma de fuerzas y momentos de los apoyos coincide con la tabla «Base
  Reactions» de ETABS en los cinco casos estáticos. La comprobación es la función pura
  `contrastar_base`; las pruebas detectan un apoyo que falta, una coordenada desplazada y un
  momento con el signo cambiado.
- **Queda:**
  - la asignación de apoyos a elementos, incluidas las placas;
  - la correspondencia de casos, que declara el proyectista;
  - la vista previa;
  - el lector de tablas, ya secundario;
  - el objeto «reacciones por apoyo y por caso»;
  - la asignación por coordenadas;
  - la correspondencia de casos y la vista previa.


### Entrega C2 · Herramientas de planta · 2026-10-29 · sesión de planta

Detalle completo en `docs/c2_herramientas_de_planta.md`. Resumen:
- **Petición derivada** de los elementos, del proyecto y del lote. 422 si no casa;
  `POST /api/planta/proyecto/regenerar` la vuelve a escribir.
- **Contención en el lote** (DI-5) e **interferencias** (DI-11), con traza de scope
  «proyecto». También se rechaza la huella que pisa la sección de un elemento de otro grupo.
- **Comparador por opciones** (`POST /api/planta/comparar`), **lotes** con estado del proyecto
  (`/disenar`), **candidatas** R1–R3 (`/candidatas`) y el aviso de E.030 art. 65.1, que solo
  informa.
- **Unidades del proyecto** (`/proyecto/unidades`), **lote** (`/lote`) y `terreno.vs30_m_s`:
  los tres pedidos de la fase 4.
- **Cambios de contrato propios** (sin cambios en el contrato de la API):
  - `Proyecto.plantillas`: la parte del grupo por tipología, para las candidatas;
  - `Criterios`: `r1_distancia_vecino_m` y `r2_distancia_busqueda_m` pasan a ser
    `holgura_minima_m` (R1, como dice la DI-4) y `distancia_busqueda_vecino_m` (R2 y R3).
    Ninguna pantalla los usaba;
  - los esquemas de salida de las herramientas del agente quedan alineados con las salidas
    reales, y hay una prueba que lo comprueba.
- **Pruebas:**
  - `tests/planta/`, 117, de ellas 12 con el motor real;
  - huellas contrastadas con la escena 3D del motor;
  - 12 mutaciones detectadas.

**Abierto:**
- grupos girados y una tolerancia de alineación para la conectada. Son decisiones del
  proyectista, no implementación;
- C1, a la espera de los archivos de ETABS.


### Entrega C0 · Contratos · 2026-10-29 · sesión de planta

**Qué hay** (rama `claude/agente`):
- `planta/modelo.py`: proyecto v2 (`Proyecto`) = `unidades` + `materiales` + `terreno`
  (`lote`, `perfil_suelo`, `zona_sismica`, `suelo: SoilInput`) + `elementos` + `grupos` +
  `criterios` + `registro` + `origen_v1`. Funciones `abrir`, `guardar`, `migrar_v1` y
  `exportar_v1`.
- `planta/geometria.py`: polígono simple, punto en polígono cerrado, contención EXACTA de
  una huella convexa en un lote no convexo y superposición por eje separador. Tocarse no es
  superponerse.
- `planta/herramientas.py`: entradas y salidas de las ocho herramientas del agente, en el
  formato `tools` de la API de Anthropic, con `additionalProperties: false`.
- `api/planta_proyecto.py`: `GET /api/planta/proyecto/esquema` (JSON Schema),
  `POST /api/planta/proyecto/abrir` (valida un v2 o migra un v1; 422 con el motivo) y
  `GET /api/planta/herramientas`.

**El esquema, en lo que importa a las pestañas Terreno y Columnas y Placas:**
- **Unidades:** los números van en las unidades de `unidades`, como en las peticiones de hoy.
  El ángulo `theta_deg` va siempre en grados.
- **Lote:** `terreno.lote.vertices[]` con `x_m`, `y_m`. Polígono simple de 3 vértices o más;
  si no, 422. Solo un v1 migrado puede no tenerlo, hasta que se dibuje.
- **Elemento:**
  - `id`, `tipo` (`columna` | `placa` | `placa_L`), `seccion`, `x_m`, `y_m` y `theta_deg`;
  - la sección es `forma` + `bx_m`/`by_m`; la placa en L se declara con sus dos `alas`
    rectangulares, en ejes locales respecto del punto del elemento;
  - `cargas[]`, una por `tipo` (`CM`, `CV`, `SX`, `SY`; SX y SY a nivel de RESISTENCIA),
    con P, Mx, My, Hx y Hy, y `origen` `manual` | `etabs` (con `etabs.casos` y
    `etabs.apoyos`).
- **Validaciones 422:** el elemento fuera del lote y dos elementos superpuestos.
- **Grupo:**
  - `tipologia`, `miembros` (en el orden de la petición: `columns`, o [exterior, interior]),
    `propuesta` (origen y regla) y `aprobacion` (con fecha);
  - `peticion`: la de hoy, **literal**;
  - la petición debe declarar el MISMO suelo, los mismos materiales y las mismas unidades que
    el proyecto (DI-1). Si no, 422.
- **Placas:** pueden estar en el proyecto, pero no en un grupo (DI-3).
- **Criterios:** `holgura_minima_m`, `r1_distancia_vecino_m` y `r2_distancia_busqueda_m`
  valen `None` hasta que el proyectista los declara. `tolerancia_asignacion_etabs_m = None`
  significa 0,05 m, criterio del programa (DI-10).

**Decisión de contrato que conviene conocer:** la petición se guarda LITERAL y no la versión
validada, porque el validador de la API expande `combination_set` en
`combination_definitions`. Guardada expandida, el archivo ya no se vuelve a abrir. Es lo mismo
que hace hoy `project.ts`.

**Migración v1:** los cuatro proyectos de `proyectos/` se migran y vuelven a v1 idénticos.
- Un v1 no tiene planta: las posiciones quedan RELATIVAS, con la primera columna en el
  origen, y se dice en `origen_v1.notas`.
- Las cargas por tipo solo se derivan si los casos son exactamente CM, CV, SX y SY. Por
  ejemplo, el «CS» sin dirección de Aragón P2 se queda en la petición, sin adivinar la
  dirección.
- Un v1 de viga se rechaza: es diseño individual (DI-2).

**Pruebas:** `tests/planta/` (71):
- geometría reconstruida a mano;
- las validaciones, también por la API;
- la ida y vuelta de los cuatro v1;
- las herramientas;
- la auditoría de unidades.

Siete mutaciones deliberadas (contención, superposición, centroide, suelo único, petición
literal, cargas por tipo y rutas prohibidas al agente) son detectadas todas.

**Queda abierto:**
1. **Coherencia elemento ↔ petición.** C0 solo comprueba que el número de miembros sea el
   de columnas de la petición. Que la sección, la posición y las cargas de los elementos
   sean las de la petición lo garantizará el constructor de peticiones de C2.
2. **Ejes del grupo (θ).** El grupo aún no tiene giro propio; hace falta para proyectar
   momentos (C1) y para medir linderos (C2). Será un campo aditivo.
3. **Cambio de unidades de un proyecto entero.** Los campos están clasificados, pero la
   reescritura, que también tiene que reescribir cada petición, aún no existe.
4. **Rutas que el agente nunca propone** (`RUTAS_PROHIBIDAS_AL_AGENTE`). Es mi lectura de
   la DI-12, y es conservadora: también excluye las cargas, los materiales y las
   declaraciones de la viga y del lindero. Espera la confirmación del proyectista.

## Cambios en archivos compartidos

| Fecha | Quién | Archivo | Cambio |
|---|---|---|---|
| 2026-11-05 | Sesión principal | `CLAUDE.md` (§13, «Edificio dual y cimentación corrida»), `docs/estado_proyecto.md` (fila de la fase 13) | Decisiones D13 cerradas; solo documentación |
| 2026-11-04 | Sesión principal | `CLAUDE.md` (§6, tabla de TBD de las tres tipologías con TBD-C16; §13, «Placas y elemento soportado»), `docs/estado_proyecto.md` (fila de la fase 12) | Fase 12, rama `fase12-placas`. Sin cambios en `planta/`, `etabs/` ni `agente/` |
| 2026-11-03 | Sesión principal | `planta/verificaciones.py`, `planta/comparador.py`, `planta/candidatas.py`, `planta/modelo.py` (comentarios), `agente/conocimiento.py`, `tests/planta/test_c2_motor.py`, `tests/agente/test_conocimiento.py` | **Decisión del proyectista: holgura mínima 0,10 m** cuando el proyecto no declara otra (`verificaciones.HOLGURA_MINIMA_PROGRAMA_M`, `holgura_minima_m`). La ficha `holgura_preliminar` pasa a «decidido». Integración de `claude/agente` en `main`: no se monta «04 Proyecto completo» (repite las pestañas 02 y 03 y el archivo de `main`); `PlantaManual`, `plantaManualApi`, `DatosGrupo` y `planta_manual.e2e.ts` se retiran de `main`; `agente_integrado.e2e.ts` pasa a la pestaña 04 «Agente». Ver `docs/integracion_claude_agente_2026_11_03.md` |
| 2026-10-29 | Sesión principal | `api/server.py` | Monta `api/sitio_e030.py` (rutas `/api/e030/*`, fase 4). La rama `claude/agente` se puso al día con `main` (`f5a5f8e`) |
| 2026-10-29 | Claude | `CLAUDE.md` §15, `AGENTS.md` | Vuelta a dos agentes y reparto por carpeta |
| 2026-10-29 | Claude | `docs/plan_integracion_interfaz_cima.md` §3 y §4 | El agente usa un modelo de OpenAI; lo construye Codex |
| 2026-11-02 | Sesión principal | `api/server.py` | Monta `api.memoria_proyecto.router` (`/api/proyecto-planta/memoria`, fase 10) |
| 2026-10-31 | Sesión principal | `api/server.py` | Monta `api.pendientes.router` y `api.proyecto_planta.router` (`/api/proyecto-planta/...`, fase 8). Nuevo archivo de la sesión principal que usa `planta/` sin modificarlo |
| 2026-10-30 | Sesión de planta | `api/server.py`, `requirements.txt` | C3: monta `api.planta_agente.router`; `anthropic==2.3.0` |
| 2026-10-30 | Sesión de planta | `api/server.py` | Dos líneas: monta `api.planta_etabs.router` (`/api/planta/etabs/...`) |
| 2026-10-29 | Sesión de planta | `requirements.txt` | `pythonnet==3.2.1` para la API .NET de ETABS 22 (C1) |
| 2026-10-29 | Sesión de planta | `api/unit_fields.py` | C2: `terreno.vs30_m_s` exento; `criterios.distancia_busqueda_vecino_m` en lugar de los dos umbrales anteriores |
| 2026-10-29 | Sesión de planta | `api/server.py` | Dos líneas: importa y monta `api.planta_proyecto.router` (`/api/planta/...`) |
| 2026-10-29 | Sesión de planta | `api/unit_fields.py` | Bloque aditivo `PROJECT_UNIT_FIELDS` y `PROJECT_EXEMPT_FIELDS`; no toca los mapas de las cuatro peticiones. Auditado por `tests/planta/test_unidades_proyecto.py` |
| 2026-10-29 | Sesión principal | `CLAUDE.md` §15, `AGENTS.md`, el encargo, el plan y la DI-12 | Ya no hay Codex: la segunda línea la lleva una sesión de Claude, y el agente usa un modelo de Claude. La rama `codex/agente` pasa a llamarse `claude/agente` |

## Decisiones que esperan al proyectista

| Fecha | Tema | Pregunta | Estado |
|---|---|---|---|
| 2026-10-29 | DI-12 | ¿Confirma la lista de rutas que el agente nunca propone cambiar (`planta/herramientas.py`, `RUTAS_PROHIBIDAS_AL_AGENTE`)? | **confirmada** el 2026-11-03: «Todos esos datos del suelo del terreno, los criterios y demás sí se te proporcionarán»; los declara el proyectista y el agente no los propone. La lista queda como está |
| 2026-10-29 | Datos | Modelos de prueba de ETABS 16 y 22, la clave de API de Anthropic, la holgura mínima entre cimentaciones y los umbrales de R1–R3 | **en parte** (2026-11-03): ETABS 22 resuelto (C1); holgura mínima 0,10 m, criterio del programa; los datos del suelo, los criterios y los umbrales los declara el proyectista en cada proyecto; la clave, cuando él avise para la C4 |
