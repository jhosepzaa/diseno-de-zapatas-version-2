"""Memoria de cálculo del PROYECTO EN PLANTA (fase 10, 2026-11-02).

Un documento para el expediente que reúne todas las cimentaciones del proyecto, con la forma
habitual de una memoria de cálculo de cimentaciones en el Perú: generalidades, normas,
materiales, parámetros del suelo, cargas y combinaciones, planta, cuadro de cimentaciones,
diseño de cada una, verificaciones del conjunto, metrado, decisiones, conclusiones y, como
anexo, la traza de cálculo.

REGLAS
- **Nada se calcula aquí.** Cada número sale del archivo del proyecto (lo que declaró el
  proyectista) o del diseño de la planta (`planta.comparador.disenar_planta` y el motor).
- **Solo lo que el programa usa.** No aparecen datos que el motor no maneja —clasificación del
  suelo, nivel freático, asentamientos, módulo de elasticidad—; lo que no modela se declara en
  el alcance.
- **Unidades del proyecto.** Los datos se escriben en la unidad en que los declaró el
  proyectista, y los resultados del motor en esas mismas unidades (`ReportUnits`). La
  sustitución numérica de la traza conserva el SI de la norma (`TRACE_IN_SI_NOTE`).
- **Estados con el vocabulario único.** Una cimentación NO VERIFICADA no se presenta como
  conforme, y la conclusión del proyecto es la de la planta.
"""

from __future__ import annotations

import datetime as _dt
import re
from html import escape

from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse

from api.proyecto_planta import ConProyecto, _regenerado, faltantes
from engine.codes.peru.e030_site import parametros_sitio
from engine.domain.load_templates import CaseIdentity, TemplateBindingError, standard_combination_set
from engine.reports.html_renderer import CSS, _trace_entry
from engine.reports.print_css import PRINT_CSS
from engine.reports.report_units import TRACE_IN_SI_NOTE, ReportUnits
from engine.results.calculation_trace import CalculationTraceEntry
from planta import comparador
from planta.evaluacion import Evaluacion

router = APIRouter(prefix="/api/proyecto-planta", tags=["Proyecto en planta · memoria"])

NOMBRE_TIPOLOGIA = {"aislada": "Zapata aislada", "combinada": "Zapata combinada", "conectada": "Zapatas conectadas con viga",
                    "corrida": "Zapata corrida",
                    "doble_lindero": "Doble lindero: corridas unidas por vigas",
                    "grupo_zapatas": "Zapatas unidas por vigas en X y en Y"}
NOMBRE_PIEZA = {"zapata": "Zapata", "zapata_exterior": "Zapata exterior", "zapata_interior": "Zapata interior", "viga": "Viga de conexión"}
NOMBRE_TIPO_CARGA = {"CM": "Carga muerta", "CV": "Carga viva", "SX": "Sismo X", "SY": "Sismo Y"}
_CLASE = {"PASS": "PASS", "INFO": "INFO", "WARNING": "WARNING", "NO VERIFICADO": "NOVER", "FAIL": "FAIL"}

# Recubrimiento de la cara superior: el mismo texto que la pantalla (`ui/src/lib/opcionesDeclaraciones.ts`).
RECUBRIMIENTO_SUPERIOR = {
    "contacto_suelo_barras_pequenas": "Enterrada, barras ≤ 5/8\" — 40 mm (E.060 §7.7.1 b)",
    "contacto_suelo_barras_grandes": "Enterrada, barras ≥ 3/4\" — 50 mm (E.060 §7.7.1 b)",
    "no_expuesto": "Protegida, no expuesta — 20 mm (E.060 §7.7.1 c)",
    "vaciado_contra_suelo": "Vaciada contra el suelo — 75 mm (E.060 §7.7.1 a)",
}

_DOC = r"`?(?:docs/)?[\w./-]+\.md`?(?:\s*§\s*[\w.]+)?"
# Un paréntesis que solo cita un documento interno, y un documento citado dentro de otro texto.
_PARENTESIS_DE_DOCUMENTO = re.compile(r"\s*\(\s*(?:ver\s+)?" + _DOC + r"(?:\s*[,;]\s*" + _DOC + r")*\s*\)")
_DOCUMENTO_EN_TEXTO = re.compile(r"\s*[,;]?\s*(?:ver\s+)?" + _DOC)


def _limpiar(texto: str) -> str:
    """Quita las referencias a documentos internos del programa (`docs/….md`): en una memoria
    para el expediente no dicen nada al lector y no son fuente normativa."""
    limpio = _DOCUMENTO_EN_TEXTO.sub("", _PARENTESIS_DE_DOCUMENTO.sub("", texto))
    return re.sub(r"\s+([.,;)])", r"", limpio).strip()


def _referencia(t: dict) -> str:
    """La referencia normativa sin repetir la norma («E.050 E.050 art. 26.2»)."""
    nombre, ref = (t.get("code_name") or "").strip(), (t.get("code_reference") or "").strip()
    if not nombre or nombre.upper().startswith("N/A") or ref.startswith(nombre):
        return _limpiar(ref or nombre)
    return _limpiar(f"{nombre} {ref}")


def _resultado(t: dict, u: ReportUnits) -> str:
    """El resultado de una verificación en las unidades del proyecto, para el cuadro resumen."""
    v, unidad, ident = t.get("result_value"), t.get("result_unit", ""), t.get("id", "")
    # El motor usa FS = 0 cuando la estabilidad no aplica (sin fuerzas horizontales ni momento):
    # escribir «0» se leería como una falla.
    if v is None:
        return "—"
    if unidad == "FS" and v == 0:
        return "No aplica"
    # Las áreas de acero salen en m² en la traza; en obra se escriben en cm².
    if unidad in ("m2", "m²") and any(k in ident for k in ("flexure", "rebar", "steel")):
        return f"{v * 1e4:.2f} cm²"
    return u.resultado(v, unidad)[0]

# Normas que aplica el motor (CLAUDE.md §1). Solo las que intervienen en el cálculo.
NORMAS = [
    ("E.020", "Cargas", "Peso propio y estabilidad: solo la carga muerta estabiliza."),
    ("E.030", "Diseño sismorresistente (2026)", "Parámetros de sitio, que solo informan, y reducción del sismo para el suelo."),
    ("E.050", "Suelos y cimentaciones", "Presión admisible, profundidad mínima y cimentación superficial."),
    ("E.060", "Concreto armado", "Combinaciones, flexión, cortante, punzonamiento, anclaje y peralte mínimo."),
]


def _e(x: object) -> str:
    return escape(str(x), quote=True)


def _badge(estado: str | None, rotulo: str | None = None) -> str:
    if not estado:
        return "<span class='badge NOVER'>SIN DISEÑAR</span>"
    return f"<span class='badge {_CLASE.get(estado, 'INFO')}'>{_e(rotulo or estado)}</span>"


def _num(v: float | None, dec: int = 2) -> str:
    return "—" if v is None else f"{v:.{dec}f}"


def _tabla(cabeza: list[str], filas: list[list[str]], num: set[int] = frozenset()) -> str:
    th = "".join(f"<th class='{'num' if i in num else ''}'>{c}</th>" for i, c in enumerate(cabeza))
    tr = "".join("<tr>" + "".join(f"<td class='{'num' if i in num else ''}'>{c}</td>" for i, c in enumerate(f)) + "</tr>"
                 for f in filas)
    return f"<table><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table>"


# ----------------------------------------------------------------- datos del motor por grupo

def _respuesta_elegida(ev: Evaluacion) -> tuple[dict | None, list[dict]]:
    """La fila del motor de la alternativa elegida y su traza (SI)."""
    if ev.elegida is None or ev.resultado is None or ev.resultado.respuesta is None:
        return None, []
    r = ev.resultado.respuesta
    if ev.tipologia in ("aislada", "combinada", "corrida"):
        top = next((a for a in r.get("top", []) if a.get("id") == ev.elegida.id), None)
        return top, (top or {}).get("trace", [])
    if ev.tipologia == "grupo_zapatas":
        return r, r.get("trace", [])
    if ev.tipologia == "doble_lindero":
        fila = next((a for a in r.get("alternatives", []) if a.get("id") == ev.elegida.id), None)
        top = next((a for a in r.get("top", []) if a.get("id") == ev.elegida.id), None)
        return fila, (top or {}).get("trace", [])
    fila = next((a for a in r.get("accepted", []) if a.get("id") == ev.elegida.id), None)
    # La conectada entrega la traza de la recomendada: si la elegida es otra, no hay traza aquí.
    mejor = (r.get("accepted") or [{}])[0].get("id")
    return fila, (r.get("trace", []) if ev.elegida.id == mejor else [])


def _acero_conectada(traza: list[dict], ambito: str, eje: str) -> str:
    for t in traza:
        if t.get("scope") == ambito and t.get("id") == f"rebar_{eje}":
            return t.get("equation_substituted", "").split("->")[0].strip() or "—"
    return "ver anexo"


def _transversal_corrida(traza: list[dict]) -> str:
    """El acero transversal de la corrida, por metro, tal como lo dice su traza."""
    for t in traza:
        if t.get("id", "").startswith("transverse_strip_"):
            return t.get("equation_substituted", "").split("->")[-1].strip() or "ver anexo"
    return "ver anexo"


def _barra(cara: dict | None) -> str:
    if not cara or not cara.get("bar_designation"):
        return "—"
    return f"{cara['bar_designation']} @ {cara['spacing_m'] * 100:.1f} cm"


def piezas_del_cuadro(ev: Evaluacion, u: ReportUnits) -> list[list[str]]:
    """Filas del cuadro de cimentaciones de un grupo: dimensiones y armado del motor."""
    fila, traza = _respuesta_elegida(ev)
    if fila is None:
        return []
    L = lambda v: u.fmt(v, "length", 2)
    if ev.tipologia == "aislada":
        return [["Zapata", L(fila["B_m"]), L(fila["L_m"]), L(fila["h_m"]),
                 _e(fila.get("rebar_x_label") or "—"), _e(fila.get("rebar_y_label") or "—"), "—"]]
    if ev.tipologia == "doble_lindero":
        return _piezas_doble(ev, fila, u)
    if ev.tipologia == "grupo_zapatas":
        filas = [[f"Zapata {_e(z['label'])}", L(z["B_m"]), L(z["L_m"]), L(z["h_m"]), _e(z.get("rebar_x_label") or "—"),
                  _e(z.get("rebar_y_label") or "—"),
                  _e(" / ".join(f"{e}: {z[k]}" for e, k in (("X", "top_rebar_x_label"), ("Y", "top_rebar_y_label"))
                                if z.get(k)) or "—")] for z in fila["footings"]]
        filas += [[f"Viga {_e(v['label'])}" + ("" if v.get("rigid", True) else " (solo carga)"), f"b = {L(v['b_m'])}",
                   f"vano {L(v['free_span_m'])}", f"h = {L(v['h_m'])}",
                   _e("abajo " + v["bottom_bars_label"]) if v.get("bottom_bars_label") else f"As+ {v['As_positive_m2'] * 1e4:.2f} cm²",
                   _e("estribos " + v["stirrups_label"]) if v.get("stirrups_label") else "—",
                   _e("arriba " + v["top_bars_label"]) if v.get("top_bars_label") else f"As− {v['As_negative_m2'] * 1e4:.2f} cm²"]
                  for v in fila["beams"]]
        return filas
    if ev.tipologia == "corrida":
        largo, ancho = fila["length_m"], fila["width_m"]
        eje = fila.get("longitudinal_direction") or "X"
        B, Lg = (largo, ancho) if eje == "X" else (ancho, largo)
        a_lo_largo = f"{_barra(fila.get('bottom_face'))} (longitudinal, {eje})"
        transversal = f"{_transversal_corrida(traza)} (transversal, por metro)"
        superior = _barra(fila.get("top_face")) if fila.get("has_top_steel") else "—"
        return [["Zapata corrida", L(B), L(Lg), L(fila["h_m"]), _e(a_lo_largo if eje == "X" else transversal),
                 _e(a_lo_largo if eje == "Y" else transversal), _e(superior)]]
    if ev.tipologia == "combinada":
        largo, ancho = fila["length_m"], fila["width_m"]
        eje = fila.get("longitudinal_direction") or "X"
        B, Lg = (largo, ancho) if eje == "X" else (ancho, largo)
        inferior = _barra(fila.get("bottom_face"))
        superior = _barra(fila.get("top_face")) if fila.get("has_top_steel") else "—"
        longit = f"{inferior} (longitudinal, {eje}); transversal en franjas: ver anexo"
        return [["Zapata", L(B), L(Lg), L(fila["h_m"]), _e(longit if eje == "X" else "franjas: ver anexo"),
                 _e(longit if eje == "Y" else "franjas: ver anexo"), _e(superior)]]
    viga = (ev.peticion or {}).get("beam") or {}
    return [
        ["Zapata exterior", L(fila["exterior_B_m"]), L(fila["exterior_L_m"]), L(fila["exterior_h_m"]),
         _e(_acero_conectada(traza, "zap_ext", "x")), _e(_acero_conectada(traza, "zap_ext", "y")), "—"],
        ["Zapata interior", L(fila["interior_B_m"]), L(fila["interior_L_m"]), L(fila["interior_h_m"]),
         _e(_acero_conectada(traza, "zap_int", "x")), _e(_acero_conectada(traza, "zap_int", "y")), "—"],
        ["Viga de conexión", f"b = {_num(viga.get('b_m'))}", f"vano {u.fmt(fila.get('beam_span_m'), 'length', 2)}",
         f"h = {_num(viga.get('h_m'))}", "ver anexo", "ver anexo", "ver anexo"],
    ]


# ----------------------------------------------------------------- planta en SVG

def _svg_planta(p, diseno: dict, registro: dict[str, Evaluacion]) -> str:
    """Dibujo de la planta (SI): lote, huellas de las cimentaciones y columnas. Solo dibujo."""
    from planta import verificaciones

    lote = verificaciones.lote_si(p) or []
    pts = list(lote)
    huellas = []
    for gid, ev in registro.items():
        for h in ev.huellas:
            huellas.append((gid, h.pieza, h.vertices, (ev.estado.value if ev.estado else None)))
            pts += h.vertices
    secciones = [(e.id, verificaciones.secciones_si(p, e)) for e in p.elementos]
    for _, ss in secciones:
        for s in ss:
            pts += s
    if not pts:
        return ""
    xs, ys = [x for x, _ in pts], [y for _, y in pts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    m = max(x1 - x0, y1 - y0) * 0.06 + 0.5
    w, h = x1 - x0 + 2 * m, y1 - y0 + 2 * m
    poly = lambda vs: " ".join(f"{x:.3f},{-y:.3f}" for x, y in vs)
    color = {"PASS": "#1f7a44", "INFO": "#1f7a44", "WARNING": "#9a6a00", "NO VERIFICADO": "#7a5aa8", "FAIL": "#a32a2a"}
    f = max(w, h) / 60
    partes = []
    if lote:
        partes.append(f"<polygon points='{poly(lote)}' fill='none' stroke='#1e4d8c' stroke-width='{f * 0.12:.3f}' stroke-dasharray='{f * 0.6:.3f} {f * 0.3:.3f}'/>")
    for gid, pieza, vs, est in huellas:
        c = color.get(est or "", "#7a8395")
        partes.append(f"<polygon points='{poly(vs)}' fill='{c}' fill-opacity='0.16' stroke='{c}' stroke-width='{f * 0.1:.3f}'/>")
        if pieza in ("zapata", "zapata_exterior"):
            cx = min(x for x, _ in vs); cy = max(y for _, y in vs)
            partes.append(f"<text x='{cx + f * 0.3:.3f}' y='{-cy + f * 1.1:.3f}' font-size='{f:.3f}' fill='#14171f'>{_e(gid)}</text>")
    for eid, ss in secciones:
        if not ss:
            continue  # un apoyo sin sección no tiene nada que dibujar: su carga está en el cuadro
        for s in ss:
            partes.append(f"<polygon points='{poly(s)}' fill='#14171f'/>")
        cx = max(x for s in ss for x, _ in s); cy = max(y for s in ss for _, y in s)
        partes.append(f"<text x='{cx + f * 0.2:.3f}' y='{-cy - f * 0.2:.3f}' font-size='{f * 0.8:.3f}' fill='#475065'>{_e(eid)}</text>")
    # Barra de escala de 1 m o 5 m, según el tamaño.
    esc = 5.0 if max(w, h) > 30 else 1.0
    bx, by = x0 - m * 0.6, -(y0 - m * 0.6)
    partes.append(f"<line x1='{bx:.3f}' y1='{by:.3f}' x2='{bx + esc:.3f}' y2='{by:.3f}' stroke='#14171f' stroke-width='{f * 0.15:.3f}'/>"
                  f"<text x='{bx:.3f}' y='{by - f * 0.4:.3f}' font-size='{f * 0.8:.3f}' fill='#14171f'>{esc:g} m</text>")
    return (f"<svg viewBox='{x0 - m:.3f} {-(y1 + m):.3f} {w:.3f} {h:.3f}' style='width:100%;max-height:520px;border:1px solid #dfe3ea' "
            f"role='img' aria-label='Planta de cimentaciones'>{''.join(partes)}</svg>")


# ----------------------------------------------------------------- secciones

def _planilla(fila: dict | None) -> str:
    """La planilla de acero del motor (Fase 15). Solo presenta: largos y masas vienen calculados."""
    if not fila or not fila.get("steel_schedule"):
        return ""
    filas = [[_e(f["element"]), _e(f["piece"]), _e(f["designation"]), str(f["count"]), f"{f['length_m']:.2f}",
              f"{f['total_length_m']:.2f}", f"{f['mass_kg']:.1f}", _e(f.get("note") or "")] for f in fila["steel_schedule"]]
    por_diametro: dict[str, float] = {}
    for f in fila["steel_schedule"]:
        por_diametro[f["designation"]] = por_diametro.get(f["designation"], 0.0) + f["mass_kg"]
    resumen = _tabla(["Diámetro", "kg"], [[_e(d), f"{k:.1f}"] for d, k in sorted(por_diametro.items())]
                     + [["<strong>Total</strong>", f"<strong>{fila['steel_schedule_total_kg']:.1f}</strong>"]], num={1})
    return ("<h4>Planilla de acero</h4>"
            + _tabla(["Elemento", "Pieza", "∅", "N.º", "Largo (m)", "Largo total (m)", "kg", "Nota"], filas, num={3, 4, 5, 6})
            + resumen + "".join(f"<p class='ref'>{_e(n)}</p>" for n in fila.get("steel_schedule_notes") or []))


def _seccion(titulo: str, cuerpo: str, salto: bool = False) -> str:
    return f"<div class='{'section' if salto else ''}'><h2>{_e(titulo)}</h2>{cuerpo}</div>"


def _suelo(p, u_decl) -> str:
    s = p.terreno.suelo
    from engine.domain.soil import PERUVIAN_NET_PRESSURE_WARNING, PRESSURE_BASIS_DEFINITION, PressureBasis

    filas = [["Presión admisible del suelo, qa", f"{_num(s.qadm_kPa, 3)} {u_decl.pressure}",
              PRESSURE_BASIS_DEFINITION[s.pressure_basis]
              + (" " + PERUVIAN_NET_PRESSURE_WARNING if s.pressure_basis is PressureBasis.NETA else "")],
             ["Peso unitario del suelo, γ", f"{_num(s.gamma_kNm3, 3)} {u_decl.unit_weight}", ""],
             ["Profundidad de cimentación, Df", f"{_num(s.Df_m, 3)} {u_decl.length}", ""]]
    if s.mu_friction_soil_concrete is not None:
        filas.append(["Coeficiente de fricción suelo-concreto, μ", _num(s.mu_friction_soil_concrete, 3), "Deslizamiento (E.020 art. 22.2)"])
    if s.cohesion_kPa is not None:
        filas.append(["Cohesión, c", f"{_num(s.cohesion_kPa, 3)} {u_decl.pressure}", "Deslizamiento"])
    if s.FS_overturning_required is not None:
        filas.append(["FS exigido al volteo", _num(s.FS_overturning_required), "Declarado por el proyectista"])
    if getattr(s, "FS_overturning_seismic_required", None) is not None:
        filas.append(["FS exigido al volteo con sismo", _num(s.FS_overturning_seismic_required),
                      "Declarado por el proyectista; E.030 art. 64.2 exige 1,20"])
    if s.FS_sliding_required is not None:
        filas.append(["FS exigido al deslizamiento", _num(s.FS_sliding_required), "Declarado por el proyectista"])
    if s.surcharge_kPa:
        filas.append(["Sobrecarga sobre el terreno, s/c", f"{_num(s.surcharge_kPa, 3)} {u_decl.pressure}",
                      "Solo en la presión de servicio, en combinaciones sin sismo ni viento"])
    if s.founded_on_rock:
        filas.append(["Cimentación sobre roca", "Sí", "Excepción al Df mínimo (E.050 art. 26.2)"])
    if s.allow_temporary_increase_30pct:
        filas.append(["Incremento del 30 % de qa", "Habilitado", "Solo con sismo o viento (E.060 §15.2.4)"])
    fuente = s.source_notes.strip() if s.source_notes else ""
    nota = (f"<p><strong>Fuente de los datos:</strong> {_e(fuente)}</p>" if fuente else
            "<div class='note warn'><strong>Fuente de los datos</strong>Valores ingresados por el proyectista. "
            "No se cita el estudio de mecánica de suelos del que proceden: anótelo en Terreno › Suelo.</div>")
    t = p.terreno
    sitio = ""
    if t.perfil_suelo and t.zona_sismica:
        try:
            ps = parametros_sitio(t.zona_sismica, t.perfil_suelo, t.vs30_m_s)
            sitio = _tabla(["Parámetro", "Valor", "Fuente"], [
                ["Zona sísmica", str(t.zona_sismica), "E.030 (2026) Tabla Nº 1"],
                ["Perfil de suelo", t.perfil_suelo, "E.030 (2026) Tabla N° 3"],
                ["Z", _num(ps.Z, 2), "Tabla Nº 1"],
                ["S", _num(ps.S, 2) if ps.S is not None else "—", "Tabla N° 4"],
                ["TP / TL", f"{_num(ps.TP_s, 2)} s / {_num(ps.TL_s, 2)} s", "Tabla N° 5"],
            ]) + "<p class='ref'>Solo informan: las cargas de sismo son las del análisis de la estructura.</p>"
        except ValueError as exc:
            sitio = f"<div class='note warn'>{_e(exc)}</div>"
    return _tabla(["Parámetro", "Valor", "Uso"], filas) + nota + ("<h3>Parámetros sísmicos de sitio</h3>" + sitio if sitio else "")


def _cargas(p) -> str:
    u = p.unidades
    filas, etabs = [], {}
    for e in p.elementos:
        for c in e.cargas:
            filas.append([_e(e.id), NOMBRE_TIPO_CARGA.get(c.tipo, c.tipo), _num(c.P_kN), _num(c.Mx_kNm), _num(c.My_kNm),
                          _num(c.Hx_kN), _num(c.Hy_kN), "ETABS" if c.origen == "etabs" else "Manual"])
            if c.origen == "etabs" and getattr(c, "etabs", None):
                info = c.etabs
                etabs.setdefault((info.archivo, info.version), {}).setdefault(c.tipo, set()).update(info.casos)
        if not e.cargas:
            filas.append([_e(e.id), "<em>sin cargas</em>", "", "", "", "", "", ""])
    tabla = _tabla(["Elemento", "Caso", f"P ({u.force})", f"Mx ({u.moment})", f"My ({u.moment})", f"Hx ({u.force})",
                    f"Hy ({u.force})", "Origen"], filas, num={2, 3, 4, 5, 6})
    nota = ("<p class='ref'>Cargas sin factorizar por caso. Mx desplaza la resultante a lo largo de X y My a lo largo "
            "de Y (E.050 art. 28.1). SX y SY van a nivel de resistencia, como salen del análisis sísmico.</p>")
    origen = ""
    for (archivo, version), tipos in etabs.items():
        origen += (f"<p><strong>Cargas leídas de ETABS {_e(version)}</strong> ({_e(archivo)}): "
                   + "; ".join(f"{t} = {' + '.join(sorted(cs))}" for t, cs in sorted(tipos.items())) + ".</p>")
    return tabla + nota + origen


def _combinaciones(p) -> str:
    tipos = sorted({c.tipo for e in p.elementos for c in e.cargas})
    casos = [CaseIdentity(name=t, kind={"CM": "CM", "CV": "CV", "SX": "CS", "SY": "CS"}[t],
                          level="RESISTENCIA" if t in ("SX", "SY") else None) for t in tipos]
    try:
        defs = standard_combination_set(casos)
    except (TemplateBindingError, ValueError) as exc:
        return f"<div class='note warn'>{_e(exc)}</div>"
    filas = [[_e(d.name), "Servicio" if d.type.value == "SERVICIO" else "Última (factorizada)",
              " + ".join(f"{f:g}·{c}" for c, f in d.factors.items()).replace("+ -", "− ")] for d in defs]
    s = p.terreno.suelo
    return (_tabla(["Combinación", "Tipo", "Factores"], filas)
            + "<p class='ref'>Conjunto estándar E.060 §9.2 y E.030 que forma el programa. Para el suelo, el sismo "
              "se reduce al 80 % (E.030 art. 29) en las combinaciones de servicio; no en la estabilidad ni en el diseño."
            + (" El incremento del 30 % de qa está habilitado para estados con sismo o viento." if s.allow_temporary_increase_30pct else "")
            + "</p>")


def _verificaciones_grupo(traza: list[dict], u: ReportUnits, con_ambito: bool) -> str:
    filas = []
    for t in traza:
        if t.get("status") == "INFO" and not t.get("governing_combo"):
            continue
        res = _resultado(t, u)
        fila = ([_e(t.get("scope") or "—")] if con_ambito else []) + [
            _e(t.get("description", "")), _e(t.get("governing_combo") or "—"), _e(res),
            _badge(t.get("status")), f"<span class='ref'>{_e(_referencia(t))}</span>"]
        filas.append(fila)
    cab = (["Ámbito"] if con_ambito else []) + ["Verificación", "Combinación", "Resultado", "Estado", "Referencia"]
    return _tabla(cab, filas) if filas else "<p class='ref'>Sin verificaciones en la respuesta del motor.</p>"


def _largo_de_huella(ev: Evaluacion, pieza: str, u: ReportUnits) -> str:
    """El lado largo de la huella que la planta ya situó. Es la geometría, no un cálculo."""
    h = next((h for h in ev.huellas if h.pieza == pieza), None)
    if h is None:
        return "—"
    xs, ys = [x for x, _ in h.vertices], [y for _, y in h.vertices]
    return u.fmt(max(max(xs) - min(xs), max(ys) - min(ys)), "length", 2)


def _piezas_doble(ev: Evaluacion, fila: dict, u: ReportUnits) -> list[list[str]]:
    """Cada pieza del doble lindero con su ancho, largo y peralte; el armado está en el anexo."""
    L = lambda v: u.fmt(v, "length", 2)
    pet = ev.peticion or {}
    filas = []
    for nombre, ancho, h in (("line_a", fila["width_a_m"], fila["h_a_m"]), ("line_b", fila["width_b_m"], fila["h_b_m"])):
        rotulo = (pet.get(nombre) or {}).get("label", nombre)
        filas.append([f"Corrida {_e(rotulo)}", L(ancho), _largo_de_huella(ev, nombre, u), L(h),
                      "ver anexo", "ver anexo", "ver anexo"])
    for z in fila.get("far_footings", []):
        origen = "buscada" if z.get("searched") else "declarada"
        filas.append([f"Zapata {_e(z['label'])} ({origen})", L(z["B_m"]), L(z["L_m"]), L(z["h_m"]),
                      "ver anexo", "ver anexo", "—"])
    for z in fila.get("far_lines", []):
        filas.append([f"Combinada {_e(z['label'])}", L(z["width_m"]), L(z["length_m"]), L(z["h_m"]),
                      "ver anexo", "ver anexo", "ver anexo"])
    vigas = {v.get("label"): v.get("beam") or {} for v in pet.get("beams", [])}
    for v in fila.get("beams", []):
        b = vigas.get(v["label"]) or vigas.get(v["label"].split("/")[0], {})  # un eje de tres huellas: «1/A»
        # La sección es la del RESULTADO cuando la planta la entrega (en SI): con V2 el peralte elegido puede
        # ser mayor que el de la petición. Sin ella, la declarada en la petición, en sus unidades.
        ancho = L(v["b_m"]) if v.get("b_m") is not None else _num(b.get("b_m"))
        canto = L(v["h_m"]) if v.get("h_m") is not None else _num(b.get("h_m"))
        filas.append([f"Viga {_e(v['label'])}", f"b = {ancho}", f"vano {L(v['clear_span_m'])}",
                      f"h = {canto}", f"As⁻ = {v['As_negative_m2'] * 1e4:.2f} cm²",
                      f"As⁺ = {v['As_positive_m2'] * 1e4:.2f} cm²", "—"])
    return filas


def construir_memoria(p, diseno: dict, registro: dict[str, Evaluacion], hoy: _dt.date | None = None) -> str:
    u = ReportUnits.from_input(p.unidades)
    hoy = hoy or _dt.date.today()
    grupos = {g.id: g for g in p.grupos}
    evs = [registro[g] for g in sorted(registro, key=lambda k: (len(k), k))]
    columnas = [e for e in p.elementos if not e.fuera_de_alcance]
    placas = [e.id for e in p.elementos if e.fuera_de_alcance]
    cuenta = {t: sum(1 for ev in evs if ev.tipologia == t) for t in NOMBRE_TIPOLOGIA}

    # Portada y datos del documento.
    portada = f"""
<div class="masthead">
  <div class="sub">MEMORIA DE CÁLCULO</div>
  <h1>Cimentaciones superficiales de concreto armado</h1>
  <div class="sub">Proyecto: <strong>{_e(p.nombre)}</strong></div>
  <div class="meta"><span>Fecha: {hoy.strftime('%d/%m/%Y')}</span><span>Elaborada con Foundix</span>
  <span>Estado del proyecto: {_badge(diseno.get('estado_proyecto'), diseno.get('status_label'))}</span></div>
</div>
{_tabla(["Dato", "Valor"], [["Ubicación", "<em>a completar por el proyectista</em>"],
                             ["Profesional responsable / CIP", "<em>a completar por el proyectista</em>"]])}"""

    titulos = ["1. Generalidades", "2. Normas aplicadas", "3. Materiales", "4. Parámetros del suelo",
               "5. Cargas", "6. Combinaciones de carga", "7. Planta de cimentaciones", "8. Cuadro de cimentaciones",
               "9. Diseño de cada cimentación", "10. Verificaciones del conjunto", "11. Metrado de concreto y acero",
               "12. Decisiones del proyecto", "13. Conclusiones", "Anexo A. Traza de cálculo"]
    indice = "<div class='toc'><ul style='list-style:none;padding-left:0'>" + "".join(f"<li>{_e(t)}</li>" for t in titulos) + "</ul></div>"

    contar = {"aislada": ("zapata aislada", "zapatas aisladas"), "combinada": ("zapata combinada", "zapatas combinadas"),
              "conectada": ("par de zapatas conectadas", "pares de zapatas conectadas"),
              "corrida": ("zapata corrida", "zapatas corridas"),
              "doble_lindero": ("sistema de doble lindero", "sistemas de doble lindero"),
              "grupo_zapatas": ("sistema de zapatas unidas por vigas", "sistemas de zapatas unidas por vigas")}
    resumen_tipos = ", ".join(f"{n} {contar[t][0] if n == 1 else contar[t][1]}" for t, n in cuenta.items() if n)
    alcance = [
        "Diseño de las cimentaciones superficiales de concreto armado de las columnas del proyecto: zapatas "
        "aisladas, combinadas" + (", conectadas con viga y corridas" if cuenta["corrida"] else " y conectadas con viga")
        + ", con las verificaciones implementadas en el programa.",
        "La presión admisible del suelo es la que declara el proyectista a partir del estudio de mecánica de "
        "suelos; el programa no calcula capacidad portante ni asentamientos.",
        "No se considera el nivel freático.",
        "Las cimentaciones se suponen apoyadas a la misma profundidad Df.",
    ]
    if placas:
        alcance.append(f"Las placas ({', '.join(placas)}) se dibujan y se leen sus cargas, pero su cimentación queda "
                       "fuera del alcance de esta memoria.")
    generalidades = (
        f"<h3>1.1 Objeto</h3><p>Diseñar las cimentaciones de las {len(columnas)} columnas del proyecto «{_e(p.nombre)}», "
        f"agrupadas en {len(evs)} cimentaciones aprobadas por el proyectista ({_e(resumen_tipos) or '—'}).</p>"
        "<h3>1.2 Alcance</h3><ul>" + "".join(f"<li>{_e(a)}</li>" for a in alcance) + "</ul>"
        "<h3>1.3 Unidades</h3>" + _tabla(["Magnitud", "Unidad"], [
            ["Fuerza", u.force], ["Momento", u.moment], ["Presión del suelo", u.pressure],
            ["Resistencia de materiales", u.strength], ["Longitud", u.length], ["Peso unitario", u.unit_weight],
            ["Volumen, área de acero, masa, diámetros", "m³, cm², kg, mm (unidades de obra)"]])
        + f"<p class='ref'>{_e(TRACE_IN_SI_NOTE)}</p>")

    normas = _tabla(["Norma", "Título", "Para qué"], [[f"RNE {n}", t, d] for n, t, d in NORMAS])

    m = p.materiales
    tapa = {g.tipologia: (g.peticion.get("top_cover") or {}) for g in p.grupos if g.tipologia in ("combinada", "corrida")}
    materiales = _tabla(["Material", "Valor"], [
        ["Concreto, f'c", f"{_num(m.fc_MPa, 1)} {u.strength}"],
        ["Acero de refuerzo, fy", f"{_num(m.fy_MPa, 1)} {u.strength} ({_e(m.bar_type)})"],
        ["Peso unitario del concreto", f"{_num(m.concrete_unit_weight_kNm3, 2)} {u.unit_weight}"],
        ["Recubrimiento de la cara inferior", "75 mm (concreto vaciado contra el suelo)"],
    ] + ([["Recubrimiento de la cara superior (combinadas)",
           _e(RECUBRIMIENTO_SUPERIOR.get(tapa["combinada"].get("case") or "", f"{tapa['combinada'].get('explicit_mm')} mm (declarado)"))]]
         if "combinada" in tapa else [])
       + ([["Recubrimiento de la cara superior (corridas)",
            _e(RECUBRIMIENTO_SUPERIOR.get(tapa["corrida"].get("case") or "", f"{tapa['corrida'].get('explicit_mm')} mm (declarado)"))]]
          if "corrida" in tapa else []))

    planta = (_svg_planta(p, diseno, registro)
              + "<p class='ref'>Coordenadas del proyecto. Línea discontinua: límite del lote. Cimentaciones coloreadas "
                "por estado: verde conforme, ámbar con observaciones, violeta no verificada, rojo rechazada.</p>")

    filas_cuadro, filas_metrado = [], []
    tot_v = tot_a = 0.0
    for ev in evs:
        rot = _badge(ev.estado.value if ev.estado else None, ev.rotulo)
        for i, f in enumerate(piezas_del_cuadro(ev, u)):
            filas_cuadro.append([f"<strong>{_e(ev.clave)}</strong>" if i == 0 else "", _e(", ".join(ev.miembros)) if i == 0 else "",
                                 f[0]] + f[1:] + [rot if i == 0 else ""])
        if ev.elegida:
            # Fase 15: en el sistema de zapatas y vigas, `acero_kg` ya es el de su planilla (`planta.motor`).
            acero = ev.elegida.acero_kg
            tot_v += ev.elegida.volumen_m3
            tot_a += acero
            filas_metrado.append([_e(ev.clave), NOMBRE_TIPOLOGIA[ev.tipologia], _num(ev.elegida.volumen_m3),
                                  _num(acero, 1)])
    cuadro = (_tabla(["Cimentación", "Elementos", "Pieza", f"B ({u.length})", f"L ({u.length})", f"h ({u.length})",
                      "Acero inferior X", "Acero inferior Y", "Acero superior", "Estado"], filas_cuadro, num={3, 4, 5})
              + "<p class='ref'>B a lo largo de X y L a lo largo de Y (E.050 art. 28.1). Armado: barra @ separación. "
                "El armado de las franjas transversales de las combinadas y de la viga de conexión está en el anexo."
              + (" En las corridas, el acero transversal va por metro, con la presión pico a lo largo, y el mismo "
                 "armado corre en toda la longitud; los nudos del muro son cargas sin sección." if cuenta["corrida"] else "")
              + "</p>")
    metrado = (_tabla(["Cimentación", "Tipo", "Concreto (m³)", "Acero (kg)"],
                      filas_metrado + [["<strong>Total</strong>", "", f"<strong>{tot_v:.2f}</strong>", f"<strong>{tot_a:.1f}</strong>"]],
                      num={2, 3})
               + "<p class='ref'>Valores del motor para la alternativa elegida de cada cimentación.</p>")

    diseno_html = ""
    for ev in evs:
        g = grupos.get(ev.clave)
        fila, traza = _respuesta_elegida(ev)
        sub = (f"<h3>{_e(ev.clave)} · {_e(NOMBRE_TIPOLOGIA[ev.tipologia])} · {_e(', '.join(ev.miembros))} "
               f"{_badge(ev.estado.value if ev.estado else None, ev.rotulo)}</h3>")
        if ev.elegida is None:
            motivos = ev.motivos + ev.datos_faltantes + ([ev.error_motor] if ev.error_motor else []) + ([ev.fuera_de_alcance] if ev.fuera_de_alcance else [])
            diseno_html += sub + "<div class='note fail'><strong>Sin cimentación diseñada</strong>" + "<br>".join(_e(x) for x in motivos) + "</div>"
            continue
        datos = [["Alternativa elegida", _e(ev.elegida.id)],
                 ["Posición en el orden del motor", f"{(ev.posicion_en_orden_del_motor or 0) + 1}.ª de {len(ev.resultado.aceptadas)} aceptadas"]]
        if g and g.alternativa_elegida:
            datos.append(["Fijada por el proyectista", "Sí"])
        if ev.elegida.open_tbds:
            datos.append(["Pendientes del motor", _e(", ".join(ev.elegida.open_tbds))])
        diseno_html += (sub + _tabla(["Dato", "Valor"], datos)
                        + "".join(f"<div class='note warn'>{_e(x)}</div>" for x in ev.motivos)
                        + _planilla(fila if ev.tipologia == "grupo_zapatas" else None)
                        + "<h4>Verificaciones</h4>"
                        + _verificaciones_grupo(traza, u, ev.tipologia in ("conectada", "doble_lindero", "grupo_zapatas"))
                        + ("<h4>Verificaciones de planta</h4>" + _verificaciones_grupo([t.model_dump(mode="json") for t in ev.traza], u, False)
                           if ev.traza else ""))

    inter = diseno.get("interferencias") or []
    conjunto = (_verificaciones_grupo(inter, u, False) if inter else "<p>Una sola cimentación: no hay interferencias que verificar.</p>")
    aviso = diseno.get("aviso_e030_65_1") or {}
    conjunto += (f"<div class='note {'warn' if aviso.get('aplica') else 'info'}'><strong>{_e(aviso.get('referencia', ''))}</strong>"
                 f"{_e(_limpiar(aviso.get('motivo', '')))} {_e(_limpiar(aviso.get('efecto', '')))}</div>") if aviso else ""

    decisiones = []
    for g in p.grupos:
        pr = g.propuesta
        quien = {"proyectista": "Proyectista", "regla": f"Regla {pr.regla}", "agente": "Agente de proyecto", "migracion_v1": "Proyecto anterior"}.get(pr.origen, pr.origen)
        decisiones.append([_e(g.id), NOMBRE_TIPOLOGIA[g.tipologia], _e(", ".join(g.miembros)), _e(quien), _e(pr.justificacion or "—"),
                           _e(g.aprobacion.estado) + (f" ({g.aprobacion.decidido_en:%d/%m/%Y})" if g.aprobacion.decidido_en else "")])
    decisiones_html = _tabla(["Grupo", "Tipo", "Elementos", "Propuesto por", "Motivo", "Aprobación"], decisiones)
    if p.registro:
        decisiones_html += "<h3>Propuestas del agente y respuestas</h3>" + _tabla(
            ["Fecha", "Autor", "Acción", "Resumen", "Respuesta"],
            [[f"{r.fecha:%d/%m/%Y}", _e(r.autor), _e(r.accion), _e(r.resumen), _e(r.respuesta)] for r in p.registro])

    pend = diseno.get("pendientes") or []
    tbds = sorted({t for ev in evs if ev.elegida for t in ev.elegida.open_tbds})
    estado = diseno.get("status_label") or "SIN DISEÑAR"
    conclusiones = (f"<div class='conclusion'><div class='verdict'>Estado del proyecto: {_e(estado)}</div>"
                    f"<p>{len(evs)} cimentaciones diseñadas: "
                    + ", ".join(f"{sum(1 for ev in evs if (ev.rotulo or 'SIN DISEÑAR') == r)} {r.lower()}"
                                for r in sorted({ev.rotulo or 'SIN DISEÑAR' for ev in evs}))
                    + ".</p>"
                    + ("<p>El proyecto no puede presentarse como conforme mientras quede algún pendiente:</p><ul>"
                       + "".join(f"<li>{_e(x)}</li>" for x in pend) + "</ul>" if pend else "")
                    + (f"<p>Pendientes del motor que impiden afirmar la conformidad: {_e(', '.join(tbds))}.</p>" if tbds else "")
                    + "<p class='ref'>La conformidad se limita a las verificaciones implementadas en el programa y a los "
                      "datos declarados. Las limitaciones de cada verificación están en sus supuestos (Anexo A).</p></div>"
                    + "<p style='margin-top:40px'>______________________________<br>Profesional responsable</p>")

    anexo = ""
    for ev in evs:
        _, traza = _respuesta_elegida(ev)
        anexo += f"<h3>{_e(ev.clave)} · {_e(NOMBRE_TIPOLOGIA[ev.tipologia])}</h3>"
        if not traza:
            anexo += ("<p class='ref'>La traza completa de esta alternativa no viene en la respuesta del motor: ábrala en el "
                      "diseño individual para su memoria detallada.</p>" if ev.elegida else "")
            continue
        for t in traza:
            try:
                e = CalculationTraceEntry.model_validate(t)
                anexo += _trace_entry(e.model_copy(update={
                    "hypotheses": [_limpiar(h) for h in e.hypotheses],
                    "code_reference": _limpiar(e.code_reference)}), u)
            except Exception:  # una entrada que no valida no impide la memoria
                anexo += f"<div class='note warn'>Entrada {_e(t.get('id'))} no representable.</div>"

    cuerpo = (portada + "<h2>Contenido</h2>" + indice
              + _seccion(titulos[0], generalidades) + _seccion(titulos[1], normas) + _seccion(titulos[2], materiales)
              + _seccion(titulos[3], _suelo(p, p.unidades)) + _seccion(titulos[4], _cargas(p), True)
              + _seccion(titulos[5], _combinaciones(p)) + _seccion(titulos[6], planta, True)
              + _seccion(titulos[7], cuadro) + _seccion(titulos[8], diseno_html, True)
              + _seccion(titulos[9], conjunto) + _seccion(titulos[10], metrado) + _seccion(titulos[11], decisiones_html)
              + _seccion(titulos[12], conclusiones) + _seccion(titulos[13], f"<p class='ref'>{_e(TRACE_IN_SI_NOTE)}</p>" + anexo, True))
    return (f"<!doctype html><html lang='es'><head><meta charset='utf-8'><title>Memoria de cálculo — {_e(p.nombre)}</title>"
            f"<style>{CSS}{PRINT_CSS}</style></head><body>{cuerpo}"
            "<div class='footer'>Memoria generada por Foundix. Los resultados provienen del motor de cálculo; los datos, del "
            "proyectista. Imprimir con Ctrl+P → Guardar como PDF.</div></body></html>")


@router.post("/memoria", response_class=HTMLResponse)
def memoria(req: ConProyecto) -> HTMLResponse:
    """Memoria de cálculo del proyecto en planta: diseña los grupos aprobados y la escribe."""
    datos, p = _regenerado(req.proyecto)
    falta = faltantes(datos)
    if falta:
        raise HTTPException(422, detail=f"Para la memoria falta: {', '.join(falta)}.")
    if not any(g.aprobacion.estado == "aprobado" for g in p.grupos):
        raise HTTPException(422, detail="No hay cimentaciones aprobadas: apruebe al menos un grupo.")
    registro: dict[str, Evaluacion] = {}
    diseno = comparador.disenar_planta(p, None, registro)
    return HTMLResponse(construir_memoria(p, diseno, registro))

