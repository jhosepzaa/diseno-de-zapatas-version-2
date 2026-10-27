"""Endpoints de asociación C3; reutilizan búsquedas reales sin cambiar sus contratos."""
from typing import Annotated, Literal, get_args, get_origin, Union
from html import escape
import json
from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import Field, BaseModel, model_validator
from api import schemas, mapping
from engine.results.mechanism import EngineeringModel
from engine.domain.column_transfer import ColumnTransferRequest
from engine.foundation.column_transfer_adapter import (
    AssociationContext, AssociationSelection, AssociatedTransferResult, content_key,
    make_element, make_support, make_alternative, check_associated_transfer,
)
from engine.reports.local_check_report import render_local_check_report
from engine.units.unit_registry import length_to_m
from engine.results.status import CheckStatus as S


# Campos que el contrato tuvo y RETIRÓ a propósito. Un proyecto anterior que todavía los trae
# no describe otro modelo: describe el mismo con un dato que el motor ya no usa. Se aceptan y
# se ignoran; cualquier otro campo desconocido sigue siendo un 422.
#   design.weights — pesos de optimización, retirados el 2026-10-27 (el orden es por menor
#   volumen de concreto, `engine/optimization/ordering.py`).
RETIRED_FIELDS = {"design": {"weights"}}


def _reject_unknown_fields(value, annotation, path='design'):
    """El endpoint nuevo no hereda extra=ignore de los DTO históricos.

    Un usuario que declara apoyos/identidades no representados debe recibir 422;
    ignorar esos datos permitiría asociar un modelo distinto del que presentó.
    Los campos de `RETIRED_FIELDS` son la excepción declarada.
    """
    if isinstance(annotation,type) and issubclass(annotation,BaseModel) and isinstance(value,dict):
        unknown=value.keys()-annotation.model_fields.keys()-RETIRED_FIELDS.get(path,set())
        if unknown:
            raise ValueError(path+': campos no representados: '+', '.join(sorted(unknown)))
        for key,item in value.items():
            if key in annotation.model_fields:
                _reject_unknown_fields(item,annotation.model_fields[key].annotation,path+'.'+key)
        return
    origin=get_origin(annotation)
    args=get_args(annotation)
    if origin is list and isinstance(value,list):
        for i,item in enumerate(value):_reject_unknown_fields(item,args[0],path+f'[{i}]')
    elif origin is Annotated:
        _reject_unknown_fields(value,args[0],path)
    elif origin is Union or str(origin)=="<class 'types.UnionType'>":
        for candidate in args:
            if candidate is not type(None):_reject_unknown_fields(value,candidate,path)


class _DesignSource(EngineeringModel):
    @model_validator(mode='before')
    @classmethod
    def reject_unsupported_model_data(cls,value):
        if isinstance(value,dict) and isinstance(value.get('design'),dict):
            _reject_unknown_fields(value['design'],cls.model_fields['design'].annotation)
        return value


class IsolatedSource(_DesignSource):
    foundation_type: Literal['aislada']
    design: schemas.DesignRequest


class CombinedSource(_DesignSource):
    foundation_type: Literal['combinada']
    design: schemas.CombinedDesignRequest


class ConnectedSource(_DesignSource):
    foundation_type: Literal['conectada']
    design: schemas.ConnectedDesignRequest


DesignSource = Annotated[IsolatedSource | CombinedSource | ConnectedSource, Field(discriminator='foundation_type')]


class AssociatedTransferRequest(EngineeringModel):
    source: DesignSource
    selection: AssociationSelection
    transfer: ColumnTransferRequest


router=APIRouter(prefix='/column-transfer',tags=['Asociación C3'])


def build_association_context(source: DesignSource) -> AssociationContext:
    # Importación diferida: server registra el router; no se crea una segunda app.
    from api import server
    from engine.optimization.combined_generator import ColumnSpec, build_layout
    source=type(source).model_validate(source.model_dump())
    req=source.design
    key=content_key('calculation',source)
    concrete,_=mapping.build_materials(req.materials,req.units)
    elements=[]; alternatives=[]
    if source.foundation_type=='aislada':
        placement=mapping.build_placement(req.column,req.units)
        loads=mapping.build_loads(req.combinations,req.units,req.load_cases,req.combination_definitions)
        element=make_element('column','Columna aislada',placement.column,loads,placement.model_dump())
        elements=[element]
        response=server.design(req)
        for row in response.table:
            support=make_support(element,'footing',placement,row.B_m,row.L_m,row.h_m,concrete.fc_MPa)
            alternatives.append(make_alternative(key,row.id,S(row.status),[support]))
    elif source.foundation_type=='combinada':
        # La etiqueta solo sirve para resolver el modelo nativo, nunca como clave
        # persistente. Duplicarla hace imposible esa resolución: se rechaza.
        if len({c.label for c in req.columns})!=len(req.columns):
            raise ValueError('Etiquetas de columna duplicadas: asociación ambigua en el modelo combinado.')
        specs=[]; by_label={}
        for c in req.columns:
            col=mapping.build_column(c,req.units)
            loads=mapping.build_loads(c.combinations,req.units,c.load_cases,req.combination_definitions)
            spec=ColumnSpec(label=c.label,column=col,loads=loads,
                distance_from_first_m=length_to_m(c.distance_from_first_m,req.units.length),
                transverse_offset_m=length_to_m(c.transverse_offset_m,req.units.length))
            specs.append(spec)
            element=make_element('column',c.label,col,loads,dict(distance_from_first_m=spec.distance_from_first_m,
                                                               transverse_offset_m=spec.transverse_offset_m))
            elements.append(element); by_label[c.label]=element
        response=server.design_combined(req)
        for row in response.comparison:
            if row.first_column_edge_distance_m is None:
                raise ValueError('Alternativa combinada sin posición resuelta; asociación no demostrable.')
            layout=build_layout(specs,row.length_m,row.width_m,row.first_column_edge_distance_m,
                req.search.longitudinal_direction,row.transverse_shift_m)
            supports=[make_support(by_label[c.label],'shared_footing',c.placement,layout.B_m,layout.L_m,
                                   row.h_m,concrete.fc_MPa) for c in layout.columns]
            alternatives.append(make_alternative(key,row.id,S(row.status),supports))
    else:
        layout=server._build_connected_layout(req)
        conjunto=server._run_connected_search(req)
        by_role={}
        for role in ('exterior','interior'):
            member=getattr(layout,role)
            element=make_element(role,member.label,member.column,member.loads)
            elements.append(element); by_role[role]=element
        # Las rechazadas conservan geometría y estado; nunca se las sustituye por
        # una aceptada. No se usan cargas corregidas del solver en la interfaz.
        records=[(a.id,a.overall_status,a.geometry) for a in conjunto.accepted]
        records.extend(('rechazada',S.FAIL,r.geometry) for r in conjunto.rejected)
        for display,state,g in records:
            supports=[]
            for role in ('exterior','interior'):
                member=getattr(layout,role)
                B,L,h=(getattr(g,role+'_'+p) for p in ('B_m','L_m','h_m'))
                supports.append(make_support(by_role[role],role+'_footing',member.placement_for(B,L),B,L,h,concrete.fc_MPa))
            alternatives.append(make_alternative(key,display,state,supports))
    return AssociationContext(calculation_key=key,foundation_type=source.foundation_type,
                              elements=elements,alternatives=alternatives)


@router.post('/association-context',response_model=AssociationContext)
def association_context(source: DesignSource):
    try:
        return build_association_context(source)
    except ValueError as exc:
        raise HTTPException(422,detail=str(exc)) from exc


def evaluate_association(request):
    try:
        context=build_association_context(request.source)
        return check_associated_transfer(context,request.selection,request.transfer)
    except ValueError as exc:
        raise HTTPException(422,detail=str(exc)) from exc


@router.post('/associated/check',response_model=AssociatedTransferResult)
def associated_check(request: AssociatedTransferRequest):
    return evaluate_association(request)


@router.post('/associated/report',response_class=HTMLResponse)
def associated_report(request: AssociatedTransferRequest):
    result=evaluate_association(request)
    checks=list(result.association_checks)
    if result.verification: checks.extend(result.verification.checks)
    return render_local_check_report(title='Transmisión asociada a alternativa real',
        scope_text='INTERFAZ ASOCIADA. La conformidad local no certifica el diseño global.',
        label=result.status_label,status=result.overall_status,checks=checks,request=request,
        limitations=result.limitations,extra='<h2>Procedencia resuelta por el motor</h2><pre>'+escape(json.dumps(result.provenance,ensure_ascii=False,indent=2))+'</pre>')
