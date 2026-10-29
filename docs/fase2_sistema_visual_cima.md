# Fase 2 · Sistema visual de la interfaz CIMA · 2026-10-29

Plan: `docs/plan_integracion_interfaz_cima.md` §5, fase 2. La pidió el proyectista el
2026-10-29.

Tipo de tarea: **implementación de solo apariencia**:
- ningún cálculo cambia;
- ninguna petición cambia;
- ningún texto de resultado cambia.

La referencia es el prototipo `docs/diseno/cima_interfaz/CIMA Interfaz.dc.html`. Para verlo con
sus scripts, `.claude/launch.json` tiene ahora la configuración `diseno-cima`, un servidor
estático en el puerto 8765.

## 1. Qué cambió en pantalla

| Pieza | Antes | Ahora |
|---|---|---|
| **Cabecera** | Clara, con el selector de tipología y todos los botones | **Oscura**, como el diseño. Muestra el nombre del proyecto con un subtítulo en mono («Diseño individual · Zapata aislada»), la marca de datos de ejemplo, el estado del motor y las unidades |
| **Pestañas del proyecto** | No existían | **01 Terreno · 02 Columnas y Placas · 03 Cimentación 3D**. La 03 es la pantalla de siempre. La 01 y la 02 se ven **deshabilitadas** hasta las fases 4 y 5, para que la estructura ya sea la definitiva |
| **Cinta de herramientas** | No existía | Debajo de las pestañas, con tres grupos rotulados en mono: **Tipo de cimentación** (el mismo selector, ahora en mosaicos con el glifo arriba), **Proyecto** (Datos, Guardar, Abrir) y **Cálculo** (Generar o Calcular) |
| **Barra de estado** | No existía | Abajo, en mono: tipología, unidades, si hay datos suficientes para calcular y cuántos avisos tiene el cajón, la marca de ejemplo y si hay resultado. **Solo repite estados que la aplicación ya conoce**: no calcula ni interpreta nada |
| **Tema oscuro** | No existía | Sigue al sistema operativo (`prefers-color-scheme`). Se puede forzar con `data-theme="dark"` o `"light"` en la raíz, aunque todavía no hay un selector en pantalla |
| **Teléfono (≤ 900 px)** | La cabecera envolvía sus botones | Todo se apila. La cinta **envuelve** en vez de desplazarse, para que «Calcular» siempre se vea. La página no se desplaza a lo ancho |

Los botones, sus nombres y sus roles accesibles son los mismos: el selector sigue siendo el
`tablist` «Tipo de cimentación» y Datos sigue siendo un botón conmutable. Solo cambió dónde
están.

## 2. Tokens

- **Colores fijos → tokens.** Los colores escritos a mano en `ui/src/styles.css` pasan a tokens:
  `--hover`, `--row-hover`, `--scroll`, `--glass`, `--glass-soft`, `--glass-view`,
  `--glifo-fill`, `--on-acc` y el texto de las notas de cada estado (`--pass-ink`…`--fail-ink`).
  Los componentes se pintan **solo con tokens**.
- **El tema oscuro redefine tokens y nada más:** ningún componente declara un color dentro del
  bloque oscuro. Está en dos bloques idénticos:
  - `@media (prefers-color-scheme: dark)` con `:root:not([data-theme="light"])`;
  - `:root[data-theme="dark"]`.
- **Armazón:** `--hdr-*` para la cabecera, que es oscura en los dos temas, y `--pestanas-h`,
  `--cinta-h` y `--estado-h` para las alturas.
- **Los cinco estados conservan color propio en los dos temas.** PASS, INFO, WARNING,
  NO VERIFICADO y FAIL siguen distinguibles, y ninguno usa el acento.
- **Tipografía:** IBM Plex Sans y Mono, servidas en local desde `@fontsource` (ya estaban). El
  programa no necesita internet para verse bien.

## 3. Lo que NO cambia

- **El dibujo no cambia con el tema:**
  - los colores de material del visor 3D (concreto, viga, acero, suelo) y su rejilla;
  - los diagramas SVG de los resultados.

  Con el tema oscuro la rejilla del visor se ve más marcada sobre el fondo. Ajustarla es una
  decisión de dibujo que queda para cuando se toque el visor (fase 8).
- **El comportamiento no cambia:** los mismos datos, botones, cálculos y resultados.
  - Verificado en el navegador: la aislada de Aragón da 354 alternativas, todas CONFORMES, y
    la recomendada 3,90 × 2,70 × 0,65 m, igual que antes.
  - La consola no muestra errores.

## 4. Pruebas

| Suite | Resultado |
|---|---|
| Vitest | 138/138 |
| ESLint | sin errores |
| `tsc --noEmit` | sin errores |
| Build | correcto |
| E2E (Playwright) | **25/25**. La primera corrida dio 18 fallos, todos por la misma causa: las pruebas buscaban el botón de calcular dentro de la cabecera, y ahora está en la cinta. Se corrigieron solo los selectores (`ui/e2e/apoyo.ts`, `detalle.e2e.ts`), que es lo que el plan prevé para esta fase. Dos que fallaron al repetir por causas ajenas —un reinicio del servidor durante la prueba y un límite de tiempo con otra carga en la máquina— pasaron solas |
| pytest | no aplica: no se tocó Python |

## 5. Estado

**Cerrada.** La fase 3, el modelo de proyecto, la cubrió la sesión de planta con su C0, ya
revisada e integrada. La siguiente de esta sesión es la **4**, la pestaña Terreno
(`docs/fase4_pestana_terreno.md`).
