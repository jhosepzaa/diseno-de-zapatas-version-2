# Preparación del enlace V3-e/f/g a planta · 2026-11-11

## Entrega de la parte B · 2026-11-12

La planta deriva una sola combinada C4 con 79, 84, 89 y 94 y seis ejes de conexión. Los ejes 1 y 2 atraviesan C4 con las filas 79–84 y 89–94 y distancia inicial de 2,65 m. Aportan cuatro vanos físicos. Los otros cuatro ejes aportan un vano cada uno. Las dos corridas, la combinada y los ocho vanos conforman once huellas.

El archivo importado conserva sus elementos, reacciones originales, suelo, materiales y lote. Su plantilla incorpora las conexiones aprobadas y una entrada identifica la transcripción de las decisiones del chat del motor. Las secciones preliminares proceden de las funciones V1 y L/7 del motor. Las declaraciones del proyectista se guardan separadas de las posiciones y cargas que se regeneran.

La reconstrucción de huellas usa el largo final y la posición entregados por el motor. Los vanos usan las caras y el ancho calculado de sus piezas. Las verificaciones C2 y el diseño por lotes reciben esas huellas. Los cruces L8 de los ejes 3–6 conservan sus pendientes. En ejes vía se rechazan peso EXPLÍCITO y depth_search.

La interfaz permite declarar los ganchos y rangos de C4, editar secciones y d, elegir el peso por eje y consultar las piezas, estados y trazas del resultado. Guardar y crear conservan las conexiones y las declaraciones. Crear deja el grupo pendiente. El agente conoce la derivación y conserva los permisos sobre datos del proyectista.

Se ejecutaron las siguientes validaciones locales.

- Regresión completa Python con congelamientos. 3338 aprobadas y 4 omitidas, en 807,38 s.
- Regresión final de planta, ETABS y agente después de los ajustes de compatibilidad. 384 aprobadas y 1 omitida.
- Vitest. 201 pruebas aprobadas en 35 archivos.
- Build con comprobación TypeScript y lint aprobados. Vite conserva su aviso sobre el tamaño de algunos chunks.
- Navegador contra API local con una copia del edificio y búsqueda limitada. Revisión, declaraciones, prueba, creación pendiente, aprobación manual, memoria, guardado y reapertura. Cero peticiones POST al agente.
- El recorrido final sobre el build de entrega pasó en 29,2 s. La captura de revisión quedó en ui/e2e/salida/doble-cuatro-revision.png. Se corrigieron la espera de lectura del archivo y un selector. Las interrupciones intermedias y la memoria disponible se registraron en coordinación.
- Suma independiente de las acciones originales de 56 nudos para CM/CV/SX/SY, con P, momentos globales y cortantes. La plantilla histórica de ocho conexiones sigue en la regresión.
- Caso pequeño del motor con geometría global trasladada. Se contrastaron a mano la combinada final, sus cuatro vanos y la invasión del borde lejano. Se comprobó interferencia de cada pieza con una huella ajena.
- Cuatro mutaciones en memoria detectadas por las pruebas. Omisión y duplicación de columna, desplazamiento de huella y supresión de vano.

El archivo del edificio conserva pendientes d, apoyo y peso propio de las vigas, recubrimiento superior y ganchos de C4. Las declaraciones de rigidez y anclajes siguen a cargo del proyectista. Los datos exclusivos de las pruebas están en sus fixtures. El barrido completo del edificio requiere completar las declaraciones.

Quedan dos pedidos a la sesión principal. La tabla compartida de pendientes debe reconocer rigid_body_premise como la premisa de rigidez declarable. La memoria conjunta debe usar b/h calculados cuando V2 modifica el peralte. El panel de planta ya muestra las dimensiones calculadas por vano. Ambos pedidos tienen evidencia en el registro de coordinación.

La descripción del plan original que sigue conserva el contexto anterior a esta entrega.

**Actualización parte A del agente:** main **e28006c** ya fue incorporado por merge
**b0f959e**. El paso 1 de recepción está hecho; la derivación, las huellas y el recorrido
del edificio que siguen abajo pertenecen a la parte B y continúan pendientes. La descripción
del corte 1adeb75 siguiente conserva el contexto en que se preparó este plan.

Estado: **plan de adaptación**, sin cambiar el proyecto ni ejecutar su diseño. Se ha leído
el commit del motor **0fc4e2e** y su documento `fase13_v3_combinada_lejana.md` §9. Al cerrar
esta ronda, la sesión principal publicó la entrega definitiva en **7eb5c6b**, con ajuste
**efc8f4c** y registro **037f143**. Se revisó ese ajuste: rótulos neutrales y rechazo 422
temprano de peso propio EXPLÍCITO y `depth_search` en ejes vía. La rama de planta mantiene
el corte **1adeb75**, sobre el que se validó la interfaz; todavía no incorpora esa entrega.

## Contrato recibido y decisiones ya aprobadas

Las columnas 79, 84, 89 y 94 forman una sola combinada interior, en vez de dos combinadas
solapadas. En los ejes 1 y 2 la conexión recorre corrida A → combinada → corrida E.
Se usan las posiciones reales de las columnas, sin desplazar ni duplicar reacciones.
Son decisiones V3-e A, V3-f A y V3-g A del proyectista, registradas por la sesión del motor.

El DTO añade `BeamTieInput.via_line`, `via_columns` y `via_distance_m`, además del
`far_lines` ya publicado. La petición describe un eje que atraviesa la combinada; el
resultado conserva sus **dos vanos físicos**. Por ello la interfaz no debe confundir
«cantidad de ejes» con «cantidad de vigas/vanos» ni duplicar sus cargas o metrados.

En un eje de tres huellas el commit **rechaza** el peso propio EXPLÍCITO y la búsqueda
de peralte V2. La existencia de V2 para otras conexiones no lo habilita aquí. No se cambia
la declaración de peso propio del proyectista para sortear ese rechazo.

## Cambios que corresponderán a planta

1. **Recepción:** incorporar por commit la entrega definitiva del motor y sus pruebas;
   no copiar archivos sin confirmar de la otra copia de trabajo. Actualizar coordinación,
   disponibilidad del agente y estado del proyecto distinguiendo ensayo e importación real.
2. **Miembros y cargas:** ampliar `planta/doble_lindero.py` para reunir las columnas de
   `far_lines`, y reconstruir cada nudo original una sola vez. Una columna que aparece como
   extremo de un eje no se suma de nuevo como carga independiente. Mantener la comprobación
   independiente de resultantes globales CM/CV/SX/SY y las declaraciones por elemento.
3. **Conexiones:** derivar `via_columns` y `via_distance_m` de los centros reales del
   proyecto. Validar pertenencia, sentido, alineación y unicidad. No trasladar un apoyo
   a un eje por proximidad ni reconstruir el diagrama del motor en planta.
4. **Geometría:** usar el largo FINAL y `start_to_first_column_m` de la alternativa, no
   el largo de centrado inicial. Reconstruir las huellas con el layout/constructores del
   motor recibido. Confirmar también la referencia transversal. Si la salida no permite
   situar sin ambigüedad una pieza, solicitar el campo a la sesión del motor.
5. **Contención e interferencias:** comprobar corrida A, corrida E, combinada interior
   y cada vano físico contra el lote. Mantener los cruces L8 y la interacción con los demás
   grupos. La poda antigua de las zapatas concéntricas 79/84 no se aplica a una combinada
   como si siguieran siendo dos aisladas. Que el ensayo resistente salga CONFORME no
   demuestra contención ni conformidad de toda la planta.
6. **Secciones de vigas:** usar la función V1 publicada por el motor, con la luz que
   corresponda al layout definido; no aproximarla por cuenta propia. Separar los ejes
   donde el motor admite V2 de los ejes vía donde exige sección fija. Recubrimiento,
   estribo, d, peso, ganchos y declaraciones pendientes no proceden del ensayo de Claude.
7. **Presentación y persistencia:** mostrar la combinada y ambos vanos con sus nombres,
   estados, trazas y metrados originales. Las plantillas guardan decisiones y conexiones;
   posiciones/cargas derivadas se regeneran. Crear sigue dejando el grupo pendiente.
   Guardar/reabrir y actualizar elementos no deben perder ni duplicar componentes.

## Validación necesaria antes de dar el caso por enlazado

- DTO y archivo v2: ida/vuelta, unidades, peticiones obsoletas y edición de declaraciones.
- Reconstrucción independiente de las resultantes de los nudos y cargas originales.
- Una prueba pequeña del motor con tres huellas y dos vanos, con geometría global
  trasladada, para contrastar huellas y estados sin un barrido de 35 minutos.
- Contención del rectángulo final alargado; ninguna superposición se silencia por ser
  una alternativa aceptada por el motor. Conservación de los cruces y pendientes reales.
- Rechazo explícito de peso propio EXPLÍCITO/depth_search donde el motor no los admite.
- Mutaciones deliberadas de omisión/duplicación de columna, ubicación de huella y vano.
- Recorrido de navegador: revisar, declarar, crear pendiente, aprobar, probar, consultar
  memoria, guardar y reabrir. Sin llamadas a Anthropic para validar herramientas manuales.
- Regresión y congelamientos sin regenerarlos. Coordinar las baterías completas para
  no ejecutarlas a la vez en la laptop.

## Lo que este plan no adopta

Los 12 aceptados, 51,9 m³ y DL-001 CONFORME son resultados del **ensayo del motor** con
sus supuestos, descritos en 0fc4e2e. No son resultados calculados del archivo importado
de esta rama. Tampoco se heredan sus secciones, ganchos, L9 o rigideces. La torsión por
encima del umbral conserva TBD-C17 y su diseño sigue aplazado.
