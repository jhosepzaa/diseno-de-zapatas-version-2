# Fase 10 · Memoria de cálculo del proyecto · 2026-11-02

Plan: `docs/plan_integracion_interfaz_cima.md` §5, fase 10. Pedido del proyectista:
- una memoria con el formato y los datos de las memorias de cálculo de cimentaciones reales;
- verificar que no lleve datos de más;
- en las unidades que se definen al diseñar, y no en SI.

Tipo de tarea: implementación de informe, más la corrección de un defecto de unidades (§4). No
cambia el motor ni ningún resultado congelado.

## 1. El formato: de dónde sale

Se revisaron memorias y expedientes publicados: tesis peruanas de la PUCP y de otras
universidades, una memoria de cimentación de una nave industrial (España) y el contenido mínimo
de una memoria estructural de un organismo público (México). Muchos no se pudieron leer de forma
automática. La estructura que se repite en todos es la que se adoptó:

1. Generalidades: objeto, alcance y unidades.
2. Normas.
3. Materiales.
4. Parámetros del suelo, del estudio de mecánica de suelos.
5. Cargas.
6. Combinaciones.
7. Planta de cimentaciones.
8. Cuadro de cimentaciones (dimensiones y armado), la tabla que pasa a los planos.
9. Diseño de cada cimentación.
10. Verificaciones del conjunto.
11. Metrado.
12. Decisiones.
13. Conclusiones y firma.
14. Anexo con el cálculo detallado.

Las memorias peruanas trabajan en t, t·m y kg/cm². Ningún texto se copió: se tomó la estructura.

## 2. Solo lo que el programa usa

| Va | No va, y por qué |
|---|---|
| f'c, fy y peso del concreto; recubrimientos | Módulo de elasticidad: el motor no lo usa |
| qa (bruta o neta), γ, Df, y μ, c, FS, s/c y roca **solo si se declararon** | Clasificación SUCS, ensayos, capacidad última, asentamientos: el motor no los calcula. Se dice en el alcance |
| Zona, perfil, Z, S, TP y TL de E.030 (2026), que solo informan | Espectro y análisis sísmico: son de la estructura, no de la cimentación |
| Cargas por elemento y caso, con su origen (manual o ETABS, archivo y casos) | — |
| Las combinaciones que de verdad forma el programa (`standard_combination_set`), con sus factores | Combinaciones que el programa no usa |
| Por cimentación: alternativa, verificaciones (combinación gobernante, resultado, estado y referencia) y verificaciones de planta | — |
| Interferencias, aviso de E.030 art. 65.1, pendientes y TBD | — |
| «Ubicación» y «Profesional responsable / CIP», en blanco, para completar | Datos que el programa no tiene: no se inventan |

**Limpieza.** Las hipótesis del motor citan documentos internos del programa (`docs/….md`). En
la memoria se quitan, porque no dicen nada al lector ni son fuente normativa. Las referencias
normativas no se repiten («E.050 E.050 art. 26.2» pasó a «E.050 art. 26.2»).

**Estabilidad «No aplica».** El motor marca FS = 0 cuando la estabilidad no aplica, porque no hay
fuerza horizontal ni momento. En el cuadro se escribe «No aplica» y no un 0 que se leería como
falla.

## 3. Unidades

**Datos.** Van en la unidad en que los declaró el proyectista.

**Resultados.** Van en las unidades del proyecto, con `ReportUnits.resultado` y el registro
único (§9 bis).

**Áreas de acero.** En cm², como en obra; la traza las da en m².

**Sustitución numérica.** Conserva el SI. No es una preferencia: las ecuaciones de E.060 tienen
coeficientes calibrados en MPa y mm (0,33·√f'c). Escribirlas en kgf/cm² obligaría a cambiar
coeficientes de la norma. La memoria lo explica en «1.3 Unidades» y en el anexo.

**Las memorias individuales** (aislada, combinada, conectada) cambian igual:
- el resultado de cada entrada de la traza se escribe en las unidades elegidas: en la aislada,
  con el valor SI del motor al lado; en la combinada y la conectada, dentro de la celda de la
  verificación. Una columna más desbordaba el A4 de la conectada en 32 px, y lo detectó
  `ui/e2e/impresion.e2e.ts`;
- el rótulo de la sustitución dice «unidades SI de la norma».

Antes, el cuerpo de la memoria individual quedaba casi todo en kN y MPa.

## 4. Defecto corregido: valores por defecto con unidad

**Hallazgo.** Los contratos de la API tienen valores por defecto escritos en SI: 24 kN/m³ para el
concreto, pasos de búsqueda de 0,1 m, peralte mínimo y máximo de búsqueda, entre otros. Pero
cada número de una petición se lee en las unidades que la petición declara. En un proyecto en
planta en tonf/m³ que no declaraba el peso del concreto, el motor tomaba **24 tonf/m³**, diez veces
el real. En el diseño individual no pasaba, porque la pantalla envía siempre el valor.

**Corrección** (`api/proyecto_planta.py::con_defectos_en_unidades`). Antes de derivar las
peticiones, cada campo con unidad que el proyecto, una plantilla o un grupo no declaran recibe su
valor por defecto convertido a las unidades del proyecto. Es el mismo valor físico que el programa
quiso siempre. Reglas:
- lo declarado no se toca;
- las secciones de las columnas no entran, porque salen de los elementos;
- solo se crea un bloque intermedio que el contrato tiene como opcional, para que un bloque
  obligatorio que falta lo siga diciendo la validación.

**Prueba.** `test_el_mismo_proyecto_en_tonf_y_en_si_da_la_misma_cimentacion`: el mismo proyecto
en tonf y en SI da la misma alternativa, el mismo volumen y la misma huella. Desactivando la
corrección, cuatro pruebas fallan.

**En la API general (2026-11-03, aprobado por el proyectista).** El mismo defecto afectaba a
cualquier cliente que omitiera un campo con unidad en unidades que no son SI: una petición en cm
sin paso de búsqueda buscaba con pasos de 0,1 cm, y una en tonf/m³ sin peso del concreto tomaba
24 tonf/m³ (con el proyecto de prueba de esta sección, la aislada se quedaba sin ninguna
alternativa). Corrección:
- una sola implementación, `api.unit_fields.fill_unit_defaults`;
- la usa un validador previo (`mode="before"`) de las cuatro peticiones (`DesignRequest`,
  `CombinedDesignRequest`, `ConnectedDesignRequest`, `BeamDesignRequest`), con el mapa auditado
  `UNIT_FIELDS`, y la usa también `con_defectos_en_unidades`, que ya no tiene copia propia;
- recorre también las listas (la sección por defecto de cada columna de la combinada);
- un bloque que falta solo se crea si el contrato lo construye por defecto (`search` y `column`
  de la aislada); uno obligatorio que falta lo sigue diciendo la validación, y uno cuyo defecto
  es None sigue siendo None;
- sin `units`, o en SI, la petición pasa tal cual.

**Casos congelados.** Ninguno se movió, y no podía: los congelamientos del motor construyen sus
objetos directamente, sin pasar por la API. Las rutas de la sesión de planta (`/api/planta/*`) y
el agente validan con estos contratos (`planta/motor.py`), así que quedan cubiertos sin cambios.

Pruebas: `tests/test_api_defectos_en_unidades.py` (8). La misma aislada en tonf y en SI da la
misma zapata y el mismo peso propio; desactivando el validador, cuatro fallan.

## 5. En la pantalla

Pestaña 03 › Proyecto en planta › Cálculo › **«Memoria del proyecto»**. Abre la memoria en una
pestaña nueva, con el mismo mecanismo de las memorias individuales: la pestaña se abre en el clic,
y el error, si lo hay, se dice en las dos. Necesita el proyecto completo y al menos un grupo
aprobado. Se imprime a PDF con Ctrl+P.

## 6. Pruebas

| Suite | Qué cubre |
|---|---|
| `tests/test_memoria_proyecto.py` (9) | Secciones; datos tal como se declararon (tonf, kgf/cm²); presión de contacto y peso propio **convertidos a mano** de kPa y kN; cuadro de cimentaciones con las dimensiones y el acero del motor; sin referencias internas ni normas repetidas; estado de la planta; 422 sin datos o sin grupos aprobados; estabilidad «No aplica»; **tonf y SI dan la misma cimentación** |
| `tests/test_report_units.py` (+1) | Memoria individual en tonf: el resultado en kgf/cm² con el kPa del motor al lado, y la conversión hecha a mano |
| `ui/e2e/proyecto_planta.e2e.ts` (+1 paso) | «Memoria del proyecto» abre la memoria con cuadro, planta y estado |

## 7. Pendiente de la fase

- ~~Casos de proyecto congelados~~: **hechos** el 2026-11-03 con aprobación del proyectista, en
  `tests/freeze/baseline_proyecto.json` (`tests/freeze/test_freeze_proyecto.py`), sin tocar los
  existentes. Recorren la cadena entera por la API: crear los grupos, derivar sus peticiones,
  diseñar la planta. Congelan los números de la petición derivada, el volumen, el acero y las
  cotas de las piezas 3D (`numeros`), y la alternativa, su estado, la truncación y el estado del
  proyecto (`estados`):
  - `P1_dos_aisladas_tonf`: el proyecto de esta fase en tonf, sin el peso del concreto
    (queda congelado en 2,44732 tonf/m³, que es la corrección del §4). CONFORME;
  - `P2_tres_tipologias_si`: conectada de lindero (C1-C2), combinada (C3-C4) y aislada (C5) en
    un lote de 16 × 12 m. NO VERIFICADA por la conectada (TBD-C1 sin declarar).
  Rangos explícitos alrededor de la solución, ninguna contra un borde: el archivo tarda unos 10 s.
- **Armado de las franjas transversales de la combinada y de la viga de conexión en el cuadro:**
  hoy se remite al anexo; el motor los entrega en estructuras distintas.

## 8. Decisión A: la posición de la combinada en la planta (2026-11-03)

**Hallazgo**, al crear el caso congelado `P2_tres_tipologias_si`. El contrato de la combinada trae
`first_column_edge_distance_m = 0,25 m`: el borde inicial de la zapata a 0,25 m del EJE de la
primera columna. La pantalla de datos de grupo no lo muestra, de modo que en la planta toda
combinada salía con esa posición. La zapata no podía crecer hacia atrás de la primera columna y
crecía de lado: 2,60 × 7,25 m.

**Decisión del proyectista: A.** En la planta, si la plantilla o el grupo no declaran la posición,
vale None: el motor centra la resultante de la combinación permanente y recorta contra los
linderos, igual que en el diseño individual (CLAUDE.md §13). Una posición declarada se respeta.
La opción B (mantener 0,25 m y mostrar el campo) se descartó. Es heurística de búsqueda: cada
geometría se verifica con los mismos criterios normativos.

Implementación: `api.proyecto_planta._posicion_de_la_combinada`, en `con_defectos_en_unidades`,
antes de rellenar los valores por defecto (si no, el 0,25 m se escribiría convertido). Cubre la
creación de grupos, el diseño, el comparador, las candidatas y la memoria. Las rutas de la sesión
de planta y el agente derivan por su cuenta: pedido anotado en la coordinación.

**Diff por caso** de `baseline_proyecto.json`, regenerado de forma dirigida (solo ese archivo):

| Caso | Grupo | Antes | Después |
|---|---|---|---|
| `P2_tres_tipologias_si` | G2 combinada C3-C4 | 2,60 × 7,25 m, h 0,80 m, 15,08 m³, 1044 kg, CONFORME | 4,50 × 2,80 m, h 0,50 m, 6,30 m³, 390 kg, CONFORME |
| `P2_tres_tipologias_si` | G1 conectada, G3 aislada | — | sin cambios |
| `P1_dos_aisladas_tonf` | G1, G2 aisladas | — | sin cambios numéricos |

Con la búsqueda automática la combinada pasa de 16,6 m³ a 6,19 m³ (5,05 × 2,45 m). El rango
explícito del caso se recentró en la nueva solución, sin dejarla contra un borde. En la misma
regeneración el congelamiento añadió a `estados` las declaraciones de cada petición derivada
(modelo de análisis, ganchos, posición de la combinada…): son claves nuevas, ningún valor anterior
cambió. Los congelamientos del motor (`baseline.json`, `baseline_connected.json`) no se tocaron.

Prueba: `tests/test_proyecto_planta_pantalla.py::test_la_posicion_de_la_combinada_la_elige_el_programa_salvo_que_se_declare`;
quitando la regla, falla.
