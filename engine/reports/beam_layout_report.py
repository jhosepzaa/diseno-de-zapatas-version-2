"""Memoria del componente comercial de viga; coordenadas provienen del motor."""
from html import escape
from engine.reports.local_check_report import render_local_check_report
from engine.reinforcement.beam_layout import BeamLayoutResult


def render_beam_layout_report(result: BeamLayoutResult) -> str:
    e=lambda value:escape(str(value))
    table='<p>No hay disposición geométricamente válida para representar.</p>'
    if result.geometry_valid:
        table='<table><tr><th>Barra</th><th>Cara</th><th>Diámetro</th><th>x (m)</th><th>z desde arriba (m)</th></tr>'+''.join(
            f'<tr><td>{e(b.id)}</td><td>{e(b.face)}</td><td>{e(b.designation)}</td><td>{b.x_m:.6g}</td><td>{b.z_from_top_m:.6g}</td></tr>' for b in result.bars)+'</table>'
    return render_local_check_report(title='Sección comercial de viga '+result.request.section_id,
        scope_text='SECCIÓN LOCAL. No constituye armado completo de la viga.',label=result.status_label,
        status=result.overall_status,checks=result.checks,request=result.request,limitations=result.limitations,
        extra=f'<p>Estado de las comprobaciones de sección: {e(result.section_status.value)}.</p>'+table)
