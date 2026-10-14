# D9 — Datos de suelo y materiales omitidos en el contrato

2026-10-13. **Opción A aprobada e implementada.** Hallazgo UI-D9 de Claude,
contrastado de forma independiente en el worktree Codex. El diagnóstico previo
se conserva abajo; la aprobación y la validación se registran al final.

## Problema y evidencia

Comportamiento anterior a D9:

`MaterialsInput` rellena f'c=21 MPa y fy=420 MPa; `SoilInput` rellena qadm=150 kPa,
γ=18 kN/m³ y Df=1,20 m. Las cuatro peticiones de diseño crean ambos bloques cuando
se omiten. `/api/units/rewrite`, usado para abrir proyectos, devuelve esos números
sin distinguir un dato enviado de uno rellenado por el contrato.

Se confirmó HTTP 200 tanto al diseñar como al reescribir unidades, suprimiendo
alternativamente `soil` y `materials` de ejemplos de aislada, combinada, conectada
y viga. Los tres proyectos de demostración completos sí declaran sus datos.
La viga usa qadm en su contexto sísmico; no es seguro presumir que todo su suelo
sea un bloque ajeno al cálculo.

Evidencia reproducible: `analisis/d9_defaults_entrada.py` y
`analisis/d9_defaults_resultados.json`. El script observa las llamadas originales
de TestClient sin cambiar DTO, cálculos ni respuestas.

## Impacto de compatibilidad medido

En **ocho módulos existentes** se ejecutaron 146 pruebas correctas. Se observaron
71 peticiones de diseño o unidades; **29 peticiones HTTP 200 de 25 pruebas
distintas omiten al menos uno de los cinco campos**. Omisiones por campo:

| Campo | Peticiones HTTP 200 que lo omiten |
|---|---:|
| `soil.qadm_kPa` | 13 |
| `soil.gamma_kNm3` | 13 |
| `soil.Df_m` | 13 |
| `materials.fc_MPa` | 29 |
| `materials.fy_MPa` | 29 |

Es un recuento de ese conjunto, **no una estimación de todos los tests afectados**.
Los nombres de las 25 pruebas y cada llamada están en el JSON. Algunos casos
ejercitan errores deliberados; no se convierte automáticamente cada omisión en
una prueba que necesariamente fallaría con A.

Los freeze/golden de dominio construyen objetos del motor, no pasan por estos DTO.
Ninguna alternativa A/B/C autoriza cambiar sus números, estados, tolerancias o
referencias. H2 tiene su expediente y aprobación de freeze independientes de D9.

## Opciones concretas

- **A — datos técnicos explícitos (recomendada).** Hacer obligatorios los bloques
  `soil` y `materials` y los cinco campos de la tabla, en las cuatro peticiones de
  diseño, memorias y `/api/units/rewrite`. Una omisión devuelve 422 con ubicación
  de campo. Los formularios y ejemplos completos siguen calculando igual. Las
  pruebas sintéticas que dependen de defaults se vuelven explícitas conservando
  exactamente los valores físicos anteriores; no se cambian expectativas de
  ingeniería ni baselines. Se mide el impacto real mediante la suite posterior.
- **B — informar defaults al abrir.** Mantener los defaults de diseño y añadir
  `defaulted_fields` a `/api/units/rewrite`, enumerando los cinco campos ausentes
  en el JSON original. Claude muestra esos campos como no declarados y bloquea
  el cálculo del proyecto abierto hasta su confirmación. Es aditivo y conserva
  peticiones anteriores, pero llamadas directas a `/api/design*` aún pueden
  calcular con datos omitidos. Requiere integrar y verificar ese bloqueo visual.
- **C — mantener como limitación.** Documentar la reposición de datos por defecto
  sin cambiar el contrato. El problema de integridad del proyecto permanece.

A conserva las demás opciones existentes del contrato: no abre decisiones sobre
factores de carga, FS, μ, presión neta/bruta, densidad del concreto o declaraciones
de modelación. La obligación de estos cinco campos no demuestra que procedan de
un estudio real; los ejemplos siguen identificados como sintéticos.

## Aceptación después de decidir

1. Omisiones por bloque y por campo responden según A/B/C, con prueba por tipología.
2. Los tres proyectos completos conservan sus resultados físicos y estados.
3. Ningún baseline se modifica por D9; se comprueba el hash de las referencias.
4. Los errores muestran campo y mensaje. Con B, el bloqueo al abrir exige prueba
   en la UI integrada; la prueba API sola no cierra D9.

La parada se debe a `CLAUDE.md` §3: cambia la interpretación de entradas y la
compatibilidad de peticiones incompletas. No se considera aprobada por el encargo
de trabajo continuo ni por la aprobación independiente de H2.

## Decisión y validación

El usuario respondió A: exigir los cinco datos explícitos. `api/schemas.py`
los hace obligatorios, junto con sus bloques, en las cuatro peticiones. Las
memorias heredan esos contratos y `/api/units/rewrite` valida el mismo DTO.
No se añadieron factores ni datos de proyecto al motor.

Se explicitaron en los fixtures los mismos números que antes aportaba el DTO,
sin cambiar demandas, criterios, expectativas numéricas ni tolerancias. Los
casos negativos de cargas/unidades/declaciones conservan datos técnicos completos
para que sus pruebas sigan comprobando el error que les corresponde.

`test_d9_datos_tecnicos_explicitados.py`: **88 pruebas pasan**. Recorren los dos
bloques y cinco campos omitidos, las cuatro peticiones y diseño/memoria/apertura;
comprueban además equivalencia exacta de las tres respuestas completas previas
a D9, salvo duración real, y hashes inalterados de los baselines H2 aprobados.
El cliente de apertura conserva `ErrorDeApi` con campo y HTTP 422; prueba Node correcta.

Regresión completa: **2292 pasan, 2 omisiones de regeneración, 0 fallos**. D9 no
necesitó ni recibió una actualización de baseline. Un archivo incompleto anterior
se rechaza hasta que se declaren sus datos; ese cambio de compatibilidad es intencional.
