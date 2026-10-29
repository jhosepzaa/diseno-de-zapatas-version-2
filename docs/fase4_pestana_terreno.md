# Fase 4 · Pestaña 01 Terreno · 2026-10-29

Plan: `docs/plan_integracion_interfaz_cima.md` §5, fase 4. Decisiones que aplica:
- DI-1: un solo suelo por proyecto;
- DI-5: el lote es un polígono;
- DI-6: E.030 (2026) solo informa, y el aviso del art. 65.1 solo informa;
- DI-13: el suelo va en esta pestaña.

Tipo de tarea: **implementación**, en `engine/` (tabla de referencia), `api/` (ruta nueva) y
`ui/`. **Ningún cálculo de cimentación cambia y ningún baseline se toca.** Los valores de
E.030 no entran en ninguna verificación.

## 1. Motor: E.030 (2026), parámetros de sitio

`engine/codes/peru/e030_site.py`, con las tablas copiadas del PDF y contrastadas con dos
extractores (DI-6):

| Tabla | Contenido |
|---|---|
| Tabla Nº 1 | Factor Z de las zonas 1 a 4 |
| Tabla Nº 2 | Nombres de los perfiles, literales: S0 Roca · S1 Suelos muy rígidos · S2 Suelos rígidos · S3 Suelos intermedios · S4 Suelos blandos · S5 Suelos excepcionales |
| Tabla N° 3 | V̄s30 de cada perfil |
| Tabla N° 4 | Factor S, con los intervalos de S2 y S3 y el «Requiere un análisis de respuesta de sitio» de Z4 · S4 |
| Tabla N° 5 | TP y TL |

**Hallazgo: los nombres de los perfiles también cambiaron respecto del prototipo.** El
prototipo decía «S2 Intermedio» y «S3 Blando», de la versión anterior; en 2026, S2 es «Suelos
rígidos» y S3 «Suelos intermedios».

**S5** no figura en las Tablas N° 3 a N° 5. La Tabla Nº 2 dice:

> «Se prohíbe las construcciones apoyadas sobre estos perfiles, salvo que, se efectúe un estudio específico para el sitio»

El programa no da parámetros para S5: la función responde con ese texto.

**Interpretación declarada de la nota (*).** La nota manda interpolar los intervalos «en
función de las velocidades de ondas de corte», sin decir qué extremo va con qué velocidad. El
programa toma:
- el **primer** valor impreso en el límite **rígido**, es decir, la V̄s mayor;
- el **segundo**, en el límite **blando**.

La sostienen tres hechos de las mismas tablas:
1. Los intervalos empalman sin salto entre perfiles: S1 = 1,00 es el primer valor de S2, y el
   último de S2 es el primero de S3, en S, TP y TL.
2. Sin V̄s, la nota fija justo los segundos valores.
3. A menor velocidad, más amplificación.

Las pruebas comprueban el empalme (`test_los_intervalos_empalman_entre_perfiles`), y una
mutación que invierte el sentido las hace fallar.

**Una V̄s30 fuera del intervalo del perfil se rechaza**, porque el programa no reclasifica el
suelo. **No se aplica el art. 14.8**, el período Ts de la Zona 4: exige un ensayo H/V que el
programa no recibe.

**Aviso de E.030 art. 65.1.** Reutiliza la condición que ya tenía la viga,
`SeismicContext.triggers_e030_65_1`: una sola implementación. Se dispara con S3 o S4 en las
zonas 3 y 4, o con qa < 0,10 MPa, y la qa se convierte con `unit_registry`. **Solo informa**
(decidido): no cambia ningún estado.

## 2. API

`api/sitio_e030.py`, montada en `api/server.py`:
- `GET /api/e030/tablas`: las tablas tal como las imprime la norma.
- `POST /api/e030/sitio`: recibe `{zona, perfil, vs30_m_s?, qadm?, unidad_presion}` y devuelve
  Z, S, TP, TL, origen («tabla», «interpolado» o «sin_vs»), la nota y el aviso del art. 65.1.
  Una entrada inválida da 422.

De paso se corrigió una nota de `/api/reference`: todavía decía que §15.7 era «parametrizable».

## 3. Interfaz

**Pestaña 01 Terreno**, en `ui/src/components/Terreno.tsx`:

**Cinta:**
- tipo de suelo, S0 a S4, con los nombres que entrega el motor;
- zona sísmica, Z4 a Z1, con su Z;
- forma de partida del lote (rectángulo, en L, trapecio), con frente y fondo;
- deshacer y rehacer.

**Panel lateral «Contenido seleccionado»**, con tres vistas:
- **Suelo:**
  - V̄s30, opcional;
  - S, TP y TL del motor, con su nota;
  - el formulario de suelo de siempre (`SoilPanel`, sin duplicarlo).
- **Zona:** Z y el aviso del art. 65.1.
- **Lote:**
  - tabla de vértices editable;
  - área y perímetro del dibujo.

**Planta en SVG:**
- arrastrar un vértice, con la rejilla de 0,05 m llevada a la unidad del proyecto mediante el
  factor del motor;
- «+» en cada lado para añadir un vértice;
- doble clic para quitarlo, con un mínimo de tres;
- rueda para el zoom, arrastre del fondo para desplazar y F para ajustar la vista;
- cotas de los lados, norte y escala gráfica.

**Barra de estado:** coordenadas del cursor, SNAP, vértices, área y los datos que faltan.

**Historial:** 80 pasos, con Ctrl+Z y Ctrl+Y.

**Sin valores que parezcan del suelo** (plan §2, P1):
- qa, γ y Df empiezan vacíos;
- perfil y zona empiezan sin elegir;
- elegir el tipo de suelo no toca qa.

**Dónde vive el dato.** `ui/src/lib/proyectoPlanta.ts` es el borrador de la parte `terreno` del
proyecto v2 (`planta/modelo.py`), guardado en la memoria del navegador con las mismas reglas
que `project.ts`. El archivo v2 completo se arma cuando materiales, elementos y grupos tengan
pantalla.

**La pestaña 03 sigue siendo el diseño individual.** La cabecera lo dice en la pestaña Terreno,
y el proyecto en planta llega a las cimentaciones en la fase 8.

**Medidas del dibujo.** Lados, área y perímetro son geometría de presentación
(`ui/src/lib/lote.ts`): ningún cálculo los lee. Que el polígono sea simple lo decide la planta
(`planta/geometria.py`, 422 al abrir o guardar el proyecto).

## 4. Pruebas

| Suite | Qué cubre |
|---|---|
| `tests/test_e030_sitio.py` (28) | Las tablas reconstruidas a mano desde el PDF, la interpolación, el empalme, el rechazo de una V̄s fuera del perfil, S5, los nombres de la Tabla Nº 2, la ruta y el aviso del art. 65.1 con la qa convertida. Una mutación del sentido de la interpolación se detecta |
| `ui/src/lib/lote.test.ts` y `proyectoPlanta.test.ts` (12) | Formas de partida, área, insertar y quitar, rejilla, historial de 80 pasos, borrador sin qa por defecto y memoria del navegador |
| `ui/e2e/terreno.e2e.ts` | Flujo completo en el navegador |

## 5. Pendiente para cerrar la fase

- **Cambiar las unidades del proyecto en planta.** Lo hace la ruta de la sesión de planta que
  ya está pedida (nota 2 de la revisión de C0, `docs/coordinacion_claude_codex_agente.md`).
  Hasta entonces el borrador usa las unidades por defecto (las de los apuntes).
- **Nombre del proyecto en planta y su archivo v2:** cuando haya materiales y elementos (fase
  5).
