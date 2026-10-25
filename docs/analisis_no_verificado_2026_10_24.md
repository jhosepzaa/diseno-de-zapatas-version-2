# Análisis · ¿Por qué el programa dice NO VERIFICADO? · 2026-10-24

Tipo de tarea: **análisis** (CLAUDE.md §17). Este documento no cambia código.

**Decisiones del proyectista (2026-10-24):**
- grupo A completo;
- B1: mantener y ocultar en opciones avanzadas;
- B2: implementar el relleno sobre el vano como carga muerta, sin parámetros nuevos;
- B3–B9: en fases aparte, cada una con su análisis normativo y su aprobación.

El registro de implementación va al final. Una
verificación solo puede dejar de ser NO VERIFICADO de tres maneras:

- el proyectista aporta el dato que falta;
- se implementa la verificación que hoy no existe;
- se cambia el criterio.

Las dos últimas cambian estados y resultados, así que son **decisiones de ingeniería** y
requieren aprobación (§3). Convertir un NO VERIFICADO en PASS sin una de esas tres vías está
prohibido (§18).

## Método

1. Se capturaron las peticiones REALES de los datos de ejemplo de la pantalla en el
   navegador: aislada, combinada y conectada.
2. Se recorrieron todas las emisiones de `NOT_VERIFIED` del motor (`engine/`) y las salidas
   de contrato de C3/C4 (`docs/contratos/c3_c4_ciclo2/*_salida.json`).
3. Cada causa se reprodujo con una variante de entrada, lo más cerca posible de lo que hace
   el usuario.

Resultado con los ejemplos de la pantalla, sin tocar nada:

| Tipología | Estado del Top-5 | NO VERIFICADO |
|---|---|---|
| Aislada | 5 CONFORMES | ninguno |
| Combinada | 5 CONFORMES | ninguno |
| Conectada | 5 NO VERIFICADAS | solo TBD-C1: la rigidez de §15.2.6 no está declarada |

El resto de los NO VERIFICADO aparece en otras situaciones:

- al activar la verificación de estabilidad;
- en los modos de carga avanzados;
- con opciones concretas de la conectada;
- en la viga;
- en las pestañas de detalle C3/C4 y Acero.

## Inventario

### Grupo A — falta un dato del proyectista

El motor no lo supone (§1: no inventar μ, FS ni k_s). Se resuelve dando el dato, y la
solución es de **interfaz**: pedirlo donde y cuando hace falta.

| # | Dónde aparece | Causa | Se reproduce con | Solución propuesta |
|---|---|---|---|---|
| A1 | Conectada, todas las ternas | No se declaró la rigidez de la viga, E.060 §15.2.6 (TBD-C1, decisión 4) | Ejemplo de pantalla | Declararla. Comprobado: con la declaración, las ternas pasan a CONFORME. Hacer visible en Resultados qué falta y dónde se declara |
| A2 | Deslizamiento en las tres tipologías | Hay fuerza horizontal y falta μ suelo-concreto (E.020 art. 22.2) | Marcar «Verificar deslizamiento y volteo» con H en el sismo | Pedir μ, y la cohesión si la hay, junto a la casilla de estabilidad, como dato obligatorio de esa verificación. Comprobado: con μ = 0,45 la aislada vuelve a CONFORME |
| A3 | Estabilidad en modo DIRECTO | Sin composición de cargas el motor no separa la carga muerta (E.020 art. 20.1): un cumplimiento con la P total no se puede afirmar | Modo «directo» con H | Ya resuelto con el modo por tipos, el predeterminado. En modo directo, avisar que la estabilidad no podrá salir conforme |
| A4 | Conectada, modo DIRECTO con peso EXPLÍCITO de la viga | No se declaró el factor de carga muerta del peso propio (TBD-C13, decisión A′) | Modo directo + EXPLÍCITO | Ya resuelto en el modo por tipos. En modo directo, pedir el factor junto al selector del peso propio |
| A5 | Presión con área efectiva (E.050 art. 28) | El qadm declarado es para B×L; sobre B′×L′ un cumplimiento no se puede afirmar sin declararlo | Activar el área efectiva | Casilla «qadm válido para el área efectiva» con explicación; ya existe en Suelo |
| A6 | Conectada, peso EXPLÍCITO con fondo de viga por encima del canto de una zapata | z_b > h: la geometría de la viga no está definida respecto de esa zapata | z_b mayor que h | Validar en pantalla y explicar la relación entre z_b y h |
| A7 | Viga de conexión que forma parte del sistema sismorresistente | Se declaró que recibe flexión del sistema lateral, pero no cuál sistema, y §21.2 remite a §21.4 o a §21.5 | Esa declaración sin el sistema | Pedir el sistema (muros o pórticos/dual) cuando se marca la casilla |
| A8 | Viga, estribos | No hay separación adoptada (`spacing_provided` vacío) | Viga sin separación | Pedir la separación o tomar la que propone el motor; se decide al implementar |
| A9 | Detalle C3 (transferencia columna–zapata) | Faltan datos: f'c del apoyo, rugosidad, tipo de concreto, barras | Ejemplos C3 | Listar en la pantalla de C3 los datos que faltan (el motor ya los entrega en `missing`) |
| A10 | Asociación C3 desde una alternativa | Nombres de combinación ambiguos, o f'c del apoyo sin confirmar | Contrato `ambiguo_422` | Mensaje claro y campo de confirmación (ya existe; revisar su redacción) |

### Grupo B — la verificación no está implementada

Son pendientes abiertos. **Cada uno es una decisión de ingeniería**: implementarlo cambia
estados, y en algunos casos números y baselines.

| # | Dónde | Causa | Opciones |
|---|---|---|---|
| B1 | Conectada con PAR_PURO_EN_ZAPATA (TBD-C11) | La rama del par que va al pórtico no se verifica: el motor no tiene el pórtico | (a) Mantener NO VERIFICADO. (b) Rechazar el modo por validación, como TBD-C4. (c) Pedir y verificar las acciones del pórtico: exige el modelo del pórtico, fuera del alcance. **Recomendado (a)**: EQUILIBRIO_EN_CIMENTACION ya resuelve sin pendiente; ocultar PAR_PURO en opciones avanzadas |
| B2 | Conectada, peso EXPLÍCITO con relleno sobre el vano de la viga | El relleno sobre la viga no se contabiliza | (a) Implementarlo como carga muerta con γ del suelo declarado y la geometría (Df, z_b, h y b de la viga): es estática, sin parámetros nuevos. (b) Mantenerlo. **Recomendado (a)**; cambia números solo en ese caso, que hoy es NO VERIFICADO; revisar casos congelados |
| B3 | Viga de conexión del sistema lateral, §21.4 | No implementado: §21.4.3 (cortante por capacidad o sismo × 2,5), §21.4.4.2 (zona sin traslapes) y §21.4.4.4 (confinamiento) | Implementar con el texto de E.060 de `docs/normativa/fuentes/`. Cambio grande, con decisión de alcance |
| B4 | Ídem, §21.5 | No implementado: §21.5.3 (transversal y cortante por capacidad) | Ídem |
| B5 | Combinada, franja transversal | La carga de la columna cae fuera de la franja (\|e\| ≥ W/2, D-1b): no hay campo de presión que la equilibre | (a) Mantener. (b) Ensanchar la franja hasta contener la resultante: cambia el criterio de la franja de D-1a. Decisión |
| B6 | Punzonamiento, todas las tipologías | El cuerpo libre local no queda demostrado: campo no disponible o resultante local ascendente | Caso raro. Implementar el caso local con contacto unilateral. Decisión |
| B7 | C3 · transferencia columna–zapata (TBD-C14) | Sin modelo para: interacción N–M combinada, transferencia normal completa, conexiones prefabricadas o articuladas, fy > 420, distribución asimétrica, detalle 3D de anclajes con gancho | Implementar por partes, cada una con su artículo. Trabajo grande |
| B8 | C4 · sección comercial de la viga (TBD-C15) | Sin modelo para: viga de gran peralte (§10.7), refuerzo de alma (§9.9.6), continuidad, anclaje y empalmes, confinamiento del acero comprimido (§7.10.5), detallado sísmico (§21.12.3.3) | Ídem |
| B9 | Asociación C3 con varios apoyos | No hay modelo de reparto de acciones entre apoyos | Implementar el reparto o pedir el apoyo. Decisión |

### Ya cerrados, no aplican

- TBD-C4 (viga apoyada en el suelo) se rechaza por validación.
- La rama «sin FS de volcamiento» de `stability.py` ya no se alcanza: el programa adopta
  1,50 (D10-2b).

## Recomendación de orden

1. **Grupo A (interfaz).** Es lo que más NO VERIFICADO quita en el uso diario y no cambia la
   ingeniería: el estado cambia solo cuando el proyectista da el dato.
2. **B1 y B2:** decisiones acotadas, con impacto conocido.
3. **B3/B4, B7/B8:** proyectos aparte; cada uno con su análisis normativo previo.
4. **B5 y B6:** casos raros; mantener NO VERIFICADO salvo decisión contraria.
