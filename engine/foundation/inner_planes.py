"""Planos interiores de una zapata con varios elementos dentro (TBD-C18, núcleo de muros, 2026-11-18).

EL PROBLEMA
===========
La zapata de un núcleo (decisión A del proyectista, 2026-11-17) lleva DOS muros con sus columnas. El diseño de la zapata
toma la caja que los envuelve como una sección maciza: verifica flexión, cortante y punzonamiento en las caras EXTERIORES
de la caja. Entre los muros, en cambio, el suelo empuja hacia arriba entre dos cargas y la losa se flexiona como una viga
invertida: tracción ARRIBA en el centro del vano y ABAJO junto a los muros. Ese tramo no lo ve el diseño de la caja.

NORMA (docs/normativa/texto/e.060-concreto-armado-sencico.txt)
==============================================================
- §15.4.1: el momento «en cualquier sección» se determina «pasando un plano vertical a través de la zapata y calculando
  el momento de las fuerzas que actúan sobre el área total de la zapata que quede a un lado de dicho plano vertical».
- §15.4.2: las secciones críticas, en la cara del elemento (columna, muro de concreto) o en el punto medio entre el eje y
  la cara del muro de albañilería.
- §15.5.2: el cortante se mide desde esas secciones (a d, capítulo 11); §11.12.1.1, el plano atraviesa el ancho total.
- §15.4.3: el refuerzo se reparte en el ancho total.

MODELO (aplicación directa de §15.4.1, con los campos ya aprobados)
===================================================================
- Fuerzas sobre la zapata, cada una EN SU POSICIÓN REAL: las cargas de los elementos (columnas, muros, apoyos sin
  sección), las fuerzas de unión de las vigas de la parrilla en sus puntos de unión y el peso de las vigas que llega a
  ellos. Su suma es la carga corregida de la zapata (se comprueba: si no cierra, la entrada queda NO VERIFICADA).
- Cara inferior y cortante: el campo de diseño de contacto unilateral de las factorizadas SIN peso propio, el mismo de la
  aislada y del diagrama de la combinada.
- Cara superior: el campo con la carga TOTAL, Pu + f_CM·W, y el peso factorizado como carga descendente uniforme
  (P12-14 A, la misma lectura del acero superior). Sin f_CM (modo directo sin declararlo), NO VERIFICADA sin `open_tbd`.
- Planos: todos los que cruzan la zapata entre dos elementos interiores (las «brechas» entre sus secciones críticas de
  §15.4.2, proyectadas en cada dirección), muestreados en el tramo y justo a cada lado de cada carga puntual; el cortante,
  a d de cada borde de la brecha. Fuera de la caja no: allí ya verifica el diseño de la zapata.
- Momento en el plano x = xp, con la parte izquierda (positivo = tracción abajo):
      M = ∫ q·(xp − x) dA − Σ [P_i·(xp − x_i) − Mx_i] − wu·L·(xp − x₀)²/2      (el último término, solo en la cara
                                                                                    superior)
  Mx_i es el momento de E.050 art. 28.1 (corre la resultante hacia +x), de modo que la carga P_i con Mx_i equivale a P_i en
  x_i + Mx_i/P_i. En y, lo mismo con My.
- Diseño: la cara inferior se compara con el acero inferior que ya lleva la zapata en esa dirección; la superior se diseña
  (mínimo de la cara inferior, como P12-17) y se elige su armado; el cortante, con el concreto solo, como el resto de la
  zapata.
- Punzonamiento de cada elemento interior con su propia carga (las fuerzas dentro de su rectángulo) y el campo de toda la
  zapata, como en la combinada (`field_P_u_kN`). En la dirección en que llega una viga a ese elemento no se transfiere
  momento por punzonamiento (E11).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from engine.codes.base import IConcreteCode
from engine.foundation.flexure import design_flexure
from engine.foundation.punching_shear import check_punching_shear
from engine.foundation.shear_oneway import check_shear_oneway
from engine.foundation.top_reinforcement import default_top_cover_mm
from engine.foundation.unilateral_contact import ContactFieldImpossible, solve_unilateral_contact
from engine.reinforcement.rebar_selector import select_rebar
from engine.results.calculation_trace import CalculationTraceEntry
from engine.results.status import CheckStatus

MASONRY_FACTOR = 0.5         # §15.4.2, muro de albañilería: núcleo de espesor t/2 (el de `element_section`)
PLANES_PER_GAP = 41          # muestreo del tramo; además, a cada lado de cada carga y en los bordes
EDGE_EPS_M = 1e-6
CLOSURE_REL_TOL = 1e-6       # cierre de la suma de fuerzas frente a la carga corregida

INNER_PLANES_DISCARD_REASON = {
    "bottom": "Acero inferior insuficiente entre los elementos interiores.",
    "top": "Acero superior entre los elementos interiores no cumple.",
    "shear": "Cortante entre los elementos interiores no cumple.",
    "punching": "Punzonamiento de un elemento interior no cumple.",
}

INNER_PLANES_HYPOTHESES = [
    "E.060 §15.4.1: momento de las fuerzas que actúan sobre el área total de la zapata a un lado de cada plano vertical; "
    "planos entre los elementos interiores, que el diseño de la caja no verifica.",
    "Cada fuerza en su posición real (cargas de los elementos, fuerzas de unión de las vigas en sus puntos de unión, peso "
    "de las vigas). Su suma es la carga corregida de la zapata por la parrilla.",
    "Cara inferior y cortante con el campo de diseño sin peso propio; cara superior con la carga total Pu + f_CM·W y el "
    "peso como carga descendente (P12-14 A).",
    "Secciones críticas de §15.4.2 en las caras de los elementos (en el muro de albañilería, en el punto medio entre su "
    "eje y su cara); cortante a d de ellas con el concreto solo; ancho total de la zapata (§15.4.3, §11.12.1.1).",
]


@dataclass(frozen=True)
class InnerForce:
    """Fuerza hacia abajo sobre la zapata en (x, y) de la planta, con sus momentos de E.050 (Mx corre hacia +x)."""

    x_m: float
    y_m: float
    P_kN: float
    Mx_kNm: float = 0.0
    My_kNm: float = 0.0
    beam_axis: str | None = None    # "X" o "Y" si es una fuerza de unión de viga; None si es carga de un elemento


@dataclass(frozen=True)
class InnerElement:
    label: str
    x_m: float
    y_m: float
    bx_m: float
    by_m: float
    element_type: str = "COLUMNA"

    def critical(self) -> tuple[float, float]:
        """(bx, by) de la sección crítica de §15.4.2 (la misma regla de `element_section`)."""
        if self.element_type != "MURO_ALBANILERIA":
            return self.bx_m, self.by_m
        if self.bx_m < self.by_m:
            return self.bx_m * MASONRY_FACTOR, self.by_m
        return self.bx_m, self.by_m * MASONRY_FACTOR

    def contains(self, x: float, y: float, tol: float = 1e-6) -> bool:
        return abs(x - self.x_m) <= self.bx_m / 2 + tol and abs(y - self.y_m) <= self.by_m / 2 + tol


@dataclass(frozen=True)
class InnerCombo:
    name: str
    forces: tuple[InnerForce, ...]
    dead_load_factor: float | None    # f_CM; None en modo directo sin declararlo
    corrected: tuple[float, float, float] | None = None   # (P, Mx, My) en (x_ref, y_ref), para comprobar el cierre
    ref: tuple[float, float] = (0.0, 0.0)


def gaps(elements: list[InnerElement], xc: float, yc: float, axis: str) -> list[tuple[float, float]]:
    """Brechas entre las secciones críticas proyectadas sobre `axis`, en coordenadas locales (desde el centroide)."""
    tramos = []
    for e in elements:
        bx, by = e.critical()
        c, half = (e.x_m - xc, bx / 2) if axis == "X" else (e.y_m - yc, by / 2)
        tramos.append((c - half, c + half))
    tramos.sort()
    unidos: list[list[float]] = []
    for a, b in tramos:
        if unidos and a <= unidos[-1][1] + EDGE_EPS_M:
            unidos[-1][1] = max(unidos[-1][1], b)
        else:
            unidos.append([a, b])
    return [(unidos[i][1], unidos[i + 1][0]) for i in range(len(unidos) - 1)]


def _local(f: InnerForce, xc: float, yc: float):
    return f.x_m - xc, f.y_m - yc


def _resultante(forces, xc, yc):
    P = sum(f.P_kN for f in forces)
    Mx = sum(f.P_kN * (f.x_m - xc) + f.Mx_kNm for f in forces)
    My = sum(f.P_kN * (f.y_m - yc) + f.My_kNm for f in forces)
    return P, Mx, My


def _momento_en_plano(campo, forces, xc, yc, B, L, axis, xp, wu=0.0) -> tuple[float, float]:
    """(M, V) en el plano local `xp` perpendicular a `axis`, con la parte de menor coordenada. M > 0: tracción abajo;
    V: fuerza neta hacia arriba de esa parte."""
    if axis == "X":
        F, S, _ = campo.resultants_over_rectangle(-B / 2, xp, -L / 2, L / 2)
        ancho, desde = L, -B / 2
    else:
        F, _, S = campo.resultants_over_rectangle(-B / 2, B / 2, -L / 2, xp)
        ancho, desde = B, -L / 2
    M = xp * F - S
    V = F
    for f in forces:
        u, v = _local(f, xc, yc)
        pos, mom = (u, f.Mx_kNm) if axis == "X" else (v, f.My_kNm)
        if pos < xp:
            M -= f.P_kN * (xp - pos) - mom
            V -= f.P_kN
    if wu:
        M -= wu * ancho * (xp - desde) ** 2 / 2.0
        V -= wu * ancho * (xp - desde)
    return M, V


def _planos(a, b, forces, xc, yc, axis):
    xs = {a, b} | {a + (b - a) * i / (PLANES_PER_GAP - 1) for i in range(PLANES_PER_GAP)}
    for f in forces:
        p = (f.x_m - xc) if axis == "X" else (f.y_m - yc)
        if a < p < b:
            xs |= {max(a, p - EDGE_EPS_M), min(b, p + EDGE_EPS_M)}
    return sorted(xs)


def check_inner_planes(
    *, label: str, B_m: float, L_m: float, h_m: float, d_m: float, xc_m: float, yc_m: float,
    elements: list[InnerElement], combos: list[InnerCombo], W_total_kN: float,
    fc_MPa: float, fy_MPa: float, bar_type: str, code: IConcreteCode,
    As_bottom_x_m2: float, As_bottom_y_m2: float, bottom_db_mm: float,
    top_cover_mm: float | None = None, tension_declared: bool = False, bars_out: list | None = None,
    rho_min_fy_MPa: float | None = None,
) -> tuple[list[CalculationTraceEntry], list[str]]:
    """Entradas de traza y motivos de descarte de los planos interiores de la zapata `label`.

    `bars_out`, si se da, recibe (eje, RebarSelection, ancho) del acero superior diseñado entre los elementos (Fase 15:
    la planilla de acero lo necesita como dato, no como texto)."""
    entradas: list[CalculationTraceEntry] = []
    motivos: list[str] = []
    cierre_mal = []
    for c in combos:
        if c.corrected is not None:
            P, Mx, My = _resultante(c.forces, *c.ref)
            escala = max(abs(c.corrected[0]), 1.0) * max(B_m, L_m, 1.0)
            if (abs(P - c.corrected[0]) > CLOSURE_REL_TOL * max(abs(c.corrected[0]), 1.0)
                    or abs(Mx - c.corrected[1]) > CLOSURE_REL_TOL * escala
                    or abs(My - c.corrected[2]) > CLOSURE_REL_TOL * escala):
                cierre_mal.append(c.name)
    base = dict(scope=label, code_name="E.060", hypotheses=list(INNER_PLANES_HYPOTHESES))
    if cierre_mal:
        entradas.append(CalculationTraceEntry(
            id="inner_planes", description=f"Planos interiores de {label}: las fuerzas no cierran con la carga corregida",
            equation_symbolic="Σ fuerzas en su posición = carga corregida por la parrilla",
            equation_substituted="no cierra en: " + ", ".join(cierre_mal), result_value=float(len(cierre_mal)),
            result_unit="combinaciones", status=CheckStatus.NOT_VERIFIED, code_reference="E.060 §15.4.1", **base))
        return entradas, motivos

    d_sup = h_m - (top_cover_mm if top_cover_mm is not None else default_top_cover_mm(bottom_db_mm)[0]) / 1000.0 \
        - bottom_db_mm / 2000.0
    wu_por_combo = {c.name: (c.dead_load_factor * W_total_kN / (B_m * L_m)) if c.dead_load_factor is not None else None
                    for c in combos}
    campos_net, campos_tot, sin_factor, sin_campo = {}, {}, [], []
    for c in combos:
        P, Mx, My = _resultante(c.forces, xc_m, yc_m)
        if P > 0.0:
            try:
                campos_net[c.name] = solve_unilateral_contact(P, B_m, L_m, Mx / P, My / P)
            except ContactFieldImpossible:
                pass
        wu = wu_por_combo[c.name]
        if wu is None:
            sin_factor.append(c.name)
            continue
        Pt = P + wu * B_m * L_m
        if Pt > 0.0:
            try:
                campos_tot[c.name] = solve_unilateral_contact(Pt, B_m, L_m, Mx / Pt, My / Pt)
            except ContactFieldImpossible:
                sin_campo.append(c.name)
        else:
            sin_campo.append(c.name)

    for axis, As_inf in (("X", As_bottom_x_m2), ("Y", As_bottom_y_m2)):
        brechas = gaps(elements, xc_m, yc_m, axis)
        if not brechas:
            continue
        ancho = L_m if axis == "X" else B_m
        Mb = (0.0, None, None)     # (valor, combo, plano)
        Mt = (0.0, None, None)
        Vu = (0.0, None, None)
        for a, b in brechas:
            for c in combos:
                campo = campos_net.get(c.name)
                if campo is not None:
                    for xp in _planos(a, b, c.forces, xc_m, yc_m, axis):
                        M, _ = _momento_en_plano(campo, c.forces, xc_m, yc_m, B_m, L_m, axis, xp)
                        if M > Mb[0]:
                            Mb = (M, c.name, xp)
                    for xp in (a + d_m, b - d_m):
                        if a < xp < b:
                            _, V = _momento_en_plano(campo, c.forces, xc_m, yc_m, B_m, L_m, axis, xp)
                            if abs(V) > Vu[0]:
                                Vu = (abs(V), c.name, xp)
                campo_t = campos_tot.get(c.name)
                if campo_t is not None:
                    for xp in _planos(a, b, c.forces, xc_m, yc_m, axis):
                        M, _ = _momento_en_plano(campo_t, c.forces, xc_m, yc_m, B_m, L_m, axis, xp,
                                                 wu=wu_por_combo[c.name])
                        if -M > Mt[0]:
                            Mt = (-M, c.name, xp)
        tramo = "; ".join(f"[{a:+.3f}; {b:+.3f}] m" for a, b in brechas)
        # Cara inferior: con el acero inferior que ya lleva la zapata en esa dirección.
        fx = design_flexure(Mb[0], b_m=ancho, h_m=h_m, d_m=d_m, cantilever_m=0.0, fc_MPa=fc_MPa, fy_MPa=fy_MPa,
                            bar_type=bar_type, code=code, rho_min_fy_MPa=rho_min_fy_MPa)
        ok_inf = fx.status is not CheckStatus.FAIL and not math.isnan(fx.As_required_m2) \
            and fx.As_required_m2 <= As_inf * (1.0 + 1e-9)
        estado = CheckStatus.PASS if ok_inf else CheckStatus.FAIL
        if not ok_inf:
            motivos.append(INNER_PLANES_DISCARD_REASON["bottom"])
        entradas.append(CalculationTraceEntry(
            id=f"inner_flexure_bottom_{axis.lower()}", description=f"Flexión inferior entre los elementos interiores, "
            f"planos perpendiculares a {axis}", equation_symbolic="M = ∫q·(xp − x)dA − Σ[P·(xp − x) − M_E050]",
            equation_substituted=f"brechas {tramo}; Mu+ = {Mb[0]:.2f} kN·m ({Mb[1] or '—'}, plano "
            f"{'—' if Mb[2] is None else f'{Mb[2]:+.3f}'} m), b = {ancho:.2f} m, d = {d_m:.3f} m → As req = "
            f"{fx.As_required_m2 * 1e4:.2f} cm² frente a {As_inf * 1e4:.2f} cm² inferiores",
            result_value=Mb[0], result_unit="kN·m", status=estado, code_reference="E.060 §15.4.1, §15.4.2", **base))
        # Cara superior: se diseña.
        if Mt[0] > 0.0:
            ft = design_flexure(Mt[0], b_m=ancho, h_m=h_m, d_m=d_sup, cantilever_m=0.0, fc_MPa=fc_MPa, fy_MPa=fy_MPa,
                                bar_type=bar_type, code=code, rho_min_fy_MPa=rho_min_fy_MPa)
            barras = select_rebar(ft.As_design_m2, width_m=ancho, h_m=h_m)
            if bars_out is not None:
                bars_out.append((axis, barras, ancho))
            estado = CheckStatus.worst([ft.status, barras.status])
            texto = (f"Mu− = {Mt[0]:.2f} kN·m ({Mt[1]}, plano {Mt[2]:+.3f} m), b = {ancho:.2f} m, d = {d_sup:.3f} m → "
                     f"As = {ft.As_design_m2 * 1e4:.2f} cm² → {barras.n_bars} {barras.bar_designation} @ "
                     f"{barras.spacing_m:.2f} m arriba, entre los elementos")
        else:
            estado, texto = CheckStatus.PASS, "sin momento negativo entre los elementos"
        if sin_factor:
            estado = CheckStatus.worst([estado, CheckStatus.NOT_VERIFIED])
            texto += f"; sin f_CM declarado en {', '.join(sin_factor)} (modo directo): NO VERIFICADO"
        if estado is CheckStatus.FAIL:
            motivos.append(INNER_PLANES_DISCARD_REASON["top"])
        entradas.append(CalculationTraceEntry(
            id=f"inner_flexure_top_{axis.lower()}", description=f"Flexión superior entre los elementos interiores, "
            f"planos perpendiculares a {axis}",
            equation_symbolic="M⁻ = −[∫q_total·(xp − x)dA − Σ[P·(xp − x) − M_E050] − wu·b·(xp − x₀)²/2]",
            equation_substituted=f"brechas {tramo}; " + texto, result_value=Mt[0], result_unit="kN·m", status=estado,
            code_reference="E.060 §15.4.1; P12-14 A", **base))
        # Cortante a d de los bordes de la brecha.
        sv = check_shear_oneway(Vu[0], fc_MPa, bw_m=ancho, d_m=d_m, code=code)
        if sv.status is CheckStatus.FAIL:
            motivos.append(INNER_PLANES_DISCARD_REASON["shear"])
        entradas.append(CalculationTraceEntry(
            id=f"inner_shear_{axis.lower()}", description=f"Cortante entre los elementos interiores, a d de sus "
            f"secciones, planos perpendiculares a {axis}", equation_symbolic="Vu = |∫q dA − ΣP| a un lado; Vu ≤ φVc",
            equation_substituted=f"Vu = {Vu[0]:.2f} kN ({Vu[1] or '—'}); " + sv.equation_substituted,
            result_value=Vu[0], result_unit="kN", status=sv.status, code_reference="E.060 §15.5.2, §11.12.1.1", **base))

    # Punzonamiento de cada elemento interior con su propia carga y el campo de toda la zapata.
    peor = None
    for e in elements:
        bx, by = e.critical()
        for c in combos:
            dentro = [f for f in c.forces if e.contains(f.x_m, f.y_m)]
            if not dentro:
                continue
            P_e = sum(f.P_kN for f in dentro)
            Mx_e = sum(f.P_kN * (f.x_m - e.x_m) + f.Mx_kNm for f in dentro)
            My_e = sum(f.P_kN * (f.y_m - e.y_m) + f.My_kNm for f in dentro)
            # E11: en la dirección en que llega una viga, la losa no transfiere momento por punzonamiento.
            if any(f.beam_axis == "X" for f in dentro):
                Mx_e = 0.0
            if any(f.beam_axis == "Y" for f in dentro):
                My_e = 0.0
            P, Mx, My = _resultante(c.forces, xc_m, yc_m)
            p = check_punching_shear(
                P_u_column_kN=P_e, B_m=B_m, L_m=L_m, bx_m=bx, by_m=by, d_m=d_m, fc_MPa=fc_MPa, code=code,
                Mux_kNm=Mx_e, Muy_kNm=My_e, offset_x_m=e.x_m - xc_m, offset_y_m=e.y_m - yc_m,
                ex_m=Mx / P if P > 0 else 0.0, ey_m=My / P if P > 0 else 0.0,
                field_P_u_kN=P if P > 0 else None, tension_declared=tension_declared)
            clave = (p.status.severity, p.governing_ratio if math.isfinite(p.governing_ratio) else 0.0)
            if peor is None or clave > peor[0]:
                peor = (clave, e.label, c.name, p)
    if peor is not None:
        _, quien, combo, p = peor
        if p.status is CheckStatus.FAIL:
            motivos.append(INNER_PLANES_DISCARD_REASON["punching"])
        entradas.append(CalculationTraceEntry(
            id="inner_punching", description=f"Punzonamiento de los elementos interiores (gobierna {quien})",
            equation_symbolic="Vu ≤ φVc en el perímetro a d/2 de la sección del elemento, con el campo de toda la zapata",
            equation_substituted=f"{quien}, {combo}: aprovechamiento {p.governing_ratio:.3f}",
            result_value=p.governing_ratio if math.isfinite(p.governing_ratio) else 0.0, result_unit="—",
            status=p.status, code_reference="E.060 §11.12.2, §15.5.2", scope=label, code_name="E.060",
            hypotheses=list(INNER_PLANES_HYPOTHESES) + [
                "Carga de cada elemento: las fuerzas dentro de su rectángulo (incluida la de unión de una viga en él). "
                "E11: sin transferencia de momento en la dirección de esa viga."]))
    return entradas, motivos
