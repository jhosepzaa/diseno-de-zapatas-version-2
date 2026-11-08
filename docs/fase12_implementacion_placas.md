# Fase 12 · Cimentación de placas — implementación

Fecha: 2026-11-04. Sesión principal, rama `fase12-placas` (no está en `main`).

Tipo de tarea: **implementación** de las decisiones P12-1 a P12-9, aprobadas por el proyectista
el 2026-11-04 con las recomendaciones de `docs/fase12_analisis_cimentacion_placas.md` §7.
Incluye además el **análisis** de dos ampliaciones del alcance pedidas el mismo día:
- placas en L, T, Y y otras secciones irregulares (§6);
- solución del acero superior por levantamiento, es decir P12-6 A (§7).

Las dos ampliaciones tienen decisiones nuevas, P12-10 a P12-19, y **no se implementan hasta que
se cierren** (CLAUDE.md §3).

**Congelamiento:**
- no se regeneró ningún baseline;
- el diff por caso está en §5 y espera aprobación (CLAUDE.md §11).

---

## 1. Qué se implementó

| Decisión | Contenido | Dónde |
|---|---|---|
| **P12-1 A** | La placa rectangular es una columna alargada en las tres tipologías. `Column.element_type` («COLUMNA» o «PLACA») solo **rotula**: traza, memoria y la pantalla dicen «placa». La placa no avisa por su largo (la banda de plausibilidad 0,15–2,0 m solo mira el mínimo) | `engine/domain/column.py`; `api/schemas.py::SupportedElementInput`; `api/mapping.py::supported_element_fields`; `ui/src/components/ElementoSoportado.tsx` |
| **P12-2 A** | Sin límite propio: rigen la ec. (11-41) con su β y E.050 art. 23.3 | sin cambios |
| **P12-3 A** | Núcleo central por defecto y área efectiva (E.050 art. 28) a elección; `qadm_declared_for_effective_area` ya existía | sin cambios. La distribución triangular (B) queda para una decisión aparte |
| **P12-4 B** | `soil.FS_overturning_seismic_required`, aditivo y opcional. Prioridad: con sismo, el FS sísmico declarado; después el general declarado; después el adoptado D10-2b (1,50). Sin declararlo, nada cambia | `engine/soil/stability.py::_fs_overturning_required`, `engine/foundation/combined_stability.py`, `api/schemas.py`, `api/unit_fields.py`, memoria e informe, `SoilPanel` |
| **P12-5 A** | Verificación nueva `anchorage` (en la combinada `anchorage_<columna>`): peralte compatible con el anclaje del refuerzo del elemento, E.060 §15.7 (segunda frase) y §21.12.2.1. Datos opcionales: `column.vertical_bar` y `column.vertical_bar_hooked`. Sin ellos: NO VERIFICADO sin `open_tbd` | `engine/foundation/supported_element.py`; `engine/codes/peru/e060_development.py::compression_development_length` |
| **P12-6 B** | Entrada `uplift_top_steel`, E.060 §21.12.2.4. Si el campo de diseño despega en una combinación con sismo: NO VERIFICADO con **TBD-C16** (el motor no diseña ese acero). Sin despegue: INFO. Sin combinaciones con sismo, no hay entrada | `engine/foundation/design_field.py` |
| **P12-7 A** | Entrada INFO `edge_stirrups`, §21.12.2.3: un borde del elemento a h/2 o menos del borde de la zapata, con sismo. No cambia estados; solo aparece cuando la regla se activa | `engine/foundation/supported_element.py` |
| **P12-8** | Columnas de borde unidas a la placa y núcleos: fuera de alcance. **Las placas en L, T e irregulares pasan a análisis** por pedido del proyectista (§6) | — |
| **P12-9 B** | Entrada `design_field`: si en una combinación factorizada la resultante cae fuera de la huella, o Pu ≤ 0, no existe campo de presión de diseño y la geometría se **rechaza** (FAIL). Texto de descarte: «Resultante factorizada fuera de la huella: no existe campo de presión de diseño.» | `engine/foundation/design_field.py` |

Una sola implementación para las tres tipologías:
- la aislada y cada zapata de la conectada pasan por `depth_solver.evaluate_candidate`;
- la combinada llama a las mismas funciones, con la **resultante** de sus columnas para el campo
  y con cada columna para el anclaje.

La auditoría de paridad lo vigila:
- `design_field` está en `COMUNES_A_LAS_TRES`;
- `anchorage` está en `POR_ELEMENTO_EN_LAS_TRES`.

Las categorías de descarte de la combinada son tres nuevas:
- `CAMPO_DE_DISENO`;
- `ACERO_SUPERIOR_LEVANTAMIENTO`;
- `ANCLAJE_ELEMENTO`.

`api/pendientes.py` explica cómo se resuelve el NO VERIFICADO del anclaje: es un dato que se
declara.

### 1.1 Anclaje (P12-5): requisito, interpretación, hipótesis

- **Requisito normativo.**
  - §15.7: «El peralte de la zapata deberá ser compatible con los requerimientos de anclaje de
    las armaduras de las columnas, pedestales y muros que se apoyen en la zapata.»
  - §21.12.2.1: el refuerzo longitudinal de los elementos que resisten sismo «debe estar
    anclado para desarrollar totalmente la tracción en la interfase».
- **Interpretación del programa.** Las barras se desarrollan a fy en la interfase, que es la
  cara superior de la zapata:
  - en **tracción** si alguna combinación factorizada tiene sismo, tracción neta o momento. El
    motor no conoce el reparto de esfuerzos en la sección del elemento. Es el mismo criterio del
    módulo de transferencia C3;
  - en **compresión** si alguna tiene Pu > 0 (§12.3).
- **Hipótesis de modelación.**
  - La barra se apoya sobre la parrilla inferior: disponible = h − r − 2·db_parrilla.
  - En compresión el gancho no cuenta (§12.5.5): se descuenta el doblez con el diámetro mínimo
    de la Tabla 7.1, 6db hasta 1".
  - No se aplican las reducciones de §12.3.3 ni de §12.5.3: ψc = ψr = 1, que §12.5.3 permite.
  - λ = ψe = 1.
- **Barra recta en tracción.** La ec. 12-1 pide cb, que depende del armado del elemento: queda
  NO VERIFICADO con el dato que falta. El motor no lo supone.
- **Ejemplo.**
  - Barra de 3/4" con gancho: ldg = 0,24·420/√21·19,1 = 420 mm. Con 1/2" de parrilla hacen
    falta h ≈ 0,52 m.
  - En compresión, ldc = 420 mm de recta antes del doblez (h ≈ 0,60 m).
  - Es el orden de magnitud de la práctica peruana (zapata de 0,60 m para columnas con barras
    de 3/4").

### 1.2 Campo de diseño (P12-9) y levantamiento (P12-6 B)

El campo es el contacto unilateral de siempre, con las cargas **factorizadas** y sin peso
propio. La función común `assess_design_field` lo clasifica por combinación:
- `CONTACTO_TOTAL`;
- `DESPEGUE`;
- `IMPOSIBLE`.

No cambia ningún campo: lo consulta.

En la aislada, una combinación factorizada con Pu < 0 sigue siendo, como antes, un error de
entrada del motor (`compute_total_eccentricity`). En la conectada esa carga ya se rechaza antes,
como `CARGA_NETA_ASCENDENTE`.

### 1.3 Efecto medido fuera de los casos congelados

**P12-6 B no afecta solo a placas.** El ejemplo de la aislada en pantalla es Aragón CR2 §3.4.1,
una columna de 0,45 m con sismo. Comprobado en el navegador, con barra de 1/2" y gancho
declarados:
- de 354 alternativas, **233 quedan NO VERIFICADAS solo por el levantamiento**;
- con 0,9 CM ± S el campo de diseño despega en las cuatro combinaciones U3;
- el anclaje sale PASS.

A mano, para la primera alternativa (3,90 × 2,70 × 0,65 m):
- Pu = 90 − 15 = 75 tonf y Mux = 7,2 + 65 = 72,2 tonf·m, de modo que e = 0,96 m > B/6 = 0,65 m;
- incluso sumando el peso propio factorizado (0,9 × 23,1 tonf), e = 0,75 m > 0,65 m.

El despegue es real, no un artefacto del campo sin peso. Hasta implementar P12-6 A, la mayoría
de los diseños sísmicos reales se presentarán como NO VERIFICADOS. Es lo que el motor puede
demostrar hoy, y es la razón para cerrar §7 en esta misma fase.

**Placa de prueba** (`docs/datos/fase12_prueba_placa.py`, Mx sismo = 1500 kN·m, área efectiva):
- P12-9 rechaza 110 de 154 geometrías;
- las aceptadas bajan de 64 a 35;
- la primera pasa de 5,2 × 1,6 × 0,60 m (5,0 m³, que nunca podía llegar a conforme) a
  5,4 × 1,8 × 0,60 m (5,83 m³).

## 2. Qué no cambia

- Ninguna ecuación existente, ningún número congelado, ningún criterio de aceptación (NO_FAIL).
  El orden de las alternativas tampoco.
- El comportamiento sin las declaraciones nuevas, salvo el estado: sin barra vertical declarada,
  toda alternativa queda **NO VERIFICADA** (P12-5 A, previsto en el análisis).
- El modelo de presión de contacto y el diseño del acero inferior.

## 3. Pruebas

`tests/test_fase12_placas.py`, con 24 pruebas:
- P12-4 en aislada y combinada, con reconstrucción del FS a mano;
- I12-1: placa y columna de la misma sección dan la misma instantánea congelable;
- P12-9: resultante fuera de la huella reconstruida a mano, ex = 2,80 m frente a B/2 = 2,50 m;
- P12-6: despegue con sismo, TBD-C16; sin despegue, INFO; sin sismo, sin entrada;
- P12-5 en cuatro casos:
  - falta de datos;
  - gancho con ldg y ldc a mano;
  - barra recta en tracción;
  - solo compresión;
- designación fuera del catálogo (422 por la API);
- P12-7: placa de lindero.

Auditoría de paridad: `design_field` en las tres tipologías y `anchorage` por elemento.

## 4. Batería completa (sin regenerar nada)

- **2819 aprobadas, 150 fallan, 4 omitidas.**
- Todas las fallas son el efecto previsto de P12-5 A —«sin barra vertical declarada, NO
  VERIFICADA»— o de las entradas de traza nuevas. Ninguna falla viene de un número.

| Grupo | Pruebas | Qué cambia |
|---|---|---|
| `tests/freeze/test_freeze_isolated.py` | 73 | §5 |
| `tests/freeze/test_freeze_connected.py` | 37 | §5 |
| `tests/freeze/test_freeze_proyecto.py` | 2 | §5 |
| Golden case `test_case_01_centered_square` | 1 | estado global PASS → NO VERIFICADO (referencia histórica: requiere autorización) |
| Referencias de contrato (`test_d9_datos_tecnicos_explicitados`, `test_contratos_primer_entregable`) | 6 | las respuestas llevan las entradas nuevas y el estado NO VERIFICADO |
| Estática de la conectada (`test_connected_beam_statics_phase5a`) | 6 | comparan contra el baseline de la conectada (orden de traza y estados) |
| Pruebas que esperan CONFORME o PASS para probar otra cosa | 23 | vocabulario, aceptación, escena, estabilidad, explicación de descartes, planta (C2, manual) y agente |

## 5. Diff por caso del congelamiento (para aprobar)

Script reproducible: `docs/datos/fase12_diff_congelamiento.py`. La salida completa está en
`docs/fase12_diff_congelamiento.md`.

**Resumen:**
- **Números: ningún cambio** en ningún caso, ni en los barridos (el h elegido es el mismo).
- **Trazas en fallo:** ninguna cambia.
- **Entradas nuevas:**
  - `design_field` = PASS en los 48 cálculos que tienen combinaciones factorizadas;
  - `anchorage` = NO VERIFICADO en 53 elementos;
  - `uplift_top_steel` = INFO en 1 caso (`11_sismica_con_horizontales`).
- **Estados que cambian, todos PASS → NO VERIFICADO:**
  - estado global de 25 casos de la aislada, combinada y conectada;
  - `implemented_checks_status` de 6 casos de la conectada;
  - en `baseline_proyecto.json`, los grupos CONFORME de P1 y P2, que pasan a NO VERIFICADA, y
    el estado del proyecto P1.
- **Lo que no cambia:** las alternativas elegidas, los volúmenes y las piezas 3D.
- **Mecanismo:** el anclaje del elemento soportado es una verificación implementada que
  necesita un dato del proyecto que los casos no declaran. Es exactamente lo que dice CLAUDE.md
  §6 de un dato faltante: NO VERIFICADO sin `open_tbd`.
- **Invariantes que se mantienen:**
  - ningún WARNING ni NO VERIFICADO pasa a PASS;
  - ningún FAIL cambia;
  - el orden y la aceptación no cambian;
  - las entradas existentes conservan número y estado.

**Dos formas de cerrarlo (decisión P12-20):**
- A. **Aprobar el diff tal cual** (recomendado). Los casos congelados no declaran barra y por
  eso quedan NO VERIFICADOS, que es la verdad del programa con esos datos. Se regeneran:
  - los tres baselines, de forma dirigida;
  - el golden case 01;
  - las referencias de contrato.

  Las 23 pruebas que esperan CONFORME para probar otra cosa declaran una barra que cumple
  (1/2" con gancho a h = 0,50 m cumple tracción y compresión). Se añaden casos congelados
  nuevos con barra declarada: placa con anclaje PASS y FAIL, placa con despegue sísmico.
- B. Declarar una barra en los casos congelados existentes para que sigan CONFORME. Cambia las
  **entradas** de casos históricos y en algunos el anclaje podría fallar y mover el peralte: no
  se recomienda.

## 6. Ampliación: placas en L, T, Y e irregulares (análisis, decisiones P12-10 a P12-13)

> **DESCARTADA por cambio de enfoque del proyectista (2026-11-05):** «no trabajaremos con
> placas irregulares por ahora, solamente con columnas y muros regulares». P12-10 a P12-13 no
> se implementan. Se conserva el análisis como historial (CLAUDE.md §16). El alcance pasa a
> columnas, muros rectangulares de concreto y muros de albañilería, con una tipología nueva: la
> zapata o cimiento corrido (fase 13).

### Qué dice la norma

- §11.12.1.2: el punzonamiento se mide a d/2 de las «áreas de reacción», de cualquier forma.
  Para un área no rectangular, la Fig. 11-12.2.1 define β = an/bn.
- §11.12.7 (transferencia de momento) da γ con b1 y b2 de una sección **rectangular**: para una
  sección crítica en L no hay fórmula.
- §15.3 solo permite tratar como cuadrado equivalente a la columna **circular o de polígono
  regular**, no a una L.
- §15.4.2 pone la sección crítica en la «Cara del muro», pero no dice cuál es la cara de un muro
  en L en cada dirección.

En resumen, la norma cubre el punzonamiento directo de una L y deja sin regla la transferencia
de momento, la flexión y el cortante. Habría que interpretar.

### Cómo se representa hoy

El modelo de planta (sesión de planta) admite la sección en L con dos alas rectangulares,
referidas al punto de las cargas. T, U, H o Y no existen todavía.

### Decisiones

**P12-10 · Representación de la sección.**
- A. Unión de rectángulos (alas) en ejes locales, cada uno con su giro. Cubre L, T, U, H, cruz y
  Y (ala oblicua).
- B. Polígono general.
- **Recomendado: A.** Es la generalización directa de la L que ya existe y lo que entrega ETABS
  por tramos. El cambio es del modelo de planta: pedido a la otra sesión.

**P12-11 · Modelo resistente de la zapata bajo una sección irregular.**
- A. **«Rectángulo resistente».**
  - Flexión, cortante, punzonamiento y anclaje se verifican alrededor de UN ala alineada con la
    zapata, con todas las cargas trasladadas estáticamente a su centro (M' = M + P·e).
  - Se evalúan todas las alas alineadas como candidatas y gobierna la **envolvente**: la peor.
  - Presión de contacto y estabilidad, con la resultante de siempre, que es exacta.
  - Del lado de la seguridad: el área cargada es un subconjunto de la real, así que los
    voladizos son más largos y el perímetro crítico más corto.
  - Reutiliza el motor entero.
- B. Rectángulo **envolvente** de la sección. Acorta los voladizos y alarga el perímetro con
  zonas vacías: del lado inseguro. No se recomienda.
- C. **Polígono exacto.**
  - Perímetro a d/2 de la sección real, con β = an/bn.
  - Propiedades de la sección crítica poligonal para la transferencia de momento: γ sin fórmula
    normativa.
  - Secciones de flexión en cada cara.
  - Es ingeniería nueva con interpretaciones de §11.12.7 y §15.4.2.
- D. Fuera de alcance: zapata combinada o losa.
- **Recomendado: A ahora, C como decisión aparte** si el sobrecosto resulta grande en los
  proyectos reales. A es una hipótesis declarada, no una regla de la norma, y se presenta así en
  la traza.

**P12-12 · Contención.** Toda la sección, todas sus alas, tiene que quedar dentro de la huella.
Si no cabe, FAIL por geometría, como hoy cuando la columna sobresale. La regla §21.12.2.3 se mide
con el borde más cercano de **cualquier** ala. **Recomendado: sí.**

**P12-13 · Tipologías.** Como P12-1, en las tres. En la combinada y la conectada el rectángulo
resistente sustituye a la columna en el reparto. **Recomendado: las tres**, aislada primero en la
implementación.

## 7. Ampliación: acero superior por levantamiento (P12-6 A, decisiones P12-14 a P12-19)

> **Decisiones CERRADAS el 2026-11-05.** El proyectista aprobó P12-14 a P12-18 («Apruebo desde
> P12-14 a P12-18») y eligió **B en P12-19** (toda combinación factorizada con momento negativo
> en la cara). P12-18 se aprobó en su versión corregida del mismo día:
> - el recubrimiento superior por defecto es el mínimo de E.060 §7.7.1 b), porque la cara
>   superior queda en contacto permanente con el relleno: 40 mm para barras de 5/8" o
>   menores y 50 mm para 3/4" o mayores;
> - el proyectista puede declarar uno mayor;
> - ya no queda NO VERIFICADO por falta de ese dato.
>
> Barra vertical de los casos sin dato (P12-20): el proyectista encarga a la sesión de planta
> que el AGENTE declare 1/2" con gancho por defecto, como supuesto modificable
> (`docs/prompt_codex_barra_vertical_por_defecto.md`). El motor sigue recibiendo `None` cuando
> nadie declara nada.

### El problema físico

Con despegue, la parte de la zapata sin presión del suelo cuelga como voladizo. Su peso propio y
el relleno producen momento **negativo**, con tracción arriba, en la cara del elemento.
§21.12.2.4 dice de ese refuerzo: «Este refuerzo no debe ser menor que el requerido en 10.5».

El campo de diseño actual no lo ve porque se arma **sin peso propio**: se supone que el peso lo
equilibra su propia reacción uniforme. Eso solo es cierto con contacto total.

### Decisiones

**P12-14 · Campo para el acero superior.**
- A. Contacto unilateral con la carga **total** factorizada (Pu + Wu) y momento neto
  `∫(q_total − w_u)·brazo` en cada cara.
- B. El campo actual sin peso, más w_u como carga hacia abajo solo en la zona despegada
  (aproximado).
- **Recomendado: A**, solo para el acero superior. Unificar después el acero inferior con el
  mismo campo sería otra decisión, con su diff.

**P12-15 · Factor del peso propio y del relleno.** Con la regla de TBD-C13 (decisión A′):
- modo por casos: × el factor de CM de cada combinación (1,25 en ec. 9-4, 0,9 en ec. 9-5);
- modo directo: factor declarado por el proyectista o NO VERIFICADO sin `open_tbd`.

El motor no supone el factor. **Recomendado: así.**

**P12-16 · Secciones.** Flexión en la cara del elemento (§15.4.2), en las dos direcciones y los
dos lados. Cortante a d de la cara con el concreto solo, como el inferior. **Recomendado: así.**

**P12-17 · Acero mínimo.** §21.12.2.4 remite a 10.5. Para zapatas de espesor uniforme, §10.5.4
da el mínimo de temperatura, el mismo que el motor ya usa abajo. Repartido uniforme en el ancho
(§15.4.3). **Recomendado: el mismo mínimo que la cara inferior.**

**P12-18 · Recubrimiento superior.** La aislada y la conectada no lo piden hoy. §7.7.1 depende de
la exposición, y la combinada ya exige `top_cover`. **Recomendado:** pedirlo solo cuando haga
falta acero superior. Sin él, NO VERIFICADO por dato faltante.

**P12-19 · Cuándo se exige.**
- A. Solo en combinaciones con sismo: la letra de §21.12.2.4.
- B. En toda combinación factorizada con momento negativo en la cara. §15.4.1 pide el momento
  «en cualquier sección», y un momento negativo necesita acero arriba aunque no haya sismo.
- **Recomendado: B.** Incluye a A.

**Resultado:**
- La alternativa lleva un campo nuevo `top_reinforcement` (aditivo) con barras, desarrollo,
  escena 3D y memoria.
- `uplift_top_steel` pasa a PASS cuando el acero está diseñado, y se cierra TBD-C16.
- La combinada ya diseña su cara superior longitudinal. Su dirección transversal entra en el
  mismo análisis.

## 7 bis. Implementación del acero superior (2026-11-05)

**Aislada y conectada, hechas.** Cada zapata de la conectada pasa por
`depth_solver.evaluate_candidate`. Una sola implementación: `engine/foundation/top_reinforcement.py`.

| Pieza | Qué hace |
|---|---|
| `design_top_reinforcement` | Para cada combinación factorizada: `Wu = f_CM·W`, contacto unilateral con `Pu + Wu` y `e_t = Pu·e/(Pu + Wu)`. En cada cara del elemento calcula `M⁻ = wu·b·c²/2 − ∫∫q·brazo` y `V⁻` a d. Diseña As ≥ mínimo, elige barras con `select_face_rebar` (ψt = 1,3 de barra superior, desarrollo con la regla de la cara que gobierna, separación máxima) y verifica el cortante con el concreto solo |
| Factor del peso (P12-15) | `composition.dead_load_factor`; una combinación sin CM da 0, como el peso de la viga. En modo directo, `DepthSearchParameters.self_weight_dead_load_factor`; sin él, NO VERIFICADO sin `open_tbd`, y solo si esa combinación despega |
| Recubrimiento (P12-18) | `default_top_cover_mm`: 40 o 50 mm según §7.7.1 b) y la barra real (se recalcula si la barra elegida cambia de caso). Declarable con `DepthSearchParameters.top_cover` (`TopCoverDeclaration`) |
| Cuándo (P12-19 B) | Momento negativo en cualquier combinación factorizada; con levantamiento sísmico, además, el mínimo en las dos direcciones (§21.12.2.4) |
| Traza | `top_reinforcement_x`, `top_reinforcement_y`, siempre presentes (INFO si no se requiere). `uplift_top_steel` ya no lleva TBD: su estado es el del acero diseñado |
| Resultado y API | `FootingCandidate.top_reinforcement`, None si ninguna dirección lo requiere. En la API, `top_rebar_x_label` y `top_rebar_y_label` (aditivos) |
| Descarte | «Acero superior X no cumple.» / «Acero superior Y no cumple.» |

Pruebas: `tests/test_fase12_acero_superior.py` (6).
- La reconstrucción a mano integra el bloque triangular con Simpson y coincide con una
  tolerancia relativa de 1e-6.
- Invariante de superposición: con contacto total, M⁻ = −M⁺.
- Se probó con una mutación (el término del peso con /3 en vez de /2): dos pruebas fallan.
  Revertida.

**Efecto medido.** En el ejemplo de Aragón CR2 §3.4.1 de la pantalla, con 1/2" con gancho
declarado, las 354 alternativas son CONFORMES; antes, 233 eran NO VERIFICADAS por el
levantamiento. La primera (3,90 × 2,70 × 0,65 m) lleva una malla superior mínima: 1/2" @ 10 cm
en las dos direcciones.

**Pendiente:**
1. ~~**Combinada.**~~ Resuelto el mismo día, §7 ter.
2. **Escena 3D y memoria** del acero superior. Hoy está en la traza y en los rótulos de la API.
3. **Masa de acero:** `steel_mass_kg` sigue definida como la parrilla inferior. Incluir la
   superior cambia la métrica del orden (desempate) y se decide aparte.

**Hallazgo en la combinada (defecto previo).**
- El diagrama longitudinal (`analysis/beam_diagram.build_beam_diagram`) usa una presión LINEAL
  sin truncar. Con despegue factorizado da presión negativa: lo avisa en una hipótesis, pero no
  degrada el estado.
- Contradice la regla de que el contacto unilateral es el único campo de diseño.
- Con contacto total no cambia nada: el peso cancela exactamente, que es por qué ningún caso
  congelado se mueve.
- Cerrar el acero superior de la combinada pide usar el campo truncado en el diagrama. Es la
  corrección natural, pero cambia el momento inferior y el cortante de las combinadas que
  despegan con cargas factorizadas. Se presenta al proyectista.

**Efecto en los casos congelados del modo directo.** Los casos 13 a 18 (columna descentrada)
despegan en la factorizada y no declaraban factor de CM: su acero superior quedaba NO VERIFICADO
(P12-15). El proyectista autorizó declarar 1,25 en los seis (2026-11-05, `tests/freeze/cases.py`).
Resultado:
- 13 a 15: INFO, no se requiere acero superior;
- 16 a 18 (columna de borde y de esquina): daban **FAIL por desarrollo** de la barra superior
  recta. Con P12-21 B (2026-11-07) se declaró el gancho superior de 90° en las mismas direcciones
  que el inferior y pasan (PASS). Los tres siguen rechazados por la presión de contacto, como
  antes.

Ningún número existente cambia.

## 7 ter. Combinada: diagrama con despegue y acero superior (2026-11-05)

**Decisión del proyectista (2026-11-05):** corregir el defecto del hallazgo de §7 bis. El
diagrama longitudinal usa el campo recortado cuando el campo de diseño despega.

| Pieza | Qué hace |
|---|---|
| `beam_diagram.build_beam_diagram_from_field` | V(s) y M(s) con la reacción = marginal del contacto unilateral sobre el ancho, más una carga descendente uniforme opcional. Integrales EXACTAS (recorte del rectángulo [0, s] × ancho contra la zona comprimida). Los extremos de M se buscan por cambio de signo de V y bisección. Exige el cierre de momentos en el extremo libre, como el lineal |
| `combined_solver._diagramas_factorizados` | Por combinación factorizada. Contacto total: el lineal de siempre, para las dos caras (bit a bit lo de antes). Despegue: acero inferior y cortante con el campo de las factorizadas sin peso (criterio de la aislada); acero superior con Pu + f_CM·W, e_t = Pu·e/(Pu + f_CM·W), y f_CM·W/L como carga descendente (P12-14 A) |
| Factor de CM (P12-15) | El de la composición; en modo directo, `CombinedSearchParameters.self_weight_dead_load_factor` (API: `search.self_weight_dead_load_factor`). Sin él, una combinación que despega deja `flexure_top` NO VERIFICADO sin `open_tbd` |
| Cara superior longitudinal | `flexure_top`, como antes, con la envolvente de los diagramas del acero superior. Con levantamiento sísmico sin momento negativo se dispone el mínimo (§21.12.2.4, P12-19) |
| Cara superior transversal | `design_top_reinforcement`, el mismo de la aislada, con el campo de la resultante y la cara de cada columna; gobierna la peor (como H2 en el cortante transversal). Traza `top_reinforcement_x` o `_y` según la dirección transversal; resultado `top_reinforcement_transverse` (aditivo) |
| `uplift_top_steel` | Sin TBD. Su estado es el peor de las dos direcciones del acero superior |

Pruebas: `tests/test_tbd_c16_combinada.py` (5).
- Contacto total: el diagrama es exactamente el lineal.
- Despegue: los momentos inferior y superior se reconstruyen a mano con el bloque triangular
  de la marginal uniaxial, tolerancia relativa de 1e-6.
- Modo directo sin factor: NO VERIFICADO sin TBD.
- Con factor y sismo: levantamiento verificado y acero superior en las dos direcciones.
- Mutaciones (peso con /3 en vez de /2; excentricidad del campo con peso sin reducir): tres
  pruebas fallan con cada una. Revertidas.

**Efecto en los congelados:** ninguna combinada congelada despega; solo aparece la entrada
nueva `top_reinforcement_y` (INFO). Ningún número cambia.

**P12-21 · Desarrollo de la barra superior con la columna en el borde. CERRADA: B (2026-11-07).**
- En los casos 16 a 18 la columna está en el borde. El momento negativo gobierna en la cara del
  voladizo largo y la barra superior solo dispone, del otro lado, del ancho de la columna:
  0,425 m frente a 0,58 m (1/2") y 0,73 m (5/8") exigidos.
- Es la misma situación que la barra inferior resolvió con el gancho de 90° declarado por el
  proyectista el 2026-09-28. Pero hoy el gancho declarado (`hook_type_x/_y`) solo se aplica a
  la parrilla inferior, y la barra superior se verifica recta.
- El As que pide el momento es muy pequeño (0,37 cm² frente a un mínimo de 40 cm²): manda el
  mínimo.
- Pasa igual en cualquier zapata de lindero aislada que despegue. Se presentó al proyectista.

Opciones: A, extender el gancho declarado a las dos parrillas; **B, declarar el de la barra
superior aparte**; C, reducir ld por exceso de refuerzo (§12.2.5); D, dejar el FAIL.

**Decisión B (2026-11-07).** Implementación:
- `top_hook_type_x/_y` en `DepthSearchParameters` y en `ConnectedElement` (por zapata), sin
  valor por defecto distinto de «ninguno». En la API: `search.top_hook_type_x/_y` (aislada) y
  `exterior/interior.top_hook_type_x/_y` (conectada). Aditivos.
- `select_face_rebar(..., hook_type)`: con gancho, la longitud exigida es la ldg de §12.5.2
  con los mismos factores que la parrilla inferior (`development_check`), sin las reducciones
  de §12.5.3. La nota de desarrollo dice cuál se usó.
- `design_top_reinforcement(..., top_hooks)` lo aplica por dirección. La combinada no tiene
  ganchos declarables en ninguna cara: su acero superior sigue recto, como el inferior.
- Casos congelados 16 a 18: gancho superior de 90° en las mismas direcciones que el inferior.
- Pruebas: `tests/test_p12_21_gancho_superior.py` (5), con la ldg escrita a mano. Mutación
  (ignorar el gancho): cuatro fallan. Revertida.

## 8. Pedidos a la sesión de planta (Codex)

Están en `docs/coordinacion_claude_codex_agente.md`, «Pedidos abiertos», del 2026-11-04.

## 9. Estado

| Subfase | Estado |
|---|---|
| 12A · placa rectangular | Motor, API, pantalla de las tipologías y memoria **hechos**. Falta la derivación de la planta (pedido a la sesión de planta) |
| 12B · FS sísmico | **hecha** |
| 12C · anclaje | **hecha**; congelamiento pendiente de aprobación (§5) |
| 12D · §21.12.2.3, §21.12.2.4 B y P12-9 | **hecha**; sin efecto en los números congelados |
| 12E · E2E con placas | pendiente, después de la derivación de la planta |
| 12F · placas irregulares | **descartada** (cambio de enfoque, 2026-11-05) |
| 12G · acero superior (P12-6 A) | **hecho en las tres** (2026-11-05, §7 bis y §7 ter); P12-21 cerrada (B, gancho superior declarado aparte); escena 3D y memoria pendientes |
