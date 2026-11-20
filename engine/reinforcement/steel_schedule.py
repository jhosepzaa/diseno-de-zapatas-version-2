"""Planilla de acero del sistema de zapatas y vigas (Fase 15, 2026-11-20).

Lista, pieza por pieza, las barras que el motor ya diseñó: parrillas inferior y superior de cada zapata, acero superior
entre los elementos de una zapata combinada (TBD-C18), barras longitudinales y estribos de cada viga. No diseña nada:
mide lo diseñado.

LONGITUDES (lectura del programa, declarada en las notas de la planilla)
- Barra de zapata: el lado de la zapata menos dos recubrimientos, más los ganchos declarados: 90° → 12 db de extensión
  (E.060 §7.1.2), 180° → 4 db y no menos de 65 mm (§7.1.1). Sin el desarrollo del doblez.
- Barra de viga: atraviesa cada zapata de extremo hasta su cara opuesta menos el recubrimiento (el anclaje que verifica
  `beam_detailing`), más el vano libre; con gancho de 90°, 12 db más en ese extremo.
- Estribo cerrado: perímetro de la sección menos los recubrimientos, más dos ganchos sísmicos de 135° con extensión de
  8 db y no menos de 75 mm (§21.1). Las ramas adicionales (grapas) llevan el peralte menos los recubrimientos y sus
  dos ganchos.
- Masa: área nominal del catálogo × largo × 7850 kg/m³ (la densidad de `metrics`).
- SIN EMPALMES (AC-6, decisión del proyectista): cada barra con su largo total. Las de más de 9 m —la barra comercial,
  supuesto de obra— quedan marcadas: su empalme no está detallado.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from engine.codes.peru.rebar_catalog_peru import rebar_by_designation
from engine.optimization.metrics import STEEL_DENSITY_KGM3

COMMERCIAL_BAR_LENGTH_M = 9.0          # supuesto de obra (barra comercial), no norma
SCHEDULE_NOTES = [
    "Largos sin el desarrollo de los dobleces; ganchos de 90° con 12 db (E.060 §7.1.2) y de 180° con 4 db, mínimo "
    "65 mm (§7.1.1); estribos con ganchos sísmicos de 135° y 8 db, mínimo 75 mm (§21.1).",
    "Las barras de viga atraviesan cada zapata de extremo hasta la cara opuesta menos el recubrimiento. Entre dos vigas "
    "de una misma línea, las de cada una se cruzan dentro de la zapata: la continuidad no está detallada.",
    "Sin empalmes (AC-6). Las barras de más de 9 m (barra comercial, supuesto de obra) se marcan: su empalme queda "
    "pendiente de detallar.",
    "Masa con el área nominal del catálogo y 7850 kg/m³.",
]


@dataclass
class ScheduleRow:
    element: str
    piece: str
    designation: str
    count: int
    length_m: float
    note: str = ""

    @property
    def kg_per_m(self) -> float:
        return rebar_by_designation(self.designation).area_mm2 / 1e6 * STEEL_DENSITY_KGM3

    @property
    def total_length_m(self) -> float:
        return self.count * self.length_m

    @property
    def mass_kg(self) -> float:
        return self.total_length_m * self.kg_per_m


@dataclass
class SteelSchedule:
    rows: list[ScheduleRow] = field(default_factory=list)
    notes: list[str] = field(default_factory=lambda: list(SCHEDULE_NOTES))

    @property
    def total_kg(self) -> float:
        return sum(r.mass_kg for r in self.rows)

    def by_designation(self) -> dict[str, float]:
        salida: dict[str, float] = {}
        for r in self.rows:
            salida[r.designation] = salida.get(r.designation, 0.0) + r.mass_kg
        return salida


def hook_extension_m(hook_type: str | None, db_m: float) -> float:
    if hook_type == "90":
        return 12.0 * db_m                       # §7.1.2
    if hook_type == "180":
        return max(4.0 * db_m, 0.065)            # §7.1.1
    return 0.0


def seismic_hook_m(db_m: float) -> float:
    return max(8.0 * db_m, 0.075)                # §21.1, gancho sísmico


def _fila(element, piece, designation, count, length, rows):
    if count <= 0 or length <= 0:
        return
    nota = (f"más de {COMMERCIAL_BAR_LENGTH_M:g} m: empalme no detallado (AC-6)"
            if length > COMMERCIAL_BAR_LENGTH_M + 1e-9 else "")
    rows.append(ScheduleRow(element, piece, designation, int(count), length, nota))


def group_schedule(result, cover_m: float) -> SteelSchedule:
    """La planilla de un `FootingGroupResult` (`footing_group.solve_footing_group`)."""
    plan = SteelSchedule()
    rows = plan.rows
    por = {f.label: f for f in result.layout.footings}
    for k, c in result.footings.items():
        g, f = result.geometry[k], por[k]
        nombre = f"Zapata {k}"
        for eje, sel, lado, gancho in (("X", c.rebar_x, g.B_m, f.hook_type_x), ("Y", c.rebar_y, g.L_m, f.hook_type_y)):
            if sel is None:
                continue
            db = sel.diameter_mm / 1000.0
            _fila(nombre, f"Parrilla inferior, barras a lo largo de {eje}", sel.bar_designation, sel.n_bars,
                  lado - 2.0 * cover_m + 2.0 * hook_extension_m(gancho, db), rows)
        sup = getattr(c, "top_reinforcement", None)
        for eje, lado, gancho in (("x", g.B_m, f.top_hook_type_x), ("y", g.L_m, f.top_hook_type_y)):
            r = getattr(sup, eje, None) if sup is not None else None
            if r is None or r.rebar is None:
                continue
            db = r.rebar.diameter_mm / 1000.0
            _fila(nombre, f"Acero superior, barras a lo largo de {eje.upper()}", r.rebar.bar_designation,
                  r.rebar.n_bars, lado - 2.0 * cover_m + 2.0 * hook_extension_m(gancho, db), rows)
        for eje, sel, _ancho in (result.extra or {}).get("inner_top_bars", {}).get(k, []):
            lado = g.B_m if eje == "X" else g.L_m
            _fila(nombre, f"Acero superior entre los elementos interiores, a lo largo de {eje} (TBD-C18)",
                  sel.bar_designation, sel.n_bars, lado - 2.0 * cover_m, rows)
    vigas = {v.label: v for v in result.layout.beams}
    for b in result.beams:
        det = b.detail
        if det is None or det.top is None or det.bottom is None:
            continue
        v = vigas[b.label]
        nombre = f"Viga {b.label}"
        vano = max(b.end_m - b.start_m, 0.0)
        extremos = {}
        for k in (v.a, v.b):
            h = result.footprints[k]
            extremos[k] = max((h.Bx_m if b.axis == "X" else h.Ly_m) - cover_m, 0.0)
        for cara, fb in (("superiores", det.top), ("inferiores", det.bottom)):
            largo = vano + sum(extremos.values()) + sum(hook_extension_m("90", fb.db_m)
                                                        for k in extremos if det.anchorage.get(k) == "gancho 90")
            _fila(nombre, f"Barras {cara} ({fb.label})", fb.designation, fb.n, largo, rows)
        n_estribos = sum(z.count for z in det.zones)
        st = rebar_by_designation(det.stirrup_designation)
        dst = st.diameter_mm / 1000.0
        perimetro = 2.0 * (det.b_m - 2.0 * det.cover_m) + 2.0 * (det.h_m - 2.0 * det.cover_m) + 2.0 * seismic_hook_m(dst)
        _fila(nombre, f"Estribos cerrados ({det.stirrups_label})", det.stirrup_designation, n_estribos, perimetro, rows)
        if det.n_legs > 2:
            grapa = (det.h_m - 2.0 * det.cover_m) + 2.0 * seismic_hook_m(dst)
            _fila(nombre, "Grapas suplementarias (ramas adicionales)", det.stirrup_designation,
                  n_estribos * (det.n_legs - 2), grapa, rows)
    return plan
