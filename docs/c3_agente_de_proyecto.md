# C3 · El agente de proyecto (modelo de Claude) · 2026-10-30

Actualización parte A: **2026-11-11**. Merge **b0f959e**, main recibido **e28006c**.
Entrega local de la parte A: **030d223**, sin push.
Los resultados de la primera entrega que figuran más abajo son históricos; el cierre
actual se registra en §7 y en el documento de coordinación común.

Encargo: `docs/encargo_codex_agente.md` §4, C3. Decisión: DI-12 (el agente **solo propone**).

## 1. Qué hay

| Pieza | Archivo | Qué hace |
|---|---|---|
| Configuración | `agente/config.py` | Clave en `ANTHROPIC_API_KEY` del servidor local (o un perfil de `ant auth login`). Modelo `AGENTE_MODELO`, por defecto `claude-opus-5-5`; esfuerzo `AGENTE_ESFUERZO`, por defecto `high`; respaldo ante rechazo `AGENTE_RESPALDO` (activado); tope de rondas `AGENTE_MAX_RONDAS` (25). Nada de esto va al proyecto, al navegador ni a git |
| Instrucciones | `agente/instrucciones.py` | Las reglas del encargo §3, escritas para el modelo. Texto estable, sin datos del proyecto, para que se cachee |
| Sesión | `agente/sesion.py` | El proyecto, las lecturas de ETABS, las evaluaciones y las tarjetas. Ejecuta las **ocho** herramientas, validando cada entrada con su modelo de `planta/herramientas.py` |
| Bucle | `agente/bucle.py` | Selecciona las herramientas estrictas con AGENTE_ESTRICTO y envía el esquema original de las demás. La sesión valida cada entrada con Pydantic. |
| Rutas | `api/planta_agente.py` | `GET /estado`, `POST /sesion`, `POST /{sesion}/mensaje`, `GET /{sesion}/en-curso`, `GET/POST /{sesion}/tarjetas[/{id}]` y `PUT /{sesion}/proyecto`, bajo `/api/planta/agente` |
| Interfaz | `ui/src/agente/` | `PanelAgente` (conversación, indicador de herramienta y tarjetas Aceptar / Rechazar) y su cliente `api.ts`. Se integra por contrato: recibe el proyecto y avisa con `onProyecto` |

## 2. Permisos (DI-12)

| Nivel | Qué |
|---|---|
| Sin preguntar | `leer_proyecto`, `leer_etabs`, `listar_candidatas`, `comparar_alternativas` (no guarda nada), `disenar_planta` (solo grupos aprobados), `leer_pendientes`, `explicar_rechazo` |
| Con tarjeta | `proponer` crea una tarjeta. Solo `POST /{sesion}/tarjetas/{id}` con `aceptar` —el botón del proyectista— cambia el proyecto. El agente no tiene ruta ni herramienta para aplicarla |
| Nunca | `RUTAS_PROHIBIDAS_AL_AGENTE`: suelo, materiales, criterios (holguras y umbrales), ganchos, viga (rigidez incluida), declaraciones de la conectada, lindero, recubrimientos, aprobaciones y cargas. Se rechaza al validar la propuesta, y otra vez al aplicarla |

Qué hace cada tarjeta aceptada:
- **crear_grupo:** crea el grupo con su petición derivada, `propuesta.origen = "agente"` y la
  aprobación con fecha.
- **deshacer_grupo:** quita el grupo.
- **elegir_alternativa:** fija `alternativa_elegida`.
- **confirmar_correspondencia:** guarda la correspondencia de casos, validada contra la lectura.
- **aplicar_cargas_etabs:** solo con la correspondencia ya confirmada; usa la vista previa y la
  aplicación de C1.
- **cambiar_dato:** cambia la ruta indicada y regenera las peticiones.

**Registro:** aceptada o rechazada, cada tarjeta queda en `proyecto.registro` con:
- `autor = "agente"`, la acción, el resumen y la justificación;
- la fecha de la propuesta y la de la respuesta.

## 3. La llamada a la API

- **Bucle propio, no el «tool runner» de la SDK:** las herramientas viven en la sesión, se
  validan antes de correr, y las tarjetas y el registro son del programa.
- **En el subconjunto estricto** se quitan del esquema las restricciones que el modo estricto no
  admite (longitudes, mínimos…), y Pydantic las valida igual. Todas las propiedades van en
  `required`; se conserva `null` donde el tipo Pydantic lo admite, sin alterar tipos.
- **Pensamiento y esfuerzo.** El pensamiento adaptativo siempre está activo en Claude Opus 5.5.
  El esfuerzo se fija en `high`, porque el modelo trae `medium` por defecto y comparar
  cimentaciones encadena herramientas.
- **Respaldo ante rechazo:** `fallbacks: "default"` con la beta `server-side-fallback-2026-07-01`.
  Si el modelo declina por sus salvaguardas, la API reintenta con otro modelo en la misma
  llamada. Se apaga con `AGENTE_RESPALDO=0`.
- **Historial completo.** El contenido de cada respuesta vuelve entero al historial, con los
  bloques de pensamiento.
- **Caché:** las instrucciones van con `cache_control`.
- **Errores:** toda herramienta, incluido un fallo inesperado de despacho/serialización,
  devuelve `tool_result` con `is_error`. Los errores HTTP del proveedor tienen `motivo_fin`
  propio y `error_api=true`; la ruta los entrega con la explicación y el panel muestra una
  alerta. No se publican excepciones completas, peticiones ni cabeceras.
- **Recuperación:** si falla la primera petición, se retira solo el nuevo mensaje. Si ya
  hubo herramientas o pausa, se conservan los bloques completos, todos los pares
  tool_use/tool_result, uso y tarjetas; un aviso local del asistente cierra ese turno.
  Se puede pedir continuar sin recrear la sesión. Ninguna tarjeta se aplica por el fallo.
- **Uso:** cada respuesta trae los tokens del turno (`uso`), para medir el costo en C4.

## 4. `leer_pendientes`

- Devuelve las entradas NO VERIFICADO de la traza de planta y de la del motor, con su
  `open_tbd` y la primera hipótesis del motor.
- La tabla que dice dónde declara cada dato el proyectista vive hoy en la interfaz
  (`ui/src/lib/pendientes.ts`). Copiarla en Python sería un mapa duplicado (CLAUDE.md §5).
- Queda **pedido a la sesión principal** que el motor o la API la sirvan.

## 5. Validación

- **`tests/agente/` (21 pruebas)** usan un cliente **simulado**: las respuestas del modelo
  están guionadas, y las herramientas corren de verdad contra la planta y el motor. Cubren:
  - esquemas estrictos;
  - el bucle completo, con los parámetros de cada petición: modelo, respaldo, esfuerzo, caché,
    sin `tool_choice` forzado;
  - errores de herramienta, tope de rondas, rechazo del modelo y modo sin clave;
  - las seis rutas prohibidas;
  - tarjetas aceptadas y rechazadas con su registro, y el cambio de dato con regeneración;
  - el flujo ETABS: correspondencia confirmada y después cargas;
  - `explicar_rechazo` con su contención y `leer_pendientes` con TBD-C1;
  - las rutas sin clave.
- **Mutación:** las 8 mutaciones deliberadas se detectan.
- **`ui/src/agente/PanelAgente.test.tsx` (4 pruebas):**
  - el aviso de privacidad aparece antes de activar el agente;
  - sin clave, el panel queda en modo manual;
  - la conversación muestra la herramienta usada y la tarjeta, y Aceptar devuelve el proyecto;
  - Rechazar solo cambia la tarjeta.

El 2026-11-12 se ejecutaron las seis conversaciones reales. El informe de C4 conserva
las respuestas y las observaciones manuales, incluido el fallo de T2.

## 6. Pendiente

- **Montaje y tabla de pendientes:** resueltos en entregas posteriores; el panel está en
  la pestaña 04 y la sesión importa `api.pendientes`, sin duplicar su tabla.
- **C4:** cinco de seis casos pasaron sus comprobaciones automáticas. Conciliación del
  costo calculado pendiente de la facturación del proyectista. Ver [informe C4](c4_evaluacion_agente.md).

## 7. Preparación de API, parte A · 2026-11-11

**OBSERVADO el 2026-11-12.** Una ejecución de la escalera comenzó en `simples` y la
primera llamada terminó en `end_turn` con `claude-opus-5-5`, esfuerzo high y beta de
respaldo. Este nivel queda como predeterminado. Cinco herramientas usan strict
(listar_candidatas, comparar_alternativas, disenar_planta, leer_pendientes y
explicar_rechazo). Las otras tres envían el esquema original. La validación Pydantic
precede al despacho y las rutas prohibidas se comprueban al proponer y aplicar. Solo
la respuesta del proyectista a la tarjeta aplica cambios.

Los niveles configurables son todas, simples y ninguna. La prueba comienza en el
configurado y baja un nivel exclusivamente ante un rechazo de esquema. Comprobación
local sobre el conjunto estricto: 25/3/0 uniones respectivamente, 0 opcionales y
0 combinadores en la raíz. Todas supera el máximo 16 y ya tenía rechazo observado.
Límites publicados consultados el 2026-11-12 en [Structured outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs#schema-complexity-limits).

### Contraste oficial A5

Fecha de consulta de todas las páginas: **2026-11-11**. La documentación confirma:

| Punto | Evidencia oficial | Resultado y tratamiento |
|---|---|---|
| Pensamiento de Opus 5.5 | [Guía de migración, requisitos de cada petición](https://platform.claude.com/docs/en/models/opus-5-5/migration-guide) | Omitir `thinking` equivale a adaptativo; siempre activo. Se conserva la omisión y `output_config.effort=high`, configurable. Los cinco niveles están admitidos; medium es el predeterminado del proveedor. |
| Respaldo | [Refusals and fallback](https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback) | Confirma `server-side-fallback-2026-07-01` y `fallbacks="default"`. Responde a rechazos de seguridad, no resuelve 429, sobrecarga o errores del servidor. Se conserva configurable. |
| Esquemas | [Structured outputs, JSON Schema limitations](https://platform.claude.com/docs/en/build-with-claude/structured-outputs#json-schema-limitations) | No admite restricciones numéricas, longitudes de texto ni límites de arrays salvo minItems 0/1; additionalProperties debe ser false. Admite default y un subconjunto de regex. El filtro anterior era conservador, no una lista exacta de prohibiciones: se renombra `_OMITIDAS_EN_ESTRICTO`. También omite default, pattern y todo minItems; Pydantic conserva todas las restricciones al ejecutar. No se debilita la validación de ingeniería. |
| Tarifa | [Pricing, fila Claude Opus 5.5](https://platform.claude.com/docs/en/about-claude/pricing) | USD por millón: entrada 4; salida 20; lectura de caché 0,20; escritura 5 min 5 (1 h 8, no utilizada por nuestra caché). TARIFA era correcta y conserva sus valores. Es tarifa estándar, no fast/batch, ni facturación medida. |

**Observación real del 2026-11-12:** se enviaron tres peticiones autorizadas. La API
rechazó el esquema por exceso de uniones (22 frente al límite de 16), luego por tamaño
de gramática, y finalmente por anyOf en la raíz de proponer. La conexión **no queda
superada**: no hubo respuesta de modelo que confirme la combinación de parámetros.
El dato observado se distingue del contraste documental anterior. Los adaptadores de
ensayo se retiraron y C4 no se inició, cumpliendo la parada del tercer rechazo.
Véase `docs/datos/conexion_real_2026_11_12_tres_intentos.json`.

Consulta adicional oficial del 2026-11-12:
[Schema complexity limits](https://platform.claude.com/docs/en/build-with-claude/structured-outputs#schema-complexity-limits)
confirma 16 parámetros con uniones, 24 opcionales y límites internos de gramática.
Las pruebas simuladas anteriores no comprobaban esos límites del compilador real.

**NO VERIFICADO aún:** acceso de la cuenta, saldo, aceptación real
del modelo/esquemas/beta por el endpoint y criterio del modelo. La SDK instalada y un cliente
simulado no demuestran esas condiciones. Un modelo de respaldo puede tener otra tarifa;
el costo calculado de C4 debe contrastarse con las iteraciones/modelos y la consola.

### Prueba mínima A4

`py -3 -m agente.prueba_conexion` realiza una petición corta por nivel, con reintentos de SDK
desactivados. Comparte `agente.transporte.solicitar` con el bucle: mismo modelo, esfuerzo,
esquemas strict y beta/fallbacks cuando están activados. Usa un saludo técnico, sin
instrucciones ni datos del proyecto; no ejecuta ninguna herramienta aunque el modelo la
pida. El presupuesto de salida es 256 tokens; no mide calidad de diseño.

Imprime presencia de clave, modelo respondido y aceptación de cada parámetro. Un rechazo
global deja los demás NO VERIFICADO y muestra solo el mensaje JSON de API acotado/redactado,
nunca la excepción o cabeceras. Código 0: respuesta; 1: fallo API; 2: falta clave/configuración.
Esta entrega **no ejecuta la llamada real**. Se valida por inyección de clientes simulados.

### Preparación del servidor A6 y alcance A7

El panel indica cómo crear la variable de usuario ANTHROPIC_API_KEY mediante las variables
de entorno de esta cuenta en Windows, cerrar el programa y volver a abrir
`Abrir programa.bat`, y pulsar Comprobar disponibilidad. No contiene un campo de clave.
Comprobar disponibilidad consulta solo el servidor local; no prueba saldo ni acceso real.

El conocimiento del agente distingue el motor recibido V3-d a V3-g de la parte B pendiente:
el motor resuelve cuatro columnas, pero la planta todavía no las deriva. Los 12 aceptados
del ensayo no son resultados del archivo importado; no se heredan sus declaraciones.

Validación final: **3321 Python aprobadas y 4 omitidas**, incluidos congelamientos,
**201 Vitest**, lint/tipos/build y **1 E2E** API/bucle locales con cliente simulado.
**8 mutaciones detectadas**, sin proveedor real. El recorrido conserva el proyecto al
guardar y continúa tras un fallo inesperado de herramienta y un 429. La batería completa
usó `PYTHONDONTWRITEBYTECODE=1` y `PYTHON_CPU_COUNT=3` por memoria (28 min 57,88 s);
no se cambian casos, tolerancias ni tiempos. Evidencia:
`docs/datos/validacion_agente_api_parte_a_2026_11_11.json`; entrega en el registro común.
La reconstrucción independiente comprueba los identificadores del protocolo, sin usar
funciones del bucle para calcular lo esperado: dos tool_use producen dos tool_result en
el mensaje inmediatamente siguiente, incluso si falla el primero. Se contrastó con
[Handle tool calls](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls)
(consulta 2026-11-11), que exige esa adyacencia y describe `is_error`. Un fallo inicial conserva
exactamente el prefijo anterior; tras una ronda con herramienta se conservan usuario,
asistente/tool_use y usuario/tool_result, y se añade el aviso local que cierra el turno.
Se contrasta también una sola tarjeta pendiente, el uso recibido antes del fallo y un
segundo mensaje válido, sin duplicar la propuesta ni alterar el proyecto.
Los ocho mutantes son reproducibles con
`py -3 -B -m tests.agente.mutar_preparacion_api <nombre>` desde la raíz, con
`PYTHONDONTWRITEBYTECODE=1`. Los nombres están en `CASOS`; solo se altera el módulo en
memoria de ese proceso y el código 0 significa que pytest detectó el defecto (salida 1).
