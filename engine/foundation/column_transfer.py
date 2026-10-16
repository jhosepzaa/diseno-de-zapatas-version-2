"""Verificación aditiva E.060 §15.8 para interfaz rectangular en obra.

Modelo v1: acciones concéntricas N/H, barras verticales separadas por función,
concreto normal, barras rectas continuas o ganchos estándar con detalle explícito. N-M requiere distribución resistente
no disponible en este módulo; se conserva la demanda y se bloquea PASS.
No invocado por los optimizadores: no modifica aceptación ni referencias previas.
"""
from __future__ import annotations

from math import hypot, sqrt
from engine.reinforcement.column_anchors import check_standard_hook, check_hook_clearance
from engine.domain.column_transfer import ColumnTransferRequest, ColumnTransferResult
from engine.codes.peru.rebar_catalog_peru import rebar_by_designation
from engine.codes.peru.e060_development import development_length_eq_12_1, SQRT_FC_MAX_MPA
from engine.results.status import CheckStatus as S
from engine.results.vocabulary import status_label
from engine.results.mechanism import CheckBuilder

SOURCE = "E.060 designada: propuesta 2019"
LIMITATIONS = [
    "Resultado exclusivo de la interfaz declarada; no verifica la cimentación, columna ni estabilidad global.",
    "Modelo v1: concreto normal, apoyo prismático rectangular, barras verticales rectas o ganchos estándar detallados y acciones concéntricas N/H.",
    "N-M biaxial, conectores, prefabricados, articulaciones y empalmes requieren verificaciones adicionales; ganchos exigen detalle geométrico explícito.",
    "No se acredita la compresión permanente como resistencia de fricción ni se comparte acero entre fuerza axial y fricción.",
    "Las acciones se reciben ya factorizadas en el centro de la interfaz; no son reacciones redistribuidas de la zapata conectada.",
    "No demuestra cobertura del conjunto de combinaciones ni detallado sísmico completo de columna y cimentación.",
]


def bearing_geometry(g):
    """Pirámide 1V:2H, §2.1 A2 y figura 10.17.1, contenida en apoyo prismático."""
    margins = [(g.support_x_m-g.column_x_m)/2-g.offset_x_m,
               (g.support_x_m-g.column_x_m)/2+g.offset_x_m,
               (g.support_y_m-g.column_y_m)/2-g.offset_y_m,
               (g.support_y_m-g.column_y_m)/2+g.offset_y_m]
    spread = max(0.0, min(*margins, 2*g.support_depth_m))
    a1 = g.column_x_m*g.column_y_m
    a2 = (g.column_x_m+2*spread)*(g.column_y_m+2*spread)
    factor = min(2.0, sqrt(a2/a1)) if min(margins) > 0 else 1.0
    return a1, a2, factor, min(margins)


def _anchor_checks(req, out, tension_required):
    """Cap.12 a fy completo; Ktr=0, barras verticales sin tratamiento, lambda=1.

    Las coordenadas determinan cb; no reutiliza la geometría horizontal de parrilla.
    El cálculo general de tracción sí reutiliza la implementación existente.
    """
    g, m = req.geometry, req.materials
    envelopes = {}
    for bar in req.bars or []:
        size = rebar_by_designation(bar.designation)
        db = size.diameter_mm / 1000
        in_tension = tension_required or bar.role == "FRICCION"
        for side in ("supported", "support"):
            key = f"anchor:{bar.id}:{side}"
            anchor = getattr(bar, side+"_anchor")
            fc = getattr(m, "fc_"+side+"_MPa")
            missing = [p for p, v in [(f"bars.{bar.id}.{side}_anchor", anchor),
                       (f"materials.fc_{side}_MPa", fc), ("materials.fy_MPa", m.fy_MPa),
                       ("materials.concrete_type", m.concrete_type)] if v is None]
            if missing:
                out.add(key, "Desarrollo a ambos lados", "§12.1.1; §§12.2/12.3; §11.7.8",
                        status=S.NOT_VERIFIED, missing=missing, message="Faltan datos para anclaje.")
                continue
            if anchor.termination in ("GANCHO_90", "GANCHO_180") and m.concrete_type == "NORMAL":
                box=check_standard_hook(req,bar,side,fc,db,out,
                    compression_required=bar.role=="LONGITUDINAL" and any(a.P_kN>0 for a in req.actions), tension_required=in_tension)
                if box is not None: envelopes[(bar.id,side)]=box
                continue
            if anchor.termination != "RECTA_CONTINUA" or m.concrete_type != "NORMAL":
                out.add(key, "Desarrollo a ambos lados", "§12.1.1; §§12.5/12.18",
                        status=S.NOT_VERIFIED, tbd="TBD-C14", message="Terminación o concreto fuera del desarrollo implementado.")
                continue
            # Centro de barra a superficie lateral más próxima, en cada elemento.
            bx, by = (g.column_x_m, g.column_y_m) if side == "supported" else (g.support_x_m, g.support_y_m)
            x, y = (bar.x_m, bar.y_m) if side == "supported" else (bar.x_m+g.offset_x_m, bar.y_m+g.offset_y_m)
            cb = min(bx/2-abs(x), by/2-abs(y))
            for other in req.bars or []:
                if other.id != bar.id:
                    cb = min(cb, hypot(bar.x_m-other.x_m, bar.y_m-other.y_m)/2)
            if in_tension:
                # Catálogo nominal 3/4=19,1 mm: la clasificación normativa es
                # por designación, no se confunde con 19,05 mm de conversión exacta.
                psi_s = 0.8 if bar.designation in ('3/8"', '1/2"', '5/8"', '3/4"') else 1.0
                dev = development_length_eq_12_1(db, m.fy_MPa, fc, cb, 1.0, 1.0, psi_s)
                required, eq, sub, ref = dev.ld_m, dev.equation_symbolic, dev.equation_substituted, dev.code_reference
            else:
                root = min(sqrt(fc), SQRT_FC_MAX_MPA)
                required = max(.24*m.fy_MPa/root*db, .043*m.fy_MPa*db, .2)
                eq = "ldc = max(0.24 fy db/min(sqrt(fc),7.3), 0.043 fy db, 0.200 m)"
                sub = f"max(0.24*{m.fy_MPa}*{db}/{root}, 0.043*{m.fy_MPa}*{db}, 0.200) = {required:.12g} m"
                ref = "§12.3.1–12.3.3; §12.1.3"
            out.add(key, "Desarrollo en tracción" if in_tension else "Desarrollo en compresión", ref,
                    demand=required, capacity=anchor.available_m, unit="m",
                    inputs={"fc_MPa": fc, "fy_MPa": m.fy_MPa, "db_m": db, "cb_m": cb},
                    equation=eq, substitution=sub+f"; disponible={anchor.available_m} m",
                    hypotheses=["Barras verticales rectas continuas sin tratamiento superficial, no agrupadas; desarrollo a fy completo.",
                                "Concreto normal; Ktr=0 permitido, sin reducción por exceso de acero ni confinamiento.",
                                "sqrt(fc) limitado a 7,3 según fuente designada; psi_t=1 para barras verticales."],
                    message="Comparación de longitud requerida con longitud recta físicamente disponible.")

    check_hook_clearance(req, out, envelopes)


def check_column_transfer(request: ColumnTransferRequest) -> ColumnTransferResult:
    # También protege llamadas de Python que usan model_construct/model_copy sin validar.
    req = ColumnTransferRequest.model_validate(request.model_dump())
    out = CheckBuilder(req.interface_id)
    g, m, bars = req.geometry, req.materials, req.bars
    a1, a2, factor, edge = bearing_geometry(g)
    out.add("geometry", "Área de apoyo", "§2.1 A1/A2; §10.14.1, figura 10.17.1",
            status=S.INFO, applicable=True, inputs={"A1_m2": a1, "A2_m2": a2, "factor_support": factor},
            equation="A2=(cx+2t)(cy+2t); t=min(márgenes,2h); k=min(sqrt(A2/A1),2)",
            substitution=f"A1={a1:.12g} m²; A2={a2:.12g} m²; k={factor:.12g}; margen mínimo={edge:.12g} m",
            message="Apoyo prismático y contacto rectangular completo; en el elemento soportado k=1.")
    if req.construction != "EN_OBRA":
        out.add("construction", "Tipo de conexión", "§15.8.2.3; §15.8.3",
                status=S.NOT_VERIFIED, tbd="TBD-C14", message="Conexión prefabricada o articulada requiere mecanismos no implementados.")
    if m.concrete_type != "NORMAL":
        out.add("concrete_type", "Tipo de concreto", "§11.7.4.3; Tabla 12.2",
                status=S.NOT_VERIFIED, missing=["materials.concrete_type"] if m.concrete_type is None else [],
                tbd="TBD-C14" if m.concrete_type else None, message="Este alcance requiere concreto de peso normal explícito.")
    for side in ("supported", "support"):
        fc=getattr(m,"fc_"+side+"_MPa")
        if fc is not None:
            out.add("concrete_minimum:"+side,"Resistencia mínima de concreto","§9.4.1",demand=17,capacity=fc,unit="MPa",
                    equation="fc >= 17 MPa",substitution=f"fc={fc} MPa >= 17 MPa",
                    message="Mínimo general estructural; exposición y requisitos sísmicos pueden exigir más.")
    if m.fy_MPa is not None and m.fy_MPa > 420:
        out.add("steel_grade_scope", "Grado del refuerzo", "§11.7.6; §12.2; §15.8",
                status=S.NOT_VERIFIED, tbd="TBD-C14", message="Alcance v1 limitado a fy<=420 MPa; fricción siempre limita fy a 420.")
    total_as = sum(rebar_by_designation(b.designation).area_mm2 for b in bars or [])
    axial_as = sum(rebar_by_designation(b.designation).area_mm2 for b in bars or [] if b.role == "LONGITUDINAL")
    friction_as = total_as-axial_as
    minimum = (.0015 if req.element_type == "MURO" else .005)*a1*1e6
    if req.construction == "EN_OBRA":
        out.add("minimum_steel", "Refuerzo mínimo a través de junta", "§15.8.2.1/15.8.2.2",
                demand=minimum if bars is not None else None, capacity=total_as if bars is not None else None,
                unit="mm²", status=S.NOT_VERIFIED if bars is None else None,
                missing=["bars"] if bars is None else [],
                inputs={"Ag_m2": a1, "As_longitudinal_mm2": axial_as, "Avf_mm2": friction_as},
                equation="As_junta >= rho_min Ag; rho_min=0.005 columna/pedestal, 0.0015 muro",
                substitution=f"As={total_as:.12g} mm²; mínimo={minimum:.12g} mm²",
                message="Cada barra física se cuenta una vez; mínimo geométrico separado de resistencia/anclaje.")
    if any(a.includes_seismic_loads for a in req.actions):
        out.add("seismic_detail", "Detalle de transmisión sísmica", "§21.12.1/21.12.2; §21.3",
                status=S.NOT_VERIFIED, tbd="TBD-C14",
                message="Se comprueba desarrollo en tracción, pero el detalle sísmico del elemento, confinamiento y refuerzo superior de cimentación no queda demostrado por este contrato local.")
    tension_required = req.fixed_base or any(a.P_kN < 0 or a.Mx_kNm or a.My_kNm or a.includes_seismic_loads for a in req.actions)
    _anchor_checks(req, out, tension_required)
    if (req.fixed_base or any(a.includes_seismic_loads for a in req.actions)) and edge <= g.support_depth_m/2:
        out.add("edge_confinement", "Confinamiento en borde", "§21.12.2.3",
                status=S.NOT_VERIFIED, tbd="TBD-C14",
                message="Se requiere detalle del refuerzo transversal dentro del apoyo; una longitud declarada sola no verifica el detalle.")
    for a in req.actions:
        prefix = a.name+":"
        inputs = {"P_kN": a.P_kN, "Mx_kNm": a.Mx_kNm, "My_kNm": a.My_kNm, "Hx_kN": a.Hx_kN, "Hy_kN": a.Hy_kN}
        moments = bool(a.Mx_kNm or a.My_kNm)
        axial_bars = [b for b in bars or [] if b.role == "LONGITUDINAL"]
        asymmetric = axial_as > 0 and any(abs(sum(rebar_by_designation(b.designation).area_mm2*getattr(b, coord) for b in axial_bars)/axial_as) > 1e-10 for coord in ("x_m", "y_m"))
        if moments or asymmetric:
            out.add(prefix+"combined_actions", "Transferencia N-M", "§15.8.1.3; §12.18; §§10.2/10.3",
                    combo=a.name, status=S.NOT_VERIFIED, inputs=inputs, tbd="TBD-C14",
                    message="Falta distribución compatible de esfuerzos N-M y comprobación de empalmes. Se conservan signos; no se reduce a |N|/A.")
        missing = [key for key, value in [("materials.fc_supported_MPa", m.fc_supported_MPa),
                   ("materials.fc_support_MPa", m.fc_support_MPa), ("materials.fy_MPa", m.fy_MPa), ("bars", bars)] if value is None]
        if moments or asymmetric or missing:
            out.add(prefix+"normal_transfer", "Transferencia normal", "§15.8.1.1–15.8.1.3",
                    combo=a.name, status=S.NOT_VERIFIED, missing=missing, inputs=inputs,
                    message="La resistencia normal requiere datos completos y distribución de acciones dentro del alcance.")
        elif a.P_kN > 0:
            # Área de concreto efectivamente presente: no sumar concreto en los
            # huecos de barras y a la vez capacidad del acero en esos mismos huecos.
            ac = max(a1*1e6-total_as, 0.0)
            cap_column = .7*.85*m.fc_supported_MPa*ac/1000
            cap_support = .7*.85*m.fc_support_MPa*ac*factor/1000
            concrete_capacity = min(cap_column, cap_support)
            steel_capacity = .7*m.fy_MPa*axial_as/1000
            nc = min(a.P_kN, concrete_capacity)
            ns = max(a.P_kN-concrete_capacity, 0.0)
            if ns > 0:
                out.add(prefix+"compression_detail", "Detalle del acero comprimido", "§15.8.1.2(a); §7.10.5",
                        combo=a.name, status=S.NOT_VERIFIED, tbd="TBD-C14",
                        message="Se calcula la resistencia axial de las barras, pero falta comprobar confinamiento y estabilidad de esas barras en compresión excedente.")
            for side, cap, fc, k in (("supported", cap_column, m.fc_supported_MPa, 1), ("support", cap_support, m.fc_support_MPa, factor)):
                out.add(prefix+"bearing_"+side, "Aplastamiento: "+side, "§15.8.1.1; §10.14.1; §9.3.2.4",
                        combo=a.name, demand=nc, capacity=cap, unit="kN",
                        inputs={**inputs, "A1_gross_mm2": a1*1e6, "Ac_net_mm2": ac, "fc_MPa": fc, "k": k},
                        equation="phi Rb = 0.70*0.85 fc Ac_neta k; Nc=min(Pu,min(phi Rb))",
                        substitution=f"0.70*0.85*{fc}*{ac:.12g}*{k:.12g}/1000={cap:.12g} kN; Nc={nc:.12g} kN",
                        hypotheses=["Modelo de transferencia concéntrica: concreto ocupa Ag menos áreas de todas las barras; acero axial recibe el exceso.",
                                    "A2 y ampliación solo en el apoyo; superficie del elemento soportado sin ampliación."],
                        message="La fracción de carga en concreto se comprueba en ambas superficies; el exceso se verifica por separado.")
            out.add(prefix+"compression_steel", "Compresión excedente por barras", "§15.8.1.2(a); §9.3.2.2(b)",
                    combo=a.name, demand=ns, capacity=steel_capacity, unit="kN", inputs=inputs,
                    equation="Ns=max(Pu-min(phi Rb_superior,phi Rb_inferior),0) <= 0.70 fy As_longitudinal",
                    substitution=f"max({a.P_kN}-{concrete_capacity:.12g},0)={ns:.12g} <= 0.70*{m.fy_MPa}*{axial_as}/1000={steel_capacity:.12g} kN",
                    message="No se acredita acero reservado para fricción; el desarrollo de las barras es obligatorio y separado.")
        elif a.P_kN < 0:
            cap = .9*m.fy_MPa*axial_as/1000
            out.add(prefix+"tension_steel", "Tracción normal por barras", "§15.8.1.2(b); §9.3.2.2(a); §11.7.7",
                    combo=a.name, demand=-a.P_kN, capacity=cap, unit="kN", inputs=inputs,
                    equation="Tu=-Pu <= phi Tn=0.90 fy As_longitudinal",
                    substitution=f"Tu={-a.P_kN}; phi Tn=0.90*{m.fy_MPa}*{axial_as}/1000={cap:.12g} kN",
                    message="Toda la tracción se asigna al acero axial adicional al de fricción.")
            out.add(prefix+"bearing", "Aplastamiento", "§15.8.1.1", combo=a.name,
                    status=S.INFO, applicable=False, message="Tracción concéntrica: no se acredita resistencia del concreto en tracción.")
        else:
            out.add(prefix+"normal_transfer", "Transferencia normal", "§15.8.1", combo=a.name,
                    status=S.INFO, applicable=False, message="P=0 y M=0: sin demanda normal.")
        _shear_checks(req, out, a, friction_as, a1, moments)
    states = [c.status for c in out.checks]
    overall = S.worst(states)
    return ColumnTransferResult(request=req, overall_status=overall, status_label=status_label(overall),
        verified=all(c.status not in (S.NOT_VERIFIED, S.WARNING) for c in out.checks),
        compliant=overall == S.PASS, checks=out.checks, trace=out.trace,
        missing_data=sorted({p for c in out.checks for p in c.missing_data}),
        rejection_reasons=[f"{c.id}: {c.mechanism}. {c.message}" for c in out.checks if c.status == S.FAIL],
        limitations=LIMITATIONS)


def _shear_checks(req, out, a, avf, a1, moments):
    key = a.name+":shear_friction"
    vu = hypot(a.Hx_kN, a.Hy_kN)
    if vu == 0:
        out.add(key, "Cortante por fricción", "§15.8.1.4; §11.7", combo=a.name,
                status=S.INFO, applicable=False, message="Hx=Hy=0: sin demanda de cortante en esta combinación.")
        return
    m, surface = req.materials, req.surface
    missing = [k for k, v in [("surface", surface), ("bars", req.bars), ("materials.fc_supported_MPa", m.fc_supported_MPa),
               ("materials.fc_support_MPa", m.fc_support_MPa), ("materials.fy_MPa", m.fy_MPa),
               ("materials.concrete_type", m.concrete_type)] if v is None]
    if missing or m.concrete_type != "NORMAL" or moments:
        out.add(key, "Cortante por fricción", "§11.7", combo=a.name, status=S.NOT_VERIFIED,
                missing=missing, message="Faltan datos o el estado simultáneo N-M/H está fuera del alcance validado.")
        return
    checks = [("specified_in_construction_documents", surface.specified_in_construction_documents, "§11.7.3.2")]
    if surface.kind != "MONOLITICA":
        checks.append(("clean_and_laitance_free", surface.clean_and_laitance_free, "§11.7.9"))
    for field, value, ref in checks:
        out.add(a.name+":"+field, "Preparación de interfaz", ref, combo=a.name,
                status=S.NOT_VERIFIED if value is None else S.PASS if value else S.FAIL,
                missing=["surface."+field] if value is None else [],
                message=f"{field}={value}; condición declarada en documentos de construcción.")
    if surface.kind == "RUGOSA":
        out.add(a.name+":roughness", "Rugosidad de junta", "§11.7.9", combo=a.name,
                demand=6 if surface.roughness_mm is not None else None, capacity=surface.roughness_mm, unit="mm",
                status=S.NOT_VERIFIED if surface.roughness_mm is None else None,
                missing=["surface.roughness_mm"] if surface.roughness_mm is None else [],
                equation="amplitud completa >= 6 mm", substitution=f"amplitud={surface.roughness_mm} mm",
                message="La fricción de junta rugosa requiere la preparación declarada.")
    friction_bars=[b for b in req.bars or [] if b.role=="FRICCION"]
    if avf and any(abs(sum(rebar_by_designation(b.designation).area_mm2*getattr(b,coord) for b in friction_bars)/avf)>1e-10 for coord in ("x_m","y_m")):
        out.add(a.name+":friction_distribution","Distribución de acero de fricción","§11.7.8",combo=a.name,
                status=S.NOT_VERIFIED,tbd="TBD-C14",message="La distribución asimétrica requiere resolver su acción normal excéntrica; no se presume reparto concéntrico.")
    fc = min(m.fc_supported_MPa, m.fc_support_MPa)
    fy = min(m.fy_MPa, 420.0)
    mu = {"MONOLITICA": 1.4, "RUGOSA": 1.0, "NO_RUGOSA": .6}[surface.kind]
    stress_limit = min(.2*fc, 3.3+.08*fc, 11) if surface.kind != "NO_RUGOSA" else min(.2*fc, 5.5)
    limit = stress_limit*a1*1000
    vn_steel = avf*fy*mu/1000
    cap = .85*min(vn_steel, limit)
    out.add(key, "Cortante por fricción", "§11.7.4.1, ec.11-34; §11.7.4.3; §11.7.5–11.7.8; §9.3.2.3",
            combo=a.name, demand=vu, capacity=cap, unit="kN",
            inputs={"Hx_kN": a.Hx_kN, "Hy_kN": a.Hy_kN, "Avf_mm2": avf, "fy_used_MPa": fy, "fc_min_MPa": fc,
                    "mu": mu, "Ac_m2": a1, "Vn_steel_kN": vn_steel, "Vn_limit_kN": limit},
            equation="Vu=hypot(Hx,Hy); phi Vn=0.85 min(Avf min(fy,420) mu, Vn_max)",
            substitution=f"Vu=hypot({a.Hx_kN},{a.Hy_kN})={vu:.12g}; 0.85 min({vn_steel:.12g},{limit:.12g})={cap:.12g} kN",
            hypotheses=["Barras verticales perpendiculares al plano; capacidad isotrópica del plano, demanda vectorial H.",
                        "Sin crédito de compresión permanente; acero exclusivo adicional al que resiste N.",
                        "§11.7.5(b): lectura dimensional (3.3+0.08 fc) Ac aprobada por el usuario, expediente decision_c3_limite_friccion.md."],
            message="Resistencia condicionada a preparación y desarrollo en tracción a ambos lados, comprobados por separado.")
