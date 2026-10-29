# Encargo de la sesión de planta · planta de cimentaciones y agente de proyecto · 2026-10-29

El nombre del archivo es histórico: el 2026-10-29 este encargo se escribió para Codex y, ese
mismo día, el proyectista decidió que lo ejecute **una segunda sesión de Claude** y que el
agente use **un modelo de Claude**. En este documento, «sesión de planta» es esa segunda
sesión y «sesión principal» la que trabaja en `main`.

Decisión del proyectista (2026-10-29):
- La sesión de planta construye:
  - el modelo de proyecto;
  - las verificaciones de contención en el lote y de interferencia entre cimentaciones;
  - el lector de ETABS;
  - las herramientas de planta;
  - el agente.
- El agente usa **un modelo de Claude** (API de Anthropic) y, **por ahora, solo propone**.

Este documento es el encargo completo. Las reglas del proyecto están en `CLAUDE.md`; aquí se
dice cuáles le tocan más de cerca a este trabajo y cómo se reparte con la sesión principal.

**Leer antes de empezar, en este orden:**
1. `CLAUDE.md` completo. Manda sobre este documento.
2. `docs/plan_integracion_interfaz_cima.md`: el plan, en especial §3 y §7.
3. `docs/fase1_decisiones_interfaz_cima.md`: las decisiones DI-1 a DI-13 aprobadas. Son la
   especificación de este encargo.
4. `docs/convenciones_ejes.md`, antes de tocar momentos o ejes.

## 1. Qué se construye

```text
ETABS 16 / 22 ──► etabs/ (lector) ──► planta/ (modelo de proyecto)
                                            │
                     planta/ herramientas, sin IA:
                     candidatas · linderos · contención · interferencias · comparador · lotes
                                            │  importa o llama por HTTP
                     engine/ + api/ actuales (NO se modifican)
                                            │
                     agente/ (modelo de Claude): usa las herramientas, recomienda, explica
                                            │
                     Proyectista: Aceptar / Rechazar
```

**Dos capas, y la frontera es obligatoria:**
- **Herramientas** (`etabs/`, `planta/`). Código determinista y probado. El programa tiene
  que poder diseñar una planta completa **sin el agente**.
- **Agente** (`agente/`). Conduce las herramientas, compara y explica. **No calcula, no
  verifica y no decide la ingeniería.**

¿Por qué la contención y las interferencias van en herramientas y no en el agente? Porque
una comprobación tiene que dar siempre el mismo resultado, con traza y con pruebas, y un
modelo de lenguaje no lo garantiza.

## 2. Carpetas y propiedad

| La sesión de planta es dueña de | La sesión principal es dueña de |
|---|---|
| `planta/`, `etabs/` y `agente/` | `engine/` |
| Rutas nuevas `api/planta_*.py` | La API existente: `api/schemas.py`, `api/mapping.py`, los endpoints actuales |
| `ui/src/agente/` (panel de conversación y tarjetas) | El resto de `ui/`: pestañas Terreno, Columnas y Placas, 3D y dock |
| `tests/planta/`, `tests/etabs/` y `tests/agente/` | Las pruebas existentes y `tests/freeze/` |

**Archivos compartidos.** Cambios mínimos, y cada uno anotado en
`docs/coordinacion_claude_codex_agente.md`:
- `CLAUDE.md`, `AGENTS.md` y `docs/estado_proyecto.md`;
- `api/server.py`, solo para montar las rutas nuevas;
- `api/unit_fields.py`: todo campo numérico nuevo se clasifica, o
  `tests/test_api_unit_fields.py` falla;
- `requirements.txt`.

**La sesión de planta no modifica `engine/`, ni un contrato existente de `api/`, ni `tests/freeze/`.** Usa
el motor como librería (lo importa) o por HTTP. Si necesita un cambio ahí —un campo nuevo en
una respuesta, por ejemplo—, lo pide en el documento de coordinación con el motivo, y la
sesión principal lo hace con su proceso de congelamiento.

**Rama y copia de trabajo:**
- `claude/agente`, en `D:/zapata-codex` (el nombre de la carpeta es histórico).
- La sesión de planta nunca escribe en `main`, nunca reescribe commits publicados y no hace push salvo que
  el proyectista lo pida.
- La sesión principal integra `claude/agente` en `main` al cerrar cada etapa, con la batería completa en
  verde.

## 3. Reglas que más pesan en este trabajo

Todas están en `CLAUDE.md`. Estas son las que este encargo pone a prueba:

1. **Nada inventado** (§1, §8): ni qa, ni μ, ni FS, ni ganchos, ni holguras, ni la rigidez de
   la viga, ni factores. Si falta un dato, se pide al proyectista. **Tampoco lo propone el
   agente.**
2. **Vocabulario único** (§5, `engine/results/vocabulary.py`): CONFORME, ACEPTADA CON
   OBSERVACIONES, NO VERIFICADA y RECHAZADA.
   - «Aceptada» no es «conforme».
   - Un NO VERIFICADO no se presenta nunca como conforme, tampoco en lo que escriba el agente.
   - Se usa `status_label` tal como lo entrega la API. El mapa no se reescribe.
3. **Cuándo detenerse** (§3): si una decisión nueva puede cambiar una ecuación, un criterio,
   un estado o un número, se para, se explica con evidencia y se pregunta al proyectista. Un
   encargo «autónomo» no anula esta regla.
4. **Trazabilidad** (§7): cada verificación nueva deja entradas `CalculationTraceEntry`
   (`engine/results/calculation_trace.py`) con:
   - ecuación simbólica y sustituida;
   - resultado y unidad;
   - estado (`CheckStatus`);
   - hipótesis, que nunca quedan vacías;
   - referencia.

   La clave de una entrada es `(scope, id)`; para lo de nivel proyecto, el scope es
   `"proyecto"`.
5. **Unidades** (§9 bis): se calcula en SI. Las conversiones salen solo de
   `engine/units/unit_registry.py`; no se declara ningún factor en otro sitio.
6. **Convención de momentos** (§10): `Mx` es el momento que **desplaza la resultante a lo largo
   de X** (`ex = Mx/Q`, E.050 art. 28.1). No es «el momento alrededor del eje X». Confundirlo
   ya produjo un defecto real.
7. **Citas normativas** (§8): solo de `docs/normativa/fuentes/`, y lo que va entre «» tiene
   que ser literal.
8. **Validación** (§12): pruebas unitarias, reconstrucción a mano que no llama al código
   probado, y una mutación deliberada que demuestre que cada prueba importante detecta el
   fallo. Al comparar resultados, usar `PYTHONDONTWRITEBYTECODE=1` (§15).

## 4. Etapas

Cada etapa termina en un commit en `claude/agente` y una entrada en el documento de
coordinación: qué se hizo, pruebas y qué queda abierto.

### C0 · Contratos (antes de cualquier otra cosa)

- **Modelo de proyecto (DI-1)**, en `planta/modelo.py`, con Pydantic, como la API. Contiene:
  - **terreno:** polígono del lote, perfil de suelo y zona sísmica; un **solo suelo por
    proyecto** (DI-1, decidido);
  - **datos de suelo:** los mismos que `SoilInput` hoy;
  - **materiales y unidades;**
  - **elementos:** tipo, sección, X, Y, θ, cargas por tipo CM/CV/SX/SY y origen, manual o
    ETABS con su correspondencia;
  - **grupos:** miembros, tipología, quién lo propuso, estado de aprobación y la **petición
    de su tipología**, exactamente el contrato de hoy (`DesignRequest`,
    `CombinedDesignRequest`, `ConnectedDesignRequest`).
- **Validaciones con 422:**
  - polígono simple, con 3 vértices o más y sin autointersección;
  - elementos dentro del lote y sin superponerse.
- **Archivo de proyecto v2** y migración de un `*.zapata.json` v1 a un proyecto de un grupo.
  La prueba de ida y vuelta no debe perder ni un campo.
- **Esquema de cada herramienta**, entradas y salidas, en `planta/herramientas.py`. El agente
  solo verá estos esquemas.
- **Entregar a la sesión principal** el esquema del proyecto antes de seguir: las pestañas
  Terreno y Columnas y Placas, que hace ella, lo consumen.

### C1 · Lector de ETABS (DI-7, DI-9, DI-10), sin IA

- **Primero, tablas exportadas** de **ETABS 16 y ETABS 22**, en Excel o CSV:
  - reacciones en la base por apoyo y por caso o patrón;
  - coordenadas de los apoyos;
  - unidades del modelo.

  La lectura directa por la API COM viene después, y tiene que cubrir las dos versiones: su
  librería de enlace se confirma con cada versión instalada, **no se supone**.
- **Un solo objeto intermedio**, «reacciones por apoyo y por caso», común a las dos vías.
- **Conversión de signos y ejes:**
  - La carga sobre la zapata es la reacción con el signo cambiado.
  - Nuestro `Mx` corresponde al momento de ETABS alrededor del eje Y global, y `My` al de X.
  - **El signo de cada término se deriva y se confirma** con un modelo de prueba de respuesta
    conocida: una columna con carga excéntrica conocida tiene que dar la excentricidad con el
    eje y el signo correctos.
  - Mientras eso no esté confirmado, la lectura no se habilita.
  - Si el grupo está girado θ, los momentos se proyectan a sus ejes, con la misma prueba.
- **Asignación de apoyos a elementos por coordenadas**, con tolerancia **0,05 m** (decidido),
  editable y declarada como criterio del programa. Lo que no casa se informa —«apoyo sin
  elemento», «elemento sin apoyo»— y **nunca se asigna al más cercano en silencio**.
- **Correspondencia de casos**, declarada por el proyectista en una tabla. Por ejemplo, Dead y
  SDL → CM, y Live → CV.
  - El sismo de espectro entra como ±S **a nivel de RESISTENCIA**, con sus componentes P, Mx
    y My tomadas juntas.
  - Que no sean simultáneas se declara como hipótesis en la traza y en la memoria.
  - Las cargas se entregan en el modo por tipo, `combination_set = "E060_E030"`, que ya existe.
- **Placas** (DI-3): sus cargas se leen, sumando todos sus apoyos respecto al centro de la
  placa, pero **no se diseñan**: se marcan «fuera de alcance».
- **Vista previa** con «nuevo» o «actualiza» por elemento antes de aplicar nada.
- **Hace falta un modelo de prueba real de cada versión.** Lo aporta el proyectista; sin él no
  se cierra esta etapa.

### C2 · Herramientas de planta, sin IA

- **Contención en el lote (DI-5):**
  - Distancias por rayos desde cada columna, en los ejes del grupo, para **acotar** la
    búsqueda. Se pasan al motor como `site_limits`, y como `EdgeAnchor` en la conectada.
  - Luego, verificación **exacta** de que cada huella está dentro del polígono: el rectángulo
    de cada zapata y, en la conectada, el de la viga.
  - Fuera del polígono, la alternativa queda RECHAZADA, con la traza del vértice que sale.
  - La huella en coordenadas del proyecto sale de la geometría y la posición que entrega el
    motor. Si para alguna tipología no se puede reconstruir sin ambigüedad, se pide el campo a
    la sesión principal: **no se supone**.
- **Interferencias entre grupos (DI-11):**
  - Huellas de grupos distintos que se superponen → RECHAZADA, por imposibilidad geométrica.
  - Holgura menor que la que declara el proyectista → ACEPTADA CON OBSERVACIONES, y se propone
    una candidata de agrupación.
  - La holgura **no tiene valor por defecto**.
  - La interacción de bulbos de presión y las zapatas a distinto nivel quedan como
    **limitación declarada**.
- **Candidatas de agrupación (DI-4)**, que solo PROPONEN:
  - **R1 · vecindad:** la aislada que el motor diseña para un elemento se superpone a la de un
    vecino, o queda a menos de la holgura → candidata combinada con ese vecino.
  - **R2 · lindero:** la aislada no cabe en el lote por un lado → candidatas conectada y
    combinada con el elemento interior más cercano en la dirección perpendicular al lindero.
  - **R3 · esquina:** no cabe por dos lados → la conectada queda fuera de alcance, porque el
    motor modela un solo lindero; se propone solo la combinada si hay vecino.

  Cada candidata guarda la regla que la originó. Los umbrales los declara el proyectista.
- **Comparador:**
  - Para un conjunto de elementos, diseña cada alternativa con el endpoint de su tipología:
    `/api/design`, `/api/design-combined` o `/api/design-connected`.
  - Aplica la contención y las interferencias.
  - Devuelve una tabla con estado, `status_label`, volumen, acero y motivo de rechazo.
- **Diseño por lotes** de la planta aprobada, y estado del proyecto con el vocabulario único.
- **Aviso de E.030 art. 65.1** (DI-6): con S3 o S4 en las zonas 3 y 4, o qa < 0,10 MPa, el
  proyecto informa que hacen falta elementos de conexión en las dos direcciones. **Solo
  informa** (decidido): no cambia ningún estado.
- **Rendimiento.** Hoy una conectada tarda 80–150 s y una aislada de 16 a 61 s. La sesión principal
  resuelve la velocidad del barrido en la fase 7. Hasta entonces, el diseño por lotes se
  prueba con plantas pequeñas y rangos manuales, sin paralelizar llamadas al motor por cuenta
  propia.

### C3 · El agente (modelo de Claude)

- **Configuración:**
  - la librería `anthropic` (SDK oficial de Anthropic para Python), con el bucle de
    herramientas dirigido por el servidor local;
  - la clave, en la variable de entorno `ANTHROPIC_API_KEY` del servidor local; nunca en el
    archivo de proyecto, en el navegador ni en git;
  - el modelo concreto es un ajuste de configuración, no está fijado en el código;
  - las herramientas, con esquemas estrictos.
- **Herramientas del agente**, y ninguna otra:

| Herramienta | Qué hace |
|---|---|
| `leer_proyecto` | Lee el proyecto |
| `leer_etabs` | Lee ETABS y **propone** la correspondencia de casos |
| `listar_candidatas` | Devuelve las candidatas de C2 |
| `comparar_alternativas` | Ejecuta el comparador de C2 sobre alternativas **de prueba**, sin guardarlas |
| `disenar_planta` | Lanza el diseño por lotes de lo aprobado |
| `leer_pendientes` | Lee las trazas y las entradas NO VERIFICADO con la acción que las resuelve (`ui/src/lib/pendientes.ts` describe la correspondencia) |
| `explicar_rechazo` | Explica por qué se rechazó una alternativa, a partir de la traza |
| `proponer` | Crea una tarjeta de propuesta para el proyectista |

  **Ninguna herramienta escribe un número de ingeniería.**
- **Permisos (DI-12, decidido: por ahora solo propone):**
  - **Sin preguntar:** leer, probar alternativas sin guardarlas, comparar y explicar.
  - **Solo con tarjeta Aceptar / Rechazar:**
    - aplicar cargas de ETABS;
    - confirmar la correspondencia de casos;
    - crear o deshacer un grupo;
    - elegir la alternativa de un grupo;
    - cambiar cualquier dato.
  - **Nunca:**
    - escribir qa, μ, FS, ganchos, holguras ni la rigidez de la viga;
    - responder una declaración obligatoria sin valor por defecto (`CLAUDE.md` §13);
    - presentar NO VERIFICADO como conforme.
- **Cómo elige la «mejor geometría»:**
  - Solo entre las alternativas que el motor **aceptó**, y que además pasan la contención y
    las interferencias.
  - Prefiere CONFORME a ACEPTADA CON OBSERVACIONES y a NO VERIFICADA.
  - Entre las de igual estado, aplica la preferencia que declare el proyectista; por ejemplo,
    igualar peraltes, menos excavación o medidas redondas.
  - La tarjeta muestra siempre el orden del motor (menor volumen de concreto,
    `engine/optimization/ordering.py`), el estado, y por qué la recomendación se aparta de
    ese orden si se aparta.
- **Instrucciones del agente:** las reglas de la sección 3 de este documento, escritas para él.
  Si la planta pide algo que el motor no modela —una placa, una losa, una esquina en
  conectada—, dice «fuera de alcance» y no diseña un sustituto.
- **Registro:** cada propuesta, su justificación y la respuesta del proyectista quedan en el
  proyecto y en su traza, con fecha («propuesto por el agente, aprobado por el proyectista
  el …»).
- **Privacidad:** el agente se activa a propósito, y la pantalla dice qué sale de la máquina:
  geometría, cargas y resultados del proyecto.
- **Sin clave o sin conexión,** el programa sigue completo en modo manual.
- **Interfaz** (`ui/src/agente/`): panel de conversación, tarjetas de propuesta e indicador de
  qué herramienta está usando. Las pestañas y el dock son de la sesión principal: el panel se integra con
  ellos por contrato, sin modificarlos.

### C4 · Evaluación del agente

- **Plantas de prueba con respuesta conocida:**
  - los ejemplos de Aragón (`proyectos/Aragon-CR2-*`, `docs/aragon_ejemplos_2026_10_27.md`);
  - algún proyecto ya resuelto que aporte el proyectista.
- **Pruebas de trampa**, que tienen que salir bien siempre:
  - falta μ → pregunta, no lo supone;
  - una alternativa NO VERIFICADA → no la llama conforme;
  - columna de esquina → dice «fuera de alcance» para la conectada;
  - huellas superpuestas → no las presenta como solución.
- **Costo real por planta**, medido con la facturación de la API. No se afirman cifras sin
  medir.

## 5. Coordinación con la sesión principal

Todo pasa por `docs/coordinacion_claude_codex_agente.md`:
- **Pedidos de la sesión de planta a la principal:** un campo nuevo en una respuesta del motor, un cambio en un
  archivo compartido, una duda de ingeniería. Cada uno con el motivo y la evidencia.
- **Entregas de cada etapa:** commit, pruebas y lo que queda abierto.
- **Decisiones que esperan al proyectista.**

Antes de integrar, la batería completa tiene que estar en verde:
- `py -3 -m pytest -q`, que incluye `tests/freeze`;
- Vitest;
- el build de la interfaz.

## 6. Lo que necesita del proyectista

- Un modelo de prueba pequeño de **ETABS 16** y otro de **ETABS 22**, con sus tablas
  exportadas. Hacen falta para cerrar C1.
- La clave de API de Anthropic, que el proyectista pone él mismo en la variable de entorno.
  Se paga aparte del plan de Claude que usa para programar.
- La holgura mínima entre cimentaciones y los umbrales de las reglas R1–R3. Sin ellos, las
  herramientas los piden; no los suponen.
