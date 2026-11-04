# Flujo unificado y cierre F11 del agente · 2026-11-04

El proyectista pide continuar el flujo, aplazar la red neuronal e incorporar cinco avisos
de la sesión del motor. Se incorpora en `claude/agente` el `main` aprobado hasta
`a4b464e720e42b12f86492c5774f62e0f846ede0`. Respaldo local previo:
`codex/respaldo-lindero-antes-f11-20261103`, en `1236990`.
La entrega se identifica por el commit de integración con asunto
`merge(main): unificar flujo y cerrar pendientes F11 del agente`.
No se hace push ni se integra esta entrega en `main`.

## Resultado

| Pedido | Cambio y evidencia |
|---|---|
| F11-3: recubrimiento superior | `planta.motor.validar_peticion` reutiliza `TopCoverDeclaration.resolve_mm` del dominio. El agente valida al emitir y al aceptar la tarjeta. Sin declaración válida pide el dato en 03 Cimentaciones, sin tarjeta aplicable ni diseño. No elige exposición ni valor. Se bloquea también proponer un recubrimiento mediante la plantilla. |
| F11-10: Aceptar/Rechazar | Los botones de tarjeta heredaban el ancho, margen y posición del botón global de cálculo. Se corrige únicamente el estilo de acciones de tarjeta. Se comprueban contención y separación de áreas de clic a 1440 y 390 px, aceptación, rechazo y bloqueo de propuestas antiguas. |
| Decisión A | `planta.derivacion.peticion_efectiva` escribe `None` cuando falta `search.first_column_edge_distance_m`, antes del DTO, cuyo defecto histórico sigue en 0,25 m. Una posición explícita se conserva. El comparador recibe la misma petición que el agente. |
| «04 Proyecto completo» | No se monta: repetía ETABS de 02, grupos y lotes de 03 y archivo de proyecto, con otro borrador. Se incorpora el flujo aprobado de `main` y se porta la revisión del lindero al borrador único. La pantalla antigua queda como historial documental. |
| Nombre de 03 | **Cimentaciones**, conforme a F11-11. El panel conversacional vive en **04 Agente** y permanece montado al cambiar de pestaña. |

`leer_pendientes` consume ahora `api.pendientes.pendientes_no_verificado`. La pantalla y
el agente comparten la guía; se conservan los estados de la traza y el contrato de salida
de la herramienta. No se mantiene una copia de la tabla de acciones en el agente.

## Revisión del lindero y propiedad de archivos

01 Terreno conserva carga, superposición y aceptación explícita del archivo de revisión.
Se adapta `RevisionLindero` a `BorradorPlanta.materiales` y `resto`. Las referencias del
archivo siguen siendo documentales y no se importan como elementos del proyecto.

Propagación mecánica mínima fuera de las carpetas propias, anotada en coordinación:

- `ui/src/components/Terreno.tsx`: montaje de revisión sobre la conversión de unidades
  incorporada desde `main`; conversión en curso bloquea las acciones de revisión.
- `ui/src/lib/proyectoPlanta.ts` y `archivoPlanta.ts`: conservar `revision_lindero` en
  `resto`, también al aceptar una tarjeta y abrir un archivo. Conservar asimismo todos
  los campos de materiales ya declarados, además de f'c y fy.
- `api/proyecto_planta.py::ArchivoBorrador`: un campo opcional del modelo de revisión
  **ya existente**, para guardar/abrir el lote sin declarar suelo. Sin propagarlo, el
  contrato estricto de borrador rechazaba el archivo por campo extra. No cambia el
  contrato de diseño ni se completa ningún dato de ingeniería.
- `docs/estado_proyecto.md`: estado y flujo vigentes.

Los cambios de `engine/`, DTOs de diseño y `tests/freeze/` proceden íntegramente del
`main` aprobado. `git diff a4b464e -- engine api/schemas.py tests/freeze` debe quedar vacío.
No se regeneran baselines ni se cambian tolerancias. La holgura de programa de 0,10 m
se incorpora tal como la documentó la sesión principal, con su aprobación del proyectista;
no se reemplaza por la propuesta aproximada anterior.

Al cerrar la integración se detecta una pérdida en los adaptadores de materiales de
`main`: la fixture declara peso específico del concreto de 2,4 tonf/m³ y, al descartar
ese campo, el guardado devolvía 2,44732 tonf/m³ por el valor predeterminado del contrato.
Se conservan `bar_type` y `concrete_unit_weight_kNm3` en apertura, contenido de archivo
y aceptación del agente; las conversiones siguen en el servidor. No se elige un nuevo
valor. Dos pruebas existentes ampliadas reproducen la pérdida antes de la corrección;
se mantiene la comparación de **todos** los materiales en los recorridos de navegador.

## Validación

Comprobación del contrato, sin ejecutar su implementación para construir el esperado:
plantilla sin posición → petición efectiva `None`; posición explícita 0,25 u 0,80 m →
misma posición; declaración superior ausente/inválida → no hay tarjeta ni grupo;
declaración válida del proyectista → se conserva exactamente, primero en propuesta y
después en aceptación. Se reutilizan opciones y datos de fixtures existentes, no un
recubrimiento predeterminado para proyectos reales.

Las pruebas cubren además tarjetas antiguas, prohibición de completar el recubrimiento,
guía de pendientes sobre una conectada con pendientes reales, guardado y reapertura del
lindero en archivo completo/incompleto y conversión con evidencia archivada en SI.

Tres mutaciones deliberadas, sin reescribir producción:

1. Omitir la validación de recubrimiento en memoria: fallan las pruebas de declaración.
2. Reintroducir 0,25 m en la derivación en memoria: falla la entrega de `None` al motor.
3. Reintroducir ancho y margen globales mediante CSS temporal del navegador: falla la
   contención del botón en la tarjeta (385 px frente al límite mínimo de 387 px).

Se usa `PYTHONDONTWRITEBYTECODE=1` y `python -B`; los mutantes no se guardan.
El control de mutación CSS solo existe en el test E2E (`E2E_MUTAR_TARJETA=1`).
Capturas y archivos generados quedan en `ui/e2e/salida/`, ignorado por git.

Python completo, incluido freeze: **2994 aprobadas, 4 omitidas**, en 1195,10 s. Comando:
`python -B -m pytest -q -p no:cacheprovider --durations=8`, con
`PYTHONDONTWRITEBYTECODE=1` y sin `FREEZE_REGEN`. Tras ese resultado solo cambian
documentación y adaptadores/pruebas de interfaz para conservar materiales.

Interfaz final: **186 pruebas Vitest aprobadas** en 31 archivos; build con TypeScript y
lint de los archivos modificados aprobados. El build conserva el aviso conocido de
paquetes superiores a 500 kB; no falla la compilación. **Cuatro recorridos de navegador
aprobados** con API real y conversación simulada, incluyendo la igualdad completa de
materiales, aceptación/rechazo y archivo del lindero completo e incompleto. Capturas
de los botones revisadas a 1440 y 390 px. Las tres mutaciones indicadas fueron detectadas.

Reproducción del navegador, con `ui/dist` compilado: iniciar el servidor
`tests.agente.servidor_integracion` con `AGENTE_PRUEBA_LOCAL=1` en 127.0.0.1:8023;
desde `ui/`, definir `E2E_BASE_URL=http://127.0.0.1:8023`, `E2E_CHANNEL=chrome` y
`E2E_AGENTE_SIMULADO=1`, y ejecutar
`npx playwright test e2e/agente_integrado.e2e.ts e2e/lindero_revision.e2e.ts`.
`E2E_MUTAR_TARJETA` debe estar ausente para los recorridos normales.

## Siguiente paso y límites

Continuar con el contorno de trabajo aprobado y completar los datos declarados del
proyecto antes del diseño real. Quedan las discrepancias CAD–ETABS aplazadas, las
superposiciones y elementos sin representación compatible ya documentados, y la solución
de placas con columnas de borde, que sigue fuera del alcance de diseño actual.
El lector DWG genérico todavía no está integrado.

No se llama a Anthropic ni se prueba el agente real. C4 sigue pendiente de autorización,
clave local `ANTHROPIC_API_KEY` y modelo configurable con `AGENTE_MODELO`; la clave no se
envía por chat. Los recorridos de navegador usan el servidor de conversación simulada,
con API y persistencia reales. La red neuronal y el entrenamiento quedan aplazados.
