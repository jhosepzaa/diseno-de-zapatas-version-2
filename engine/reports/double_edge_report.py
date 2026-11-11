"""Memoria de cálculo del doble lindero (Fase 13, paso 5).

CLAUDE.md §14: indica la alternativa, su estado con el rótulo del vocabulario único, qué no es
conforme, los TBD y las limitaciones. Presenta; no calcula ni reinterpreta ningún estado. Cada
corrida reutiliza la memoria de la corrida, de modo que no hay una segunda redacción de lo mismo.
"""

from __future__ import annotations

import html
import re

from engine.foundation.double_edge import DoubleEdgeResult, EJE_POR_EJE_NOTE, REACTION_NOTE, TORSION_NOTE
from engine.optimization.double_edge_generator import DoubleEdgeAlternative
from engine.reports.combined_report import render_combined_report_html
from engine.reports.report_units import ReportUnits
from engine.results.status import CheckStatus
from engine.results.vocabulary import status_label


def _e(texto: object) -> str:
    return html.escape(str(texto))


def _abiertos(result: DoubleEdgeResult) -> tuple[str, ...]:
    entradas = list(result.trace.entries) + list(result.line_a.trace.entries) + list(result.line_b.trace.entries)
    return tuple(sorted({e.open_tbd for e in entradas if e.open_tbd}))


def alternative_status_label(result: DoubleEdgeResult) -> str:
    return status_label(result.overall_status, _abiertos(result))


def _cuerpo(documento: str) -> tuple[str, str]:
    """(estilos, contenido del body) de una memoria autocontenida."""
    estilos = "".join(re.findall(r"<style>.*?</style>", documento, re.S))
    m = re.search(r"<body[^>]*>(.*)</body>", documento, re.S)
    return estilos, (m.group(1) if m else documento)


def _tabla_lejanas(result: DoubleEdgeResult, u: ReportUnits) -> str:
    if not result.far_footings:
        return ""
    buscadas = set(result.far_footings_searched)
    filas = "".join(
        f"<tr><td>{_e(nombre)}</td><td>{_e(u.resultado(z.B_m, 'm')[0])} × {_e(u.resultado(z.L_m, 'm')[0])}</td>"
        f"<td>{_e(u.resultado(z.h_m, 'm')[0])}</td>"
        f"<td>{'buscada por el programa' if nombre in buscadas else 'declarada'}</td>"
        f"<td>{_e(status_label(z.overall_status, ()))}</td></tr>"
        for nombre, z in result.far_footings.items()
    )
    nota = (
        "Las declaradas se verifican con las cargas corregidas, en la traza. Las buscadas son las de menor "
        "volumen, cuadradas, cuyo eje no despega y que no fallan: heurística de búsqueda, no un criterio de "
        "diseño, y se verifican igual."
    )
    return (
        "<h2>Zapatas concéntricas de las vigas que no llegan a la otra corrida</h2>"
        f"<p class='nota'>{nota}</p>"
        "<table><thead><tr><th>Zapata</th><th>B × L</th><th>h</th><th>Dimensiones</th><th>Estado</th></tr></thead>"
        f"<tbody>{filas}</tbody></table>"
    )


def _tabla_combinadas_lejanas(result: DoubleEdgeResult, u: ReportUnits) -> str:
    if not result.far_lines:
        return ""
    filas = []
    for nombre, z in result.far_lines.items():
        lay = result.far_line_sides[nombre].layout
        largo, ancho = lay.longitudinal_length_m, lay.transverse_width_m
        inicio = min(lay.longitudinal_position_m(c) for c in lay.columns)
        filas.append(
            f"<tr><td>{_e(nombre)}</td><td>{_e(u.resultado(largo, 'm')[0])} × {_e(u.resultado(ancho, 'm')[0])}</td>"
            f"<td>{_e(u.resultado(z.h_m, 'm')[0])}</td><td>{_e(u.resultado(inicio, 'm')[0])}</td>"
            f"<td>{_e(status_label(z.overall_status, ()))}</td></tr>"
        )
    nota = (
        "Combinadas interiores del sistema (V3): al final de una viga o en medio de un eje que pasa por ellas. Su largo parte del que centra la resultante "
        "de la combinación permanente contra su lindero y se alarga por el extremo lejano, nunca hacia el "
        "lindero, solo lo que falte para desarrollar la barra inferior longitudinal (entrada far_line_length "
        "de su traza). El ancho y el peralte son los de menor volumen que no fallan: heurística de búsqueda."
    )
    return (
        "<h2>Combinadas interiores del sistema</h2>"
        f"<p class='nota'>{nota}</p>"
        "<table><thead><tr><th>Combinada</th><th>Largo × ancho</th><th>h</th>"
        "<th>Lindero a la primera columna</th><th>Estado</th></tr></thead>"
        f"<tbody>{''.join(filas)}</tbody></table>"
    )


def render_double_edge_report_html(
    alternative: DoubleEdgeAlternative, titulo: str, units: ReportUnits | None = None,
    *, label_a: str = "A", label_b: str = "B", loads_a=None, loads_b=None, combinations_note: str | None = None,
) -> str:
    u = units or ReportUnits()
    r = alternative.result
    tbd = _abiertos(r)
    rotulo = alternative_status_label(r)
    filas_vigas = "".join(
        f"<tr><td>{_e(et)}</td><td>{_e(u.resultado(luz, 'm')[0])}</td>"
        f"<td>{_e(u.resultado(v.Mu_negative_kNm, 'kN·m')[0])}</td>"
        f"<td>{_e(u.resultado(v.shear.Vu_kN, 'kN')[0])}</td>"
        f"<td>{v.As_negative_m2 * 1e4:.2f} / {v.As_positive_m2 * 1e4:.2f}</td>"
        f"<td>{_e(status_label(v.status, ()))}</td></tr>"
        for et, v, luz in zip(r.beam_labels, r.beams, r.beam_clear_spans_m)
    )
    no_conformes = [e for e in r.trace.entries if e.status not in (CheckStatus.PASS, CheckStatus.INFO)]
    lista_nc = "".join(
        f"<li><code>{_e(e.scope or '—')}/{_e(e.id)}</code>: {_e(e.status.value)}"
        f"{' (' + _e(e.open_tbd) + ')' if e.open_tbd else ''}. {_e(e.description)}</li>"
        for e in no_conformes
    ) or "<li>Ninguna en el sistema. Cada corrida lista las suyas abajo.</li>"
    filas_traza = "".join(
        f"<tr><td>{_e(e.scope or '—')}</td><td>{_e(e.id)}</td>"
        f"<td>{_e(e.description)}<br>Resultado: {_e(u.resultado(e.result_value, e.result_unit)[0])}</td>"
        f"<td class='eq'>{_e(e.equation_substituted)}</td>"
        f"<td>{_e(e.code_name)} {_e(e.code_reference)}</td>"
        f"<td>{_e(e.status.value)}</td><td>{_e(e.open_tbd) if e.open_tbd else '—'}</td></tr>"
        for e in r.trace.entries
    )
    doc_a = render_combined_report_html(
        r.line_a, f"Corrida {label_a}", units=u, loads=loads_a, es_corrida=True, combinations_note=combinations_note,
    )
    doc_b = render_combined_report_html(
        r.line_b, f"Corrida {label_b}", units=u, loads=loads_b, es_corrida=True, combinations_note=combinations_note,
    )
    estilos, cuerpo_a = _cuerpo(doc_a)
    _, cuerpo_b = _cuerpo(doc_b)
    cuerpos_lejanos = "".join(
        f"<hr><section>{_cuerpo(render_combined_report_html(z, f'Combinada {nombre}', units=u, combinations_note=combinations_note))[1]}</section>"
        for nombre, z in r.far_lines.items()
    )
    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<title>{_e(titulo)}</title>{estilos}</head><body>
<h1>{_e(titulo)}</h1>
<p><b>Tipología:</b> dos corridas en linderos opuestos unidas por vigas de conexión (doble lindero).
<b>Alternativa:</b> {_e(alternative.id)}. <b>Estado:</b> {_e(rotulo)}.
{('<b>Pendientes abiertos:</b> ' + _e(', '.join(tbd)) + '.') if tbd else ''}</p>
<h2>Geometría</h2>
<table><tbody>
<tr><th>Corrida {_e(label_a)}</th><td>ancho {_e(u.resultado(alternative.width_a_m, 'm')[0])}, peralte {_e(u.resultado(alternative.h_a_m, 'm')[0])}</td></tr>
<tr><th>Corrida {_e(label_b)}</th><td>ancho {_e(u.resultado(alternative.width_b_m, 'm')[0])}, peralte {_e(u.resultado(alternative.h_b_m, 'm')[0])}</td></tr>
<tr><th>Volumen de concreto</th><td>{alternative.concrete_volume_m3:.2f} m³ (corridas y vanos libres de las vigas)</td></tr>
<tr><th>Masa de acero</th><td>{alternative.steel_mass_kg:.0f} kg, sin acero superior aparte, estribos ni anclajes: es para ordenar, no un metrado</td></tr>
</tbody></table>
<h2>Modelo</h2>
<ul>
<li>{_e(EJE_POR_EJE_NOTE)}</li>
<li>Cada viga se resuelve como un cuerpo rígido con la misma recta de presión sobre sus dos tramos
tributarios (L1 A). No es exigencia de la norma: E.060 §15.2.6 pide evaluar la conexión según su rigidez,
y la respuesta la da el proyectista.</li>
<li>{_e(REACTION_NOTE)}</li>
<li>{_e(TORSION_NOTE)}</li>
<li>Lo que la viga entrega a la corrida entra como una carga sin sección en su eje: no punzona.</li>
</ul>
<h2>Vigas de conexión</h2>
<table><thead><tr><th>Viga</th><th>Vano libre</th><th>Mu⁻</th><th>Vu</th><th>As⁻ / As⁺ (cm²)</th><th>Estado</th></tr></thead>
<tbody>{filas_vigas}</tbody></table>
{_tabla_lejanas(r, u)}
{_tabla_combinadas_lejanas(r, u)}
<h2>Verificaciones del sistema que no son conformes</h2>
<ul>{lista_nc}</ul>
<h2>Traza del sistema, de las vigas y de la torsión</h2>
<p class="nota">La traza está en SI; el resultado de cada entrada, en las unidades elegidas.</p>
<table class="trace-print trace-7"><thead><tr><th>Ámbito</th><th>Id</th><th>Verificación y resultado</th>
<th>Sustitución (SI de la norma)</th><th>Referencia</th><th>Estado</th><th>Pendiente</th></tr></thead>
<tbody>{filas_traza}</tbody></table>
<hr><section>{cuerpo_a}</section>
<hr><section>{cuerpo_b}</section>
{cuerpos_lejanos}
</body></html>"""
