"""Hoja de estilos de IMPRESIÓN común a las memorias de combinada, conectada y viga (UI-D12).

Solo presentación: no cambia ningún número, estado, texto ni contrato. Resuelve que, al
imprimir en A4, la traza de la conectada perdiera las columnas Referencia, Estado y
Pendiente (la tabla medía 940 px por fichas largas sin cortes en la sustitución) y que la
viga recortara hasta 55 px. La aislada tiene sus propias reglas en `html_renderer.py`.

- `@page` A4 con 10 mm laterales: 190 mm útiles, el ancho con que se mide en
  `ui/e2e/impresion.e2e.ts` (718 px a 96 ppp).
- `overflow-wrap: anywhere` deja cortar una ficha larga en cualquier punto. Es lo que reduce
  la anchura MÍNIMA de una tabla con anchura automática; `break-word` no la reduce. Se aplica
  SOLO a la sustitución (`td.eq`) y al código: puesto en todas las celdas, la tabla encogía
  las columnas cortas a una letra y «ESTADO», «PASS» o «INFO» se leían en vertical.
- Los SVG cuentan su borde dentro del ancho: `width: 100%` + 1 px de borde a cada lado hacía
  que el diagrama de la combinada midiera 2 px más que la página.
- Cabeceras repetidas en cada página, filas y recuadros sin partir, títulos pegados a su
  contenido.

Se inserta tal cual dentro del `<style>` de cada informe: es una cadena normal, no una
f-string, de modo que sus llaves no se duplican.
"""

PRINT_CSS = """
 td.eq, code { overflow-wrap: anywhere; }
 svg { max-width: 100%; box-sizing: border-box; }
 @page { size: A4; margin: 12mm 10mm 14mm 10mm; }
 @media print {
   body { margin: 0; padding: 0; max-width: none; font-size: 12px; }
   table { font-size: 10.5px; }
   th, td { padding: 4px 5px; }
   th { font-size: 9.5px; letter-spacing: .02em; }
   td.eq { font-size: 9.5px; }
   thead { display: table-header-group; }
   tr, .nota, .aviso, .estado, svg { break-inside: avoid; }
   h2, h3 { break-after: avoid; }
 }
"""
