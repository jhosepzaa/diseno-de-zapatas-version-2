# Congelamiento: cuantía máxima de la viga de conexión (E.060 §21.5.2.1) · 2026-11-14

## Qué cambió

`engine/beam/connecting_beam.py` verifica en las dos caras de toda viga de conexión la cuantía máxima en tracción de
E.060 §21.5.2.1: εt ≥ 0,005 (con c = As·fy/(0,85·f'c·b·β1), §10.2.7.3) y ρ = As/(b·d) ≤ 0,025.
`ConnectingBeamResult` gana `max_steel_negative` y `max_steel_positive` (cambio aditivo), y la traza de la viga, las
entradas `beam_max_steel_negativo` y `beam_max_steel_positivo`.

## Por qué

- Decisión del proyectista del 2026-11-14 (pregunta «Cuantía máx», opción §21.5.2.1): las vigas de cimentación
  trabajan con el sismo.
- Antes el límite de 0,025 estaba declarado en `LateralSystemRequirements.max_tension_ratio`, solo cuando aplicaba
  §21.12.3.3 con §21.5, y **no se comprobaba en ningún sitio**.
- Lo destapó el ensayo del eje 8 (`docs/fase14_cimentacion_como_sesion17.md` §7), junto con el defecto de la viga
  que sin solución a flexión daba As = NaN y quedaba CONFORME (corregido en `ea56d0d`).

Texto de la fuente, `docs/normativa/texto/e.060-concreto-armado-sencico.txt`: §21.5.2.1 remite a §10.3.5 con
εt ≥ 0,005 y añade que la cuantía «tampoco deberá exceder de 0,025».

## Casos afectados

18 casos, con aprobación explícita del proyectista del 2026-11-14 («Sí, regenerar los 18»):

- `baseline.json`: V1 a V6 (las seis vigas);
- `baseline_connected.json`: Z1, Z1b, Z2, Z3, Z5, Z6, Z8, Z11, Z12, Z13, Z14 y Z15.

Diff semántico (comparación de los JSON aplanados, antes y después):
- `baseline.json`: 108 campos nuevos, 0 cambiados, 0 quitados;
- `baseline_connected.json`: 216 campos nuevos, 0 cambiados, 0 quitados;
- además cambia en cada caso `traza.orden`, por las dos entradas nuevas;
- todas las entradas nuevas están en PASS;
- `baseline_proyecto.json`, los barridos de la conectada y los casos de la aislada y la combinada no cambian.

También se actualizaron, con el mismo cambio y nada más:
- `docs/contratos/ejemplos/conectada.respuesta.json`: sus dos entradas nuevas de la traza de la viga y los campos
  `max_steel_*` (comparación por (scope, id): ninguna entrada cambiada ni quitada);
- los hashes de `tests/test_d9_datos_tecnicos_explicitados.py`;
- la interfaz: las dos entradas entran en el grupo «Flexión y acero longitudinal» de `BeamResultsView.tsx`.

## Invariantes que se mantienen

Ningún número ni estado existente cambia: la verificación nueva solo puede añadir un FAIL, y en los casos congelados
no lo añade. La aceptación de los barridos es la misma.

## Por qué es intencional

Es la verificación que el contrato ya anunciaba y no hacía, con el límite elegido por el proyectista.

Nota de mecánica: la regeneración escribe los JSON con CRLF en esta máquina. Se normalizaron a LF como estaban,
para que el diff de git muestre solo las 342 líneas nuevas.
