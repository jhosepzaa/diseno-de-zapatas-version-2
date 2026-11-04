# Fase 7 · Rendimiento del barrido · 2026-10-31

Plan: `docs/plan_integracion_interfaz_cima.md` §5, fase 7 (hallazgos E5 y F0-2). Regla de la
fase: **ningún número cambia**.

## 1. Medición, con la máquina libre (12 núcleos lógicos)

Por la API real (uvicorn) o en proceso, sin otra carga:

| Caso | Antes (hallazgo) | Hoy |
|---|---|---|
| E5: conectada con el barrido de la pantalla (3000 sistemas, 18 combinaciones del programa) | 80–150 s (2026-10-23) | **11–13 s** |
| Conectada en búsqueda automática, 18 combinaciones (dos pasadas, 5970 sistemas) | — | 21–23 s |
| Conectada de contrato con el rango de la pantalla y sus combinaciones | — | 21 s |
| F0-2: el ejemplo de la aislada de la pantalla (481 plantas, 5347 candidatos) | 16 s por curl, 61 s en la interfaz | 23,7 s antes de esta fase; **5–6,6 s** con la primera pasada en paralelo (§3) |
| Combinada automática, 18 combinaciones | — | 8–14 s |

**E5 ya no se reproduce.** Lo resolvió el trabajo anterior sobre el barrido paralelo de la
conectada:
- procesos reutilizados entre barridos;
- ventana deslizante en lugar de despachar todo de golpe;
- lotes de plantas por tarea;
- generación perezosa de las plantas.

**F0-2 sí se reproducía, y la primera medición de esta fase lo pasó por alto.** Se midió con
una petición de contrato de pocas plantas (0,6–0,8 s) y se dio por resuelto. Al revisar el tema
claro, el ejemplo de la aislada de la pantalla tardó 24 s: su búsqueda de 481 plantas corría
en un solo proceso. Se corrigió el mismo día (§3).

## 2. Dónde se va el tiempo (perfil secuencial, 5970 sistemas, ~47 ms por sistema con el perfilador)

| Parte | Tiempo acumulado | Qué es |
|---|---|---|
| `solve_connecting_beam` | 90 s de 280 | Estática de la viga por combinación: momento y cortante en ~400 estaciones |
| `redistributed_compositions` | 88 s | Composición de las cargas corregidas: seis repartos por combinación para los coeficientes (Fase 10C) |
| `evaluate_candidate` de cada zapata | 72 s | Presión, punzonamiento, flexión, cortante, anclaje, estabilidad |
| Validación de pydantic | ~34 s, repartidos | ~2000 objetos por sistema (`Force`, `NetPressureField`, `Eccentricity`, `LoadComposition`…) |

El proceso principal casi no calcula: espera a los trabajadores. El envío de resultados entre
procesos ya no pesa (era parte de E5).

Entre las dos pasadas de la búsqueda automática solo se repiten 78 de 5970 geometrías: guardar
resultados entre pasadas no compensa.

## 3. Lo que se cambió

**Primera pasada de la aislada en paralelo** (`alternative_generator._resolver_plantas`).
- Cada planta se resuelve sola y el barrido las resuelve todas, sin tope que corte antes. Se
  reparten en lotes de 8 entre los mismos procesos de la conectada, desde 60 plantas.
- Los resultados se toman en el orden del barrido (`Executor.map`): mismos identificadores
  ALT y DESC, mismos recuentos y mismos descartes.
- El ejemplo de la pantalla baja de 23,7 s a 5–6,6 s. La respuesta completa tiene la misma
  huella SHA-256.
- `tests/test_barrido_paralelo_aislada.py` exige igualdad exacta entre 1 y 3 procesos. Una
  mutación que invierte el orden de los lotes la hace fallar.
- La batería completa de Python baja de 12,6 a 3,8 minutos.

**Procesos del barrido conectado:** el tope pasa de 8 a `os.cpu_count() − 1`. Con 12 núcleos
lógicos son 11, y la conectada automática baja de ~22 a ~20 s.
- El resultado es el **mismo bit a bit**: huella SHA-256 idéntica de la respuesta completa con 8
  y 11 procesos, en los dos casos medidos.
- Lo comprueban además `tests/test_barrido_paralelo_conectada.py` (igualdad exacta entre el
  camino secuencial y el paralelo) y el congelamiento (231 pruebas).

## 4. Lo que NO se cambió, y por qué

- **Construir los objetos sin validar** (`model_construct`): ahorraría parte de los ~34 s, pero
  pydantic convierte enteros en flotantes al validar. Sin esa conversión, un 0 entero se
  escribiría «0» y no «0.0» en la respuesta: cambia el texto que se congela. Exige revisar
  modelo por modelo, y no compensa con la regla de esta fase.
- **Extremos de la viga en forma cerrada** en vez de muestrear estaciones: daría otros números
  (el máximo exacto frente al muestreado). Es un cambio de resultado y necesitaría decisión y
  diff por caso.
- **Coeficientes de la composición compartidos entre combinaciones:** en aritmética exacta son
  los mismos, pero el punto de referencia cambia con cada combinación y el redondeo no
  coincide bit a bit.

## 5. Siguiente, si hace falta más velocidad

Para el diseño por lotes de la fase 10, lo que más rinde es no repetir el barrido de un grupo
que no cambió (la caché por petición que ya tiene la API). Si aun así hiciera falta, las tres
vías del §4 son posibles, cada una con su diff por caso y su aprobación.
