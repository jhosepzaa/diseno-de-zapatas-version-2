"""Comprobaciones locales auditables compartidas por C3/C4; estados existentes."""
from pydantic import BaseModel, ConfigDict, Field
from engine.results.status import CheckStatus
from engine.results.calculation_trace import CalculationTrace, CalculationTraceEntry
S = CheckStatus
SOURCE = "E.060 designada: propuesta 2019"

class EngineeringModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class MechanismCheck(EngineeringModel):
    id: str
    scope: str
    mechanism: str
    combination: str | None
    applicable: bool | None
    calculated: bool
    verified: bool
    compliant: bool
    status: CheckStatus
    demand: float | None
    capacity: float | None
    unit: str
    ratio: float | None
    inputs: dict[str, float | str | bool]
    equation_symbolic: str
    equation_substituted: str
    code_reference: str
    hypotheses: list[str]
    message: str
    missing_data: list[str] = Field(default_factory=list)
    open_tbd: str | None = None


class CheckBuilder:
    """Una sola representación calculada alimenta DTO y traza; sin aritmética HTML."""
    def __init__(self, scope: str):
        self.scope = scope
        self.checks: list[MechanismCheck] = []
        self.trace = CalculationTrace()

    def add(self, id, mechanism, ref, *, combo=None, demand=None, capacity=None,
            unit="", inputs=None, equation="", substitution="", hypotheses=None,
            status=None, message="", missing=None, applicable=True, tbd=None):
        if status is None:
            status = S.PASS if demand <= capacity else S.FAIL
        calculated = demand is not None and capacity is not None
        ratio = demand / capacity if calculated and capacity > 0 else None
        # Null para capacidad nula o desconocida: JSON nunca emite Infinity/NaN.
        item = MechanismCheck(
            id=id, scope=self.scope, mechanism=mechanism, combination=combo,
            applicable=applicable, calculated=calculated,
            verified=status in (S.PASS, S.FAIL), compliant=status == S.PASS,
            status=status, demand=demand, capacity=capacity, unit=unit, ratio=ratio,
            inputs=inputs or {}, equation_symbolic=equation or "Sin cálculo resistente aplicable",
            equation_substituted=substitution or message,
            code_reference=ref, hypotheses=hypotheses or ["Evaluación limitada al mecanismo y datos explícitos de esta interfaz."],
            message=message, missing_data=missing or [], open_tbd=tbd,
        )
        self.checks.append(item)
        # El contrato histórico de traza exige un número. Sin cálculo se registra
        # un contador de pendientes, explícitamente identificado; no una capacidad cero.
        numeric = capacity if calculated else (1 if status in (S.PASS, S.NOT_VERIFIED, S.WARNING) else 0)
        trace_unit = unit if calculated else ("pendiente sin capacidad calculada" if status in (S.NOT_VERIFIED, S.WARNING) else "indicador (1=condición satisfecha, 0=no satisfecha/no aplicable)")
        self.trace.add(CalculationTraceEntry(
            id=id, scope=self.scope, description=mechanism + ": " + message,
            equation_symbolic=item.equation_symbolic, equation_substituted=item.equation_substituted,
            result_value=numeric, result_unit=trace_unit,
            hypotheses=item.hypotheses, governing_combo=combo, code_name=SOURCE,
            code_reference=ref, status=status, open_tbd=tbd,
        ))
        return item
