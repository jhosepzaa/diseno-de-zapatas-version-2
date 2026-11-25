# Proceso de «Proponer toda la cimentación» (estado al 2026-11-25)

Qué hace el programa, paso a paso, desde que el proyectista pulsa el botón hasta que aplica la propuesta. Describe el
código vigente (`main`, commit `24eae17`); cada paso nombra el archivo y la función que lo hacen.

**En una frase:** la planta arma la cimentación con **reglas fijas del programa** (no con la API de Anthropic), el
**motor** busca las dimensiones y verifica cada pieza con E.060, E.050 y E.030, y el **proyectista** revisa, declara y
aprueba. Nada de lo propuesto queda aprobado solo.

---

## 0. Mapa general

```text
Pantalla (ProponerTodo.tsx)
  │  POST /api/planta/proponer-todo/tareas   (tarea en segundo plano, una a la vez)
  │  GET  …/tareas/{id}  cada 1 s            (etapa, elementos cubiertos / total)
  ▼
api/planta_total.py ──► planta/total.py :: proponer(proyecto)
                          │
   1. Preparar el proyecto (unidades, peticiones)               preparar()
   2. Fuentes de carga y filtros previos                        fuentes(), filtros
   3. Grupos que ya existen (se conservan)                      regla EXISTENTE
   4. T5 · sistemas de zapatas y vigas                          grupo_zapatas.sistemas() + resolver_t5()
        4a. reglas de topología (D13-1, R-A, R-M, R-L/E1, R-T, núcleo)
        4b. fila exterior: centrada o al ras del lote
        4c. motor: búsqueda del sistema (size_footing_group)
        4d. AC-7: fusión de vigas cortas (solución A si colapsa)
        4e. segundo intento con despegue en resistencia
   5. Reserva de líneas de muro y de doble lindero              corrida.lineas(), _doble()
   6. T1 · aisladas de las columnas interiores                  evaluar('aislada')
   7. R1 · combinadas por vecindad, comparadas por volumen      candidatas.listar()
   8. T3 · doble lindero                                        evaluar('doble_lindero')
   9. T4 · corridas armadas bajo muros interiores               evaluar('corrida')
  10. Lo que queda: «sin propuesta», con su causa
  11. Interferencias entre grupos                               verificaciones.interferencia()
  12. Estado global, resumen, avisos y traza de cobertura
                          │
                          ▼
  Propuesta (no escribe el proyecto)  ──►  «Aplicar como grupos pendientes»
                                            POST …/proponer-todo/aplicar  → total.aplicar()
```

Cada vez que una regla necesita un diseño, llama a **`planta/evaluacion.py :: evaluar`**, que es el mismo paso para
todas las tipologías (§3).

---

## 1. Lo que hace la pantalla

`ui/src/agente/ProponerTodo.tsx`, en «03 Cimentaciones».

1. El botón **Proponer toda la cimentación** abre el diálogo y lanza el cálculo.
2. A la izquierda, cuatro **declaraciones del proyectista** (plantilla `grupo_zapatas`). Sin marcar, la propuesta se
   calcula igual y esas verificaciones quedan NO VERIFICADAS. Al cambiar una, se calcula de nuevo.

   | Declaración | Clave | Qué responde |
   |---|---|---|
   | Rigidez de las vigas evaluada | `stiffness_declared` | E.060 §15.2.6: la premisa de cuerpo rígido |
   | Punzonamiento con columna en tracción | `tension_punching_declared` | L9: el programa no lo calcula |
   | Despegue parcial en resistencia | `factored_uplift_declared` | E10: contacto total en servicio, despegue parcial en las factorizadas |
   | Supuestos constructivos | `supuestos_confirmados` | Vigas sin apoyo en el suelo, ganchos de 90°, recubrimiento superior de 50 mm |

3. También ofrece «Preparar muros y apoyos de una importación EDB» (marca muros de albañilería y apoyos sin elemento,
   como la escalera).
4. Mientras calcula, muestra la etapa y «N / M elementos cubiertos». El cálculo puede tardar varios minutos (el
   sistema de zapatas y vigas es lo más lento). «Descartar» detiene la tarea entre dos evaluaciones.
5. Al terminar muestra: el rótulo global, los avisos, el resumen (grupos, concreto, acero, huellas, vigas), cada grupo
   con sus tablas de zapatas, vigas y planilla de acero, sus supuestos y pendientes, la lista **Sin propuesta** con su
   motivo y el plano con las huellas coloreadas por estado.
6. **Aplicar como grupos pendientes** solo se habilita si el proyecto no cambió desde el cálculo.

### API

`api/planta_total.py`:

| Ruta | Qué hace |
|---|---|
| `POST /api/planta/proponer-todo/tareas` | Valida el proyecto, crea la tarea y la encola. Un solo hilo de trabajo: las evaluaciones del motor son secuenciales |
| `GET  /api/planta/proponer-todo/tareas/{id}` | Estado (`en_cola`, `calculando`, `completa`, `error`, `cancelada`), etapa y avance |
| `DELETE /api/planta/proponer-todo/tareas/{id}` | Marca la cancelación; se detiene en la próxima evaluación |
| `POST /api/planta/proponer-todo` | La misma propuesta, sin tarea (síncrona) |
| `POST /api/planta/proponer-todo/aplicar` | Exige `aceptar = true` y la propuesta guardada en el servidor (se guardan las 16 últimas) |

---

## 2. `proponer()` paso a paso

Archivo: `planta/total.py`.

### Paso 1 · Preparar el proyecto (`preparar`)

- Completa los valores por defecto **en las unidades del proyecto** (`api.proyecto_planta.con_defectos_en_unidades`).
- Regenera las peticiones guardadas en esas unidades (`unidades.regenerar_peticiones`) y abre el modelo
  (`modelo.abrir`).
- Todo lo que sigue trabaja sobre una copia: la propuesta **no escribe** el proyecto.

### Paso 2 · Fuentes de carga y filtros previos

- **`fuentes`**: cada apoyo físico de ETABS (archivo EDB o F2K y nombre del apoyo) debe pertenecer a **un solo**
  elemento. Si dos elementos reclaman el mismo apoyo, ambos quedan **sin propuesta** («Revise su pertenencia») y el
  estado global será FAIL. Así no se cuenta dos veces una reacción.
- Quedan sin propuesta, con su regla:
  - `DATOS`: apoyo duplicado, o elemento **sin cargas**;
  - `ALCANCE`: placa irregular (L, T…), fuera de alcance por decisión del proyectista.

### Paso 3 · Grupos que ya existen (regla `EXISTENTE`)

Los grupos que el proyectista ya tiene en el proyecto (salvo los **rechazados**) se conservan y se vuelven a evaluar
con su misma petición y su alternativa elegida. El botón no los reemplaza. Si un grupo contiene un miembro con datos
pendientes, queda sin propuesta.

### Paso 4 · T5, sistemas de zapatas unidas por vigas (E7 a E13, AC-7)

Es el corazón de la propuesta para edificios con lindero, muros o columnas en tracción. Archivos:
`planta/grupo_zapatas.py` (topología) y `engine/foundation/footing_group.py` (cálculo).

#### 4a. Topología: `grupo_zapatas.sistemas(proyecto)`

Trabaja con los elementos libres (no ocupados por el paso 3 ni descartados en el paso 2). Reglas de **propuesta**,
declaradas, no normativas:

| Paso | Regla | Qué hace |
|---|---|---|
| Nodos | — | Cada **columna** (y cada placa que no sea muro) es un nodo con su zapata. Un elemento girado un ángulo que no sea 0°/90°/180° queda fuera (el grupo modela elementos alineados con los ejes) |
| Muros | — | Un `muro` de albañilería, o una **placa esbelta** (largo ≥ 4 × espesor) que llega a una columna por cada extremo (a menos de 0,10 m de su sección), se trata como muro. Una placa suelta es una columna alargada (P12-1) |
| Zapata bajo muro | **D13-1** | Una línea de muro de **un solo paño** con columna en cada extremo forma una sola pieza: una zapata bajo el muro y sus dos columnas |
| Muro sin columna en un extremo | — | Queda fuera: necesitaría un cimiento corrido propio, que este botón aún no enlaza |
| Apoyo sin sección | **R-A** | La escalera u otro apoyo descansa en una viga entre sus dos columnas vecinas en línea (si están a ≤ 7,5 m entre ellas) |
| Muro de varios paños | **R-M** | Cada paño descansa en una viga entre las columnas de sus extremos (carga uniforme) |
| Lindero | **R-L** | Cada columna al ras de un lado del lote lleva una viga perpendicular a ese lado hacia la siguiente columna de su línea (en línea: ejes a ≤ 0,06 m; distancia ≤ 7,5 m) |
| Eje entero | **E1** | Si esa línea llega a otra columna al ras del lado opuesto, se une el eje completo (hasta 40 m), para que el par del sismo lo resista todo el ancho |
| Fila exterior | **R-L** (2026-11-19) | La columna cuya cara está en el contorno del edificio, con terreno libre hasta el lote, también lleva la viga de R-L, **solo si su zapata ya está en un sistema** por otra regla |
| Tracción | **R-T** | Una columna que el sismo pone en tracción (0,9·CM − \|S\| < 0) se une a sus vecinas en línea, a los dos lados y en las dos direcciones |
| Núcleo | decisión A (2026-11-17) | Dos zapatas bajo muro que las reglas unirían por **dos pares de columnas distintos** se funden en una sola zapata combinada bajo todo el núcleo (la caja de sus muros y columnas) |
| Una viga por par | — | Entre dos zapatas queda una sola viga, la primera según la prioridad de las reglas |
| Rígida o de carga | — | Una viga que solo existe para cargar (R-M, R-A) trabaja **simplemente apoyada**; si además la pide el lindero o la tracción, es **rígida** (de conexión) |
| Sistemas | — | Las zapatas unidas por vigas forman componentes conexos; cada uno es un **sistema**. Una zapata bajo muro sin vigas hacia otra queda fuera |

Lo que las reglas dejan fuera pasa a las reglas siguientes (T1, R1, T3, T4).

#### 4b. La petición del sistema: `base_de_sistema` y `derivar`

Para cada sistema se arma la petición de `/api/design-footing-group`:

- **Zapatas:** posición, sección del elemento (la de la pieza bajo muro o la caja del núcleo), bordes del lote,
  ganchos, barra vertical y cargas por caso (CM, CV, SX, SY…).
- **Combinaciones:** `combination_set = "E060_E030"`. El programa forma las de servicio (CM + CV, CM + CV ± S, CM ± S)
  y las factorizadas de §9.2 (9-1, 9-4, 9-5), con la reducción del sismo al 80 % para el suelo (E.030 art. 29).
- **Vigas:** sección de partida **0,25 × 0,50 m** (supuesto), d con recubrimiento 75 mm, estribo de 3/8" y barra de
  5/8"; sin apoyo en el suelo; peso propio EXPLÍCITO con el fondo en la base común. Rigidez: `NO_EVALUADA` salvo que
  el proyectista la declare.
- **Cargas sobre vigas o zapatas:** muros, apoyos sin sección y, en un núcleo, el muro principal como carga en su
  posición real.
- **Sistema sismorresistente por dirección** (`terreno.sistema_x/_y`): decide si las vigas rígidas siguen §21.4 o §21.5
  (§21.12.3.3). Sin declararlo, eso queda NO VERIFICADO.
- **Lote** (para que las zapatas no salgan de él) y **recubrimiento superior** de 50 mm (supuesto).
- **Búsqueda** (valores de la planta, editables en la plantilla):

  | Parámetro | Valor |
  |---|---|
  | Lado de zapata | 0,80 a 4,00 m, paso 0,10 m |
  | Peralte de zapata | 0,50 a 1,20 m, paso 0,10 m |
  | Iteraciones máximas | 600 |
  | Vigas que crecen | sí: peralte hasta 1,20 m (paso 0,10), ancho hasta 0,60 m (paso 0,05) |
  | Poda | sí, hasta 260 resoluciones |

Cada supuesto queda en la traza rotulado **SUPUESTO** (`grupo_zapatas.trazas`).

#### 4c. Fila exterior: dos posiciones

Si el sistema tiene zapatas en la fila exterior que no toca el lote (`con_fila_exterior`), se resuelve dos veces: con
esas zapatas **centradas** en su columna y **al ras del lote** con la columna retirada (`clearance`). Queda la de menor
volumen de concreto (`elegir_posicion`, criterio único de orden) y se informa la comparación.

#### 4d. El motor resuelve el sistema: `size_footing_group`

`engine/foundation/footing_group.py`. Cada **resolución** (`solve_footing_group`) hace:

1. **Estática de la parrilla** (`group_statics` → `footing_grid.solve_footing_grid`): zapatas rígidas sobre suelo de
   módulo uniforme (k_s se cancela), vigas rígidas a flexión y **sin torsión** (E4, E7). Da el plano de presión bajo
   cada zapata en cada combinación. Si alguna zapata **despega** en servicio (o en resistencia sin la declaración E10),
   la resolución se rechaza (`GroupUplift`).
2. **Carga corregida** de cada zapata: la que, con su peso, reproduce bajo ella el plano de presión de la parrilla
   (P = R − W, y sus momentos).
3. **Cada zapata se diseña con el motor de la aislada** (`evaluate_candidate`): presiones, punzonamiento, cortante,
   flexión, acero, anclaje, desarrollo, acero superior. Con viga en una dirección, la viga toma esa flexión (**E8**) y
   la estabilidad la restringe el suelo (**E9**, INFO). En un núcleo, además, los planos entre los muros
   (`inner_planes`, TBD-C18).
4. **Cada viga** se diseña con el momento de la parrilla en su vano libre, la flexión local de lo que carga (**E13**) y
   su peso. Después se detalla (`beam_detailing`): barras de 5/8", 3/4" o 1" en una o dos capas, cortante por
   capacidad y estribos por zonas según §21.4 o §21.5, y anclaje en la zapata.

La **búsqueda**:

1. **Geometría inicial:** área = P de servicio / q_adm, cuadrada si el elemento cabe, alargada si el elemento es largo,
   con peralte mínimo. Si dos zapatas de partida chocan, se achica la que tiene más área de sobra.
2. **Bucle** (hasta 600 iteraciones), en cada una se resuelve el sistema completo:
   - **Despega:** la zapata que despega se corrige según la dirección del giro. Sin viga en esa dirección, crece en esa
     dirección o en peralte. Con viga, crecen las demás zapatas de su línea y ella gana peralte. Si no hay cambio
     posible, crecen las vecinas, luego las demás y al final el peralte.
   - **Falla una zapata:** según lo que falla, crece en planta (presión, sección de punzonamiento que no cabe), en
     peralte (verificaciones que gobierna el peralte) o en la dirección libre si es desarrollo de barras. Si choca con
     una vecina que no falla, la vecina **cede** un paso.
   - **Falla una viga:** crece en ancho si falla su dimensión mínima, si no en peralte, y al final en ancho.
   - **Nada falla:** se pasa a la poda.
   - **No queda nada que crecer:** termina sin solución, con el motivo (topes alcanzados, viga que no cumple ni con
     la sección máxima, desarrollo que no alcanza contra el borde…).
3. **Poda:** reduce cada zapata (de mayor a menor, primero en planta y luego en peralte) y cada viga, un paso cada vez,
   mientras nada despegue, nada falle y el estado global no empeore. Quita lo que el recorrido de la búsqueda infló.

El motor entrega **una** geometría (`SISTEMA-1`) con su estado, volumen, acero (planilla completa) y traza.

#### 4e. AC-7: vigas demasiado cortas (`con_fusion`)

Con el sistema sismorresistente declarado, una viga **rígida** con vano libre **ℓn < 4h** en una dirección de §21.4 o
§21.5 no puede ser un elemento de esas secciones (§21.5.1.2). Entonces (`vigas_cortas` → `fundir`):

- las dos zapatas de cada viga corta se **funden** en una zapata combinada (la caja que envuelve sus elementos; cada
  elemento llega como carga en su posición real);
- la viga desaparece y lo que cargaba pasa a la zapata;
- se vuelve a resolver, hasta **4 rondas**.

**Solución A (2026-11-24):** si fundir dejaría el sistema con **una sola zapata o sin vigas**, no se funde. Se entrega
el sistema con las vigas cortas **NO VERIFICADAS**, sin la exigencia de §21.12.3.3 (que no les corresponde), con la
entrada `ac7_platea` (cuántas vigas son cortas y qué parte del lote cubren las zapatas) y la nota de que conviene
evaluar una **platea**, que el programa todavía no modela (`docs/propuesta_platea_solucion_b.md`).

#### 4f. Segundo intento con despegue en resistencia (`resolver_t5`)

Si el sistema no tiene solución con el criterio estricto (contacto total en todas las combinaciones) y el proyectista
no declaró E10, se prueba otra vez exigiendo contacto total solo en servicio y admitiendo despegue parcial en las
factorizadas. Si así hay solución, se propone **NO VERIFICADA** hasta que el proyectista marque esa declaración.

#### 4g. Resultado del sistema

- **Con solución** (no FAIL): se guarda como grupo `T5`, con la geometría hallada **fijada** en la petición
  (`fijar_geometria`): evaluar el grupo después es verificar esa geometría, no buscar otra.
- **Sin solución:** se anota la causa y sus miembros quedan libres para las reglas siguientes. Si al final ninguna los
  cubre, aparecen en «Sin propuesta» con la causa real del sistema (regla `T5`).

### Paso 5 · Reserva de muros y doble lindero

- **`corrida.lineas`**: las líneas de muro que quedan (las que T5 no tomó).
- **`_doble`**: pares de líneas de lindero opuestas en el mismo eje (o la plantilla `doble_lindero` declarada), con una
  viga por cada par de columnas alineadas.

Esos elementos se reservan: no reciben aislada.

### Paso 6 · T1, aisladas de las columnas interiores

Cada columna o placa libre que **no toca un lindero** se evalúa como zapata **aislada**. Se toma la primera alternativa
del motor que cabe en el lote y no pisa otro elemento (§3).

### Paso 7 · R1, combinadas por vecindad

`planta/candidatas.py :: listar`, con las aisladas del paso 6. Si las primeras aisladas de dos columnas **se
superponen** o quedan a menos de la **holgura mínima** (la declarada; si no, 0,10 m, criterio del programa), se propone
una **combinada** con ese vecino.

Para cada candidata:
1. se evalúa la combinada;
2. se compara con las dos aisladas si las aisladas no fallan entre sí, por el criterio único de orden (menor volumen
   de concreto, luego menor masa de acero);
3. si gana la combinada, entra en la lista.

Las combinadas ganadoras se guardan en orden de volumen, sin repetir miembros (regla `R1`). La búsqueda **no es
exhaustiva**: compara parejas y elige en secuencia, y así se avisa.

### Paso 8 · Guardar las aisladas restantes (T1)

Cada columna interior que R1 no tomó queda con su aislada. Si el motor no dio ninguna admisible, queda sin propuesta
con el motivo.

### Paso 9 · T3, doble lindero

Cada par de líneas del paso 5 se evalúa como **doble lindero** (corridas armadas en los dos linderos unidas por vigas,
`planta/doble_lindero.py`). Antes del motor hay una poda geométrica: si la zapata concéntrica mínima ya sale del lote,
no se llama al motor.

### Paso 10 · T4, corridas bajo muros interiores

Cada línea de muro restante:
- si toca un lindero sin doble lindero representable → sin propuesta (`T3`);
- si tiene un error de datos (falta el archivo de nudos, varias líneas…) → sin propuesta (`T4`);
- si no, se evalúa como **corrida armada** con sus nudos originales, una sola vez (regla `T4`). Si ninguna corrida
  sobrevive por L ≤ 10B, el motor verifica el mismo modelo como combinada bajo el muro (M2) y lo rotula.

### Paso 11 · Lo que queda: «sin propuesta»

Cada elemento que ninguna regla cubrió recibe un motivo explícito, en estado NO VERIFICADO:
- el del sistema T5 que no tuvo solución, si era el caso;
- «Apoyo sin sección: requiere una agrupación combinada declarada», para la escalera suelta;
- si no, «No existe una agrupación representable con los datos y las tipologías disponibles».

### Paso 12 · Interferencias entre grupos

Para cada par de grupos con huellas: `verificaciones.interferencia` comprueba que no se superpongan y que respeten la
holgura mínima. El estado de cada grupo pasa al peor entre el suyo y el de la interferencia, y se añade a su traza y a
sus pendientes.

### Paso 13 · Estado global, resumen y avisos

- **Estado global:** el peor de los grupos; NO VERIFICADO si hay TBD abiertos, elementos sin propuesta, apoyos de
  ETABS sin elemento o un EDB sin preparar; FAIL si hay apoyos duplicados. El rótulo sale del vocabulario único
  (CONFORME, ACEPTADA CON OBSERVACIONES, NO VERIFICADA, RECHAZADA).
- **Resumen:** «completo» solo si todos los elementos están cubiertos y todo grupo tiene alternativa. Entonces da el
  volumen de concreto y la masa de acero totales; si no, cantidades **parciales**. También cuenta huellas por
  tipología y vigas.
- **Avisos:**
  - que son reglas del programa y requieren aprobación;
  - las notas de T5 (fusiones AC-7, fila exterior, despegue, sistemas sin solución);
  - que R1 no es exhaustiva;
  - EDB sin preparar;
  - **balance sísmico**: si las cargas verticales de SX o SY no suman casi cero (más del 1 % de la CM), probablemente
    falta un apoyo de ETABS, como la escalera;
  - umbrales faltantes de las candidatas;
  - el aviso de **E.030 art. 65.1** (solo informa).
- **Trazas de cobertura:** cada elemento aparece **una sola vez**, en un grupo o en «sin propuesta». Si no se cumple,
  la propuesta se aborta con error. Otra entrada verifica que cada fuente de carga tenga un único dueño.
- **Identidad:** `revision_proyecto` (firma del proyecto) e `id` de la propuesta.

---

## 3. Cómo se evalúa cada grupo: `planta/evaluacion.py :: evaluar`

Es el mismo procedimiento para aislada, combinada, corrida, conectada, doble lindero y sistema de zapatas:

1. **Petición efectiva** (`derivacion.peticion_efectiva`): lo que es del grupo (búsqueda, ganchos, viga,
   declaraciones) más lo derivado de los elementos (sección, posición, cargas), del proyecto (suelo, materiales,
   unidades) y del lote (linderos). Lo que falta **no se completa**: se informa. Excepciones aprobadas y rotuladas
   SUPUESTO: barra vertical de 1/2" con gancho, gancho de 90° en la parrilla inferior (M5).
2. **Validación** (`motor.validar_peticion`): el contrato de la API. Si falta algo, el grupo queda con
   `datos_faltantes`. En el sistema de zapatas, si llegan menos de dos zapatas o ninguna viga, el mensaje es el de la
   platea.
3. **Motor** (`motor.disenar`): el endpoint de cada tipología, sin modificarlo. Devuelve las alternativas **aceptadas**
   en el orden del motor (menor volumen de concreto).
4. **Contención en planta** (C2): se elige la **primera** aceptada cuya huella cabe en el lote y no pisa la sección de
   otro elemento (las vigas del sistema no cuentan como pisada; sus cruces los marca el motor, L8). Si no es la
   primera del motor, se dice cuántas se saltaron y por qué.
5. **Estado** = el peor entre el del motor y los de planta. Sin alternativa elegida: FAIL si el motor no aceptó nada o
   nada cabe; sin estado si no se pudo diseñar.

---

## 4. Aplicar la propuesta: `total.aplicar`

1. Comprueba que la **firma** del proyecto sea la misma que al calcular; si cambió, la propuesta está obsoleta.
2. Añade cada grupo nuevo como `G1`, `G2`… con su tipología, miembros, petición y alternativa, y
   **aprobación = pendiente**. Guarda el origen: regla y justificación.
3. Los grupos existentes no se tocan.
4. Registra la acción en el historial del proyecto (`aplicar_cimentacion_total`), con el rótulo, los grupos y los
   elementos sin propuesta.

Desde ahí, cada grupo se revisa, se declara y se aprueba en su tarjeta.

---

## 5. Orden de prioridad de las reglas

```text
EXISTENTE  →  T5 (sistemas)  →  [reserva de muros y doble lindero]  →  R1 (combinadas que ganan)
           →  T1 (aisladas)  →  T3 (doble lindero)  →  T4 (corridas)  →  sin propuesta
```

Un elemento tomado por una regla no lo toma otra. Si la propuesta intentara asignar un elemento a dos grupos, se
detiene con error.

---

## 6. Qué decide el proyectista y qué no supone el programa

| No lo supone el programa | Dónde se declara |
|---|---|
| Rigidez de las vigas (E.060 §15.2.6) | Declaración del diálogo |
| Punzonamiento con columna en tracción (L9) | Declaración del diálogo |
| Despegue parcial en resistencia (E10) | Declaración del diálogo |
| Sistema sismorresistente por dirección (§21.12.3.3) | Terreno: sistema en X y en Y |
| μ, FS, k_s y datos del EMS | Terreno y suelo |
| Grado del acero, armado declarado | Proyecto o plantilla |

| Lo supone y lo rotula SUPUESTO (autorizado) | Valor |
|---|---|
| Sección de partida de las vigas | 0,25 × 0,50 m (la búsqueda la hace crecer) |
| Vigas sin apoyo en el suelo, peso propio explícito | — |
| Ganchos de las parrillas | 90° |
| Recubrimiento superior | 50 mm |
| Barra vertical sin dato | 1/2" con gancho |

---

## 7. Límites conocidos

- **Platea:** si todas las vigas resultan cortas, el sistema se entrega NO VERIFICADO (solución A). La losa de
  cimentación está planteada, no implementada (`docs/propuesta_platea_solucion_b.md`).
- **Fusión parcial que despega** (por ejemplo, muros estructurales en X y albañilería en Y): el sistema queda sin
  solución y sus elementos caen a las aisladas o a «sin propuesta». Pendiente de decisión.
- **Muro sin columna en un extremo:** necesitaría un cimiento corrido propio que este botón aún no enlaza.
- **Elementos girados** (ángulos que no son múltiplos de 90°), placas en L o T: fuera de alcance.
- **R1 no es exhaustiva:** compara parejas y elige en secuencia.
- **Tiempo:** el sistema de zapatas y vigas resuelve la parrilla completa en cada iteración y en cada paso de la poda.
  En el edificio de 4 niveles importado, la propuesta completa usa unos 8 minutos de CPU
  (`docs/optimizacion_rendimiento_2026_11_23.md`).

## 8. Documentos de referencia

- Reglas T5 y decisiones E1 a E13: `docs/fase14_cimentacion_como_sesion17.md`.
- Acero del sistema (AC-1 a AC-7): `docs/fase15_acero_sistema_zapatas.md`.
- Criterios para el agente: `docs/criterios_diseno_para_agente.md`.
- Platea (solución B): `docs/propuesta_platea_solucion_b.md`.
