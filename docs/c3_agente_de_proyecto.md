# C3 · El agente de proyecto (modelo de Claude) · 2026-10-30

Encargo: `docs/encargo_codex_agente.md` §4, C3. Decisión: DI-12 (el agente **solo propone**).

## 1. Qué hay

| Pieza | Archivo | Qué hace |
|---|---|---|
| Configuración | `agente/config.py` | Clave en `ANTHROPIC_API_KEY` del servidor local (o un perfil de `ant auth login`). Modelo `AGENTE_MODELO`, por defecto `claude-opus-5-5`; esfuerzo `AGENTE_ESFUERZO`, por defecto `high`; respaldo ante rechazo `AGENTE_RESPALDO` (activado); tope de rondas `AGENTE_MAX_RONDAS` (25). Nada de esto va al proyecto, al navegador ni a git |
| Instrucciones | `agente/instrucciones.py` | Las reglas del encargo §3, escritas para el modelo. Texto estable, sin datos del proyecto, para que se cachee |
| Sesión | `agente/sesion.py` | El proyecto, las lecturas de ETABS, las evaluaciones y las tarjetas. Ejecuta las **ocho** herramientas, validando cada entrada con su modelo de `planta/herramientas.py` |
| Bucle | `agente/bucle.py` | Llama a la API de Anthropic (`anthropic` 2.3.0) en un bucle propio. Herramientas con `strict: true`, pensamiento adaptativo y esfuerzo explícito |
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
- **Herramientas estrictas.** Se quitan del esquema las restricciones que el modo estricto no
  admite (longitudes, mínimos…), y Pydantic las valida igual. Todas las propiedades van en
  `required`; las opcionales admiten `null`.
- **Pensamiento y esfuerzo.** El pensamiento adaptativo siempre está activo en Claude Opus 5.5.
  El esfuerzo se fija en `high`, porque el modelo trae `medium` por defecto y comparar
  cimentaciones encadena herramientas.
- **Respaldo ante rechazo:** `fallbacks: "default"` con la beta `server-side-fallback-2026-07-01`.
  Si el modelo declina por sus salvaguardas, la API reintenta con otro modelo en la misma
  llamada. Se apaga con `AGENTE_RESPALDO=0`.
- **Historial completo.** El contenido de cada respuesta vuelve entero al historial, con los
  bloques de pensamiento.
- **Caché:** las instrucciones van con `cache_control`.
- **Errores:**
  - una herramienta que falla vuelve al modelo como `tool_result` con `is_error`;
  - sin clave o sin conexión, el mensaje se retira del historial y se dice que el programa
    sigue en modo manual.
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

**Lo que NO está probado:** el criterio del modelo real. Que pregunte por μ, que no llame
conforme a una NO VERIFICADA y que diga «fuera de alcance» son las pruebas trampa de C4, y
necesitan la clave.

## 6. Pendiente

- **Montar `PanelAgente` en la interfaz** (dock o pestaña): lo hace la sesión principal, que es
  dueña de las pestañas.
- **La tabla de pendientes servida por el motor:** pedida a la sesión principal.
- **C4:** evaluación con la API real (pruebas trampa, plantas de Aragón y costo medido). Hace
  falta la clave en el servidor.
