"""Asociación C3 por contenido: sin índices, ranking ni ids de barrido como claves.

El contexto se construye en servidor desde el diseño recalculado. No se aceptan
contextos ni estados estructurales enviados por el cliente al endpoint asociado.
"""
from __future__ import annotations
import hashlib
import json
from math import isclose
from typing import Literal
from pydantic import Field
from engine.domain.column_transfer import ColumnTransferRequest, ColumnTransferResult, TransferAction
from engine.foundation.column_transfer import check_column_transfer
from engine.results.mechanism import EngineeringModel, CheckBuilder, MechanismCheck
from engine.results.status import CheckStatus as S
from engine.results.calculation_trace import CalculationTrace
from engine.results.vocabulary import status_label, StatusLabel


def content_key(kind: str, value) -> str:
    def canonical(v):
        if hasattr(v, 'model_dump'):
            v = v.model_dump(mode='json')
        if isinstance(v, dict):
            return {k: canonical(x) for k, x in sorted(v.items())}
        if isinstance(v, list):
            return sorted((canonical(x) for x in v), key=lambda x: json.dumps(x, sort_keys=True))
        return v
    raw = json.dumps(canonical(value), sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(',', ':'))
    return kind + ':' + hashlib.sha256(raw.encode('utf-8')).hexdigest()


class AssociationElement(EngineeringModel):
    key: str
    label: str
    source_role: str
    element_type: Literal['COLUMNA'] = 'COLUMNA'
    actions: list[TransferAction]


class ReceivingSupport(EngineeringModel):
    key: str
    element_key: str
    role: str
    column_x_m: float = Field(gt=0)
    column_y_m: float = Field(gt=0)
    support_x_m: float = Field(gt=0)
    support_y_m: float = Field(gt=0)
    support_depth_m: float = Field(gt=0)
    offset_x_m: float
    offset_y_m: float
    fc_support_MPa: float = Field(gt=0)


class AssociationAlternative(EngineeringModel):
    key: str
    display_id: str
    status: S
    supports: list[ReceivingSupport]


class AssociationContext(EngineeringModel):
    schema_version: Literal['1'] = '1'
    calculation_key: str
    foundation_type: Literal['aislada','combinada','conectada']
    units: Literal['SI'] = 'SI'
    elements: list[AssociationElement]
    alternatives: list[AssociationAlternative]
    limitations: list[str] = Field(default_factory=lambda: [
        'Claves por contenido del cálculo, elemento y geometría; no son identidades BIM persistentes.',
        'El modelo de origen representa columnas; no representa muros, pedestales ni reparto entre múltiples apoyos.',
        'El contexto no completa materiales de columna, armado ni anclajes ausentes.',
    ])


class AssociationSelection(EngineeringModel):
    calculation_key: str
    alternative_key: str
    element_key: str
    support_key: str


class AssociatedTransferResult(EngineeringModel):
    schema_version: Literal['1'] = '1'
    selection: AssociationSelection
    association_status: S
    overall_status: S
    status_label: StatusLabel
    foundation_compliance_assessed: Literal[False] = False
    association_checks: list[MechanismCheck]
    trace: CalculationTrace
    verification: ColumnTransferResult | None
    provenance: dict[str, str | dict[str,str]]
    limitations: list[str]


def make_element(source_role, label, column, loads, location=None):
    actions = [TransferAction(name=a.name, type='FACTORIZADA', P_kN=a.P_kN,
        Mx_kNm=a.Mx_kNm, My_kNm=a.My_kNm, Hx_kN=a.Hx_kN, Hy_kN=a.Hy_kN,
        includes_seismic_loads=a.includes_seismic_loads) for a in loads.factored]
    key = content_key('element', dict(role=source_role,label=label,column=column.model_dump(),
                                    actions=[a.model_dump() for a in actions],location=location))
    return AssociationElement(key=key,label=label,source_role=source_role,actions=actions)


def make_support(element, role, placement, B, L, h, fc):
    data=dict(element_key=element.key,role=role,column_x_m=placement.column.bx_m,
        column_y_m=placement.column.by_m,support_x_m=B,support_y_m=L,support_depth_m=h,
        offset_x_m=placement.offset_x_m,offset_y_m=placement.offset_y_m,fc_support_MPa=fc)
    return ReceivingSupport(key=content_key('support',data),**data)


def make_alternative(calculation_key, display_id, state, supports):
    key=content_key('alternative',dict(calculation_key=calculation_key,
                                     supports=[s.model_dump() for s in supports]))
    return AssociationAlternative(key=key,display_id=display_id,status=state,supports=supports)


def check_associated_transfer(context: AssociationContext, selection: AssociationSelection,
                              transfer: ColumnTransferRequest) -> AssociatedTransferResult:
    context=AssociationContext.model_validate(context.model_dump())
    transfer=ColumnTransferRequest.model_validate(transfer.model_dump())
    out=CheckBuilder(transfer.interface_id)
    provenance: dict = dict(calculation_key=context.calculation_key,element_key=selection.element_key,
        support_key=selection.support_key,alternative_key=selection.alternative_key)
    verification=None
    def issue(id, message, state=S.FAIL, tbd=None):
        out.add('association:'+id,'Asociación elemento–apoyo–alternativa','Contrato C3 de procedencia',
                status=state,message=message,tbd=tbd,hypotheses=['Se exige identidad por contenido y correspondencia completa; no se infiere por orden.',
                    f'Contexto {selection.calculation_key}; elemento {selection.element_key}; apoyo {selection.support_key}; alternativa {selection.alternative_key}.'])
    def finish():
        assoc=S.worst([c.status for c in out.checks]) if out.checks else S.PASS
        states=[assoc]
        if verification is not None: states.append(verification.overall_status)
        alt_state=provenance.get('alternative_status')
        if alt_state: states.append(S(alt_state))
        state=S.worst(states)
        trace=CalculationTrace(entries=list(out.trace.entries))
        if verification is not None: trace.entries.extend(verification.trace.entries)
        return AssociatedTransferResult(selection=selection,association_status=assoc,overall_status=state,
            status_label=status_label(state),association_checks=out.checks,trace=trace,verification=verification,
            provenance=provenance,limitations=context.limitations+[
                'Conformidad local no certifica cimentación, columna ni cobertura de todas las combinaciones.',
                'Un estado pendiente del diseño de origen permanece en el resultado asociado.'])
    if selection.calculation_key!=context.calculation_key:
        issue('stale','La petición calculada cambió; solicite un contexto nuevo.')
        return finish()
    elements=[e for e in context.elements if e.key==selection.element_key]
    alternatives=[a for a in context.alternatives if a.key==selection.alternative_key]
    if len(elements)!=1:
        issue('element','Elemento inexistente.' if not elements else 'Identidad de elemento ambigua.',
              S.FAIL if not elements else S.NOT_VERIFIED)
        return finish()
    if len(alternatives)!=1:
        issue('alternative','Alternativa inexistente.' if not alternatives else 'Geometría alternativa ambigua.',
              S.FAIL if not alternatives else S.NOT_VERIFIED)
        return finish()
    element,alternative=elements[0],alternatives[0]
    provenance.update(element_label=element.label,source_role=element.source_role,
                      alternative_display_id=alternative.display_id,alternative_status=alternative.status.value)
    if alternative.status==S.FAIL:
        issue('rejected','La alternativa de origen está rechazada; no se emite una comprobación asociada conforme.')
        return finish()
    supports=[s for s in alternative.supports if s.element_key==element.key]
    if len(supports)!=1:
        issue('supports','Elemento sin apoyo receptor.' if not supports else
              'El elemento tiene múltiples apoyos; falta un modelo de reparto de acciones.', S.NOT_VERIFIED,
              tbd='TBD-C14' if supports else None)
        return finish()
    support=supports[0]
    if support.key!=selection.support_key:
        issue('support','El apoyo solicitado no recibe al elemento seleccionado en esta alternativa.')
    if transfer.foundation_type!=context.foundation_type or transfer.element_type!=element.element_type:
        issue('type','Tipología o tipo de elemento incompatible con el modelo de origen.')
    if transfer.alternative_id not in (None,alternative.key):
        issue('declared_id','alternative_id debe ser la clave estable del contexto o null; no un id de barrido.')
    for field in ('column_x_m','column_y_m','support_x_m','support_y_m','support_depth_m','offset_x_m','offset_y_m'):
        if not isclose(getattr(transfer.geometry,field),getattr(support,field),rel_tol=1e-10,abs_tol=1e-10):
            issue('geometry:'+field,f'{field} no corresponde a la geometría SI de la alternativa.')
    if transfer.materials.fc_support_MPa is None:
        issue('material','Debe confirmar explícitamente fc_support_MPa del apoyo calculado.',S.NOT_VERIFIED)
    elif not isclose(transfer.materials.fc_support_MPa,support.fc_support_MPa,rel_tol=1e-10,abs_tol=1e-10):
        issue('material','fc_support_MPa no corresponde al concreto de cimentación del cálculo de origen.')
    original={a.name:a for a in element.actions}
    declared={a.name:a for a in transfer.actions}
    if len(original)!=len(element.actions) or len(declared)!=len(transfer.actions):
        issue('combinations','Nombres de combinación ambiguos.',S.NOT_VERIFIED)
    elif original.keys()!=declared.keys():
        issue('combinations','Se requiere el conjunto completo de combinaciones factorizadas del elemento.')
    else:
        for name,action in original.items():
            other=declared[name]
            if any(not isclose(getattr(action,k),getattr(other,k),rel_tol=1e-10,abs_tol=1e-10)
                   for k in ('P_kN','Mx_kNm','My_kNm','Hx_kN','Hy_kN')) or action.includes_seismic_loads!=other.includes_seismic_loads:
                issue('actions:'+name,'Acciones o bandera sísmica distintas en '+name+'. No usar reacciones redistribuidas.')
    if out.checks: return finish()
    provenance['combinations']={a.name:content_key('combination',a) for a in element.actions}
    issue('identity','Correspondencia geométrica, material y acciones demostrada para el contexto calculado.',S.PASS)
    evaluated=transfer.model_copy(update={'alternative_id':alternative.key})
    verification=check_column_transfer(evaluated)
    return finish()
