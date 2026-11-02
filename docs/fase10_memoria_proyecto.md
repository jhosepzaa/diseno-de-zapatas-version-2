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

**Pendiente**, anotado en la coordinación:
- las rutas de la sesión de planta (`/api/planta/disenar`, `/comparar`, `/candidatas`) y el agente
  derivan las peticiones sin esta corrección: hay que aplicarla allí;
- en la API, el mismo valor por defecto afecta a cualquier cliente que omita el campo con
  unidades que no son SI. Corregirlo en el contrato (que el valor por defecto se lea siempre en
  SI) puede mover resultados congelados, y necesita la decisión del proyectista (§3, §11).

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

- **Casos de proyecto congelados.** El plan pide casos nuevos en el congelamiento, sin tocar los
  existentes. Crear un baseline nuevo sigue el proceso del §11 y necesita la aprobación del
  proyectista. Propuesta: el proyecto de prueba de esta fase (dos aisladas) y uno con combinada y
  conectada, congelando estado, alternativa, volumen, acero y huellas de cada grupo.
- **Armado de las franjas transversales de la combinada y de la viga de conexión en el cuadro:**
  hoy se remite al anexo; el motor los entrega en estructuras distintas.
