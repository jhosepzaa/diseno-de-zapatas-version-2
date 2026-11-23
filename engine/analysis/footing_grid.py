"""Parrilla de zapatas: zapatas rígidas unidas por vigas en X y en Y (Fase 14, E7, 2026-11-14).

MODELO
======
- Cada zapata es un cuerpo rígido sobre suelo elástico de módulo UNIFORME: su presión es un plano
  `p(x, y) = w + a·(x − xc) + b·(y − yc)` sobre su huella (xc, yc: su centroide).
- Cada viga une dos zapatas a lo largo de X o de Y. Es RÍGIDA A FLEXIÓN en su plano vertical y está empotrada en las
  dos: iguala la pendiente de las dos zapatas en su dirección y obliga a que los puntos de unión (los ejes de las
  columnas) queden sobre una recta. NO TIENE RIGIDEZ A TORSIÓN (E4): no transmite la pendiente perpendicular.
- Sin vigas en una dirección, la zapata resiste sola su excentricidad en esa dirección (E4). Con una sola fila de
  zapatas unidas en X es el eje de `rigid_axis` (E2), con cada zapata libre en Y: lo comprueban las pruebas.
- El módulo de balasto se cancela: las ecuaciones de equilibrio son homogéneas en k_s, de modo que con k_s uniforme
  las presiones no dependen de su valor (la razón de TBD-C2, extendida a la parrilla). Con k_s distinto bajo cada
  zapata sí dependerían: no se admite.

ECUACIONES
==========
Incógnitas: (w, a, b) por zapata y dos multiplicadores por viga. Con k_s = 1 la «rigidez» de una zapata es su matriz
de áreas diag(A, Iy, Ix) respecto de su centroide, y la carga generalizada es (Q, M_x, M_y): la carga total hacia abajo
(columnas y peso propio) y sus momentos respecto del centroide, con los momentos de columna de E.050 art. 28.1 (Mx
desplaza la resultante hacia +x). Viga en X entre i y j, unidas en (x_i, y₀) y (x_j, y₀):
    a_i − a_j = 0                       (misma pendiente a lo largo de X)
    d_j − d_i − a_i·(x_j − x_i) = 0     (los puntos de unión sobre una recta), d = desplazamiento en el punto de unión.
En Y, lo mismo con b e y. Sistema KKT: [K Cᵀ; C 0]·[u; λ] = [F; 0].

ESFUERZOS EN LA VIGA
====================
Los multiplicadores son las fuerzas de unión. Con la convención del eje (porción izquierda, positivo = tracción abajo,
CLAUDE.md §10), el momento en la viga a la distancia s de su extremo i es M(s) = λ₁ − λ₂·(L − s), con L la distancia
entre puntos de unión, y el cortante vale λ₂ en todo el vano (sin cargas en él). Las pruebas lo contrastan con el
diagrama de `rigid_axis`, que se obtiene por cuerpo libre.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

UPLIFT_TOL_KPA = 1e-9
ALIGNMENT_TOL_M = 0.001


@dataclass(frozen=True)
class GridFootprint:
    label: str
    xc_m: float
    yc_m: float
    Bx_m: float
    Ly_m: float

    @property
    def area_m2(self) -> float:
        return self.Bx_m * self.Ly_m

    @property
    def Iy_m4(self) -> float:
        """∫(x − xc)² dA."""
        return self.Ly_m * self.Bx_m**3 / 12.0

    @property
    def Ix_m4(self) -> float:
        """∫(y − yc)² dA."""
        return self.Bx_m * self.Ly_m**3 / 12.0

    def corners(self) -> list[tuple[float, float]]:
        hx, hy = self.Bx_m / 2.0, self.Ly_m / 2.0
        return [(self.xc_m + sx * hx, self.yc_m + sy * hy) for sx in (-1, 1) for sy in (-1, 1)]


@dataclass(frozen=True)
class GridLoad:
    """Carga de un apoyo: P hacia abajo en (x, y) y sus momentos de E.050 (Mx desplaza la resultante hacia +x)."""

    footprint: str
    x_m: float
    y_m: float
    P_kN: float
    Mx_kNm: float = 0.0
    My_kNm: float = 0.0


@dataclass(frozen=True)
class GridBeam:
    label: str
    a: str
    b: str
    xa_m: float
    ya_m: float
    xb_m: float
    yb_m: float

    @property
    def axis(self) -> Literal["X", "Y"]:
        if abs(self.ya_m - self.yb_m) <= ALIGNMENT_TOL_M and abs(self.xa_m - self.xb_m) > ALIGNMENT_TOL_M:
            return "X"
        if abs(self.xa_m - self.xb_m) <= ALIGNMENT_TOL_M and abs(self.ya_m - self.yb_m) > ALIGNMENT_TOL_M:
            return "Y"
        raise ValueError(f"Viga {self.label}: une puntos que no están alineados en X ni en Y; solo se admiten vigas "
                         "paralelas a los ejes.")

    @property
    def length_m(self) -> float:
        return abs(self.xb_m - self.xa_m) if self.axis == "X" else abs(self.yb_m - self.ya_m)


def _factorizar(A: list[list[float]]):
    """LU con pivoteo parcial (Doolittle, en sitio). Lanza ValueError si el sistema es singular.

    La matriz de la parrilla solo depende de la geometría: se factoriza UNA vez y sirve para todas las combinaciones
    de carga y para las respuestas unitarias de la composición."""
    n = len(A)
    M = [fila[:] for fila in A]
    perm = list(range(n))
    escala = max((abs(v) for fila in A for v in fila), default=1.0) or 1.0
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        if abs(M[p][c]) <= 1e-12 * escala:
            raise ValueError("La parrilla es un mecanismo o tiene vigas redundantes: el sistema no tiene solución única.")
        if p != c:
            M[c], M[p] = M[p], M[c]
            perm[c], perm[p] = perm[p], perm[c]
        piv = M[c][c]
        fila_c = M[c]
        for r in range(c + 1, n):
            fila_r = M[r]
            f = fila_r[c] / piv
            if f:
                fila_r[c] = f
                for k in range(c + 1, n):
                    fila_r[k] -= f * fila_c[k]
            else:
                fila_r[c] = 0.0
    return M, perm


def _no_nulos(lu):
    """Por fila, los términos no nulos de L (k < i) y de U (k > i), en orden creciente de k. Se arman una vez por
    factorización: la sustitución recorre solo esos términos, que son los mismos que antes saltaba el `if`."""
    M, perm = lu
    n = len(M)
    L = [[(k, M[i][k]) for k in range(i) if M[i][k]] for i in range(n)]
    U = [[(k, M[i][k]) for k in range(i + 1, n) if M[i][k]] for i in range(n)]
    return L, U


_NO_NULOS: dict = {}  # id de la factorización vigente → (L, U)


def _sustituir(lu, y: list[float]) -> list[float]:
    M, perm = lu
    n = len(y)
    clave = id(lu)
    nz = _NO_NULOS.get(clave)
    if nz is None or nz[0] is not lu:
        _NO_NULOS.clear()
        nz = _NO_NULOS[clave] = (lu, *_no_nulos(lu))
    _, L, U = nz
    x = [y[perm[i]] for i in range(n)]
    for i in range(n):
        acc = x[i]
        for k, v in L[i]:
            acc -= v * x[k]
        x[i] = acc
    for i in range(n - 1, -1, -1):
        acc = x[i]
        for k, v in U[i]:
            acc -= v * x[k]
        x[i] = acc / M[i][i]
    return x


_FACTORIZACION: dict = {}     # (zapatas, vigas) → LU; una sola entrada: la geometría que se está resolviendo


@dataclass(frozen=True)
class GridSolution:
    footprints: tuple[GridFootprint, ...]
    loads: tuple[GridLoad, ...]
    beams: tuple[GridBeam, ...]
    weights: dict = field(default_factory=dict)
    planes: dict = field(default_factory=dict)       # label → (w, a, b)
    multipliers: dict = field(default_factory=dict)  # viga → (λ₁, λ₂)

    def footprint(self, label: str) -> GridFootprint:
        # Índice por etiqueta, armado una vez (optimización del 2026-11-23). Las etiquetas son únicas en la parrilla;
        # si se repitieran, gana la primera, como con la búsqueda lineal de antes.
        indice = self.__dict__.get("_indice")
        if indice is None:
            indice = {}
            for f in self.footprints:
                indice.setdefault(f.label, f)
            object.__setattr__(self, "_indice", indice)
        f = indice.get(label)
        if f is None:
            raise StopIteration
        return f

    def pressure_kPa(self, label: str, x: float, y: float) -> float:
        f = self.footprint(label)
        w, a, b = self.planes[label]
        return w + a * (x - f.xc_m) + b * (y - f.yc_m)

    def min_pressure_kPa(self, label: str) -> float:
        return min(self.pressure_kPa(label, x, y) for x, y in self.footprint(label).corners())

    def uplift_labels(self) -> list[str]:
        return [f.label for f in self.footprints if self.min_pressure_kPa(f.label) < -UPLIFT_TOL_KPA]

    @property
    def total_load_kN(self) -> float:
        return sum(c.P_kN for c in self.loads) + sum(self.weights.values())

    def reaction(self, label: str) -> tuple[float, float, float]:
        """(R hacia arriba, ∫x·p dA, ∫y·p dA) del suelo bajo la zapata, sin descontar su peso. Exactas."""
        f = self.footprint(label)
        w, a, b = self.planes[label]
        R = w * f.area_m2
        return R, R * f.xc_m + a * f.Iy_m4, R * f.yc_m + b * f.Ix_m4

    def corrected(self, label: str, x_ref: float, y_ref: float) -> tuple[float, float, float]:
        """(P, Mx, My) que la zapata debe recibir en (x_ref, y_ref), con su peso en el centroide, para que su propia
        presión sea la de la parrilla: P = R − W; Mx = ∫x·p − P·x_ref − W·xc; My, igual con y."""
        f = self.footprint(label)
        R, Sx, Sy = self.reaction(label)
        W = self.weights.get(label, 0.0)
        P = R - W
        return P, Sx - P * x_ref - W * f.xc_m, Sy - P * y_ref - W * f.yc_m

    def beam_moment(self, beam: GridBeam, s: float) -> float:
        """Momento en la viga a la distancia s de su punto de unión con `beam.a` (positivo = tracción abajo)."""
        l1, l2 = self.multipliers[beam.label]
        return l1 - l2 * (beam.length_m - s)

    def beam_shear(self, beam: GridBeam) -> float:
        """Cortante del vano, dM/ds con s medida desde `beam.a` hacia `beam.b`. Su signo depende de cómo se nombre la
        viga (a → b o b → a); el diseño usa su valor absoluto. En una viga orientada hacia +x (o +y) coincide con el
        V(s) de `rigid_axis`."""
        return self.multipliers[beam.label][1]


def solve_footing_grid(footprints: list[GridFootprint], loads: list[GridLoad], beams: list[GridBeam],
                       weights: dict[str, float] | None = None) -> GridSolution:
    """Los planos de presión de todas las zapatas y las fuerzas de unión de las vigas (ver el encabezado)."""
    etiquetas = [f.label for f in footprints]
    if len(set(etiquetas)) != len(etiquetas):
        raise ValueError(f"Zapatas repetidas en la parrilla: {etiquetas}.")
    pos = {f.label: i for i, f in enumerate(footprints)}
    por = {f.label: f for f in footprints}
    for c in loads:
        if c.footprint not in pos:
            raise ValueError(f"Carga en una zapata que no existe: {c.footprint}.")
    for v in beams:
        if v.a not in pos or v.b not in pos or v.a == v.b:
            raise ValueError(f"Viga {v.label}: debe unir dos zapatas distintas de la parrilla.")
        v.axis  # noqa: B018 — valida la alineación
    pesos = dict(weights or {})
    n = 3 * len(footprints)
    m = 2 * len(beams)
    clave = (tuple(footprints), tuple(beams))
    lu = _FACTORIZACION.get(clave)
    K = [[0.0] * (n + m) for _ in range(n + m)] if lu is None else None
    F = [0.0] * (n + m)
    for f in footprints:
        i = 3 * pos[f.label]
        if K is not None:
            K[i][i], K[i + 1][i + 1], K[i + 2][i + 2] = f.area_m2, f.Iy_m4, f.Ix_m4
        F[i] += pesos.get(f.label, 0.0)
    for c in loads:
        f = por[c.footprint]
        i = 3 * pos[c.footprint]
        F[i] += c.P_kN
        F[i + 1] += c.P_kN * (c.x_m - f.xc_m) + c.Mx_kNm
        F[i + 2] += c.P_kN * (c.y_m - f.yc_m) + c.My_kNm
    for k, v in enumerate(beams if K is not None else ()):
        fa, fb = por[v.a], por[v.b]
        ia, ib = 3 * pos[v.a], 3 * pos[v.b]
        r1, r2 = n + 2 * k, n + 2 * k + 1
        g1 = [0.0] * n
        g2 = [0.0] * n
        pend = 1 if v.axis == "X" else 2                     # pendiente que iguala la viga: a en X, b en Y
        g1[ia + pend], g1[ib + pend] = 1.0, -1.0
        # d = w + a·(x − xc) + b·(y − yc) en cada punto de unión
        for idx, f, x, y, signo in ((ia, fa, v.xa_m, v.ya_m, -1.0), (ib, fb, v.xb_m, v.yb_m, 1.0)):
            g2[idx] += signo
            g2[idx + 1] += signo * (x - f.xc_m)
            g2[idx + 2] += signo * (y - f.yc_m)
        g2[ia + pend] -= (v.xb_m - v.xa_m) if v.axis == "X" else (v.yb_m - v.ya_m)
        for col in range(n):
            K[r1][col] = K[col][r1] = g1[col]
            K[r2][col] = K[col][r2] = g2[col]
    if lu is None:
        lu = _factorizar(K)
        _FACTORIZACION.clear()
        _FACTORIZACION[clave] = lu
    sol = _sustituir(lu, F)
    planos = {f.label: tuple(sol[3 * pos[f.label]: 3 * pos[f.label] + 3]) for f in footprints}
    mult = {}
    for k, v in enumerate(beams):
        l1, l2 = sol[n + 2 * k], sol[n + 2 * k + 1]
        # Con la convención de la viga (positivo = tracción abajo) y la orientación de a → b.
        sentido = 1.0 if ((v.xb_m - v.xa_m) if v.axis == "X" else (v.yb_m - v.ya_m)) > 0 else -1.0
        mult[v.label] = (l1 * sentido, l2)
    return GridSolution(footprints=tuple(footprints), loads=tuple(loads), beams=tuple(beams), weights=pesos,
                        planes=planos, multipliers=mult)
