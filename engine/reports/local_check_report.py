"""Presentación HTML común de comprobaciones; nunca recalcula ingeniería."""
from html import escape
import json


def render_local_check_report(*, title, scope_text, label, status, checks, request, limitations, extra=''):
    e=lambda value:escape(str(value))
    rows=[]
    for c in checks:
        values='Sin cálculo resistente' if not c.calculated else f'Demanda {c.demand:.12g}; capacidad {c.capacity:.12g} {c.unit}; razón '+(f'{c.ratio:.12g}' if c.ratio is not None else 'no definida (capacidad no positiva)')
        rows.append(f'''<section data-check="{e(c.id)}"><h2>{e(c.mechanism)} — {e(c.status.value)}</h2>
<p>Combinación: {e(c.combination or 'todas')}. Aplicable: {e(c.applicable)}. Calculado: {e(c.calculated)}. Verificado: {e(c.verified)}.</p>
<p>{e(values)}</p><p>{e(c.equation_symbolic)}</p><pre>{e(c.equation_substituted)}</pre>
<p>{e(c.message)}</p><p>Referencia: {e(c.code_reference)}</p>
<p>Datos faltantes: {e(', '.join(c.missing_data) or 'ninguno')}; pendiente de motor: {e(c.open_tbd or 'ninguno')}.</p>
<ul>{''.join('<li>'+e(h)+'</li>' for h in c.hypotheses)}</ul></section>''')
    return f'''<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)}</title>
<style>body{{font:16px system-ui;max-width:1000px;margin:2rem auto;padding:0 1rem;color:#172b38}}section{{border-top:1px solid #aaa;padding:1rem 0}}pre{{white-space:pre-wrap;overflow-wrap:anywhere}}h2{{font-size:1.15rem}}table{{border-collapse:collapse;width:100%}}td,th{{padding:.3rem;border:1px solid #aaa}}@media print{{section{{break-inside:avoid}}}}</style>
<h1>{e(title)}</h1><p>Estado: <strong>{e(label)} ({e(status.value)})</strong>.</p>
<p>{e(scope_text)} Traza y resultados en SI.</p>{extra}
<p>Fuente E.060 designada por el proyecto: propuesta 2019.</p>
{''.join(rows)}<h2>Limitaciones</h2><ul>{''.join('<li>'+e(v)+'</li>' for v in limitations)}</ul>
<h2>Entrada completa evaluada (SI)</h2><pre>{e(json.dumps(request.model_dump(mode='json'),ensure_ascii=False,indent=2))}</pre></html>'''
