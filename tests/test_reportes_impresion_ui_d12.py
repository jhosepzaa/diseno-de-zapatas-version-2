"""UI-D12 — las memorias de combinada, conectada y viga llevan la hoja de impresión común.

La comprobación de que el resultado CABE en un A4 se hace en un navegador real
(`ui/e2e/impresion.e2e.ts`: cero desbordes a 718 px en las cuatro memorias). Aquí se protege
lo que puede romperse sin navegador: que ningún informe pierda la hoja ni la regla que reduce
la anchura mínima de las tablas, y que la hoja sea solo presentación.
"""
from __future__ import annotations

import re

import pytest

from engine.reports import beam_report, combined_report, connected_report
from engine.reports.print_css import PRINT_CSS


def test_la_hoja_comun_declara_a4_y_corte_de_fichas_largas():
    assert re.search(r"@page\s*\{\s*size:\s*A4", PRINT_CSS)
    assert "@media print" in PRINT_CSS
    assert "overflow-wrap: anywhere" in PRINT_CSS
    assert "display: table-header-group" in PRINT_CSS


def test_la_hoja_solo_es_presentacion():
    """Sin contenido generado ni elementos ocultos: no puede cambiar lo que dice la memoria."""
    assert "content:" not in PRINT_CSS
    assert "display: none" not in PRINT_CSS
    assert "visibility" not in PRINT_CSS


@pytest.mark.parametrize("modulo", [combined_report, connected_report, beam_report])
def test_cada_informe_inserta_la_hoja_en_su_estilo(modulo):
    import inspect

    fuente = inspect.getsource(modulo)
    assert "from engine.reports.print_css import PRINT_CSS" in fuente
    assert "{PRINT_CSS}</style>" in fuente


def test_el_corte_libre_solo_en_la_sustitucion_y_el_codigo():
    """`overflow-wrap: anywhere` en todas las celdas hacía que la tabla encogiera las columnas
    cortas a una letra: «ESTADO», «PASS» o «INFO» se imprimían en vertical (2026-10-16). Solo
    la sustitución (`td.eq`) y el código pueden cortarse en cualquier punto."""
    reglas = [linea.strip() for linea in PRINT_CSS.splitlines() if "anywhere" in linea]
    assert reglas, "la hoja debe permitir cortar las sustituciones largas"
    for regla in reglas:
        selectores = {s.strip() for s in regla.split("{", 1)[0].split(",")}
        assert selectores <= {"td.eq", "code"}, regla
