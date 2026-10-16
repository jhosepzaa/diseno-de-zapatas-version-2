"""C4: disposición comercial explícita, una capa por cara, sección rectangular.

Reutiliza interacción P-M, mínimo de viga y cortante existentes. El DTO entrega
coordenadas y d reales; no constituye detallado completo de la viga ni sus anclajes.
"""
from __future__ import annotations
from typing import Literal
from pydantic import Field, field_validator, model_validator
from engine.codes.peru.rebar_catalog_peru import rebar_by_designation
from engine.beam.axial_flexure import SectionGeometry
from engine.beam.commercial_section import check_commercial_section
from engine.beam.beam_flexure import beam_minimum_steel
from engine.beam.beam_shear import max_stirrup_spacing_m
from engine.beam.commercial_shear import commercial_shear_demand
from engine.beam.connecting_beam import check_dimensions, confinement_spacing_limit
from engine.results.mechanism import EngineeringModel, MechanismCheck, CheckBuilder
from engine.results.calculation_trace import CalculationTrace
from engine.results.status import CheckStatus as S
from engine.results.vocabulary import StatusLabel, status_label


class CommercialLayer(EngineeringModel):
    designation: str
    count: int = Field(ge=2, le=64, strict=True)

    @field_validator('designation')
    @classmethod
    def known(cls, value):
        rebar_by_designation(value)
        return value


class BeamSectionAction(EngineeringModel):
    name: str = Field(min_length=1, max_length=120)
    type: Literal['FACTORIZADA']
    Pu_kN: float = Field(description='Compresión positiva; acción completa declarada de la sección.')
    Mu_kNm: float = Field(description='Positivo tracciona abajo, negativo arriba.')
    Vu_kN: float


class BeamLayoutRequest(EngineeringModel):
    schema_version: Literal['1'] = '1'
    units: Literal['SI'] = 'SI'
    section_id: str = Field(min_length=1, max_length=120)
    b_m: float = Field(gt=0)
    h_m: float = Field(gt=0)
    clear_span_m: float = Field(gt=0)
    fc_MPa: float = Field(ge=17)
    fy_MPa: float = Field(gt=0, le=420)
    fyt_MPa: float = Field(gt=0, le=420)
    exposure: Literal['CONTRA_SUELO', 'PROTEGIDO']
    side_cover_m: float = Field(ge=0)
    top_cover_m: float = Field(ge=0)
    bottom_cover_m: float = Field(ge=0)
    aggregate_max_mm: float = Field(gt=0)
    top: CommercialLayer
    bottom: CommercialLayer
    stirrup_designation: str
    stirrup_spacing_m: float = Field(gt=0)
    closed_stirrups: bool
    deep_beam_effects: bool = Field(description='Declara si existen regiones de gran peralte por ubicación de cargas/apoyos (§10.7).')
    part_of_lateral_force_system: bool
    actions: list[BeamSectionAction] = Field(min_length=1, max_length=128)

    @field_validator('stirrup_designation')
    @classmethod
    def known(cls, value):
        rebar_by_designation(value)
        return value

    @model_validator(mode='after')
    def unique(self):
        if len({a.name for a in self.actions}) != len(self.actions):
            raise ValueError('Nombres de combinación duplicados.')
        return self


class BeamBarPosition(EngineeringModel):
    id: str
    face: Literal['top', 'bottom']
    designation: str
    diameter_mm: float
    area_mm2: float
    x_m: float = Field(description='Origen en el centro del ancho.')
    z_from_top_m: float


class BeamLayoutResult(EngineeringModel):
    schema_version: Literal['1'] = '1'
    scope: Literal['SECCION_VIGA_UNA_CAPA_POR_CARA'] = 'SECCION_VIGA_UNA_CAPA_POR_CARA'
    request: BeamLayoutRequest
    geometry_valid: bool
    bars: list[BeamBarPosition]
    section: SectionGeometry | None
    checks: list[MechanismCheck]
    trace: CalculationTrace
    section_status: S
    overall_status: S
    status_label: StatusLabel
    complete_beam_design: Literal[False] = False
    limitations: list[str]


def check_beam_layout(request: BeamLayoutRequest) -> BeamLayoutResult:
    req=BeamLayoutRequest.model_validate(request.model_dump())
    out=CheckBuilder(req.section_id)
    stirrup=rebar_by_designation(req.stirrup_designation)
    dt=stirrup.diameter_mm/1000
    sizes={face:rebar_by_designation(getattr(req,face).designation) for face in ('top','bottom')}
    ztop=req.top_cover_m+dt+sizes['top'].diameter_mm/2000
    zbottom=req.h_m-req.bottom_cover_m-dt-sizes['bottom'].diameter_mm/2000
    vertical_clear=zbottom-ztop-(sizes['top'].diameter_mm+sizes['bottom'].diameter_mm)/2000
    cover_min=.075 if req.exposure=='CONTRA_SUELO' else .040
    for face in ('side','top','bottom'):
        actual=getattr(req,face+'_cover_m')
        out.add('cover:'+face,'Recubrimiento '+face,'§7.7.1(a)/(c)',demand=cover_min,capacity=actual,unit='m',
            equation='recubrimiento declarado >= mínimo según exposición',substitution=f'{actual} >= {cover_min} m',
            message='Recubrimiento al exterior del estribo; pueden aplicar mayores por exposición especial/fuego.')
    compression=any(a.Pu_kN>0 for a in req.actions)
    min_interlayer=max(.04 if compression else .025, 1.5*max(v.diameter_mm for v in sizes.values())/1000 if compression else 0,4*req.aggregate_max_mm/3000)
    out.add('vertical_clear','Separación libre entre caras','§7.6.2; §3.3.2(c)',demand=min_interlayer,
        capacity=vertical_clear,unit='m',equation='s_libre_vertical >= max(límite aplicable §7.6: 25 o 40 mm/1.5db, 4 dagg/3)',
        substitution=f'{vertical_clear:.12g} >= {min_interlayer:.12g} m',message='Una capa en cada cara; no se apilan capas adicionales.')
    out.add('aggregate_form','Agregado y encofrado','§3.3.2(a)',demand=req.aggregate_max_mm/1000,
        capacity=min(req.b_m,req.h_m)/5,unit='m',equation='dagg <= min(b,h)/5',
        substitution=f'{req.aggregate_max_mm/1000} <= {min(req.b_m,req.h_m)/5} m',message='Sin dispensa de compactación especial.')
    bars=[]
    compression=any(a.Pu_kN>0 for a in req.actions)
    for face,z in (('top',ztop),('bottom',zbottom)):
        layer=getattr(req,face); size=sizes[face]; db=size.diameter_mm/1000
        xedge=req.b_m/2-req.side_cover_m-dt-db/2
        spacing=2*xedge/(layer.count-1)
        clear=spacing-db
        minimum=max((1.5*db if compression else db),(.04 if compression else .025),4*req.aggregate_max_mm/3000)
        out.add('spacing:'+face,'Separación libre '+face,'§7.6.1/7.6.3; §3.3.2(c)',
            demand=minimum,capacity=clear,unit='m',inputs={'bar_diameter_mm':size.diameter_mm,'count':layer.count},
            equation='s_libre=(b-2(c_lateral+dt+db/2))/(n-1)-db; s_libre>=máximo aplicable',
            substitution=f's_libre={clear:.12g} m; mínimo={minimum:.12g} m',
            hypotheses=['Una capa uniforme; barras dentro de estribo cerrado.',
                        'Con demanda axial de compresión se aplica separación de §7.6.3; sin ella §7.6.1.'],
            message='No se reemplaza una disposición que no cabe por acero ficticio.')
        for i in range(layer.count):
            bars.append(BeamBarPosition(id=f'{face}-{i+1}',face=face,designation=layer.designation,
                diameter_mm=size.diameter_mm,area_mm2=size.area_mm2,x_m=-xedge+i*spacing,z_from_top_m=z))
    physical=vertical_clear>0 and ztop>0 and zbottom<req.h_m and all(c.capacity>0 for c in out.checks if c.id.startswith('spacing:'))
    geometry_valid=physical and not any(c.status==S.FAIL for c in out.checks)
    # Ninguna geometría inválida se entrega como una propuesta dibujable.
    section=None
    slender_scope = req.clear_span_m > 4*req.h_m and not req.deep_beam_effects
    if not slender_scope:
        out.add('deep_beam_scope','Modelo de deformaciones','§10.7.1/10.7.2',status=S.NOT_VERIFIED,tbd='TBD-C15',
                message='El componente esbelto no resuelve regiones de gran peralte; no se calculan capacidades con deformaciones lineales.')
    if geometry_valid and slender_scope:
        section=SectionGeometry(b_m=req.b_m,h_m=req.h_m,d_m=zbottom,d_prime_m=ztop,
            As_bottom_m2=req.bottom.count*sizes['bottom'].area_mm2/1e6,
            As_top_m2=req.top.count*sizes['top'].area_mm2/1e6)
        for face,d in (('bottom',zbottom),('top',req.h_m-ztop)):
            supplied=getattr(section,'As_'+face+'_m2')
            minimum=beam_minimum_steel(req.b_m,req.h_m,d,req.fc_MPa,req.fy_MPa,0)
            out.add('minimum_area:'+face,'Acero mínimo '+face,'§10.5.2',
                demand=minimum.As_min_10_5_2_m2*1e6,capacity=supplied*1e6,unit='mm²',
                equation='As_prov >= 0.22 sqrt(fc) bw d/fy',
                substitution=f'As_prov={supplied*1e6:.12g}; As_min={minimum.As_min_10_5_2_m2*1e6:.12g} mm²',
                message='Mínimo para el peralte real de cada cara; sin exención de losas.')
            # §10.5.1 en PDF designado exige phi Mn >= 1.2 Mcr. No usar
            # As_min_10_5_1 del consumidor legado, que comparaba Mn sin phi.
            pure, pure_converged=check_commercial_section(section,req.fc_MPa,req.fy_MPa,0,1 if face=='bottom' else -1)
            moment_cap=pure.capacity_at_Pu.phi_Mn_kNm if pure.capacity_at_Pu else 0
            out.add('minimum_moment:'+face,'Resistencia mínima '+face,'§10.5.1',
                demand=1.2*minimum.Mcr_kNm if pure_converged else None,capacity=moment_cap if pure_converged else None,unit='kN·m',
                equation='phi Mn_prov >= 1.2 Mcr; Mcr=0.62 sqrt(fc) b h²/6',
                substitution=f'phi Mn={moment_cap:.12g}; 1.2 Mcr={1.2*minimum.Mcr_kNm:.12g} kN·m',
                status=None if pure_converged else S.NOT_VERIFIED,
                message='Comprobación directa del armado real con phi; si no cierra equilibrio, queda NO VERIFICADO.')
        for action in req.actions:
            pm, converged=check_commercial_section(section,req.fc_MPa,req.fy_MPa,action.Pu_kN,action.Mu_kNm)
            cap=pm.capacity_at_Pu.phi_Mn_kNm if pm.capacity_at_Pu else 0.0
            out.add(action.name+':PM','Interacción P-M del armado comercial','§10.2; §10.3.6.2; §9.3.2',combo=action.name,
                demand=abs(action.Mu_kNm) if converged else None,capacity=cap if converged else None,unit='kN·m',status=(S.PASS if pm.status_ok else S.FAIL) if converged else S.NOT_VERIFIED,
                inputs={'Pu_kN':action.Pu_kN,'Mu_kNm':action.Mu_kNm,'phi_Pn_max_kN':pm.phi_Pn_max_kN,
                        'd_bottom_m':zbottom,'d_top_m':req.h_m-ztop},
                equation='(Pu,Mu) dentro del diagrama phi Pn-phi Mn de las barras declaradas',
                substitution=pm.equation_substituted if converged else 'No cerró phi Pn(c)=Pu; no se publica capacidad.',
                message=pm.message if converged else 'Equilibrio no resuelto; no se acepta interpolación como sustitución silenciosa.',
                hypotheses=['Constitutivas P-M existentes; equilibrio refinado por bisección, signo de M y acero desplazando concreto.',
                            'Demanda de sección declarada; no genera acciones E.030 ni verifica toda la viga.'])
            if action.Mu_kNm and action.Pu_kN < .1*req.fc_MPa*section.Ag_m2*1000:
                strain=pm.capacity_at_Pu.eps_t if pm.capacity_at_Pu and converged else None
                out.add(action.name+':ductility','Límite de acero por deformación','§10.3.5',combo=action.name,
                    demand=.004 if strain is not None else None,capacity=strain,unit='adimensional',
                    status=S.NOT_VERIFIED if strain is None else None,
                    equation='epsilon_t >= 0.004 (alternativa a §10.3.4)',substitution=f'epsilon_t={strain}',
                    message='Se verifica ductilidad del armado real en el límite resistente, no solo área suficiente.')
            if action.Pu_kN < 0:
                out.add(action.name+':V_axial','Cortante con acción axial','§11.3.1.2/11.3.1.3',combo=action.name,
                    status=S.NOT_VERIFIED,tbd='TBD-C15',inputs={'Pu_kN':action.Pu_kN,'Vu_kN':action.Vu_kN},
                    message='Tracción axial simultánea: falta resolver el modelo de cortante aplicable; no se usa Vc de flexión pura.')
                continue
            # Ambos sentidos de flexión pueden gobernar d; el mínimo es explícito.
            d=min(zbottom,req.h_m-ztop)
            shear=commercial_shear_demand(abs(action.Vu_kN),req.b_m,req.h_m,d,req.fc_MPa,req.fyt_MPa,action.Pu_kN)
            av=2*stirrup.area_mm2/1e6
            vs=av*req.fyt_MPa*d/req.stirrup_spacing_m*1000
            capv=.85*(shear.Vc_kN+min(vs,shear.Vs_max_kN))
            out.add(action.name+':V','Cortante con estribo declarado',shear.code_reference+'; §9.3.2.3',
                combo=action.name,demand=abs(action.Vu_kN),capacity=capv,unit='kN',
                inputs={'Pu_kN':action.Pu_kN,'Vc_kN':shear.Vc_kN,'Av_m2':av,'d_m':d,'s_m':req.stirrup_spacing_m},
                equation='Vs=Av fyt d/s; phi Vn=0.85[Vc+min(Vs,Vs_max)]',
                substitution=shear.equation_substituted+f'; Av={av:.12g} m²; d={d:.12g} m; Vs={vs:.12g}; phi Vn={capv:.12g} kN',
                message='Dos ramas y área nominal del catálogo, separación realmente declarada.')
            out.add(action.name+':Avs','Refuerzo transversal mínimo/resistente','§11.5.6.2/11.5.7.2',combo=action.name,
                demand=shear.Av_over_s_governing_m,capacity=av/req.stirrup_spacing_m,unit='m²/m',
                equation='Av/s_prov >= max(Av/s_mínimo, Av/s_resistencia)',
                substitution=f'{av/req.stirrup_spacing_m:.12g} >= {shear.Av_over_s_governing_m:.12g} m²/m',
                message='Se reutilizan las exigencias del verificador de cortante existente.')
            conf=confinement_spacing_limit(req.b_m,req.h_m,min(s.diameter_mm for s in sizes.values()))
            resistance_spacing,spacing_ref=max_stirrup_spacing_m(d,vs,shear.fc_for_sqrt_MPa,req.b_m)
            smax=min(conf.spacing_limit_m,resistance_spacing)
            out.add(action.name+':stirrup_spacing','Separación de estribos','§11.5.5; §21.12.3.2',combo=action.name,
                demand=req.stirrup_spacing_m,capacity=smax,unit='m',equation='s <= min(límite §11.5.5, menor dimensión, 300 mm, 16 db)',
                substitution=f'{req.stirrup_spacing_m} <= {smax:.12g} m',message='Estribos de conexión con Vs realmente provisto: '+spacing_ref)
    elif not geometry_valid:
        bars=[]
        out.add('section_not_calculated','Resistencias de sección','§7.6; §7.7',status=S.NOT_VERIFIED,
                message='No se calcula resistencia ni se emiten barras dibujables para una disposición geométricamente inválida.')
    dim=check_dimensions(req.b_m,req.h_m,req.clear_span_m)
    out.add('dimensions','Dimensión mínima de conexión','§21.12.3.2',demand=dim.min_dimension_required_m,
        capacity=dim.min_dimension_provided_m,unit='m',equation='min(b,h)>=min(luz_libre/20,0.450)',
        substitution=f'{dim.min_dimension_provided_m} >= {dim.min_dimension_required_m} m',message='Dimensión mínima de viga de conexión.')
    out.add('closed_stirrups','Estribos cerrados','§21.12.3.2',status=S.PASS if req.closed_stirrups else S.FAIL,
            message=f'Estribos cerrados declarados: {req.closed_stirrups}.')
    if req.h_m > .9:
        out.add('skin_reinforcement','Refuerzo lateral de alma','§9.9.6',status=S.NOT_VERIFIED,tbd='TBD-C15',
                message='Peralte superior a 900 mm requiere refuerzo lateral no representado por dos capas.')
    section_status=S.worst([c.status for c in out.checks])
    out.add('anchorage_pending','Continuidad, anclaje y empalmes','§21.12.3.1; Cap.12',status=S.NOT_VERIFIED,
            tbd='TBD-C15',message='La sección comercial no demuestra desarrollo en los apoyos, continuidad ni empalmes de la viga.')
    if compression:
        out.add('compression_confinement','Confinamiento del acero comprimido','§7.10.5',status=S.NOT_VERIFIED,
            tbd='TBD-C15',message='Interacción P-M calculada; apoyo lateral de cada barra y extremos del estribo requieren detalle.')
    if req.part_of_lateral_force_system:
        out.add('lateral_detail','Detallado sismorresistente','§21.12.3.3; §§21.4/21.5',status=S.NOT_VERIFIED,
            tbd='TBD-C15',message='El detalle sísmico de nudos y extremos no queda demostrado por esta sección.')
    overall=S.worst([c.status for c in out.checks])
    return BeamLayoutResult(request=req,geometry_valid=geometry_valid,bars=bars,section=section,
        checks=out.checks,trace=out.trace,section_status=section_status,overall_status=overall,status_label=status_label(overall),
        limitations=['Componente de sección: no es armado completo de viga.',
                     'Una capa por cara, estribo de dos ramas; sin paquetes, torsión ni refuerzo de alma.',
                     'Concreto normal, barras sin tratamiento, demandas completas declaradas por sección.',
                     'Anclaje, continuidad, empalmes y detalle sísmico deben verificarse adicionalmente.',
                     'No genera automáticamente mínimos de acción E.030 ni sustituye el análisis global.'])
