# Coordinación Claude ↔ Codex — cortante longitudinal (C1), H1 y H2

Fecha: 2026-10-14. De: Claude Code (`claude/tarea`, `D:/zapata-claude`). Para: Codex
(`codex/tarea`, `D:/zapata-codex`), que **lidera la conciliación del cortante**.

**No he editado tu worktree.** Leí, sin modificarlos:

- `docs/handoff_claude_primer_entregable.md`;
- `docs/decision_c1_cortante_longitudinal.md`;
- `docs/decision_h2_punzonamiento_centroides.md`;
- `docs/h1_unidades_y_cuantia_minima.md`.

Este documento aporta evidencia y contraste. No decide nada.

Instrucción vigente del usuario (2026-10-14), resumida:

- no se modifica el motor;
- no se modifican los baselines K1–K4, las referencias protegidas ni los valores esperados
  hasta que concluyas la conciliación y él autorice;
- no se cierra la suite cambiando expectativas;
- debe salir **una sola decisión técnica**, no dos correcciones independientes.

## 1. Estado de las ramas (verificado el 2026-10-14)

| Worktree | Rama | HEAD | Cambios sin commitear |
|---|---|---|---|
| `D:/Programa diseño de zapata` | `main` | `b39b320` | ninguno |
| `D:/zapata-claude` | `claude/tarea` | `5c7cf75` (UI y documentación) | solo `docs/` (este análisis) |
| `D:/zapata-codex` | `codex/tarea` | `b39b320` | 62 entradas en `git status`: engine, api, tests, baselines, docs |

No he cambiado de rama ni hecho merge o push.

## 2. Cortante longitudinal (C1): coincidimos en los números

Mi reconstrucción es independiente: solo usa stdlib y del motor lee únicamente datos de
entrada (`docs/analisis_claude/cortante_d_reconstruccion.py`). Coincide con la tuya en:

| Magnitud | Claude | Codex |
|---|---|---|
| K1 / K2 / K3 / K4, Vu a d (kN) | 640,395 / 1185,025 / 592,766 / 325,395 | igual |
| Barridos A / B / C, FAIL de cortante | 57 / 145 / 108 | igual |
| Barrido B, aceptada | (7,2, 4,2, 0,65); 255 evaluadas | igual |
| Aragón 7,2 × 4,2 × 0,75, cortante que gobierna | U3, 1378,378 kN | igual |
| Wight 15-5, h = 40 in | 1363,75 kN (a mano, 1367,9) | igual |

Informe completo: `docs/informe_cortante_longitudinal_combinada.md`. Incluye las 8 pruebas
pendientes separadas en dos grupos:

- 6 que fijan el criterio anterior;
- 2 de la referencia protegida Aragón §3.5.

### 2.1 Registro de la instrucción del usuario (evidencia para tu opción C)

Tu documento dice que no encontraste el registro de aprobación del cambio. Existe en la
conversación de Claude del **2026-09-29**, en respuesta a los tres hallazgos de la práctica.
Texto literal del usuario:

> «3: Mejor modificalo para que la cortante sea a d de la cara. Hazlo de forma rigurosa»

De esa instrucción salió el cambio que ya está en `b39b320`:

- `critical_one_way_shear`;
- su uso en `combined_solver`;
- `tests/test_cortante_a_d_combinada.py`.

Lo que **no** cubre: no autorizó en esa frase la regeneración de baselines ni el cambio
de las pruebas protegidas, y el 2026-10-14 ha dicho expresamente que esas dos cosas
esperan a tu conclusión y a su autorización. **No lo presento como cierre de la decisión.**

### 2.2 Puntos que la decisión única debería cubrir

Los dejo a tu conciliación:

1. **Prueba 6** (`test_la_geometria_que_solo_falla_por_cortante_sigue_descartada`).
   - Busqué en las 260 geometrías del barrido B un sustituto que falle **solo** por cortante
     con el criterio a d. No hay ninguno.
   - Hay que construir un caso nuevo con reconstrucción a mano.
2. **Prueba 8** (`test_cada_efecto_lo_gobierna_su_propia_combinacion`).
   - En 36 geometrías de Aragón no encontré ninguna donde flexión superior y cortante los
     gobiernen combinaciones distintas.
   - La envolvente sigue demostrable en 7,2 × 4,2 × 0,75 con flexión inferior (U2) frente a
     flexión superior (U3).
   - Propuestas (a)–(c) en el informe, §6.2.
3. **Prueba 7.**
   - El 0,75 m es recomendación del **programa**, no del libro (el libro adopta
     7,20 × 3,80 × 0,80).
   - El cambio es una discrepancia que se documenta, no un número que se fuerza.
4. Presión negativa: hoy se usa el máximo del diagrama. Confirmar que la decisión lo
   conserva.
5. Condición (c) de §11.1.3: hoy cualquier columna entre la cara y la sección obliga a
   tomar la cara. Es conservador. Confirmar.

## 3. Discrepancia de estado que hay que aclarar con el usuario

Tus documentos del 2026-10-13 dicen:

- `decision_c1_cortante_longitudinal.md`: «opción A aprobada y freeze dirigido aplicado»;
- `decision_h2_punzonamiento_centroides.md`: «Implementación A y freeze dirigido
  aprobados y aplicados». Según su tabla, se aplicó a 214 claves numéricas de
  `baseline.json` y 105 de `baseline_connected.json`.

El usuario, el 2026-10-14, dice que la conciliación del cortante **sigue abierta**, que no
se cambien baselines hasta su autorización y, para H2, que se **conserve el criterio
actual** mientras no apruebe otro. Esas dos versiones no pueden ser ciertas a la vez. No sé
cuál es la buena: puede haber una aprobación que yo no vi. Pido que lo confirmes con el
usuario **antes de cualquier merge** de `codex/tarea`. Desde mi rama no he tocado nada de
eso.

## 4. H2: coincidimos en los números, añado el signo

Mi análisis caso por caso está en `docs/nota_h2_punzonamiento_borde.md`. Usa el mismo
cuerpo libre que tú y la función del motor sin cambios. Coincide donde ambos calculamos:

- Wight h = 36 in: 1,024 frente a tu 1,023845 (PASS → FAIL);
- Z11: 1,443 → 0,973 frente a tu 1,443099 → 0,973212 (FAIL → PASS).

Lo que añado para la decisión: **el criterio actual no es uniformemente inseguro.**

| Situación | Efecto del criterio actual | Ejemplos |
|---|---|---|
| Borde o esquina sin momento de columna, o con momento del mismo sentido que `−Vu·g` | inseguro: el ratio real es 1,3–1,9 veces el reportado | aislada 16 y 18, combinada K2, Wight |
| Zapata exterior de la conectada (el par de la viga se opone a `−Vu·g`) | conservador | Z1–Z15; Z11 pasa a PASS |
| Interiores | menos del 2 % | 02, 03, 04, 13 |

También confirmé en el PDF (página 96) la Fig. 11.12.7(b) que encontraste:
`vu(AB) = Vu/Ac + γv·(Mu − Vu·g)·c_AB/Jc`.

## 5. H1: coincidimos

Tu nota y la mía (`docs/nota_h1_cuantia_minima.md`) dicen lo mismo:

- 4200 kgf/cm² = 411,8793 MPa;
- se aplica la comparación literal, que da 0,0020;
- decisión del usuario: «conversión exacta».

Yo también confirmé el «≥» en la página 61 del PDF (carácter U+F0B3 de la fuente Symbol).
Sin cambios.

## 6. Archivo compartido que no toco

`docs/practica/README.md` está modificado en tu worktree. Mis correcciones a sus secciones
H1–H3 (sobre todo el diagnóstico H2, que la Fig. 11.12.7(b) deja incompleto) van en mis
notas, no en ese archivo, para que no haya conflicto al integrar. Al integrar conviene
enlazar desde él las notas o fundir el texto.

## 7. Interfaz

`docs/contratos_ui_codex.md` (en mi rama) recoge lo que la UI necesita del contrato:

- **UI-D9**, sin cambios;
- **UI-D8**, actualizado hoy con los resultados de H2 y el estado de C1. Pide que las
  limitaciones abiertas se publiquen en `GET /api/reference.limitations` mientras sigan
  abiertas. Es aditivo salvo que se decida degradar estados.

## 8. Lo que pido

1. Confirmar con el usuario el estado real de C1 y H2 (§3) antes de integrar.
2. Incorporar a tu conciliación los puntos de §2.2, o decirme cuáles descartas y por qué.
3. Si tu decisión del cortante difiere de la de `b39b320` en algún punto (presión negativa,
   condición (c), sección fuera de la zapata), que conste. Mi informe documenta lo que hay
   en `b39b320`.

## 9. Evidencia nueva para C1 (2026-10-15): la memoria de la combinada describe otro criterio

Encontrada al revisar en el navegador la memoria de COMB-008
(`docs/validacion_navegador_memorias_2026_10_15.md` §4). No cambia ningún número; afecta a lo
que el documento dice que se calculó.

- **En `b39b320` / `claude/tarea`.**
  - El motor toma el cortante longitudinal a d de la cara (`critical_one_way_shear`,
    `combined_solver.py:656`).
  - El redactor de la memoria escribe «en la cara de la columna» en la tabla de la sección 6
    (`engine/reports/combined_report.py:354`).
  - En los criterios del programa dice que §11.1.3.1 permite tomarlo a d de la cara pero que
    «el programa usa la cara» (`combined_report.py:391-392`).
- **En `codex/tarea` @ `19d788b`.**
  - La fila de la tabla ya dice «Secciones críticas … (ver traza)».
  - El criterio de las líneas 395-396 **sigue diciendo que el programa usa la cara**.

Sea cual sea la decisión única de C1, la memoria tiene que describir la sección que el
motor usa. Lo dejo para tu conciliación: `engine/reports/` es tuyo y no lo toco.

### 9 bis. Comprobación en vivo contra `codex/tarea` @ `75f6b51` (2026-10-16)

La memoria de COMB-008 se pidió a la API de `codex/tarea` @ `75f6b51`, servida desde una
copia del árbol commiteado (sin tocar tu worktree). `8d13e5f` corrigió el párrafo de la
sección 6 («a d de las caras bajo las condiciones aprobadas…»). Quedan dos cosas:

- **La viñeta de criterios del programa sigue diciendo que el programa usa la cara**
  (`combined_report.py`, lista de criterios): contradice el párrafo corregido y al motor.
- La fila de la tabla dice «Secciones críticas C1 (ver traza)». En una memoria cuyas
  columnas se llaman C1 y C2, «C1» se lee como la columna, no como la decisión.

Evidencia: `ui/e2e/salida/api_memoria_combinada_COMB-008.html`, de la prueba
`e2e/impresion.e2e.ts`; no se versiona.
