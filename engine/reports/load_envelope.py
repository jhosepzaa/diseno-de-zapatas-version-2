"""Combinaciones de carga y envolvente en la memoria de cálculo (2026-10-23).

Una sola implementación para la combinada y la conectada; la aislada reutiliza su tabla de
combinaciones con la misma columna de expresión. Presenta lo que el motor ya derivó —las
combinaciones de cada columna, con su expresión, y la combinación que gobernó cada
verificación según la traza—: no calcula nada.

Con el conjunto generado por el programa (`combination_set = "E060_E030"`) la sección lo
dice y cita el criterio. Así la memoria muestra la envolvente COMPLETA: todas las
combinaciones y cuál manda en cada verificación, que no tiene por qué ser la misma.
"""

from __future__ import annotations

from html import escape

from engine.domain.loads import LoadCaseSet
from engine.reports.report_units import ReportUnits

DECLARED_COMBINATIONS_NOTE = (
    "Combinaciones declaradas por el proyectista. Las de SERVICIO dimensionan la zapata frente al "
    "suelo (E.060 §15.2.2); las FACTORIZADAS diseñan el concreto (E.060 §15.2.1)."
)


def _e(texto: object) -> str:
    return escape(str(texto))


def combinations_table_html(cargas: LoadCaseSet, u: ReportUnits) -> str:
    filas = "".join(
        f"<tr><td><b>{_e(c.name)}</b></td><td>{_e(c.type.value)}</td><td>{_e(c.description or '—')}</td>"
        f"<td class='num'>{u.fmt(c.P_kN, 'force', 1)}</td>"
        f"<td class='num'>{u.fmt(c.Mx_kNm, 'moment', 1)}</td>"
        f"<td class='num'>{u.fmt(c.My_kNm, 'moment', 1)}</td>"
        f"<td class='num'>{u.fmt(c.Hx_kN, 'force', 1)}</td>"
        f"<td class='num'>{u.fmt(c.Hy_kN, 'force', 1)}</td></tr>"
        for c in (*cargas.service, *cargas.factored)
    )
    return (
        "<table><thead><tr><th>Nombre</th><th>Tipo</th><th>Expresión</th>"
        f"<th>P ({_e(u.label('force'))})</th><th>Mx ({_e(u.label('moment'))})</th>"
        f"<th>My ({_e(u.label('moment'))})</th><th>Hx ({_e(u.label('force'))})</th>"
        f"<th>Hy ({_e(u.label('force'))})</th></tr></thead>"
        f"<tbody>{filas}</tbody></table>"
    )


def governing_table_html(entradas) -> str:
    """La combinación que gobernó cada verificación, tal como la registró el solver."""
    filas = "".join(
        f"<tr><td>{_e(e.scope + ' · ' if e.scope else '')}{_e(e.description)}</td>"
        f"<td><b>{_e(e.governing_combo)}</b></td><td>{_e(e.status.value)}</td></tr>"
        for e in entradas
        if e.governing_combo
    )
    if not filas:
        return ""
    return (
        "<table><thead><tr><th>Verificación</th><th>Combinación que gobierna</th>"
        f"<th>Estado</th></tr></thead><tbody>{filas}</tbody></table>"
    )


def envelope_section_html(
    columnas: list[tuple[str, LoadCaseSet]], entradas, u: ReportUnits, nota: str | None,
    titulo: str, nivel: str = "h2",
) -> str:
    """Sección completa: origen de las combinaciones, tabla por columna y gobernantes."""
    sub = "h3" if nivel == "h2" else "h4"
    tablas = "".join(
        f"<{sub}>{_e(etiqueta)}</{sub}>{combinations_table_html(cargas, u)}"
        for etiqueta, cargas in columnas
    )
    gobierna = governing_table_html(entradas)
    return (
        f"<{nivel}>{_e(titulo)}</{nivel}>"
        f"<p class='nota'>{_e(nota or DECLARED_COMBINATIONS_NOTE)}</p>"
        f"<p class='nota'>La envolvente no es una sola combinación: cada verificación toma la "
        f"suya. P, M y H son los de la columna en cada combinación, sin el peso propio, que el "
        f"motor añade. En las presiones de suelo el sismo a nivel de resistencia entra ×0,8 "
        f"cuando la reducción está activa (E.030 art. 29); la traza lo registra en cada "
        f"combinación.</p>"
        f"{tablas}"
        + (f"<{sub}>Combinación que gobierna cada verificación</{sub}>{gobierna}" if gobierna else "")
    )
