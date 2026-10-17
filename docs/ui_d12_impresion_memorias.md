# UI-D12 — Memorias imprimibles completas (resuelto)

Fecha: 2026-10-16. Autor: Claude Code, rama `claude/tarea`. Encargo directo del usuario («resuelve
UI-D12»). Toca `engine/reports/`, que es capa de Codex. Por eso el alcance es solo
**presentación de impresión**: no cambia ningún número, estado, texto de ingeniería, contrato ni
baseline.

## 1. Problema

Medido con medios de impresión al ancho útil de un A4 con los márgenes predeterminados de
Ctrl+P (190 mm = 718 px):

- La memoria **conectada** medía 956 px y desbordaban 288 elementos. Su traza perdía las
  columnas Referencia, Estado y Pendiente, de modo que en papel desaparecían «NO VERIFICADA» y
  «TBD-C1» (`docs/validacion_navegador_2026_10_15/conectada_traza_A4_cortada.png`).
- La de la **viga** recortaba hasta 55 px de sus últimas columnas.
- La **combinada** no tenía reglas de impresión: los recuadros se partían entre páginas.

**Causa.** Tablas de anchura automática en las que la columna de sustitución
(`td.eq`, monoespaciada) tiene fichas largas sin puntos de corte. La anchura MÍNIMA de la
tabla supera el papel.

## 2. Solución

Una sola hoja, `engine/reports/print_css.py` (`PRINT_CSS`), insertada en el `<style>` de
`combined_report.py`, `connected_report.py` y `beam_report.py`: una línea en cada uno, más su
`import`. La aislada conserva las suyas, de `html_renderer.py`.

| Regla | Para qué |
|---|---|
| `td.eq, code { overflow-wrap: anywhere }` | permite cortar las fichas largas de la sustitución y del código. Es lo que reduce la anchura mínima de la tabla (`break-word` no la reduce) |
| `svg { max-width: 100%; box-sizing: border-box }` | el diagrama de la combinada medía 2 px más que la página (`width: 100%` más el borde) |
| `@page { size: A4; margin: 12mm 10mm 14mm 10mm }` | página A4 con 190 mm útiles |
| `@media print`: letra y relleno algo menores, cabeceras repetidas, filas y recuadros sin partir, títulos pegados a su contenido | legibilidad en papel |

**Lo que no se hace.** El corte libre **no** se aplica a todas las celdas. Probado: con
`th, td { overflow-wrap: anywhere }` la tabla «cabe», pero encoge las columnas cortas a una
letra. «ÁMBITO», «ESTADO» y «PENDIENTE» quedan en vertical, y «INFO» y «PASS» se parten
(`docs/validacion_ui_d12_2026_10_16/conectada_traza_A4_css_intermedio.png`). En la viga,
«Estado» ocupaba 3 líneas y «PASS» 2.

## 3. Resultado

| Memoria | Antes (718 px) | Después (718 px) | Páginas A4 |
|---|---|---|---|
| Aislada ALT-001 | 0 | 0 | 32 |
| Combinada COMB-008 | 0 desbordes; sin reglas de impresión | 0; con reglas | 5 |
| Viga | 13 elementos, hasta 55 px | 0 | 4 |
| Conectada (recomendada) | 288 elementos, hasta 238 px | **0** | 25 |

Después, la traza de la conectada se lee completa en A4, con sus siete columnas
(`conectada_traza_A4_despues.png`).

## 4. Pruebas

| Prueba | Qué protege | Resultado |
|---|---|---|
| `tests/test_reportes_impresion_ui_d12.py` (6) | hoja con A4, corte de fichas y cabeceras repetidas; solo presentación (sin `content:`, `display: none` ni `visibility`); las tres memorias la insertan; el corte libre **solo** en `td.eq` y `code` | 6 de 6 |
| `ui/e2e/impresion.e2e.ts` (4) | ahora **exige** que cada memoria declare reglas de impresión, cero desbordes a 718 px y **ninguna palabra partida** en cabeceras ni celdas de estado | 4 de 4 |
| Mutación: quitar la hoja de la conectada | — | falla la de Python (1) y la del navegador (conectada) |
| Mutación: `th, td { overflow-wrap: anywhere }` (la versión intermedia) | — | falla la de Python (1) y la del navegador (viga y conectada: «Estado» en 3 líneas, «PASS» en 2) |
| Suite de Python completa | — | 12 fallos, los mismos 12 conocidos de C1 en esta rama; ninguno nuevo |

Dos correcciones de la propia medición, en `ui/e2e/apoyo.ts`:

- **Falso positivo.** En un `<text>` de SVG, Chrome da `scrollWidth` mayor que `clientWidth`
  por el saliente de los glifos aunque el texto quepa (16–17 px en el rótulo del diagrama).
  `scrollWidth` solo se compara en cajas HTML.
- **Falso negativo.** El propio `<svg>` y el ancho del documento no se medían. Ahora sí: así
  apareció el desborde de 2 px del diagrama.

La comprobación de palabras partidas agrupa los rectángulos por solapamiento vertical, para
que un subíndice (`α<sub>s</sub>`) no cuente como otra línea.

## 5. Para Codex: diferencia con `codex/tarea` @ `62e55c1`

`62e55c1` («integrate authorized Claude print styles») incorporó una copia de mis archivos
pendientes **anterior** a la corrección de legibilidad.

- `ui/e2e/apoyo.ts` e `ui/e2e/impresion.e2e.ts` de esa copia coinciden con los de este commit,
  salvo la comprobación de palabras partidas, que es nueva aquí.
- `engine/reports/print_css.py` difiere en **una regla y un párrafo del docstring**:

```diff
-   th, td { padding: 4px 5px; overflow-wrap: anywhere; }
+   th, td { padding: 4px 5px; }
```

Con la línea de `62e55c1`, la traza de la conectada y la de la viga se imprimen con
cabeceras y estados en vertical (evidencia en el §2). La prueba de desbordes lo dejaba pasar;
la de palabras partidas de este commit y
`test_el_corte_libre_solo_en_la_sustitucion_y_el_codigo` lo detectan. Al integrar este commit,
`print_css.py` dará un conflicto de «añadido por ambos»: se resuelve tomando esta versión. No
hay otro conflicto en `engine/reports/`: los bloques `<style>` no se cruzan con los cambios de
texto de Codex (C1, H2 y §15.2.6).

## 6. Evidencia

`docs/validacion_ui_d12_2026_10_16/`: capturas después y con el CSS intermedio, desbordes a
718 px después y páginas de cada PDF A4. La captura de antes está en
`docs/validacion_navegador_2026_10_15/`.
