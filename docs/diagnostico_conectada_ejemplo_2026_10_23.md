# Diagnóstico · la conectada de ejemplo no da ninguna terna (hallazgo E4) · 2026-10-23

Tipo de tarea: **análisis** (CLAUDE.md §17). Las correcciones 1 y 2 se **aprobaron y
aplicaron** el mismo día («Aplica las correcciones 1 y 2»): ver el registro al final.

## Síntoma

Con los datos de ejemplo de la pantalla (`DEFAULT_CONNECTED`, `ui/src/App.tsx`), los 4320
sistemas evaluados salen RECHAZADOS (3960 `NO_CUMPLE`, 360 `GEOMETRIA_IMPOSIBLE`), con
ARTICULADO y con CUERPO_RIGIDO.

## Evidencia

Recuento de TODOS los rechazos del motor (no los 50 que lista la API):

| Motivo | Sistemas |
|---|---|
| [Z1] Ninguna opción de armado en dirección X puede desarrollarse en la longitud disponible | 3396 |
| [Z1] Longitud de desarrollo insuficiente en dirección X | 2676 |
| [Z1] qmax > qadm | 1656 |
| [Z1] Punzonamiento no cumple | 1212 |
| [Z2] qmax > qadm | 393 |

- **La zapata de lindero (Z1) falla en los 3960 sistemas resueltos**; ninguno falla solo por
  la interior.
- Variantes, una a la vez:

| Variante | Aceptadas |
|---|---|
| Ejemplo tal cual | 0 / 4320 |
| Sin sismo | 0 / 3000 |
| CUERPO_RIGIDO, gancho 90° en Z1 y Z2 | 181 |
| **Gancho 90° en Z1** (solo en X basta) | **166** — todas NO VERIFICADAS por TBD-C1 |
| Gancho 90° en Z1 + `stiffness_declaration = DECLARADA_POR_PROYECTISTA` | **166, todas CONFORMES** |

Ni el sismo ni el modelo de análisis son la causa.

## Causa

Los **datos de ejemplo de la pantalla no declaran gancho en la zapata de lindero** y, con la
columna en el lindero, ninguna barra recta puede desarrollarse:

- E.060 §15.6.2 exige desarrollar la tracción «a cada lado» de la sección crítica (la cara de
  la columna, §15.6.3). Hacia el lindero no hay voladizo: la barra solo cuenta con el ancho de
  la columna menos el recubrimiento, 500 − 75 = **425 mm**
  (`development_length_available`, decisión del 2026-09-28).
- La barra más delgada del catálogo, 1/2", necesita en recto
  ld = 420·1,0 / (2,6·1,0·√21) · 12,7 = **447,7 mm** (Tabla 12.1, la del motor;
  reconstruido a mano). Faltan 23 mm, y con barras mayores falta más.
- Por eso el defecto es de **datos**, no del motor. El gancho «se declara, nunca se supone»
  (CLAUDE.md §13) y la petición de contrato `docs/contratos/ejemplos/conectada.zapata.json`
  ya declara `hook_type_x = hook_type_y = "90"` en Z1, y da resultados.
- Origen: el gancho por zapata se volvió obligatorio con §15.6.2 el 2026-09-28 y
  `DEFAULT_CONNECTED` nunca lo declaró (ninguna versión de `App.tsx` lo tiene). Desde entonces
  el ejemplo de la pantalla no tiene solución.

Agravante de **presentación**: el titular solo dice «motivo dominante NO_CUMPLE» y el texto de
descarte no menciona el gancho. El usuario no tiene cómo deducir que la salida es declararlo.

## Correcciones propuestas (pendientes de aprobación)

1. **Datos de ejemplo**: declarar gancho de 90° en Z1 (X e Y, como la petición de contrato).
   `stiffness_declaration` se deja sin responder: es decisión del proyectista, y el ejemplo
   mostrará las ternas NO VERIFICADAS por TBD-C1, que es lo honesto.
2. **Diagnóstico aditivo** cuando no hay ternas aceptadas y domina el desarrollo de la zapata
   de lindero sin gancho declarado: una nota en `search_note` o en un campo nuevo, y un aviso en
   el panel de entrada. Debe decir la longitud disponible, la ld recta mínima y que el gancho se
   declara en la zapata. **No** cambia estados, textos de descarte (que son categorías
   congeladas, §5) ni números.
3. **Descartada:** suponer el gancho por defecto. Contradice la regla «nunca se suponen» y
   haría aceptables geometrías con un dato que nadie declaró.

## Observación aparte, no es la causa

El motor diseña cada zapata de la conectada como una aislada con la sección crítica en la cara
de la COLUMNA (E.060 §15.4.2 nombra «columna, pedestal o muro»). No toma la viga como apoyo de
la zapata en la dirección longitudinal. Cambiarlo sería otro modelo de flexión: es una decisión
de ingeniería, y aquí no se propone.

## Registro de implementación (2026-10-23)

- **Corrección 1.** `DEFAULT_CONNECTED` (`ui/src/App.tsx`) declara `hook_type_x = hook_type_y
  = "90"` en Z1, como la petición de contrato. Resultado: 166 ternas aceptadas, todas NO
  VERIFICADAS por TBD-C1. La rigidez de §15.2.6 sigue sin declarar.
- **Corrección 2.**
  - Motor: `engine/optimization/connected_diagnosis.py::edge_development_diagnosis`. Se
    pronuncia solo si no hay ternas aceptadas, la zapata de lindero no declara gancho en la
    dirección de la viga y ese desarrollo falla en al menos la mitad de los sistemas
    `NO_CUMPLE`. El umbral es de presentación. Cita el déficit menor que escribieron los
    descartes.
  - La nota viaja en `ConnectedAlternativeSet.diagnosis_note` y
    `ConnectedStatusSummary.diagnosis_note`, y se añade al TITULAR solo cuando no hay
    aceptadas. La API no gana campos, y las respuestas con ternas no cambian ni una letra:
    la referencia de contrato sigue idéntica.
  - Se calcula en un solo sitio, `api/server.py::_run_connected_search`, antes de guardar el
    resultado en caché; el informe usa el mismo conjunto.
  - Interfaz: aviso en la tarjeta de la zapata de lindero cuando el gancho de la dirección
    de la viga es «Sin gancho» (`ui/src/lib/ganchoLindero.ts`). No calcula nada.
- **Lo que no cambia:** estados, números, motivos estructurados, textos de descarte y
  baselines.
- **Pruebas:**
  - `tests/test_connected_diagnostico_e4.py` (9). Una mutación que retira la nota del
    titular la detectan 3 de ellas.
  - `ui/src/lib/ganchoLindero.test.ts` (3).
  - Comprobación en el navegador: el ejemplo trae el gancho, y el aviso aparece al quitarlo.
- **Observado y no resuelto (E5):** con gancho, el ejemplo de la pantalla tarda 80–150 s
  (82 s, 129 s y 149 s en tres corridas). El perfil muestra la espera del barrido paralelo y
  unos 21 s en deserializar resultados devueltos por los procesos. No afecta a las pruebas
  E2E, que cargan proyectos propios.
