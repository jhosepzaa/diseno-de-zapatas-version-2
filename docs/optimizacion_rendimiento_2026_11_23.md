# Optimización de rendimiento y evaluaciones adicionales (2026-11-23)

Trabajo autónomo pedido por el proyectista: seguir evaluando el programa y optimizarlo. **Regla seguida: ninguna
optimización cambia un resultado.** Cada cambio se comprobó comparando las salidas JSON completas, campo por campo, con
las del código anterior; además pasaron el congelamiento y la suite completa.

## 1. Dónde se iba el tiempo

Medición en esta máquina (12 núcleos), con el código del commit `57262ad`:

| Operación | Tiempo |
|---|---|
| Aislada (ejemplo del contrato) | 0,7 s |
| Aislada, búsqueda automática | 2,6 s |
| Combinada, búsqueda automática | 15,5 s |
| Conectada (ejemplo) | 0,35 s |
| Corrida automática | 0,5 s |
| Combinada en T con Winkler | 28,7 s |
| **Proponer toda la cimentación**, edificio de 4 niveles importado (38 elementos, un sistema de zapatas y vigas) | **723 s** (una primera medición, con el equipo cargado por otros procesos, dio 4780 s) |

El perfil de «Proponer toda la cimentación» mostró que casi todo el tiempo está en `size_footing_group`. Ese
dimensionamiento resuelve el sistema completo en cada iteración del crecimiento y de la poda. Dentro de cada
resolución pesaban:

- `group_statics`: el reparto de la composición de cargas crea un componente por cada par (zapata de origen, zapata
  destino) y por cada caso. Son millones de objetos pydantic, y la copia (`model_copy`) era la mitad del tiempo.
- El detallado de las vigas: la bisección del eje neutro hacía 200 pasos aunque el coma flotante converge en unos 55,
  y se repetía con las mismas entradas.
- La resolución de la parrilla y la estabilidad de cada zapata.

## 2. Qué se cambió (sin cambiar resultados)

| Cambio | Archivo | Por qué no cambia nada |
|---|---|---|
| Momento nominal de la viga en caché y bisección que se detiene cuando el punto medio ya es un extremo | `engine/beam/beam_detailing.py` | Función pura con entradas inmutables; desde ese punto las iteraciones restantes no mueven c. Prueba que compara con la bisección completa de 200 pasos |
| `component_with`: copia directa del estado del componente | `engine/domain/loads.py`, `engine/foundation/footing_group.py` | Mismo objeto que `model_copy(update=…)`: mismos valores, mismos campos declarados, igualdad y JSON iguales. Prueba de equivalencia |
| Sumas de comprobación del reparto acumuladas al crear las componentes | `footing_group.py` | Mismo orden de suma que `sum()` sobre la lista |
| Bucle triple del reparto con variables locales | `footing_group.py` | Las mismas expresiones, en el mismo orden |
| Huellas de la parrilla buscadas por etiqueta en un índice | `engine/analysis/footing_grid.py` | Etiquetas únicas; ante repetidas gana la primera, como la búsqueda lineal |
| Sustitución LU que recorre solo los términos no nulos, armados una vez por factorización | `footing_grid.py` | Son los mismos términos que antes saltaba el `if`, en el mismo orden |
| Estabilidad: el eje se decide una vez fuera del bucle de componentes | `engine/soil/stability.py` | Mismas operaciones y orden |
| Winkler: matriz en banda | `engine/analysis/winkler_beam.py` | Mismas operaciones de la eliminación; solo no se recorren ni copian los ceros. Prueba contra la matriz completa |

### Intentos descartados

- **Memoria de resultados completos de cada resolución del sistema.** El dimensionamiento repite 64 de sus 419
  geometrías, pero muy separadas: ninguna repetición cae dentro de las últimas 64 resoluciones. Una caché acotada no
  las capta, y una completa retenía cientos de megas de objetos que el recolector de basura recorría una y otra vez:
  era más lenta. Se descartó.
- **Memoria de rechazos de la poda.** Medido: la poda no repite ninguna geometría en este caso (260 llamadas, cero
  aciertos). Una primera medición pareció mostrar una mejora grande, pero era ruido del equipo. Se retiró
  (commits `baa7eaf` y `c0ac06a`; el primero quedó con un título equivocado por un revert fallido).

## 3. Resultados

**Igualdad de resultados.** En todas las comparaciones las salidas JSON completas del código optimizado son idénticas
campo por campo a las del código anterior (`57262ad`):

- la propuesta total del edificio importado, en seis corridas;
- aislada (ejemplo y búsqueda automática), combinada (ejemplo y automática), conectada, corrida, sistema de zapatas y
  vigas, y combinada en T con Winkler.

Hay tres pruebas de equivalencia en `tests/test_optimizacion_rendimiento.py`.

**Tiempo.** Este equipo mide con mucho ruido: el mismo código anterior tardó 4780, 723, 613, 310, 173 y 771 s de reloj
en distintas corridas. Para comparar se usó el **tiempo de CPU del proceso**, alternando código anterior y optimizado
en las mismas condiciones:

| Ronda | Anterior | Optimizado |
|---|---|---|
| 1 | 575 s | 479 s |
| 2 | 731 s | 472 s |
| Media | 653 s | 475 s |

**Mejora real: unas 1,4 veces (≈ 27 % menos CPU).** Corrección: el mensaje del commit `82640f9` («2,6 veces más
rápido», 723 → 275 s) se basó en mediciones de reloj contaminadas por ese ruido. La cifra válida es la de esta tabla.

**Dónde está ahora el tiempo** (perfil de una propuesta completa):

- un tercio en crear los componentes del reparto de cargas del grupo, unos 12 millones de objetos;
- un tercio en el diseño de cada zapata en cada resolución.

El número de componentes crece con el cuadrado del número de zapatas, porque cada zapata recibe un aporte de cada
caso de cada otra. Reducirlo de verdad exige agregar los aportes por caso, lo que cambia el orden de las sumas (y los
últimos dígitos de los resultados), o paralelizar el diseño de las zapatas. Las dos cosas quedan propuestas, no hechas:
la primera cambiaría resultados en el redondeo y la segunda pide medir el costo de enviar a otros procesos las
composiciones grandes.

## 4. Evaluaciones adicionales

### 4.1 Por propiedades (`docs/analisis/evaluacion_propiedades_2026_11_23/`)

30 aisladas aleatorias reproducibles (semilla 20261123), con cargas, columnas, suelo y concreto variados:

| Propiedad | Discrepancias |
|---|---|
| La misma zapata en SI y reescrita a tonf, kgf/cm² y cm da la misma geometría y estado | 0 / 30 |
| Con el momento invertido, la misma geometría y estado | 0 / 30 |
| Con 25 % más de carga, nunca menos área en planta | 0 / 30 |
| Combinada simétrica: el espejo de los momentos da la misma zapata | 0 |

### 4.2 Reevaluación con expedientes

Ya documentada en `docs/reevaluacion_documentos_externos_2026_11_23.md` (incluye el defecto corregido de la búsqueda
automática de combinadas de más de 15 m).
