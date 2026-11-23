# Mejoras M1 a M10 de la evaluación con documentos externos (2026-11-23)

Origen: `docs/evaluacion_documentos_externos_2026_11_23.md`. Decisiones del proyectista del mismo día. Cada mejora
se cerró con su commit y con la comprobación completa del programa (pytest entero en un worktree aparte, vitest y
tipos de la interfaz). Dos referencias se regeneraron con aprobación explícita del proyectista, por diff: la respuesta de ejemplo de la aislada (M8) y los estados de `baseline_proyecto.json` (M5).

| Mejora | Decisión | Estado |
|---|---|---|
| M8 | Flexión de la aislada también por metro de ancho | Implementada |
| M10 | Desglose de la presión de servicio en la memoria | Implementada |
| M6 | «Aclarar y advertir»: base BRUTA/NETA definida y aviso por la σn peruana | Implementada |
| M1 | «Declarar el grado»: el umbral de E.060 §9.7.2 con el grado; el cálculo con el fy declarado | Implementada |
| M5 | «SUPUESTO en la planta»: gancho de 90° en las parrillas cuando falta | Implementada |
| M9 | Importar la tabla de cargas por columna (PD, PL, PS, MD, ML, MS) | Implementada |
| M2 | «En el motor»: la corrida que no cumple L > 10B prueba la combinada bajo muro | Implementada |
| M7 | «Aislada, combinada y corrida»: verificar un armado declarado | Implementada |
| M3 | «Corrida y combinada»: sección T invertida | Implementada |
| M4 | «Opcional, con k_s del EMS»: análisis elástico de Winkler | Implementada |

## M8 · Flexión por metro de ancho

Presentación. `api.mapping.flexure_per_meter` y la tabla «Flexión por metro de ancho» de la memoria dividen por el
ancho lo que el motor ya calculó: la flexión en X se reparte en L y la de Y en B. Pachitea Z-1: Mu = 3,44 t·m/m, el
valor de su memoria.

## M10 · Desglose de la presión de servicio

`engine/soil/pressure_breakdown.py`. Para la combinación de servicio que gobierna: P/A de la(s) columna(s), peso del
concreto, del relleno y sobrecarga sobre el área real; su suma es la presión media. Después, el pico del modelo de
contacto y, con base NETA, γ·Df restado antes de comparar con qa. Aislada, combinada y corrida (comparten la memoria
de la combinada). Es campo de DIAGNÓSTICO del congelamiento (`DIAGNOSTIC_FIELDS`): no cambia ningún número.

## M6 · Base BRUTA / NETA

La base no cambia: q_neta = q_bruta − γ·Df (práctica geotécnica estándar, `engine/soil/pressure_basis.py`). Una sola
redacción, `engine/domain/soil.py::PRESSURE_BASIS_DEFINITION` y `PERUVIAN_NET_PRESSURE_WARNING`, en la pantalla, en
la memoria de la aislada, en la del proyecto y en el aviso de `/api/design` (`input_warnings`, campo
`pressure_basis`). El aviso: si qa es la σn = σt − γm·hf − s/c de la práctica peruana, ya descuenta el relleno y la
sobrecarga, que el programa vuelve a sumar; conviene declarar σt con base BRUTA.

## M1 · Grado del acero

`MaterialSteel.grade` (`GRADO_60`, 420 MPa nominal) y `materials.steel_grade` en la API. Solo decide de qué lado del
umbral de E.060 §9.7.2 cae el acero (`MaterialSteel.rho_min_fy_MPa`): un fy escrito como 4200 kgf/cm² (411,9 MPa)
recibe ρ = 0,0018 si se declara Grado 60, y 0,0020 si no (D-2, sin cambios). Flexión, desarrollo y cuantías siguen
con el fy declarado. Llega a todos los sitios que leen la cuantía de §9.7.2: `design_flexure` (argumento
`rho_min_fy_MPa`), el acero superior, los planos interiores del grupo, el mínimo fuera de las franjas y las dos
caras longitudinales de la combinada. La entrada `rho_min_fy_threshold` de la traza dice que el umbral se leyó con el
grado. Un fy por debajo del 97 % del nominal con el grado declarado es un 422: el grado no puede cambiar el lado del
umbral de un acero de otra resistencia (banda del aviso D-2). En el congelamiento del proyecto, `steel_grade` sin
declarar no altera los casos (`_OPCIONALES_SI_NONE`).

## M5 · Gancho de 90° supuesto en la planta

Dos partes:

- **(a) API, sin supuestos.** La combinada y la corrida no recibían los ganchos de su parrilla inferior por la API,
  aunque el motor ya los aceptaba (`solve_combined_footing(bottom_hooks=...)`, de la línea lejana del doble lindero).
  Ahora `search.hook_type_longitudinal` y `search.hook_type_transverse` llegan al motor; sin declarar, barra recta,
  como siempre. Selectores en la pantalla de la combinada (y la corrida) y en las plantillas del proyecto.
- **(b) Planta.** `planta/ganchos.py`: donde el grupo no declara el gancho de la parrilla INFERIOR, la planta escribe
  90° y lo marca en la petición (`ganchos_supuestos`, que los DTO ignoran), de modo que al volver a derivarla sigue
  siendo supuesto. Una entrada INFO «SUPUESTO · gancho de la parrilla inferior» lo dice en la traza de la planta.
  Lo declarado prevalece, incluida la barra recta. Aislada (`hook_type_x/_y`), combinada y corrida
  (`hook_type_longitudinal/_transverse`) y conectada (exterior e interior). El gancho de la barra superior no se
  supone (P12-21 B). El motor sigue sin suponer ganchos.

Congelamiento del proyecto (aprobado el 2026-11-23, regeneración dirigida de P1 y P2): ningún número cambia; los
estados ganan los ganchos supuestos y su marca, y la conectada de P2 pasa de 56 a 61 sistemas aceptados por el motor
(más desarrollo disponible con el gancho).

`planta/` es de la sesión de planta: el cambio lo pidió el proyectista directamente y queda anotado en
`docs/prompt_codex_grupo_y_criterios_agente.md`.

## Respuesta de ejemplo de la aislada (M8)

`docs/contratos/ejemplos/aislada.respuesta.json` ganó los 10 campos por metro de M8, con aprobación del 2026-11-23.
Regenerada por `docs/analisis/evaluacion_externa_2026_11_23/regenerar_aislada_respuesta_m8.py`, que comprueba antes
que nada más difiere.

## M9 · Tabla de cargas por columna

Decisiones del proyectista (2026-11-23): se importa en el PROYECTO, por id de elemento; los momentos van en la
convención del programa; el sismo va por dirección y a nivel de resistencia, como SX y SY (DI-9).

`planta/tabla_cargas.py` lee la tabla pegada (tabulador de Excel, punto y coma o coma; coma decimal con los dos
primeros) y devuelve las cargas CM, CV, SX y SY de cada elemento; `POST /api/planta/tabla-cargas` la valida y
comprueba que cada elemento siga siendo válido con sus cargas nuevas; en la pantalla, «Importar tabla de cargas» en
Columnas y Placas muestra la vista previa y reemplaza las cargas solo con «Aplicar» (Deshacer lo revierte).

- Columnas: `id` (o `elemento`, `columna`) y `<P|M|H><D|L|SX|SY>[x|y]`. PD y PL obligatorias. M y H de D y L exigen
  la componente; en el sismo, sin componente se entiende la de su dirección (MSx = sismo X a lo largo de X); los
  cruzados se escriben MSXy, MSYx.
- El componente x es el momento que desplaza la carga a lo largo de X (ex = Mx/P, E.050 art. 28.1), no el momento
  alrededor del eje X. No hay conversión de signos: el proyectista adapta la tabla.
- Con sismo, quien importa confirma que está a nivel de resistencia; sin confirmarlo, 422. Un sismo de servicio no
  se convierte.
- Una columna que la tabla no trae vale cero y la vista previa lo dice; una celda vacía en una columna presente es un
  error. También lo son una columna desconocida, un id repetido o dos columnas que dicen lo mismo.
- Ids que no son elementos del proyecto no se importan (aviso); elementos sin fila conservan sus cargas (aviso).

## M2 · Corrida que no cabe: combinada bajo el muro

Decisiones del proyectista (2026-11-23): «mismo modelo bajo muro» y «sin corrida aceptada».

`/api/design-strip` (y `/api/report-strip`) busca la corrida como siempre. Si ninguna sobrevive y alguna se descartó
por L ≤ 10B —o, en la búsqueda automática, ningún ancho cumple a la vez L > 10B y Df/B ≤ 5—, verifica el MISMO
modelo bajo el muro como zapata combinada: `StripDeclaration.as_combined` (transversal por metro con la presión pico
bajo el muro, sección del muro, nudos como cargas sin sección; las cargas no se mueven). Cambian la clasificación y
la proporción: L/B ≤ 10 de E.050 art. 23.3, con el descarte de la combinada. La búsqueda es la automática de la
combinada, porque los anchos de la corrida no pasan de L/10. La traza lleva `strip_as_combined` (INFO), y la
respuesta `designed_as = "combinada"` y `strip_fallback_note`. Si la combinada tampoco encuentra alternativa, se
entrega la respuesta de la corrida con sus descartes y la nota de que se probó la combinada. Con corrida aceptada,
nada cambia (`designed_as = "corrida"`).

## M7 · Armado declarado

`engine/reinforcement/declared_reinforcement.py`. Cuando el proyectista declara la barra y la separación, el motor
no elige otra: la toma como el armado de la alternativa y la verifica con las MISMAS reglas con que elegiría una
(n = máx(⌊ancho/s⌋ + 1, 2); As provisto ≥ As de diseño = máx(requerido, mínimo de §9.7); φMn ≥ Mu con
`flexure.nominal_flexural_strength_kNm`, la forma directa de la ecuación de §10.2; separación entre la mínima de §7.6.1
y la máxima de §9.7.3). El desarrollo lo verifica el mismo código que verifica la elegida. Si algo no cumple, la
verificación es FAIL y la alternativa se rechaza, con un motivo que lo dice.

- **Aislada:** `search.declared_rebar_x` y `declared_rebar_y`, la parrilla inferior, las dos direcciones o ninguna
  (422). El d de la capa superior sale de las barras declaradas, sin punto fijo. Motivo de descarte: «El armado
  declarado no cumple en dirección X/Y.». Pachitea Z-1 (1/2" @ 0,15 con Grado 60) se rechaza en Y: 15,48 < 15,75 cm².
- **Combinada y corrida:** `search.declared_bottom_longitudinal`, `declared_top_longitudinal` y
  `declared_transverse`, cada uno por separado; lo no declarado lo elige el motor. El transversal vale para las
  franjas de columna, la corrida por metro y el mínimo fuera de las franjas (`select_face_rebar(declared=...)`).
  Aspecto de descarte `armado_declarado`.
- Fuera de alcance por ahora: el acero SUPERIOR de la aislada y el transversal superior de la combinada los sigue
  diseñando el motor; las filas de eje (V3-g) y la conectada no reciben armado declarado.
- La separación va en las unidades de longitud de la petición (`api/unit_fields.py`); los campos son aditivos
  (`_CAMPOS_ADITIVOS`). En la pantalla, «Armado inferior X/Y» en la aislada y tres selectores en la combinada.

## M3 · Sección T invertida (combinada y corrida)

Análisis y decisiones en `docs/analisis_m3_m4_seccion_T_y_winkler.md`. `engine/foundation/tee_section.py`;
`search.tee` en la API (rangos de alma y ala, estribo del alma). Sin declararla, todo sigue rectangular y ningún
congelado cambia (`tee_section` es campo opcional del congelamiento; bw, hf y el alma de la escena solo se escriben
con la T, así que la respuesta de ejemplo de la combinada no cambia).

- Peso: concreto de la T y relleno sobre el ala a los lados del alma (`self_weight.compute_self_weight_tee`).
- Flexión longitudinal: tracción abajo → bloque comprimido en el alma (ancho bw); tracción arriba → comprime el ala
  (`design_flexure_tee`: rectángulo de ancho B si a ≤ hf; si no, ala sobresaliente más alma). Barras inferiores a lo
  ancho del ala; superiores en el alma. Mínimos de §10.5.4 y §9.7 sobre el área bruta de la T.
- Cortante longitudinal en el alma: Vc + Vs con estribos y mínimo de §11.5.6 (`check_beam_shear`, M3-4). Estribo de
  3/8" de dos ramas, supuesto editable (`stirrup_designation`, `stirrup_legs`).
- Transversal: el ala en voladizo por metro desde la cara del alma, con la presión pico, como la corrida (en la
  combinada sustituye a las franjas por columna y al mínimo fuera de ellas); cortante transversal con el d del ala.
- §15.7 al peralte del ala (M3-1). Punzonamiento con el d total solo si bw ≥ c + d; si no, con el d del ala (M3-2).
- Búsqueda (M3-3): por planta, las combinaciones (h, bw, hf) de menor a mayor volumen y la primera aceptada. Poda
  exacta con el modelo del núcleo: si la T más liviana de una planta ya excede qa, ninguna otra de esa planta cabe
  (qmax crece con el peso).
- Limitaciones: el alma exige que los elementos estén alineados sobre su eje; el número de ramas no se ajusta solo
  (con almas anchas la separación puede salir muy pequeña: declare más ramas); la planta del proyecto aún no envía T.

Ejemplo (combinada de dos columnas de la Fase 2, 7,2 × 4,0 m): rectangular h = 0,75 m, 21,6 m³; en T, alma de 1,20 m y
ala de 0,40 m, 14,54 m³, CONFORME.

## M4 · Análisis longitudinal de Winkler (opcional)

Decisiones M4-1 a M4-4 en `docs/analisis_m3_m4_seccion_T_y_winkler.md`. `engine/analysis/winkler_beam.py`;
`search.winkler.k_s_kNm3` en la API (unidades de peso unitario de la petición: fuerza por volumen). Sin declararlo,
cuerpo rígido como siempre y ningún congelado cambia.

- Viga de Euler-Bernoulli por elementos de Hermite (60 a 300) sobre resortes concentrados en los nudos,
  k_nudo = k_s·B·(longitud tributaria). Ec = 4700·√f'c (E.060 §8.5.2, ec. 8-3) e Ig de la sección bruta, rectangular
  o T (M4-2). Contacto unilateral iterado. Sistema en banda resuelto sin dependencias nuevas.
- Diseño longitudinal (M4-4): flexión y cortante con el diagrama de Winkler, por estática con sus reacciones; sin peso
  propio para el acero inferior y el cortante, y con el peso factorizado si despega, para el superior (como el rígido).
- Presión (M4-1): `contact_pressure_winkler`, con el peso y la s/c repartidos; rige la MAYOR de Winkler y del cuerpo
  rígido. Winkler es longitudinal: la excentricidad transversal la cubre la verificación rígida.
- §15.2.6 (M4-3): en la corrida, declarar Winkler responde la evaluación de rigidez (`strip_rigid_body` INFO).
- Pruebas: con EI muy grande reproduce el diagrama rígido; una viga larga con carga central reproduce Hetényi dentro
  del 1 % (con un peso repartido que la mantiene en contacto, porque Hetényi supone resortes que traccionan).
- La transversal sigue con el campo de contacto de siempre.
