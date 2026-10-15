"""Propuestas E.060 §9.2; nunca se aplican desde los solvers ni derivan cargas.

Fuente designada: propuesta E.060 2019, páginas PDF 54–55, verificadas visualmente.
El proyectista revisa aplicabilidad, sentidos, nivel y conjunto de servicio antes
de copiar una propuesta al contrato existente CombinationDefinition.
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, model_validator

from engine.domain.load_cases import ActionLevel, CombinationDefinition, LoadCase, LoadCaseKind
from engine.domain.loads import LoadCombinationType


class CaseIdentity(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=200)
    kind: LoadCaseKind
    level: ActionLevel | None = None

    @model_validator(mode="after")
    def coherent_level(self):
        # Reutiliza la validación existente; las acciones no intervienen aquí.
        LoadCase(name=self.name, kind=self.kind, level=self.level)
        return self


class LoadTemplate(BaseModel):
    model_config = ConfigDict(frozen=True)
    id: str
    article: str
    equation: str
    expression: str
    factors_by_kind: dict[LoadCaseKind, float]
    reversible_kind: LoadCaseKind | None = None
    action_level: ActionLevel | None = None
    application: str
    required_companion: str | None = None
    source_pages: list[int]


def _template(eq, article, expression, factors, application, reversible=None, level=None, companion=None):
    return LoadTemplate(id=f"e060-{eq}", article=article, equation=eq, expression=expression,
                        factors_by_kind=factors, reversible_kind=reversible, action_level=level,
                        application=application, required_companion=companion,
                        source_pages=[54, 55] if eq == "9-10" else [54])


_TEMPLATES = (
    _template("9-1", "9.2.1", "1.4 CM + 1.7 CV", {"CM": 1.4, "CV": 1.7},
              "Resistencia requerida mínima con carga muerta y viva."),
    _template("9-2", "9.2.2", "1.25 (CM + CV ± CVi)", {"CM": 1.25, "CV": 1.25, "CVi": 1.25},
              "Viento declarado a nivel de servicio; considerar ambos sentidos.", "CVi", "SERVICIO", "e060-9-1"),
    _template("9-3", "9.2.2", "0.9 CM ± 1.25 CVi", {"CM": .9, "CVi": 1.25},
              "Viento a nivel de servicio; revisar reducción del efecto estabilizante de CM.", "CVi", "SERVICIO", "e060-9-1"),
    _template("9-2a", "9.2.2", "1.25 (CM + CV) ± CVi", {"CM": 1.25, "CV": 1.25, "CVi": 1.},
              "Viento declarado a nivel de resistencia; considerar ambos sentidos.", "CVi", "RESISTENCIA", "e060-9-1"),
    _template("9-3b", "9.2.2", "0.9 CM ± CVi", {"CM": .9, "CVi": 1.},
              "Viento a nivel de resistencia. La designación 9-3b se conserva como figura en la fuente.", "CVi", "RESISTENCIA", "e060-9-1"),
    _template("9-4", "9.2.3", "1.25 (CM + CV) ± CS", {"CM": 1.25, "CV": 1.25, "CS": 1.},
              "Sismo declarado a nivel de resistencia; considerar ambos sentidos.", "CS", "RESISTENCIA", "e060-9-1"),
    _template("9-5", "9.2.3", "0.9 CM ± CS", {"CM": .9, "CS": 1.},
              "Sismo a nivel de resistencia; considerar ambos sentidos.", "CS", "RESISTENCIA", "e060-9-1"),
    _template("9-4a", "9.2.3", "1.25 (CM + CV ± CS)", {"CM": 1.25, "CV": 1.25, "CS": 1.25},
              "Sismo declarado a nivel de servicio; considerar ambos sentidos.", "CS", "SERVICIO", "e060-9-1"),
    _template("9-4b", "9.2.3", "0.9 CM ± 1.25 CS", {"CM": .9, "CS": 1.25},
              "Sismo declarado a nivel de servicio; considerar ambos sentidos.", "CS", "SERVICIO", "e060-9-1"),
    _template("9-6", "9.2.5", "1.4 CM + 1.7 CV + 1.7 CE", {"CM": 1.4, "CV": 1.7, "CE": 1.7},
              "Incluir CE cuando corresponda al peso/empuje de suelo, agua del suelo u otros materiales.", companion="e060-9-1"),
    _template("9-7", "9.2.5", "0.9 CM + 1.7 CE", {"CM": .9, "CE": 1.7},
              "Aplicable si CM o CV reducen el efecto del empuje lateral; lo determina el proyectista.", companion="e060-9-1"),
    _template("9-8", "9.2.6", "1.4 CM + 1.7 CV + 1.4 CL", {"CM": 1.4, "CV": 1.7, "CL": 1.4},
              "Líquidos con densidades bien definidas y alturas máximas controladas.", companion="e060-9-1"),
    _template("9-9", "9.2.9", "CM + 1.25 CV + CT", {"CM": 1., "CV": 1.25, "CT": 1.},
              "Efectos CT evaluados según §9.2.10; sus valores no los estima esta propuesta.", companion="e060-9-1"),
    _template("9-10", "9.2.9", "1.4 CM + 1.4 CT", {"CM": 1.4, "CT": 1.4},
              "Segunda combinación con CT; efectos evaluados según §9.2.10.", companion="e060-9-1"),
)

REVIEW_NOTE = (
    "Propuesta editable: requiere revisar y confirmar aplicabilidad, casos y sentidos antes de usarla. "
    "No modifica proyectos ni calcula acciones. No es un conjunto completo de diseño: "
    "faltan las combinaciones de servicio declaradas y las demás disposiciones aplicables. "
    "No aplica reducción sísmica al 80 %, incremento de qadm ni factores a cargas ya combinadas."
)


def templates() -> list[LoadTemplate]:
    # No exponer los diccionarios mutables del catálogo compartido a consumidores.
    return [t.model_copy(deep=True) for t in _TEMPLATES]


class TemplateBindingError(ValueError):
    def __init__(self, field: str, message: str):
        super().__init__(message)
        self.field = field


class TemplatePreview(BaseModel):
    template: LoadTemplate
    definitions: list[CombinationDefinition]
    unused_case_names: list[str]
    explicitly_absent_kinds: list[LoadCaseKind]
    requires_confirmation: bool = True
    complete_design_set: bool = False
    note: str = REVIEW_NOTE


def preview(template_id: str, cases: list[CaseIdentity], bindings: dict[LoadCaseKind, list[str]],
            name_prefix: str) -> TemplatePreview:
    """Vincula roles a nombres; cada factor se copia sin derivar P, M ni H."""
    template = next((t for t in templates() if t.id == template_id), None)
    if template is None:
        raise TemplateBindingError("template_id", f"Plantilla desconocida: {template_id}.")
    by_name = {c.name: c for c in cases}
    if len(by_name) != len(cases):
        raise TemplateBindingError("cases", "Los nombres de casos deben ser únicos.")
    if not name_prefix.strip():
        raise TemplateBindingError("name_prefix", "Declare un prefijo de nombre no vacío.")
    required = set(template.factors_by_kind)
    if set(bindings) != required:
        raise TemplateBindingError("bindings", "Declare exactamente los roles de la plantilla: " +
                                   ", ".join(sorted(k.value for k in required)) +
                                   ". CV puede ser [] únicamente como ausencia explícita.")
    selected = set()
    absent = []
    for kind, names in bindings.items():
        if not names:
            if kind is not LoadCaseKind.CV:
                raise TemplateBindingError(f"bindings.{kind.value}", "Este rol requiere al menos un caso.")
            if any(case.kind is kind for case in cases):
                raise TemplateBindingError("bindings.CV", "Hay casos CV declarados: una vinculación vacía no declara su ausencia.")
            absent.append(kind)
        if kind in (LoadCaseKind.CS, LoadCaseKind.CVi) and len(names) != 1:
            raise TemplateBindingError(f"bindings.{kind.value}", "Seleccione una acción/dirección por propuesta; no se combinan ejes automáticamente.")
        for name in names:
            case = by_name.get(name)
            field = f"bindings.{kind.value}"
            if case is None:
                raise TemplateBindingError(field, f"Caso no declarado: {name}.")
            if name in selected:
                raise TemplateBindingError(field, f"Caso vinculado más de una vez: {name}.")
            if case.kind is not kind:
                raise TemplateBindingError(field, f"{name} es {case.kind.value}, no {kind.value}.")
            if kind is template.reversible_kind and case.level is not template.action_level:
                raise TemplateBindingError(field, f"{name} requiere nivel {template.action_level.value} para esta plantilla.")
            selected.add(name)
    definitions = []
    for sign in ((1, -1) if template.reversible_kind else (1,)):
        factors = {}
        for kind, factor in template.factors_by_kind.items():
            for name in bindings[kind]:
                factors[name] = factor * (sign if kind is template.reversible_kind else 1)
        suffix = (" +" if sign == 1 else " −") if template.reversible_kind else ""
        definitions.append(CombinationDefinition(
            name=f"{name_prefix.strip()} / {template.equation}{suffix}",
            type=LoadCombinationType.FACTORIZADA, factors=factors,
            description=f"Propuesta E.060 §{template.article}, ec. {template.equation}. {template.application}",
        ))
    return TemplatePreview(template=template, definitions=definitions,
                           unused_case_names=[c.name for c in cases if c.name not in selected],
                           explicitly_absent_kinds=absent)
