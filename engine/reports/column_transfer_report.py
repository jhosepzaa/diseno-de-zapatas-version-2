"""Memoria de interfaz; presenta los valores calculados, sin modificar estados."""
from html import escape
from engine.domain.column_transfer import ColumnTransferResult
from engine.reports.local_check_report import render_local_check_report


def render_column_transfer_report(result: ColumnTransferResult) -> str:
    return render_local_check_report(title='Transmisión en la interfaz '+result.request.interface_id,
        scope_text='INTERFAZ LOCAL. No se evalúa la conformidad de la cimentación completa.',
        label=result.status_label,status=result.overall_status,checks=result.checks,request=result.request,
        limitations=result.limitations,
        extra=f'<p>Tipología: {escape(result.request.foundation_type)}. Alternativa declarada: {escape(result.request.alternative_id or "sin asociación")}. La identidad declarada no demuestra por sí sola correspondencia con una alternativa calculada.</p>')
