# C2 · Herramientas de planta, sin IA · 2026-10-29

Encargo: `docs/encargo_codex_agente.md` §4, C2. Decisiones aplicadas: DI-1, DI-3, DI-4, DI-5,
DI-6 y DI-11 (`docs/fase1_decisiones_interfaz_cima.md`), y las tres notas de la revisión de C0
(`docs/coordinacion_claude_codex_agente.md`).

Tipo de tarea: **implementación**. No toca `engine/`, ni un contrato existente de `api/`, ni
`tests/freeze/`. No cambia ningún número del motor: la planta llama a los endpoints de hoy y
añade verificaciones de **proyecto**, que no existían.

## 1. Qué hay

| Pieza | Archivo | Qué hace |
|---|---|---|
| Petición derivada | `planta/derivacion.py` | Lo que la petición de un grupo TIENE que decir de sus elementos (sección, posición relativa, cargas por tipo) y del lote (linderos). El proyecto da 422 si la petición guardada no casa; `peticion_efectiva` escribe lo derivado encima |
| Huellas | `planta/huellas.py` | La huella de cada pieza (zapata, zapatas de la conectada y viga) en coordenadas del proyecto, en SI, desde la geometría que entrega el motor |
| Verificaciones de proyecto | `planta/verificaciones.py` | Contención en el lote (DI-5), interferencia entre grupos (DI-11) y huella sobre la sección de un elemento ajeno, con su `CalculationTraceEntry` (scope «proyecto») |
| Motor | `planta/motor.py` | Llama a `/api/design`, `/api/design-combined` y `/api/design-connected` (importados) y devuelve sus aceptadas en el orden del motor |
| Evaluación | `planta/evaluacion.py` | Petición efectiva → motor → primera aceptada, en el orden del motor, que cabe en el lote y no pisa otra sección |
| Comparador y lotes | `planta/comparador.py` | Opciones de agrupación con sus totales y su estado; diseño por lotes de los grupos aprobados; estado del proyecto; aviso de E.030 art. 65.1 |
| Candidatas | `planta/candidatas.py` | Reglas R1, R2 y R3 (DI-4). Solo proponen |
| Unidades | `planta/unidades.py` | Proyecto v2 entero en otras unidades, y regeneración de las peticiones tras editar elementos |
| Rutas | `api/planta_proyecto.py` | `/api/planta/proyecto/{abrir,regenerar,unidades}`, `/lote`, `/comparar`, `/disenar`, `/candidatas` |

## 2. Una sola fuente de verdad (nota 1 de la revisión de C0)

- Elementos → sección, posición relativa y cargas por tipo.
- Proyecto → suelo, materiales y unidades.
- Lote → linderos (`site_limits`, y `anchor.face_clearance_m` en la conectada).
- Petición del grupo → solo lo que es del grupo: búsqueda, ganchos, viga, declaraciones de la
  conectada y la recta de referencia transversal de la combinada.

Si la petición guardada dice otra cosa, el archivo da 422 con la ruta y los dos valores. La
interfaz, después de editar, llama a `POST /api/planta/proyecto/regenerar`, que escribe lo
derivado encima y conserva lo del grupo.

**Plantillas.** Una alternativa que todavía no es grupo (candidata, comparador) toma la parte
del grupo de `Proyecto.plantillas[tipología]`, declarada por el proyectista. Sin plantilla, o
con una incompleta, el comparador devuelve `datos_faltantes` con las rutas del contrato que
faltan —`analysis_model`, `beam`…—, y no las completa.

## 3. Linderos desde el lote (DI-5)

Rayos desde el **centro** de cada columna, en ±X y ±Y, hasta el polígono. La holgura es la
distancia del rayo menos la media dimensión de la columna, que es lo que `SiteLimits` y
`EdgeAnchor` llaman «cara de la columna al lindero / al borde».
- Combinada: inicio desde la primera columna, fin desde la última. Laterales: el lindero más
  restrictivo medido desde la cara más saliente. Si un lindero inclinado queda por dentro de
  esa cara, se toma 0 y se anota.
- Conectada: `anchor.edge` sale de la posición de la interior (`X_MIN` si está en +X), y
  `face_clearance_m` es el rayo de la exterior hacia el lindero. **La zapata exterior queda al
  ras del lindero**: es lo que dice el encargo («como `EdgeAnchor` en la conectada»).

Los rayos solo **acotan** la búsqueda. La comprobación exacta es la contención.

## 4. Contención e interferencias: estados

| Situación | Estado | Fuente |
|---|---|---|
| Huella fuera del lote | FAIL → RECHAZADA, con el vértice que sale | DI-5 |
| Vértices dentro, pero el borde del lote cruza la huella (entrante) | FAIL | DI-5 |
| Huellas de grupos distintos superpuestas | FAIL | DI-11 |
| Huella sobre la sección de un elemento de otro grupo | FAIL: la zapata de ese elemento, sea cual sea, contiene su sección | DI-11 |
| Distancia < holgura declarada | WARNING → ACEPTADA CON OBSERVACIONES | DI-11 |
| Holgura no declarada | NO VERIFICADO sin `open_tbd`: dato de proyecto que falta (CLAUDE.md §6). La superposición sí se verifica | CLAUDE.md §6 |
| Interacción de bulbos y zapatas a distinto nivel | Limitación declarada en la hipótesis de cada entrada | DI-11 |

**Estado de una alternativa:** el peor entre el del motor y los de planta. El rótulo lo da
`status_label` del vocabulario único, con los pendientes del motor; con todo lo de planta en
PASS, es exactamente el del motor (probado).

**Qué alternativa se elige:** la primera, en el orden del motor, que cabe en el lote y no pisa
otra sección. Si no es la primera del motor, `posicion_en_orden_del_motor` y `motivos` lo
dicen. Con `alternativa_elegida`, esa; si ya no existe, se dice y **no se sustituye**
(CLAUDE.md §14).

## 5. Estado del proyecto

- Es el peor de los grupos aprobados y de sus interferencias.
- Si queda algún elemento sin cimentación aprobada, sea una columna sin grupo o una placa
  (DI-3), el programa no puede demostrar que la planta esté resuelta: **NO VERIFICADA como
  mínimo**, con la lista en `pendientes` (CLAUDE.md §18).
- El aviso de E.030 art. 65.1 usa la condición única del motor
  (`SeismicContext.triggers_e030_65_1`) y **solo informa** (DI-6): probado que no cambia
  ningún estado.

## 6. Candidatas (DI-4)

- **R1:** las primeras aisladas del motor se superponen, o quedan a menos de la holgura.
  Propone una combinada.
- **R2:** ninguna aislada aceptada cabe y la primera sale por un lado. Propone una conectada y
  una combinada con el vecino interior más cercano en esa dirección, hasta la distancia de
  búsqueda declarada.
- **R3:** sale por dos lados o más. La conectada queda fuera de alcance; propone solo la
  combinada con el vecino más cercano.
- **Heurística declarada:** el lado se detecta comparando la huella con los rayos de DI-5. Es
  exacto con linderos paralelos a los ejes; con uno inclinado puede no señalarlo, y se anota
  en `notas`.
- Sin holgura ni distancia de búsqueda, se informa en `umbrales_faltantes` y no se suponen.

## 7. Alcance de esta versión (no es ingeniería: geometría que aún no se resuelve)

- Los ejes del grupo son los del proyecto. Un grupo girado exige proyectar los momentos
  (DI-10) con su prueba de respuesta conocida: queda para cuando se haga.
- Solo columnas con θ múltiplo de 90°: el motor modela columnas alineadas con la zapata.
- Conectada solo con las dos columnas sobre una recta paralela a X o a Y. Hoy la igualdad de
  la coordenada transversal es exacta (redondeo numérico); una tolerancia de obra sería
  decisión del proyectista.

## 8. Validación

`tests/planta/`: 117 pruebas, de ellas 12 con el motor real, con rangos estrechos y menos de
1 s por diseño.
- Holguras, huellas y estados reconstruidos a mano.
- **Comprobación independiente de las huellas:** la escena 3D del motor sitúa, en su propio
  marco, la columna respecto de la zapata, la viga y las dos zapatas de la conectada. Las
  huellas de la planta dan las mismas posiciones relativas sin leer la escena.
- Las salidas del comparador, de los lotes y de las candidatas validan contra los esquemas
  que verá el agente (`planta/herramientas.py`).
- 12 mutaciones deliberadas detectadas: holgura frontal, `diferencias` anulada, signo del
  desplazamiento de la aislada, lado del lindero de la conectada, recta de referencia de la
  combinada, borde de la exterior, contención saltada, holgura sin declarar, pendientes del
  proyecto, sentido del vecino de R2, conversión de la petición y orden de la aislada.

## 9. Medido

Con los datos del ejemplo 3.4.1 de Aragón:
- la aislada con rangos automáticos tarda 57 s;
- con rangos manuales estrechos, menos de 1 s;
- la conectada con rangos automáticos, varios minutos.

El diseño por lotes de plantas reales espera la fase 7 de la sesión principal, como dice el
encargo. Las llamadas al motor no se paralelizan.
