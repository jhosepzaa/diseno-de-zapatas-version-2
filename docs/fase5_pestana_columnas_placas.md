# Fase 5 · Pestaña 02 Columnas y Placas · 2026-10-30

Plan: `docs/plan_integracion_interfaz_cima.md` §5, fase 5. Decisiones que aplica:
- DI-1: elementos con cargas por tipo, en el archivo v2;
- DI-3: las placas se dibujan y no se diseñan;
- DI-8: sin «zapata requerida» y sin área tributaria que produzca cargas;
- DI-9: SX y SY a nivel de resistencia.

Tipo de tarea: **implementación de interfaz**. No cambia el motor ni la API, ningún cálculo y
ningún baseline.

## 1. Qué hay

**Cinta:**
- **Insertar:** columna, placa y placa en L; se pulsa sobre la planta, con la rejilla de
  0,05 m llevada a la unidad del proyecto.
- **Editar:** seleccionar y mover arrastrando, rotar 90°, duplicar y eliminar.
- **Sección de los nuevos:** columna b × h, y lado y espesor de la placa.
- **Capas:** ejes, cotas y cargas.
- **Historial:** deshacer y rehacer, el mismo de 80 pasos que la pestaña Terreno.

**Atajos:** V, C, P, L, R, Ctrl+D, Supr, Esc, Ctrl+Z, Ctrl+Y y F.

**Panel lateral:**
- **Sin selección:** la lista de elementos con sus avisos.
- **Con un elemento elegido:**
  - identificador, sin repetidos;
  - sección: b y h en ejes locales, o lado y espesor de la placa en L;
  - X, Y y θ;
  - la tabla de cargas **sin factorizar** CM, CV, SX y SY con P, Mx, My, Hx y Hy, en las
    unidades del proyecto. La propia pantalla recuerda que SX y SY van a nivel de resistencia y
    que Mx desplaza la resultante a lo largo de X (E.050 art. 28.1).
- **Botón «Extraer cargas de ETABS»:** deshabilitado hasta la fase 6.

**Planta:**
- el lote de la pestaña Terreno;
- los elementos dibujados con su giro;
- ejes automáticos: las posiciones distintas, numeradas en X y con letras en Y, con sus cotas;
- en cada elemento, su id y la P de su carga muerta, o «sin cargas».

**Barra de estado:** cursor, SNAP, número de elementos, los que no tienen cargas y el modo.

**Pieza común.** La planta en SVG (zoom, desplazamiento, rejilla, norte, escala y F) pasó a
`ui/src/components/Plano.tsx`, y Terreno la usa también, sin cambiar su comportamiento: su E2E
sigue pasando.

## 2. Lo que la pestaña NO hace, a propósito

| Del prototipo | Por qué no está |
|---|---|
| Columna «P serv.» de la lista | Es CM + CV, una combinación hecha en la página. Las combinaciones las forma el motor al diseñar (CLAUDE.md §9) |
| Área tributaria | DI-8: solo como geometría informativa y nunca como origen de cargas. Queda para cuando haga falta |
| Ag de la sección | Es un número derivado que no usa nadie en esta pantalla |
| Lectura de ETABS | Fase 6 (lector de la sesión de planta, C1) |

**Verificación de «fuera del terreno» y de superposición.** La decide la planta
(`planta/geometria.py`: contención exacta y superposición), no la interfaz. La pestaña la pide
a `POST /api/planta/elementos/verificar`, que se pidió a la sesión de planta
(`docs/coordinacion_claude_codex_agente.md`). Mientras no exista, la lista lo dice y no la
calcula por su cuenta. El aviso «sin cargas» sí es de la pantalla: es un dato vacío, no
geometría.

## 3. Dónde vive el dato

En el borrador del proyecto en planta (`ui/src/lib/proyectoPlanta.ts`), con la forma exacta de
`Elemento` de `planta/modelo.py` (`ui/src/lib/elementos.ts`):
- id, tipo, sección en ejes locales, punto y giro;
- cargas por tipo con `origen: manual`.

Queda en la memoria del navegador. La pestaña 03 sigue siendo el diseño individual hasta la
fase 8.

## 4. Pruebas

| Suite | Qué cubre |
|---|---|
| `ui/src/lib/elementos.test.ts` (7) | Ids sin repetir; forma cuadrada o rectangular; alas de la L que se tocan sin solaparse, reconstruidas a mano; giro de 90° en el dibujo; duplicar sin compartir objetos; quitar una carga vacía; ejes agrupados y rotulados |
| `ui/e2e/columnas.e2e.ts` | Insertar dos columnas, cargas, rotar, duplicar, eliminar, deshacer, una placa fuera de alcance y la memoria al cambiar de pestaña |
| Vitest completo | 157/157; tipos, linter y build sin errores |
| E2E completa | 27/27. En la corrida completa, la prueba C3 de la conectada agotó sus 4 minutos esperando el cálculo, que es lento (hallazgo E5, fase 7); sola pasa |

Comprobado en el navegador en tema claro, tema oscuro y teléfono, sin desborde lateral.

## 5. Pendiente

- ~~La ruta de verificación de elementos~~: hecha por la sesión de planta e integrada el
  2026-10-30 (`2009e76`). Comprobado en el navegador: dos columnas en el mismo punto dan
  «se superpone con…» y una fuera del lote, «fuera del terreno».
- El archivo v2 completo, para guardar y abrir con elementos y lote. Falta la pantalla de
  materiales del proyecto. Hoy el borrador vive en el navegador.
