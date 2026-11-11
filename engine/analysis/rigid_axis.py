"""Cuerpo rígido de un eje con N huellas (V3-f A, decisión del proyectista, 2026-11-10).

Es L1 A extendido: la conectada `CUERPO_RIGIDO` resuelve UNA recta de presión sobre dos huellas; aquí la
misma recta se extiende a todas las huellas de un eje (corrida A → viga → combinada → viga → corrida E).
Sigue siendo isostático: dos incógnitas (p₀, p₁) y dos ecuaciones (ΣF = 0, ΣM = 0). k_s se cancela por la
misma razón que en `connected_statics._rigid_pressure` (TBD-C2).

CONVENCIONES
============
- `s` es la coordenada de la PLANTA a lo largo del eje (crece con +X o +Y), con un origen cualquiera. No nace
  en un lindero y no hace falta `EdgeAnchor.s_direction()`: todo está ya en el signo de la planta.
- Cargas hacia ABAJO positivas; presión del terreno hacia ARRIBA positiva.
- Momentos de columna con la convención de E.050 art. 28.1: desplazan la resultante hacia +s. Entran al
  momento estático respecto del origen sumados directamente, como en `connected_statics._rigid_resultant`.
- Diagrama de la viga: porción izquierda, `M(s) = Σ F_up·(s − s_i) + Σ M_E050` de las cargas a la izquierda,
  positivo = tracción abajo (CLAUDE.md §10). Con ΣF = 0 y ΣM = 0, M al final del eje es cero: se comprueba.

Peso de cada huella: carga uniforme hacia abajo sobre ella, con el factor que corresponde a la combinación
(D10C-1, `footing_weight_factor`). Lo calcula quien llama.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# Una presión por debajo de esto es ruido de cancelación, no despegue (misma escala que la conectada).
UPLIFT_TOL_KPA = 1e-9


@dataclass(frozen=True)
class AxisFootprint:
    """Una huella del eje: [start, end] a lo largo de s, con su ancho perpendicular al eje."""

    label: str
    start_m: float
    end_m: float
    width_m: float

    @property
    def length_m(self) -> float:
        return self.end_m - self.start_m

    @property
    def area_m2(self) -> float:
        return self.length_m * self.width_m

    @property
    def centroid_m(self) -> float:
        return 0.5 * (self.start_m + self.end_m)


@dataclass(frozen=True)
class AxisLoad:
    """La carga de un apoyo: P hacia abajo en s y su momento de E.050 a lo largo de +s."""

    footprint: str
    s_m: float
    P_kN: float
    M_kNm: float = 0.0


@dataclass(frozen=True)
class RigidAxisSolution:
    footprints: tuple[AxisFootprint, ...]
    loads: tuple[AxisLoad, ...]
    weights: dict = field(default_factory=dict)
    p0: float = 0.0
    p1: float = 0.0
    x_c: float = 0.0
    P_total_kN: float = 0.0
    M_origin_kNm: float = 0.0

    def footprint(self, label: str) -> AxisFootprint:
        return next(f for f in self.footprints if f.label == label)

    def pressure_kPa(self, s: float) -> float:
        return self.p0 + self.p1 * (s - self.x_c)

    def sigma_extremes_kPa(self) -> tuple[float, float]:
        """(mínima, máxima) presión sobre las huellas: la recta es lineal, basta con los bordes."""
        valores = [self.pressure_kPa(s) for f in self.footprints for s in (f.start_m, f.end_m)]
        return min(valores), max(valores)

    def uplift(self) -> bool:
        return self.sigma_extremes_kPa()[0] < -UPLIFT_TOL_KPA

    # --- Integrales EXACTAS de la recta sobre [a, x] dentro de una huella -------------------------------
    def _Q(self, f: AxisFootprint, x: float) -> float:
        """Fuerza NETA hacia arriba en [a, x]: presión menos peso de la huella."""
        a, w = f.start_m, f.width_m
        W = self.weights.get(f.label, 0.0)
        return (
            w * (self.p0 * (x - a) + self.p1 * ((x - self.x_c) ** 2 - (a - self.x_c) ** 2) / 2.0)
            - W / f.length_m * (x - a)
        )

    def _Qs(self, f: AxisFootprint, x: float) -> float:
        """∫ t·q(t) dt en [a, x], con q la carga neta hacia arriba."""
        a, w = f.start_m, f.width_m
        W = self.weights.get(f.label, 0.0)
        return (
            w * (self.p0 * (x * x - a * a) / 2.0
                 + self.p1 * ((x**3 - a**3) / 3.0 - self.x_c * (x * x - a * a) / 2.0))
            - W / f.length_m * (x * x - a * a) / 2.0
        )

    def reaction(self, label: str) -> tuple[float, float]:
        """(R hacia arriba [kN], ∫ s·p dA [kN·m]) del terreno sobre una huella, SIN descontar su peso."""
        f = self.footprint(label)
        W = self.weights.get(label, 0.0)
        b = f.end_m
        R = self._Q(f, b) + W
        primer = self._Qs(f, b) + W * f.centroid_m
        return R, primer

    def corrected(self, label: str, s_ref_m: float) -> tuple[float, float]:
        """(P, M) que la huella debe recibir en `s_ref` para que su propia presión sea la del eje.

        P = R − W. M, con la convención de E.050 sobre el apoyo en s_ref: la huella sola, con P en s_ref,
        M y su peso en el centroide, tiene la resultante donde la tiene la recta del eje:
            R·s_R = P·s_ref + M + W·c   →   M = ∫s·p dA − P·s_ref − W·c"""
        R, primer = self.reaction(label)
        W = self.weights.get(label, 0.0)
        P = R - W
        return P, primer - P * s_ref_m - W * self.footprint(label).centroid_m

    # --- Diagrama de la viga ------------------------------------------------------------------------------
    def V(self, s: float) -> float:
        v = 0.0
        for f in self.footprints:
            if s > f.start_m:
                v += self._Q(f, min(s, f.end_m))
        for c in self.loads:
            if s > c.s_m:
                v -= c.P_kN
        return v

    def M(self, s: float) -> float:
        m = 0.0
        for f in self.footprints:
            if s > f.start_m:
                x = min(s, f.end_m)
                m += s * self._Q(f, x) - self._Qs(f, x)
        for c in self.loads:
            if s > c.s_m:
                m += -c.P_kN * (s - c.s_m) + c.M_kNm
        return m

    @property
    def s_end_m(self) -> float:
        return max(f.end_m for f in self.footprints)

    @property
    def s_start_m(self) -> float:
        return min(f.start_m for f in self.footprints)


def solve_rigid_axis(
    footprints: list[AxisFootprint], loads: list[AxisLoad], weights: dict[str, float] | None = None,
) -> RigidAxisSolution:
    """La recta p(s) = p₀ + p₁·(s − x_c) que equilibra el eje con todas sus huellas."""
    if len(footprints) < 2:
        raise ValueError("Un eje rígido necesita al menos dos huellas.")
    orden = sorted(footprints, key=lambda f: f.start_m)
    for f in orden:
        if not (f.end_m > f.start_m and f.width_m > 0.0):
            raise ValueError(f"La huella {f.label} no tiene largo o ancho positivo.")
    for f, g in zip(orden, orden[1:]):
        if g.start_m < f.end_m - 1e-9:
            raise ValueError(f"Las huellas {f.label} y {g.label} se solapan a lo largo del eje.")
    etiquetas = {f.label for f in orden}
    for c in loads:
        if c.footprint not in etiquetas:
            raise ValueError(f"La carga en s = {c.s_m:.3f} m nombra una huella que no existe: {c.footprint}.")
    pesos = dict(weights or {})
    A = sum(f.area_m2 for f in orden)
    x_c = sum(f.area_m2 * f.centroid_m for f in orden) / A
    I = sum(f.width_m * f.length_m**3 / 12.0 + f.area_m2 * (f.centroid_m - x_c) ** 2 for f in orden)
    P = sum(c.P_kN for c in loads) + sum(pesos.values())
    M_o = (
        sum(c.s_m * c.P_kN + c.M_kNm for c in loads)
        + sum(pesos.get(f.label, 0.0) * f.centroid_m for f in orden)
    )
    return RigidAxisSolution(
        footprints=tuple(orden), loads=tuple(loads), weights=pesos,
        p0=P / A, p1=(M_o - P * x_c) / I, x_c=x_c, P_total_kN=P, M_origin_kNm=M_o,
    )
