# Metrados por alternativa en la interfaz (Claude 1)

Fecha: 2026-10-15. Autor: Claude Code, rama `claude/tarea`. Solo `ui/` y documentación. Sin
cambios en motor, API, pruebas de Python ni baselines.

## Qué es

Una pestaña **Metrados** en el dock de resultados (junto a Resultados, Alternativas y
Traza). Muestra, alternativa por alternativa y en el orden del motor, los valores de
cantidad que el motor YA entrega en su contrato tipado. Es de **solo lectura**:

- no tiene campos editables;
- no hay fila de totales;
- no suma, no recalcula y no convierte volumen, masa ni área;
- las longitudes se escriben en la unidad que eligió el proyectista, con el formateador de
  la petición calculada;
- no hay despiece: no existe contrato de barras con longitudes, formas ni empalmes.

| Tipología | Lista del contrato | Campos mostrados | Lo que el contrato no trae (se dice en pantalla) |
|---|---|---|---|
| Aislada | `table` (todas las aceptadas) + `top` (detalle) | `concrete_volume_m3`, `steel_mass_kg`; `footing_area_m2` y `excavation_volume_m3` solo para las de `top`, cruzadas por id | área y excavación del resto de alternativas |
| Combinada | `comparison` | `concrete_volume_m3`, `steel_mass_kg`, `footing_area_m2` | excavación |
| Conectada | `comparison` (o `accepted` si falta) | `concrete_volume_m3`, `steel_mass_kg`, `footing_area_m2`, `system_length_m`, `beam_span_m` | excavación; desglose por zapata y viga (el contrato da el total del sistema) |
| Viga | — | — | la viga verifica una sección con M y V dados: no hay metrados |

El estado se muestra como llega: el rótulo del vocabulario único, cuando el contrato lo trae,
con el `CheckStatus` crudo entre paréntesis. En la aislada solo el estado crudo, porque su
contrato en esta rama no entrega `status_label` (UI-D1).

## Lo que la interfaz NO dice, y por qué

Qué incluye cada métrica está escrito en el motor, no en el contrato. Ejemplos:

- en la aislada, la masa de acero es solo la parrilla inferior (`metrics.py`);
- en la conectada, el acero de la viga es una estimación sin anclajes ni estribos (Fase 9b).

Redactarlo en la interfaz sería duplicar una definición del motor, que es el defecto que
CLAUDE.md §5 prohíbe con el vocabulario. La vista dice que esa definición «aún no la publica»
el contrato. La petición está en `docs/contratos_ui_codex.md` como **UI-D13**.

## Archivos

| Archivo | Tipo |
|---|---|
| `ui/src/lib/metrados.ts` | nuevo: adaptador puro DTO → filas, sin aritmética |
| `ui/src/components/MetradosView.tsx` | nuevo: tabla de solo lectura |
| `ui/src/lib/metrados.test.tsx` | nuevo: 10 pruebas contra las respuestas reales de las fixtures |
| `ui/e2e/metrados.e2e.ts` | nuevo: navegador con API real (combinada y viga) |
| `ui/src/App.tsx` | modificado: 13 líneas, la pestaña y el montaje |
| `ui/e2e/apoyo.ts` | modificado: `abrirDock` admite «Metrados» |

## Verificación

| Comando (desde `ui/`) | Resultado |
|---|---|
| `npx vitest run` | 10 archivos, **60 pruebas, todas pasan** |
| `npx tsc --noEmit -p .` | sin errores |
| `npx eslint .` | sin errores |
| `E2E_CHANNEL=chrome npx playwright test metrados` | **2 de 2**. Combinada: una fila por cada una de las 89 aceptadas, valores iguales a la respuesta HTTP real, sin totales y sin desplazamiento horizontal de la página a 390 px; viga: mensaje sin metrados |

**Mutación.** Con el área de la combinada calculada como largo × ancho en lugar de leída del
campo, falla la prueba correspondiente; revertida, pasan las 10.

## Compatibilidad con `codex/tarea` (comprobada sin merge)

- Los campos que usa la vista son **idénticos** en `codex/tarea` @ `19d788b`
  (`git diff b39b320 codex/tarea -- api/schemas.py ui/src/lib/api.ts`, sin cambios en ellos).
- `git merge-tree --write-tree` del trabajo actual frente a `codex/tarea`: **sin conflictos**.
  Se hizo con un índice temporal y un commit suelto, sin rama y sin tocar el índice real.
- En el árbol combinado, extraído a una carpeta temporal: `tsc` sin errores, ESLint limpio y
  Vitest **63 de 63**, con las pruebas y fixtures de Codex más las de esta rama.
- Riesgo residual: `App.tsx` lo cambian las dos ramas. El bloque de la pestaña se colocó
  lejos del cambio de Codex en la traza para que el merge no choque. La línea del estado
  `panelDock` la tocan ambos de forma compatible; hoy combina sin conflicto.

## Pendiente

- **UI-D13:** publicar en el contrato la definición de cada métrica (qué incluye, qué no y
  la unidad), para que la vista la cite en vez de callarla.
- **Despiece:** cuando exista el contrato de barras (C2/C3 de Codex). Hasta entonces no se
  muestra ninguna barra.
- La aislada muestra área y excavación solo para las alternativas de `top`. Si el motor las
  añadiera a `table`, la vista las mostraría para todas sin otro cambio que el adaptador.
