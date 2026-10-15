# Desarrollo continuo — primera iteración de CIMA

2026-10-14. Inicio limpio en `codex/tarea`, HEAD
`7eb72f5bc652de2bb033f42bb139e65a4199f908`. Se implementaron dos capacidades
independientes de productividad; no se repitió una auditoría general.
Código entregado en **`aa1c39d8090f111eea2b48b0374b6d6091a3b157`**.

## Comportamiento implementado

1. Catálogo de **14 familias de propuestas E.060 §9.2** y previsualización con
   vinculación explícita a casos. Ocho familias reversibles entregan ambos signos;
   las otras seis una definición. Se distinguen niveles servicio/resistencia de
   CS/CVi con el contrato ya existente. El proyectista revisa y confirma la
   propuesta antes de incorporarla; se mantienen factores editables y combinaciones
   de servicio declaradas. El endpoint no guarda, aplica ni calcula acciones.
2. Catálogo y servicio HTTP de los **cuatro documentos HTML/PDF permitidos**,
   con MIME y disposición inline, disponibilidad veraz y 404 al faltar. No expone
   la carpeta de documentación ni recibe rutas del sistema de archivos.

Nuevas rutas aditivas: `GET /api/load-templates`,
`POST /api/load-templates/preview`, `GET /api/documentation` y
`GET /api/documentation/{document_id}`. Los DTO y endpoints existentes de diseño
conservan su contrato. Motor en `engine/domain/load_templates.py`; transporte en
`api/productivity.py`, incluido en `api/server.py`. `CLAUDE.md` §9 y el docstring
del derivador se actualizaron para describir propuestas optativas, conservando
la declaración y la ausencia de aplicación automática.

No cambian aceptación NO_FAIL, vocabulario, ranking, tolerancias, hipótesis físicas
ni resultados congelados. Las propuestas no declaran conformidad ni completitud.
No calculan reducciones sísmicas, qadm ni niveles desconocidos. CV ausente requiere
`[]` expreso y no puede ocultar CV existente. Las condiciones CE/CL/CT y otras
disposiciones deben revisarse; no se genera una colección completa de diseño.

## Fundamento y pruebas nuevas

E.060 designada por el proyecto, propuesta 2019, páginas PDF **54–55**,
inspeccionadas en texto y como imágenes renderizadas. SHA-256 de la fuente:
`bc4adcb2fc7199ef32de907271f1438381dd5f59cc0aead2a062c66a9957ac38`.
La designación 9-3b y los factores por nivel siguen esa fuente, sin corregirlos
por otra edición ni por una autoridad externa. El contrato publica la edición.

Se añadieron **39 pruebas**: 29 de plantillas/contrato y 10 de documentación.
Incluyen reconstrucción independiente de P/M/H y factor CM usando coeficientes
explícitos, ambas polaridades, ambas declaraciones de nivel, ramas sin CV,
varios CM, ausencia explícita, no mutación de entradas/catálogo, errores por
campo, rechazo de acciones en una identidad y compatibilidad con diseño real.
La prueba de aplicación incorpora explícitamente una propuesta junto con servicio
y datos completos al endpoint existente; no prueba una aplicación automática.
Se verifican bytes originales, MIME/inline, lista permitida y archivo inexistente.

## Resultados de esta ejecución

| Control | Comando desde la raíz, salvo donde se indica | Resultado real |
|---|---|---|
| Nuevas pruebas | `py -3 -B -m pytest -q tests/test_load_templates.py tests/test_api_documentation.py --tb=short` | 39 pasan, 1,59 s |
| Freeze e historial más cambios | `py -3 -B -m pytest -q tests/test_load_templates.py tests/test_api_documentation.py tests/freeze tests/test_connected_beam_statics_phase5a.py --tb=short` | 317 pasan, 2 omisiones, 6,65 s |
| Catálogo tras reparación | `py -3 -B -m pytest -q tests/test_integration_typology_catalog.py tests/test_load_templates.py tests/test_api_documentation.py --tb=short` | 54 pasan, 1,69 s |
| Python completa, final | `py -3 -B -m pytest -q --tb=short` | **2331 pasan, 2 omisiones, 0 fallos, 275,88 s** |
| UI automática | `npm test` en `ui` | 47 pasan en 9 archivos, 37,52 s |
| Cliente Node | `node --test tests/ui_api_error.test.mjs` | 5 pasan, 0 fallos |
| Tipos | `npx tsc --noEmit` en `ui` | salida 0 |
| Build | `NODE_OPTIONS=--max-old-space-size=4096`, `npm run build` en `ui` | salida 0, 672 módulos; aviso existente de tamaño del chunk three |
| Lint | `npm run lint` en `ui` | salida 0 |
| HTTP real | Uvicorn `127.0.0.1:8015`, script de contratos con `--base-url` | dos catálogos 200, dos propuestas 200, nivel incorrecto 422, OpenAPI 200; cuatro documentos 200, MIME/inline y bytes idénticos |
| Diff y referencias | `git -c core.whitespace=cr-at-eol diff --check`; SHA-256 de tres referencias | sin errores; hashes idénticos a la aprobación vigente |

Las dos omisiones siguen siendo las pruebas de regeneración optativa del freeze;
no se activó regeneración. La suma final es 2292 pruebas existentes más 39 nuevas.
Las cifras anteriores de integración no sustituyen esta ejecución.

La primera ejecución completa dio **2330 pasan, 1 fallo, 2 omisiones, 344,84 s**:
`test_los_endpoints_del_catalogo_existen` intentaba acceder a `.path` en todos
los elementos internos `app.routes`. FastAPI incluye ahora un objeto de router
sin ese atributo al incorporar APIRouter. Se conservó la comprobación de todos
los endpoints, usando `app.openapi()["paths"]`, interfaz pública que incluye
routers. No se eliminó ninguna prueba ni se relajó una comparación de ingeniería.
La ejecución final posterior a esa reparación es la de 2331 correctas de arriba.
Una orden inicial de tipos apuntó a `tsconfig.app.json`, que no existe aquí;
se corrigió a `npx tsc --noEmit`, con el `tsconfig.json` del repositorio y salida 0.

Referencias preservadas byte a byte:

| Archivo | SHA-256 |
|---|---|
| `tests/freeze/baseline.json` | `3e5b4c38b09d513ca47dabc8124bd85c921cc980c8a766879ff7e62346ecd270` |
| `tests/freeze/baseline_connected.json` | `9ac23c21466772ac8f3988084493afd010f69f7beae518bc4d5a01d9baff9a8e` |
| `tests/freeze/reference_pre_5a_non_beam.json` | `89f4f228d1c8fe6a0687e1292143b6d93a2613967c6e0c55f5c30b28d63fbbe7` |

## Coordinación, alcance abierto y entrega

Paquete reproducible en [`contratos/ciclo1/README.md`](contratos/ciclo1/README.md),
OpenAPI, catálogos, propuestas para ambos niveles, error 422 y prueba HTTP de
documentos. `procedencia.json` identifica el commit del código ejecutado. El
generador no escribe baselines. El estado vivo corrige el antiguo listado que
seguía presentando H2 como abierto: está cerrado por sus aprobaciones previas.

UI-D1–D4 y D7–D9 conservan el cierre; D6 sigue auxiliar. **D5 tiene backend listo,
UI pendiente.** La UI de plantillas está pendiente también. No se modificaron
archivos de UI ni se incorporaron cambios nuevos del worktree de Claude. No se
repitió el navegador de las cuatro capacidades ni se declaró verificada la ventana
emergente de impresión en este ciclo; no hay cambios en sus consumidores.
Los manuales conservan su contenido histórico, servido literalmente.

H1 mantiene la comparación literal del fy convertido. Para tratar el umbral como
grado comercial haría falta decisión de interpretación y diff/aprobación dirigida
si afecta referencias. No se necesita una nueva decisión para este ciclo.
Armado comercial completo de viga, anclajes/despiece y cantidades quedan en los
dos ciclos siguientes. Despegue conectado, torsión, zapatas colgadas y viga apoyada
en suelo requieren sus formulaciones propias; no se anuncian como implementados.
TBD-C11 y la ampliación C12 conectada conservan sus condiciones existentes.

Tareas concretas de Codex/Claude, módulos, dependencias, aceptación y pruebas en
[`coordinacion_desarrollo_continuo.md`](coordinacion_desarrollo_continuo.md).
Claude puede comenzar con los contratos de este ciclo sin esperar armado de viga.
El plan futuro de geometría/despiece está señalado como futuro, sin endpoints reales.

Se conserva `main` en `b39b320483903fe64b97ed0fee5ed6818dd97df3` y
`claude/tarea` en `5c7cf75a4e32656abc0cb1f9256dbc714ef07879`.
Los commits de este ciclo son locales en `codex/tarea`; no se publicó ni se realizó
otro merge. Esta entrega amplía el candidato integrado sin declararlo definitivo.
