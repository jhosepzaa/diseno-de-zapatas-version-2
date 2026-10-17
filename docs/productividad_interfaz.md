# Propuestas de combinaciones y manuales servidos en la interfaz (C2-UI1 y C2-UI2)

Fecha: 2026-10-16. Autor: Claude Code, rama `claude/tarea`. Solo `ui/` y documentación; sin
merge, push ni cambios en `main`, en el motor, en la API ni en los baselines.

## 1. Compatibilidad del contrato, comprobada antes de implementar

El usuario pidió confirmar la compatibilidad antes de integrar. Se hizo sin merge y sin tocar
el worktree de Codex.

| Comprobación | Resultado |
|---|---|
| Origen del contrato | `codex/tarea`, `docs/contratos/ciclo1/` (OpenAPI y capturas contra Uvicorn real, `procedencia.json` → `aa1c39d`) |
| Rutas en `claude/tarea` | **no existen** (`/api/load-templates`, `/api/load-templates/preview`, `/api/documentation`, `/api/documentation/{id}`). La UI lo detecta (404 → «no disponible») y sigue funcionando |
| Lo que entra al diseño | `TemplatePreview.definitions` = `{name, type, factors, description}`, idéntico a `CombinationDefinitionInput` de esta rama (API y UI): se añade sin transformar |
| Tipos de caso y niveles | CM, CV, CVi, CS, CE, CL y CT; SERVICIO/RESISTENCIA solo en CVi y CS: iguales en las dos ramas |
| Cambios de Codex después de la captura (`19d788b` → `75f6b51`) | ninguno en el contrato de productividad ni en `api/schemas.py`; solo un endpoint nuevo aditivo (`column_transfer`) |
| Otros cambios de contrato en `codex/tarea` | `materials` y `soil` obligatorios (UI-D9 opción A). Esta UI siempre los envía: sin efecto |

**Punto de atención, no bloqueante.** CLAUDE.md §9 dice que el motor «no genera las
combinaciones de §9.2». El contrato las **propone** con `requires_confirmation = true` y
`complete_design_set = false`, y solo entran en el proyecto con una confirmación expresa del
proyectista. La UI respeta ese límite y el texto del editor lo dice. Si el usuario entiende
que proponer ya es generar, es una decisión suya y de Codex (`engine/domain/load_templates.py`).

## 2. Qué se implementó

| Archivo | Tipo | Qué hace |
|---|---|---|
| `ui/src/lib/productividad.ts` | nuevo | Cliente tipado según el OpenAPI; 404 → `null`; 422 normalizado con su campo; URL de documento solo si apunta a `/api/documentation/{id}`; funciones puras (estructura de casos, colisiones, incorporación), sin ingeniería |
| `ui/src/components/PropuestaCombinaciones.tsx` | nuevo | Flujo completo de propuesta (abajo) |
| `ui/src/components/DocumentacionEnlaces.tsx` | nuevo | Los manuales del catálogo en pestaña nueva; los no disponibles, inactivos con explicación; nota de registros históricos; sin la ruta, conserva las rutas locales y el aviso anterior |
| `ui/src/components/LoadCasesEditor.tsx` | 7 líneas | Monta la propuesta y ajusta la nota («el programa no genera… puede pedir una propuesta que solo entra si usted la confirma») |
| `ui/src/components/Inicio.tsx` | 13 líneas | Usa `DocumentacionEnlaces`. Corrige un desborde previo: a 390 px el filtro de «Recientes» empujaba la página 3 px |
| `ui/src/test/fixtures/ciclo1/` | nuevo | Capturas de Codex copiadas sin editar (`git show`), con `LEEME.md` de procedencia |

**Flujo de la propuesta**, solo en el modo «por casos»; en modo directo no se ofrece:

1. **Abrir.** Se lee el catálogo del servidor.
2. **Elegir la ecuación.** Se muestran expresión, artículo, nivel de la acción, aplicación,
   páginas de la fuente y la propuesta complementaria que exige.
3. **Vincular los casos a mano.** **Nada se preselecciona**. CS y CVi admiten un caso (una
   dirección); el resto, varios. Se puede declarar la ausencia expresa de CV.
4. **Prefijo.** No puede quedar vacío.
5. **Ver la propuesta del motor.** Muestra los dos signos, los factores tal como llegan, los
   casos no usados («no significa que puedan omitirse») y las ausencias.
6. **Editar.** Nombres y factores se pueden cambiar, y la fila se marca como modificada.
   Editar retira la confirmación.
7. **Confirmar y añadir.** Hace falta la casilla «He revisado…» y que no haya colisiones de
   nombre. Se añade en **una sola** actualización y se conservan las definiciones previas.
8. **Cancelar.** En cualquier punto, no cambia nada.

## 3. Verificación

| Prueba | Resultado |
|---|---|
| Vitest (`src/lib/productividad.test.tsx`, 16 pruebas con las capturas reales) | todas pasan. Cubren: 404 → no disponible; petición enviada tal cual; 422 con `bindings.CS`; estructura entre columnas; colisiones; incorporación; URL segura; sin preselección; dos signos; cancelar sin cambios; confirmar en una actualización; colisión que bloquea; editar retira la confirmación; servidor sin ruta; enlaces, inactivos, sin ruta y error 500; y que el panel se presenta como propuesta revisable, nunca como validación normativa ni conjunto completo |
| Mutaciones | incorporar sin las previas → fallan 2; aceptar cualquier URL → falla 1; revertidas, pasan 15 |
| **En vivo contra la API real de `codex/tarea` @ `75f6b51`** | el árbol **commiteado** se extrajo con `git archive` a una carpeta temporal y se sirvió con `py -3 -B` (sin bytecode). `e2e/productividad.e2e.ts`, **2 de 2**: los cuatro manuales con su MIME, `inline`, pestaña nueva y 390 px sin desborde; aislada por casos con la propuesta 9-1 vinculada a mano (CM 1,4 y CV 1,7 del servidor), confirmada y enviada a `/api/design`, que responde **200** |
| Suite E2E completa con esta UI sobre la API de `codex/tarea` @ `75f6b51` (copia del árbol commiteado, `py -3 -B`) | **12 ejecutadas, 12 aprobadas, 0 omitidas** (`docs/validacion_productividad_2026_10_16/suite_codex_api.txt`) |
| Suite E2E contra la API de `claude/tarea`, servidores en frío levantados por Playwright | **12 ejecutadas: 10 aprobadas y 2 omitidas**. Las omitidas son las de productividad, porque la ruta no existe; no cuentan como aprobadas (`suite_propia_api.txt`) |
| Vitest completo · `tsc` · ESLint · build | 11 archivos, **76 pruebas, todas pasan** · sin errores · sin errores · correcto |

## 4. Hallazgos para Codex (sin cambios aquí)

| Hallazgo | Ramas | Severidad |
|---|---|---|
| Un caso con P = 0 (los casos iniciales del modo por casos vienen en cero) hace que el motor lance `ValueError` («La carga vertical total debe ser positiva») y la API responda **500** en vez de un 422 explicado | `b39b320`/`claude/tarea` y `codex/tarea` @ `75f6b51` | media: el usuario ve «Internal Server Error» |
| Memoria de la combinada: la viñeta de criterios sigue diciendo que el programa usa la cara (C1) | `codex/tarea` @ `75f6b51` | `docs/coordinacion_claude_codex_cortante_h1_h2.md` §9 bis |
| UI-D12 sigue abierto: la conectada desborda 288 elementos al imprimir y la viga 13 | `codex/tarea` @ `75f6b51` | alta (conectada) |

### 4.1 Registro para el siguiente ciclo (Codex: motor y API; no se corrige aquí)

Los tres son de `engine/` o `api/`. Esta entrega no los toca y deja las pruebas de interfaz tal
como están.

**R1. Carga vertical nula → HTTP 500.**
- *Reproducción:* `POST /api/design` en modo por casos con `load_cases` CM y CV en P = 0 y las
  definiciones S1 (CM + CV) y U1 (1,4 CM + 1,7 CV).
- *Resultado actual:* el motor lanza `ValueError` en `engine/soil/eccentricity.py`
  (`compute_total_eccentricity`) y la API responde **500** en `b39b320` y en `codex/tarea` @
  `75f6b51`.
- *Esperado:* manejo de error controlado; por ejemplo, **422** con el mensaje del motor y la
  combinación o el caso afectado, sin cambiar ningún cálculo válido.
- *Aceptación:* una prueba de regresión de API con esa petición que exija un 4xx explicado y
  que nunca devuelva 500. Revisar las tres tipologías con la misma petición.

*Actualización 2026-10-16* (comprobado con `TestClient` sobre una copia del árbol commiteado
de `codex/tarea` @ `7c91556` y sobre `claude/tarea`, con las peticiones de las fixtures y
P = 0):

| Petición | `claude/tarea` | `codex/tarea` @ `7c91556` |
|---|---|---|
| Aislada por casos | 500 | **422** «La carga vertical total debe ser positiva…» (`6a10ed5`) |
| Aislada directa | 500 | **422**, mismo mensaje |
| Combinada (todas las columnas en cero) | 200: 1764 evaluadas, 0 aceptadas, **0 descartes** | igual |
| Conectada | no medida | no medida |

La aislada queda resuelta en `codex/tarea`. La **combinada** no falla, pero entrega un
resultado vacío sin ningún motivo: ni aceptadas ni descartes, de modo que «evaluadas» no se
explica. El usuario no sabe por qué no hay alternativas. Pendiente para Codex: el mismo 422
explicado, o un motivo de descarte, con su prueba de regresión.

**R2. Memoria de la combinada: sección crítica de C1 desactualizada.**
- *Hecho:* en `codex/tarea` @ `75f6b51` la lista de criterios del programa de
  `engine/reports/combined_report.py` sigue diciendo que el programa usa la cara. El párrafo y
  el motor usan d de la cara. La fila «Secciones críticas C1 (ver traza)» puede leerse como la
  columna C1.
- *Esperado:* corregir **solo el texto** del informe para que describa la sección que usa el
  motor, **sin modificar cálculos ni los baselines conciliados**.
- *Aceptación:* una prueba que lea la memoria de COMB-008 y no encuentre «usa la cara». Freeze
  sin cambios. Evidencia en `docs/coordinacion_claude_codex_cortante_h1_h2.md` §9 y §9 bis.

**R3. UI-D12, impresión de la memoria conectada.**
- *Hecho:* a 718 px útiles (A4 con los márgenes predeterminados de Ctrl+P) desbordan
  **288 elementos**. La traza pierde Referencia, Estado y Pendiente. La viga desborda 13.
- *Esperado:* las memorias caben en A4 sin perder columnas. Es solo presentación: sin
  cambios de números, estados ni contratos.
- *Aceptación:* `npm run test:e2e -- impresion` (en `ui/`) da 0 desbordes en las cuatro
  memorias (`e2e/salida/impresion_desbordes.json`).

## 5. Pendiente

- Al integrar las ramas, repetir `E2E_CHANNEL=chrome npm run test:e2e` sobre el resultado.
  Hoy esta rama no tiene las rutas y las pruebas de productividad se saltan.
- UI-D5 queda cerrado en su parte de interfaz, a falta de esa integración.
- La vigilancia de las pruebas de navegador (`e2e/apoyo.ts`) admite el 404 de las dos rutas
  opcionales, porque es la sonda con que la UI detecta si el servidor las ofrece. Cualquier
  otro HTTP ≥ 400 sigue haciendo fallar la prueba.
