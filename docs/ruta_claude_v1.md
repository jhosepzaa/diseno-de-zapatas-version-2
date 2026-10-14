# Ruta de trabajo de Claude Code hacia la versión 1.0

Fecha: 2026-10-13. Rama `claude/tarea`, worktree `D:\zapata-claude`.
Documento de PLANIFICACIÓN: no cambia nada del motor ni decide nada de ingeniería.
Punto de partida: `docs/interfaz_integral.md` (lo ya hecho) y, como contexto de Codex,
`docs/auditoria_arquitectura_contratos_2026_10_13.md` en `codex/tarea`, leído sin modificarlo.

## 1. Qué entiendo por «primera versión entregable»

Una versión que un proyectista puede instalar, abrir con `Abrir programa.bat`, usar de
principio a fin en las tres tipologías y entregar su memoria, **sin que la interfaz
afirme nada que el motor no haya demostrado**. Criterios de aceptación de la v1.0:

| # | Criterio | Cómo se comprueba |
|---|---|---|
| A1 | Las tres tipologías (y la viga) se recorren de punta a punta: datos → cálculo → alternativas → modelo 3D → traza → memoria | recorrido E2E con los proyectos de referencia (§5) |
| A2 | Ningún rótulo de conformidad que no venga del motor; NO VERIFICADO y WARNING nunca se ven como éxito | tests de UI sobre los mapeos (F5) y revisión de pantallas |
| A3 | Todo error de la API llega al usuario con su mensaje y el campo afectado | tests del normalizador de errores (F1) |
| A4 | Faltas de datos obligatorios visibles ANTES de calcular, por tipología | recorrido E2E con peticiones incompletas |
| A5 | `tsc`, lint, tests de UI y `npm run build` en verde | comandos de §6 |
| A6 | Suite de Python en verde **o** cada fallo con decisión documentada | depende de Codex y del usuario (§4) |
| A7 | Funciona servido por la API (`ui/dist`), no solo con Vite | lanzador de doble clic |
| A8 | Manual y guía describen la interfaz que se entrega | revisión de `docs/manual_usuario.html` |

A6 y las decisiones de ingeniería (§4) no son mías: las condiciono, no las resuelvo.

## 2. Reparto de archivos (para no pisarnos)

| Zona | Dueño | Regla |
|---|---|---|
| `engine/`, `tests/` de ingeniería, baselines | Codex + usuario | no los toco |
| `api/schemas.py`, `api/server.py`, `ui/src/lib/api.ts` | Codex (reservados en su auditoría) | no los toco hasta integrar su diff; luego, solo cambios aditivos acordados |
| `ui/src/components/`, `ui/src/viewer3d/`, `ui/src/styles.css`, `ui/src/lib/*` salvo `api.ts` | Claude | |
| `docs/interfaz_*.md`, `docs/ruta_claude_v1.md` | Claude | |
| `docs/estado_proyecto.md`, manual y guía | compartidos | solo filas o secciones añadidas, sin reescribir las del otro |

Necesidades de contrato: se anotan como `UI-Dn` en `docs/interfaz_integral.md` §6 y se
piden; no se inventa ningún endpoint ni campo mientras tanto.

## 3. Fases

Tamaño relativo: S pequeño, M medio, L grande. El orden importa; dentro de una fase, no.

### F0 — Consolidar lo hecho (S) · ahora

- Commit de la interfaz integral en `claude/tarea` **cuando el usuario lo autorice**.
- Orden de integración propuesto: primero el diff de Codex (toca `api.ts`, `schemas.py`,
  `server.py`), después el mío. Único conflicto previsible: una fila cada uno en
  `estado_proyecto.md`, trivial.
- Salida: `main` con ambas ramas, `tsc` + build en verde.

### F1 — Errores y estados de carga (M) · tras F0

- `lib/errores.ts`: normalizador de las tres formas de `detail` que Codex documentó
  (texto, objeto `detail`/`error`, lista de validación de Pydantic), conservando mensaje y
  ruta del campo. Sin cambiar estados HTTP ni validaciones.
- Conectarlo a los clientes: requiere un cambio mínimo en `api.ts` → se coordina con
  Codex (o lo hace él con mi módulo).
- Error localizado: el mensaje señala el campo en el formulario cuando la ruta lo permite.
- Estados uniformes: calculando (con cancelación visible si el barrido es largo), error,
  motor sin conexión, resultado vacío, búsqueda truncada.
- Salida: A3.

### F2 — Formularios por secciones y validación previa (L)

- Cada panel de entrada partido en secciones navegables desde el riel (Geometría,
  Cargas, Materiales, Suelo, Búsqueda, Declaraciones…), **distintas por tipología**:
  la conectada tiene «Declaraciones de modelación»; la combinada, «Columnas» y
  «Recubrimiento superior»; la aislada, no.
- Lista de «qué falta para calcular» a partir de la condición que ya usa cada panel
  (`onListo`, `faltanDeclaraciones`…), sin reglas nuevas de ingeniería.
- Refactor sin cambio de comportamiento: las pruebas que leen la UI
  (`test_connected_presentation_phase4e.py` y similares) deben seguir pasando; los
  `DEFAULT_*` se quedan en `App.tsx`.
- Salida: A4.

### F3 — Resultados y memoria completos (M)

- «Memoria de esta alternativa» desde el comparador, con el `alternative_id` que ya
  admiten `/api/report`, `/api/report-combined` y `/api/report-connected` (contrato
  existente): da acceso a la memoria de cualquier aceptada, no solo de la primera.
- Ficha de alternativa común: dimensiones, armado, cantidades, presiones y
  verificaciones, mostrando solo los campos que entregue cada DTO.
- Integrar UI-D1 (rótulo de la aislada) y UI-D2 (traza de la combinada) **si Codex los
  publica**; si no, se mantiene el texto que explica su ausencia.
- Salida: A1 en su parte de resultados.

### F4 — Detalle técnico y visor (M)

- Enlace verificación → entrada de traza: desde una fila de resultados, abrir el
  explorador filtrado por su `(scope, id)`.
- Visor: carga diferida de three/@react-three (el bundle pesa 1,3 MB) y declaración
  visible de lo que no se dibuja (ya existe para la armadura; extenderla).
- Accesibilidad: foco, teclado en riel y pestañas, contraste de los cinco estados.

### F5 — Calidad del frontend (M) · puede adelantarse a F2

- Hoy no hay lint ni pruebas de UI. Propuesta: **Vitest + Testing Library** y
  **ESLint** como dependencias de desarrollo. Es una dependencia nueva: **pide la
  aprobación del usuario** antes de añadirla.
- Pruebas mínimas: que el comparador nunca derive un rótulo, que un NO VERIFICADO no
  se pinte como éxito, el normalizador de errores, los recientes (desactualizado,
  validación al abrir) y la marca de datos de ejemplo.
- Salida: A2 y A5.

### F6 — Empaquetado, documentación y verificación de entrega (M)

- Recorrido E2E en el navegador con los proyectos de referencia, servido desde
  `ui/dist` por la API (A7).
- Actualizar manual y guía con la interfaz nueva (A8), en secciones propias.
- Acta de entrega de la UI: qué se verificó, con qué datos y qué queda fuera.

## 4. Dependencias y decisiones que no son mías

| Id | Qué | De quién | Por qué bloquea |
|---|---|---|---|
| X1 | Los 12 fallos de la combinada: el motor calcula el cortante longitudinal en secciones críticas y las referencias congeladas conservan el criterio anterior (auditoría de Codex) | usuario, con análisis de Codex | A6: sin decisión no hay suite verde ni resultados de la combinada estables para presentar |
| X2 | H2, punzonamiento en borde y esquina (posible lado inseguro) | usuario, con análisis de Codex | no bloquea la interfaz, pero sí presentar la v1.0 como entregable sin declarar el límite |
| X3 | H1, umbral de fy | usuario | ídem, menor |
| X4 | UI-D1…D7 (`docs/interfaz_integral.md` §6) | Codex | sin ellas, la UI muestra la ausencia en lugar del dato |
| X5 | Vitest y ESLint como dependencias nuevas | usuario | F5 |
| X6 | Commits y merges | usuario | F0 |

Si X1 sigue abierta al llegar a F6, propongo entregar la v1.0 **declarando** en la
interfaz y en el acta que la combinada está pendiente de esa decisión, antes que ocultarla.

## 5. Proyectos de referencia para el recorrido E2E

- Aislada: ejemplo del programa y casos de lindero 16–18 de los golden cases.
- Combinada: Aragón CR2 §3.5 (afectado por X1: se usa para la interfaz, no como
  validación del motor mientras X1 siga abierta).
- Conectada: `proyectos/Aragon-CR2-problema-2-conectada.zapata.json`, con y sin
  declaración de rigidez.
- Viga: Aragón §3.6 (ejemplo del programa).
- Un proyecto incompleto por tipología, para A4.

## 6. Comprobación en cada fase

```
cd ui && npx tsc --noEmit -p .
cd ui && npm run build            (NODE_OPTIONS=--max-old-space-size=4096)
py -3 -m pytest -q                 (comparando el conjunto de fallos con main)
```

Más el recorrido en el navegador de lo que la fase toque. Una fase se cierra con su
documento o sección en `docs/interfaz_integral.md` y sin cambios de baseline.
