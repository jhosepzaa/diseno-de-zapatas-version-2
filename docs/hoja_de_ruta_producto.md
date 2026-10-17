# Hoja de ruta del producto

Fecha: 2026-10-14. Autor: Claude Code, rama `claude/tarea`. **Propuesta, no plan aprobado.**
Nada de esto está implementado ni autorizado. Separa, como pidió el usuario, las decisiones
de ingeniería (grupo 1) de las capacidades nuevas (grupo 2) y del trabajo de producto e
interfaz (grupo 3). Las decisiones del grupo 1 siguen CLAUDE.md §3 y §11: decisión
explícita, diff por caso, freeze dirigido.

Escala de prioridad:

| Prioridad | Significado |
|---|---|
| **P0** | Puede producir un falso PASS o bloquea presentar CONFORME con honestidad |
| **P1** | Afecta resultados o la confianza en ellos, sin falso PASS conocido |
| **P2** | Mejora importante del producto |
| **P3** | Conveniente |

Retirado de la lista anterior: «poner el proyecto bajo control de versiones». Git ya existe
(`b39b320`, ramas `claude/tarea` y `codex/tarea`).

---

## Grupo 1 — Correcciones normativas e ingeniería (decisiones)

### 1.1 Cortante longitudinal de la combinada a d de la cara (C1) · P0 · EN CONCILIACIÓN

- **Impacto técnico:** el motor de `b39b320` ya lo aplica. Faltan baselines y pruebas, y
  hoy la suite tiene 12 fallos. Afecta a K1–K4 (12 claves, 0 estados), a los barridos de la
  auditoría C-V y a 2 pruebas de Aragón §3.5.
- **Dependencias:** conclusión de Codex y autorización del usuario. Requiere dos casos
  nuevos: uno que falle solo por cortante y otro que demuestre la envolvente.
- **Pruebas:** reconstrucción independiente (ya existe), los 8 ajustes del informe y el
  freeze dirigido de K1–K4.
- **Documento:** `docs/informe_cortante_longitudinal_combinada.md`.

### 1.2 Punzonamiento de borde y esquina con momento al centroide (H2) · P0

- **Impacto técnico:** el criterio actual es inseguro en columnas de borde sin momento
  (ratio real 1,3–1,9 veces el reportado; Wight pasa de PASS a FAIL). En la conectada es
  conservador: Z11 pasa de FAIL a PASS. Afecta a las tres tipologías.
- **Dependencias:** decisión del usuario sobre el alcance de la analogía losa → zapata, y
  aclarar el estado que declaran los documentos de Codex («aplicado»).
- **Pruebas:**
  - Wight 15-5 a h = 36 y 40 in;
  - simetría (`g = 0` y `M_S = M_col`);
  - diff por caso de 16–18, K2 y Z;
  - barrido para saber si cambia la alternativa recomendada.
- **Documento:** `docs/nota_h2_punzonamiento_borde.md`.

### 1.3 Aplastamiento en la unión columna–zapata y dowels (E.060 §15.8) · P1

- **Impacto técnico:** no está implementado en ninguna tipología; en el motor no aparece
  ni la palabra. Con f'c de columna mucho mayor que el de la zapata puede gobernar.
  Tampoco se verifica el acero de transferencia.
- **Dependencias:** leer §15.8 y §10.14 en la fuente y decidir los datos de entrada
  (f'c de la columna y acero de la columna). Es paridad entre las tres tipologías.
- **Pruebas:** un caso a mano por tipología, un caso con pedestal y su entrada en
  `COMUNES_A_LAS_TRES`.

### 1.4 Contacto unilateral en la conectada (TBD-C12, parte conectada) · P2

- **Impacto técnico:** hoy el despegue de una zapata rechaza el candidato. Es
  conservador: solo descarta de más.
- **Dependencias:** modelo de una zapata entera que despega, que es otro problema que el de
  la huella.
- **Pruebas:** equilibrio del sistema, los casos Z9 y Z10 y un diff del barrido.

### 1.5 Umbral de §9.7.2 y grado del acero (H1) · P3 · decidido

- **Impacto técnico:** ninguno. Se decidió la conversión exacta.
- **Opcional:** un aviso INFO en la traza cuando fy cae entre 410 y 420 MPa. Es
  trazabilidad, sin cambio numérico, pero toca la estructura de la traza.
- **Dependencias:** ninguna.
- **Pruebas:** que 4200 kgf/cm² emita el aviso y que 420 MPa no lo emita.
- **Documento:** `docs/nota_h1_cuantia_minima.md`.

### 1.6 Deuda de trazabilidad (H5 y nombres heredados) · P3

- **Impacto técnico:** la combinada no emite `self_weight` ni `column_placement` en la
  traza. Hay nombres de campo heredados (`capped_at_400mm`, `Vc_eq_11_33/34/35_kN`).
- **Dependencias:** los nombres están en claves congeladas, de modo que renombrarlos exige
  regeneración dirigida por un motivo cosmético. Agruparlo con otro freeze.
- **Pruebas:** paridad de traza y freeze.

---

## Grupo 2 — Nuevas capacidades de cálculo (no implementar todavía)

Cada una es una **decisión de ingeniería nueva**: amplía el modelo físico.

| Capacidad | Impacto técnico | Dependencias | Pruebas mínimas | Prioridad |
|---|---|---|---|---|
| `Vn = Vc + Vs` en la combinada | Recupera geometrías que hoy se rechazan por concreto solo | 1.1 cerrado; ramas y separación transversal, §11.12.3, sección de §15.5.2 | caso a mano con estribos; ningún falso PASS por Vs | P2 |
| Conectada con zapata desplazada lateralmente | Linderos laterales reales sin recortar el barrido | Torsión en la viga y reparto biaxial en cuerpo rígido | equilibrio 3D; reducción al caso centrado | P2 |
| Zapata que cuelga de la viga (`CARGA_NETA_ASCENDENTE`) | Diseño con tracción arriba en vez de rechazo | Modelo de la zapata suspendida; acero superior | equilibrio; caso que hoy se rechaza | P2 |
| Viga apoyada en el terreno (`APOYA_EN_SUELO`, D5) | Otra tipología estructural | Modelo resistente viga–suelo–zapatas | reducción a `SIN_APOYO` con suelo nulo | P3 |
| Columnas circulares | Hoy se rechazan por validación | Sección crítica circular (§11.12.1.2), cara equivalente para flexión | punzonamiento a mano; paridad | P2 |
| Zapata corrida / cimiento continuo | Lo que hoy es FAIL por alcance (`L/B > 10`, E.050 art. 23.3) | Modelo de franja; muros | caso a mano | P3 |
| Platea de cimentación | Nueva tipología | Interacción suelo–estructura, k_s (dato del usuario, no inventado) | benchmark bibliográfico | P3 |
| Muros de contención | Benchmark disponible (Aragón CR2-135-169) | Empujes (E.050, E.030) y estabilidad | Aragón como benchmark, no autoridad | P3 |
| Armado detallado de la viga de conexión | Estribos y anclajes; hoy solo acero longitudinal | Cortante de la viga y longitudes de desarrollo | caso a mano | P2 |

---

## Grupo 3 — Producto y UX

Ninguna toca la ingeniería: presentan lo que el motor entrega.

| Mejora | Impacto | Dependencias | Pruebas | Prioridad |
|---|---|---|---|---|
| Limitaciones abiertas visibles junto a la verificación afectada (UI-D8) | El usuario ve la reserva de H2 y C1 mientras sigan abiertos | Contrato de Codex (`limitations`) | prueba de UI con referencia simulada | **P1** |
| Suelo y materiales sin valores por omisión silenciosos (UI-D9) | Proyectos abiertos desde archivo sin datos inventados | Decisión de contrato | prueba de API y de UI | **P1** |
| Contratos menores UI-D1 a UI-D7, UI-D10 y UI-D11 | Rótulo único y errores completos | `docs/contratos_ui_codex.md` | las de cada contrato | P2 |
| Plantilla de combinaciones de E.060 §9.2 que el usuario **confirma** | Menos errores de entrada; el motor no las genera | Ninguna de ingeniería: la plantilla se edita y se declara | que lo enviado sea lo confirmado | P2 |
| Memoria de cálculo en PDF | Entregable formal | Plantilla de impresión de la memoria actual | instantánea del documento | P2 |
| Despiece y planos DXF | Del cálculo a la obra | Detallado de barras (ganchos y traslapes ya declarados) | coincidencia As del plano = As del motor | P3 |
| Ejemplos precargados (Aragón, Wight y Structville) | Aprendizaje y confianza | `docs/practica/` | que carguen y den lo documentado | P2 |
| Planta con varias zapatas del proyecto | Vista de conjunto | Modelo de proyecto multi-elemento | prueba de UI | P3 |
| Rendimiento: code-splitting de la escena 3D | Carga inicial más rápida | Ninguna | build y Vitest | P3 |
| Instalador de escritorio | Uso sin entorno de desarrollo | Empaquetado de FastAPI y UI | arranque en limpio | P3 |
| Más benchmarks publicados | Evidencia independiente | Fuentes abiertas con números completos | una prueba por ejercicio, valores a mano | P2 |
| Pruebas automáticas de UI | **Hecho** en `claude/tarea`: Vitest 44/44, ESLint y tsc limpios | — | mantenerlas en la integración | — |

---

## Orden sugerido

1. Cerrar **1.1** (cortante) con la conciliación de Codex. Es lo que deja la suite en verde
   sin cambiar expectativas a ciegas.
2. Decidir **1.2** (H2) con el diff por caso. Mientras tanto, publicar la limitación
   (**UI-D8**), que es aditivo.
3. **UI-D9** y la integración de `claude/tarea` y `codex/tarea`, sin merge hasta que 1 y 2
   estén decididos.
4. **1.3** (aplastamiento): es la verificación normativa que falta en las tres tipologías.
5. Grupo 3 por prioridad; grupo 2 solo con decisión expresa, una capacidad a la vez.
