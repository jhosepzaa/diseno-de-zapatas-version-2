"""M4 (decisiones del proyectista, 2026-11-23): análisis longitudinal elástico de Winkler, OPCIONAL.

`docs/analisis_m3_m4_seccion_T_y_winkler.md`. Solo existe si el proyectista declara el coeficiente de balasto k_s del
EMS (E.050 art. 14.3 lo cuenta entre los parámetros que obtiene el PR); el motor nunca lo supone.

Modelo
------
Viga de Euler-Bernoulli de longitud L sobre resortes verticales, por elementos finitos de Hermite (desplazamiento y
giro por nudo) con resortes CONCENTRADOS en los nudos: k_nudo = k_s · B · (longitud tributaria). Rigidez EI con
Ec = 4700·√f'c (E.060 §8.5.2, ec. 8-3, concreto de peso normal) e I = Ig, la sección bruta (M4-2: «siempre Ig»).

Contacto unilateral: un resorte que se levanta (tracción del suelo) se retira y se vuelve a resolver, hasta que el
conjunto de nudos en contacto no cambia. Sin ningún resorte en contacto, la zapata no tiene apoyo: ValueError.

Diagramas por ESTÁTICA con las reacciones de los resortes, con la misma convención que `beam_diagram`: V(s) y M(s)
desde el extremo s = 0, M positivo = tracción abajo, y el momento de columna con el signo de E.050 art. 28.1. El
diagrama cierra exactamente porque las reacciones del modelo equilibran las cargas; se comprueba en el extremo.

Invariantes (pruebas): ΣR = ΣP; con EI → ∞ la presión es la recta del cuerpo rígido; con k_s → ∞ la viga no se
mueve y las reacciones se concentran bajo las cargas.
"""
from __future__ import annotations

import math

from pydantic import BaseModel, Field

from engine.analysis.beam_diagram import TOL_M, BeamDiagram, DiagramPoint, PointLoad

WINKLER_NOTE = (
    "M4 (decisión del proyectista, 2026-11-23): análisis longitudinal elástico de Winkler con el k_s DECLARADO del "
    "EMS (E.050 art. 14.3). Viga de Euler-Bernoulli sobre resortes, Ec = 4700·√f'c (E.060 §8.5.2) e Ig de la sección "
    "bruta; contacto unilateral (un resorte en tracción se retira). Responde la evaluación de rigidez de E.060 §15.2.6 "
    "(M4-3) y es el diagrama del diseño longitudinal (M4-4). La presión admisible se verifica con la MAYOR de la de "
    "Winkler y la del cuerpo rígido (M4-1)."
)
MAX_ITERACIONES = 60


class WinklerDeclaration(BaseModel):
    """El coeficiente de balasto declarado por el proyectista."""

    k_s_kNm3: float = Field(..., gt=0, description="Coeficiente de balasto del EMS [kN/m³]")


class WinklerSolution(BaseModel):
    nodes_m: list[float]
    settlement_m: list[float] = Field(..., description="Asentamiento de cada nudo, positivo hacia abajo")
    reactions_kN: list[float]
    pressure_kPa: list[float]
    in_contact: list[bool]
    iterations: int
    EI_kNm2: float
    k_s_kNm3: float


def concrete_modulus_MPa(fc_MPa: float) -> float:
    """E.060 §8.5.2, ec. 8-3: Ec = 4700·√f'c [MPa], concreto de peso normal."""
    return 4700.0 * math.sqrt(fc_MPa)


def gross_inertia_m4(width_m: float, h_m: float, web_width_m: float | None = None,
                     flange_thickness_m: float | None = None) -> float:
    """Ig de la sección: rectángulo B×h, o la T invertida (ala B×hf abajo y alma bw arriba)."""
    if web_width_m is None or flange_thickness_m is None:
        return width_m * h_m ** 3 / 12.0
    hf, bw, B = flange_thickness_m, web_width_m, width_m
    A1, y1 = B * hf, hf / 2.0
    A2, y2 = bw * (h_m - hf), hf + (h_m - hf) / 2.0
    yc = (A1 * y1 + A2 * y2) / (A1 + A2)
    return (B * hf ** 3 / 12.0 + A1 * (y1 - yc) ** 2 + bw * (h_m - hf) ** 3 / 12.0 + A2 * (y2 - yc) ** 2)


def _malla(length_m: float, loads: list[PointLoad]) -> list[float]:
    n = min(max(60, math.ceil(length_m / 0.10)), 300)
    xs = {round(length_m * i / n, 9) for i in range(n + 1)}
    for ld in loads:
        for x in (ld.position_m, ld.position_m - ld.width_m / 2.0, ld.position_m + ld.width_m / 2.0):
            if 0.0 <= x <= length_m:
                xs.add(round(x, 9))
    nodos = sorted(xs)
    return [x for i, x in enumerate(nodos) if i == 0 or x - nodos[i - 1] > 1e-6]


def _resolver_banda(K: list[list[float]], f: list[float], banda: int) -> list[float]:
    """Eliminación de Gauss en banda para una matriz simétrica definida positiva (sin pivoteo).

    `K` va guardada por bandas: la fila i tiene las columnas i − banda … i + banda (posición j − i + banda). Son las
    mismas operaciones, en el mismo orden, que con la matriz completa: solo no se recorren ni se copian los ceros."""
    n = len(f)
    w = banda
    A = [fila[:] for fila in K]
    b = f[:]
    for k in range(n):
        Ak = A[k]
        piv = Ak[w]
        if abs(piv) < 1e-18:
            raise ValueError("Winkler: sistema singular (la zapata no tiene apoyo suficiente).")
        fin = min(n, k + w + 1)
        for i in range(k + 1, fin):
            Ai = A[i]
            aik = Ai[k - i + w]
            if aik == 0.0:
                continue
            factor = aik / piv
            for j in range(k, fin):
                Ai[j - i + w] -= factor * Ak[j - k + w]
            b[i] -= factor * b[k]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        Ai = A[i]
        s = b[i] - sum(Ai[j - i + w] * x[j] for j in range(i + 1, min(n, i + w + 1)))
        x[i] = s / Ai[w]
    return x


def solve_winkler(length_m: float, width_m: float, EI_kNm2: float, k_s_kNm3: float, loads: list[PointLoad],
                  distributed_down_kNm: float = 0.0) -> WinklerSolution:
    """Asentamientos, reacciones y presiones de la viga sobre resortes con contacto unilateral."""
    if length_m <= 0 or width_m <= 0 or EI_kNm2 <= 0 or k_s_kNm3 <= 0:
        raise ValueError("Winkler: longitud, ancho, EI y k_s deben ser positivos.")
    xs = _malla(length_m, loads)
    nn = len(xs)
    trib = [((xs[i] - xs[i - 1]) if i > 0 else 0.0) / 2.0 + ((xs[i + 1] - xs[i]) if i < nn - 1 else 0.0) / 2.0
            for i in range(nn)]
    kn = [k_s_kNm3 * width_m * t for t in trib]
    n = 2 * nn
    banda = 3  # semiancho de banda: un elemento acopla grados de libertad a tres posiciones de distancia
    base = [[0.0] * (2 * banda + 1) for _ in range(n)]
    for e in range(nn - 1):
        le = xs[e + 1] - xs[e]
        c = EI_kNm2 / le ** 3
        ke = [[12, 6 * le, -12, 6 * le], [6 * le, 4 * le * le, -6 * le, 2 * le * le],
              [-12, -6 * le, 12, -6 * le], [6 * le, 2 * le * le, -6 * le, 4 * le * le]]
        dofs = [2 * e, 2 * e + 1, 2 * e + 2, 2 * e + 3]
        for a in range(4):
            for b in range(4):
                base[dofs[a]][dofs[b] - dofs[a] + banda] += c * ke[a][b]
    # Cargas: hacia abajo negativas (w positivo hacia arriba). El momento de columna entra como par nodal −M, que es
    # el signo con que el diagrama lo suma (convención de `beam_diagram`).
    f = [0.0] * n
    idx = {round(x, 9): i for i, x in enumerate(xs)}
    for ld in loads:
        i = idx.get(round(ld.position_m, 9))
        if i is None:
            i = min(range(nn), key=lambda j: abs(xs[j] - ld.position_m))
        f[2 * i] -= ld.P_kN
        f[2 * i + 1] -= ld.M_kNm
    if distributed_down_kNm:
        for i in range(nn):
            f[2 * i] -= distributed_down_kNm * trib[i]
    activo = [True] * nn
    w: list[float] = []
    for it in range(1, MAX_ITERACIONES + 1):
        if not any(activo):
            raise ValueError("Winkler: todos los resortes se levantan; la zapata no tiene apoyo.")
        K = [fila[:] for fila in base]
        for i in range(nn):
            if activo[i]:
                K[2 * i][banda] += kn[i]
        u = _resolver_banda(K, f, banda)
        w = [u[2 * i] for i in range(nn)]
        nuevo = [w[i] < 0.0 for i in range(nn)]   # en contacto si el nudo baja
        if nuevo == activo:
            break
        activo = nuevo
    else:
        raise ValueError("Winkler: el contacto unilateral no convergió.")
    R = [(-kn[i] * w[i]) if activo[i] else 0.0 for i in range(nn)]
    return WinklerSolution(
        nodes_m=xs, settlement_m=[-x for x in w], reactions_kN=R,
        pressure_kPa=[(R[i] / (trib[i] * width_m)) if trib[i] > 0 else 0.0 for i in range(nn)],
        in_contact=activo, iterations=it, EI_kNm2=EI_kNm2, k_s_kNm3=k_s_kNm3,
    )


def build_beam_diagram_winkler(length_m: float, width_m: float, loads: list[PointLoad], EI_kNm2: float,
                               k_s_kNm3: float, distributed_down_kNm: float = 0.0,
                               ) -> tuple[BeamDiagram, WinklerSolution]:
    """V(s) y M(s) por estática con las reacciones de Winkler. Mismo contrato que `build_beam_diagram`.

    `distributed_down_kNm`: carga descendente uniforme (el peso factorizado del diagrama del acero superior)."""
    if not loads:
        raise ValueError("Se requiere al menos una carga de columna.")
    wd = distributed_down_kNm
    sol = solve_winkler(length_m, width_m, EI_kNm2, k_s_kNm3, loads, wd)
    xs, R = sol.nodes_m, sol.reactions_kN
    # La carga repartida entra en el modelo concentrada en los nudos con su longitud tributaria; la estática usa lo
    # mismo, para que el diagrama cierre con las reacciones del modelo.
    trib = [((xs[i] - xs[i - 1]) if i > 0 else 0.0) / 2.0 + ((xs[i + 1] - xs[i]) if i < len(xs) - 1 else 0.0) / 2.0
            for i in range(len(xs))]
    R = [r - wd * t for r, t in zip(R, trib)]

    def V(s: float) -> float:
        v = sum(r for x, r in zip(xs, R) if x <= s + TOL_M)
        return v - sum(ld.P_kN for ld in loads if ld.position_m <= s + TOL_M)

    def M(s: float) -> float:
        m = sum(r * (s - x) for x, r in zip(xs, R) if x <= s + TOL_M)
        for ld in loads:
            if ld.position_m <= s + TOL_M:
                m -= ld.P_kN * (s - ld.position_m)
                m += ld.M_kNm
        return m

    candidatos: dict[float, str] = {}
    for x in xs:
        candidatos.setdefault(round(x, 9), "nudo del modelo de Winkler")
    candidatos[round(0.0, 9)] = "extremo x=0"
    candidatos[round(length_m, 9)] = f"extremo x={length_m:.3f}"
    for ld in loads:
        candidatos[round(ld.position_m, 9)] = f"eje de {ld.label}"
        for signo, lado in ((-1.0, "izquierda"), (1.0, "derecha")):
            x = ld.position_m + signo * ld.width_m / 2.0
            if -TOL_M <= x <= length_m + TOL_M:
                candidatos[round(min(max(x, 0.0), length_m), 9)] = f"cara {lado} de {ld.label}"
    puntos = [DiagramPoint(x_m=x, V_kN=V(x), M_kNm=M(x), description=d) for x, d in sorted(candidatos.items())]

    escala = sum(abs(ld.P_kN) * length_m + abs(ld.M_kNm) for ld in loads)
    cierre = sum(r * (length_m - x) for x, r in zip(xs, R)) - sum(
        ld.P_kN * (length_m - ld.position_m) - ld.M_kNm for ld in loads)
    if abs(cierre) > 1e-5 * max(escala, 1.0):  # redondeo del sistema lineal; un error de modelo es mucho mayor
        raise ArithmeticError(f"Winkler: el diagrama no cierra, M(L) = {cierre:.6g} kN·m.")
    momentos = [(p.M_kNm, p.x_m) for p in puntos]
    m_pos, x_pos = max(momentos, key=lambda t: t[0])
    m_neg, x_neg = min(momentos, key=lambda t: t[0])
    pres = sol.pressure_kPa
    dia = BeamDiagram(
        length_m=length_m, width_m=width_m,
        w_start_kNm=pres[0] * width_m, w_end_kNm=pres[-1] * width_m, loads=loads,
        critical_points=puntos,
        M_max_positive_kNm=max(m_pos, 0.0), x_M_max_positive_m=x_pos,
        M_max_negative_kNm=max(-m_neg, 0.0), x_M_max_negative_m=x_neg,
        V_max_abs_kN=max(abs(p.V_kN) for p in puntos),
        equilibrium_residual_kN=sum(R) - sum(ld.P_kN for ld in loads),  # R ya neto del peso repartido
        hypotheses=[WINKLER_NOTE,
                    f"EI = {sol.EI_kNm2:.4g} kN·m², k_s = {sol.k_s_kNm3:.4g} kN/m³, {len(xs)} nudos, "
                    f"{sum(sol.in_contact)} en contacto, {sol.iterations} iteraciones del contacto unilateral."],
        partial_contact=not all(sol.in_contact),
    )
    dia._shear_fn = V
    dia._monotone_shear = False
    return dia, sol
