# Fase 13 · pasos 2 y 3 · Decisiones del proyectista (2026-11-07)

| Decisión | Queda así |
|---|---|
| **S1 A** | El apoyo sin sección (la escalera) lleva **franja transversal sin sección**: ancho = 0 + 0,5·d a cada lado del eje, voladizo medido desde el eje. Es una carga: entra al diagrama longitudinal y a la resultante, no punzona y no tiene refuerzo que anclar. Solo lo admite la zapata combinada |
| **C1** | Solo aplica a la **zapata corrida de concreto simple**: si hay levantamiento sísmico, E.060 §21.12.2.4 exige refuerzo en la parte superior, imposible en concreto simple → **FAIL** (y §22.4.3: «debe proporcionarse refuerzo y el elemento debe diseñarse como uno de concreto armado»). Las zapatas aisladas, conectadas y combinadas son siempre de concreto armado y llevan acero superior cuando lo requieren, como ya hace el motor (P12-6 A) |
| **C2** | **El concreto simple o ciclópeo solo se admite en zapatas corridas.** En la aislada, la conectada y la combinada, la petición con concreto simple se rechaza (422). Ajusta D13-5 a, que lo admitía también en las zapatas bajo muro corto. Dentro de la corrida sigue valiendo D13-5 a: solo bajo muros de albañilería que no reciban columnas de pórtico |
| **C3 (recomendada)** | Cortante del concreto simple según el capítulo 22: como viga, con la sección crítica a h del borde de la carga (§22.7.6.2 a), partiendo de la cara del muro (§22.7.6.1), con h − 50 mm contra el suelo (§22.4.8). No el punto medio de §15.4.2, que rige al concreto armado |

## Implementación

- **Paso 2 (S1), hecho el 2026-11-07:**
  - `Column.element_type = "APOYO_SIN_SECCION"`, con bx = by = 0 y sin barra;
  - en la combinada: franja y diagrama con ancho nulo, punzonamiento y anclaje INFO, sin estribos de borde;
  - la aislada y la conectada lo rechazan (422 en la API, ValueError en el motor);
  - pantalla: «Apoyo sin sección (escalera)», solo en la combinada;
  - pruebas: `tests/test_fase13_apoyo_sin_seccion.py` (4), con la franja reconstruida a mano.
- **Paso 3 (C1 a C3):** el material de concreto simple o ciclópeo se implementa junto con la
  tipología corrida (paso 4), porque solo existe en ella. Hoy ninguna petición admite concreto
  simple, así que C2 se cumple: no hay nada que rechazar todavía.
