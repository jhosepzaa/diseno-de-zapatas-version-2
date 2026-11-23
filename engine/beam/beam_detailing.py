"""Detallado de una viga de cimentación: barras comerciales, cortante por capacidad, estribos por zonas y anclaje.

Fase 15 (2026-11-20), decisiones del proyectista AC-1 a AC-6 (`docs/fase15_acero_sistema_zapatas.md`). Se apoya
en el diseño por áreas de `connecting_beam.design_connecting_beam`, que NO se modifica: aquí se eligen las barras
que cubren esas áreas, se recalculan con el peralte real y se completan las exigencias que dependen de las barras
colocadas.

TEXTO NORMATIVO (E.060 designada, `docs/normativa/texto/e.060-concreto-armado-sencico.txt`)
- §7.6.1: «La distancia libre mínima entre barras paralelas de una capa debe ser db, pero no menor de 25 mm.»
- §7.6.2: en dos o más capas, las barras de las capas superiores van «exactamente sobre las de las capas
  inferiores, con una distancia libre entre capas no menor de 25 mm».
- §21.12.3.1: refuerzo longitudinal continuo, desarrollado dentro o más allá de la columna, o anclado dentro de
  la zapata en todas las discontinuidades.
- §21.12.3.2: estribos cerrados a s ≤ menor de la menor dimensión de la sección, 300 mm y 16 db.
- §21.12.3.3: con flexión de columnas del sistema sismorresistente, 21.4 o 21.5 según el sistema (§21.2.4: 21.4
  para muros estructurales; §21.2.5: 21.5 para pórticos y duales).
- §21.4.3.1 y §21.5.4.1: cortante de diseño por capacidad; §21.4.4.1/§21.5.2.1: dos barras continuas por cara;
  §21.4.4.3/§21.5.2.2: M+ en la cara ≥ 1/3 (21.4) o 1/2 (21.5) de M−, y en toda sección ≥ 1/4 del máximo;
  §21.4.4.4/§21.5.3.2: confinamiento en 2h; §21.4.4.5/§21.5.3.4: fuera de él, 0,5 d.
- §21.1, gancho sísmico: doblez de 135° con extensión de 8 db, no menor de 75 mm.

DECISIONES DE IMPLEMENTACIÓN (no son norma)
- Catálogo de barras longitudinales: 5/8", 3/4" y 1" (AC-2). Una capa; dos solo si en una no caben (AC-2).
- Entre las opciones que cumplen: una capa antes que dos, luego la de menor área (peso), luego menos barras.
- Una sola disposición por cara a lo largo de toda la viga (barras continuas, §21.12.3.1): sin cortes.
- La separación de estribos se redondea hacia abajo a 25 mm (constructivo).
- Mn con el bloque rectangular de §10.2 y las dos caras (compatibilidad de deformaciones), cada cara en su
  centroide; εt en la capa más alejada.
"""
from __future__ import annotations

from functools import lru_cache

import math
from dataclasses import dataclass, field

from engine.beam.axial_flexure import EPS_CU, SectionGeometry, nominal_at_neutral_axis
from engine.beam.beam_flexure import beam_minimum_steel
from engine.beam.beam_shear import check_beam_shear
from engine.codes.peru.e060_development import (
    development_length_eq_12_1, hook_development_length, psi_s_bar_size, psi_t_top_bar,
)
from engine.codes.peru.rebar_catalog_peru import rebar_by_designation
from engine.results.calculation_trace import CalculationTraceEntry
from engine.results.status import CheckStatus

BEAM_BAR_CATALOG = ('5/8"', '3/4"', '1"')      # AC-2, decisión del proyectista (2026-11-20)
MIN_CLEAR_M = 0.025                            # §7.6.1 y §7.6.2
MAX_LAYERS = 2                                 # AC-2: una capa, dos si no cabe
MAX_BARS_PER_FACE = 40
SPACING_ROUND_M = 0.025                        # redondeo constructivo de la separación de estribos
PHI_FLEXURE = 0.90
MAX_RHO = 0.025                                # §21.5.2.1; regla del programa para toda viga de conexión (E8)
MIN_EPS_T = 0.005                              # ídem
STIRRUP_DESIGNATION = '3/8"'
MAX_RESTRAINED_DISTANCE_M = 0.300              # §21.5.3.3
REFERENCE = "E.060 §7.6, §21.12.3, §21.4, §21.5"

# Sistema por dirección (AC-3). «albanileria» no está en §21.2: solo §21.12.3.2 (AC-4).
SYSTEM_SECTION = {"muros_estructurales": "§21.4", "porticos": "§21.5", "dual": "§21.5", "albanileria": None}
SYSTEM_LABEL = {"muros_estructurales": "muros estructurales (R0 = 6)", "porticos": "pórticos (R0 = 8)",
                "dual": "dual (R0 = 7)", "albanileria": "albañilería (E.070)"}


@dataclass(frozen=True)
class FaceBars:
    """Las barras de una cara: n barras de un diámetro, en una o dos capas (§7.6.2: la segunda encima de la primera)."""

    designation: str
    db_m: float
    bar_area_m2: float
    layers: tuple[int, ...]
    first_layer_m: float          # de la cara a los centros de la primera capa
    layer_pitch_m: float          # de centro a centro entre capas
    clear_spacing_m: float        # distancia libre entre barras de la primera capa

    @property
    def n(self) -> int:
        return sum(self.layers)

    @property
    def As_m2(self) -> float:
        return self.n * self.bar_area_m2

    @property
    def centroid_m(self) -> float:
        """De la cara al centroide de las barras."""
        return sum(k * (self.first_layer_m + i * self.layer_pitch_m) for i, k in enumerate(self.layers)) / self.n

    @property
    def label(self) -> str:
        capas = "" if len(self.layers) == 1 else f" en {len(self.layers)} capas ({'+'.join(map(str, self.layers))})"
        return f"{self.n} ∅{self.designation}{capas}"


def bars_per_layer(b_m: float, side_cover_m: float, stirrup_db_m: float, db_m: float) -> int:
    """Cuántas barras caben en una capa con la distancia libre de §7.6.1."""
    libre = max(db_m, MIN_CLEAR_M)
    ancho = b_m - 2.0 * (side_cover_m + stirrup_db_m)
    return max(int(math.floor((ancho + libre) / (db_m + libre) + 1e-9)), 0)


def face_bars(designation: str, n: int, b_m: float, cover_m: float, stirrup_db_m: float) -> FaceBars | None:
    """n barras en una capa o, si no caben, en dos (la segunda sobre la primera). None si no caben en dos."""
    bar = rebar_by_designation(designation)
    db, area = bar.diameter_mm / 1000.0, bar.area_mm2 / 1e6
    por_capa = bars_per_layer(b_m, cover_m, stirrup_db_m, db)
    if por_capa < 2:
        return None
    if n <= por_capa:
        capas = (n,)
    elif n <= MAX_LAYERS * por_capa and n - por_capa <= por_capa:
        capas = (por_capa, n - por_capa)
    else:
        return None
    ancho = b_m - 2.0 * (cover_m + stirrup_db_m)
    primera = capas[0]
    libre = (ancho - primera * db) / (primera - 1) if primera > 1 else ancho - db
    return FaceBars(designation, db, area, capas, cover_m + stirrup_db_m + db / 2.0, db + MIN_CLEAR_M, libre)


@lru_cache(maxsize=65536)
def nominal_moment(b_m: float, h_m: float, fc_MPa: float, fy_MPa: float, tension: FaceBars,
                   compression: FaceBars | None) -> tuple[float, float, float]:
    """(Mn kN·m, εt, c m) con la cara `tension` traccionada y P = 0 (bisección del eje neutro).

    Optimización del 2026-11-23, sin cambio de resultado: la función es pura (`FaceBars` es inmutable), así que se
    guarda en caché; y la bisección se detiene cuando el punto medio ya coincide con un extremo, porque desde ahí el
    coma flotante no deja achicar más el intervalo y las iteraciones restantes no cambian c."""
    sec = SectionGeometry(b_m=b_m, h_m=h_m, d_m=h_m - tension.centroid_m,
                          d_prime_m=compression.centroid_m if compression else tension.first_layer_m,
                          As_bottom_m2=tension.As_m2, As_top_m2=compression.As_m2 if compression else 0.0)
    lo, hi = 1e-6, h_m
    for _ in range(200):
        c = 0.5 * (lo + hi)
        if c == lo or c == hi:
            break
        P, _, _ = nominal_at_neutral_axis(sec, fc_MPa, fy_MPa, c)
        if P > 0:
            hi = c
        else:
            lo = c
    c = 0.5 * (lo + hi)
    _, M, _ = nominal_at_neutral_axis(sec, fc_MPa, fy_MPa, c)
    d_t = h_m - tension.first_layer_m                       # capa más alejada de la fibra comprimida
    eps_t = EPS_CU * (d_t - c) / c
    return abs(M), eps_t, c


def select_face(Mu_kNm: float, b_m: float, h_m: float, cover_m: float, stirrup_db_m: float, fc_MPa: float,
                fy_MPa: float, anchor_available_m: float | None = None, min_bars: int = 2) -> FaceBars | None:
    """La disposición de una cara que resiste Mu con su peralte real (AC-2). None si ninguna cumple."""
    opciones = []
    for desig in BEAM_BAR_CATALOG:
        db = rebar_by_designation(desig).diameter_mm / 1000.0
        if anchor_available_m is not None:
            ganchos = hook_development_length(db, fy_MPa, fc_MPa, "90").ldg_m
            if ganchos > anchor_available_m + 1e-9:
                continue                               # no se anclaría en la zapata ni con gancho
        for n in range(min_bars, MAX_BARS_PER_FACE + 1):
            fb = face_bars(desig, n, b_m, cover_m, stirrup_db_m)
            if fb is None:
                break
            d = h_m - fb.centroid_m
            Mn, eps_t, _ = nominal_moment(b_m, h_m, fc_MPa, fy_MPa, fb, None)
            if fb.As_m2 / (b_m * d) > MAX_RHO + 1e-12 or eps_t < MIN_EPS_T - 1e-12:
                break                                  # más barras solo empeora
            minimo = beam_minimum_steel(b_m, h_m, d, fc_MPa, fy_MPa, 0.0, PHI_FLEXURE).As_min_governing_m2
            if PHI_FLEXURE * Mn >= Mu_kNm - 1e-9 and fb.As_m2 >= minimo - 1e-12:
                opciones.append(fb)
                break
    if not opciones:
        return None
    return min(opciones, key=lambda f: (len(f.layers), f.As_m2, f.n, f.db_m))


def add_bars(fb: FaceBars, b_m: float, cover_m: float, stirrup_db_m: float) -> FaceBars | None:
    return face_bars(fb.designation, fb.n + 1, b_m, cover_m, stirrup_db_m)


def round_down(s_m: float) -> float:
    return max(math.floor(s_m / SPACING_ROUND_M + 1e-9) * SPACING_ROUND_M, SPACING_ROUND_M)


@dataclass
class StirrupZone:
    name: str
    length_m: float
    first_m: float
    spacing_m: float
    count: int


@dataclass
class BeamDetail:
    label: str
    b_m: float
    h_m: float
    cover_m: float
    top: FaceBars | None
    bottom: FaceBars | None
    phi_Mn_negative_kNm: float = 0.0
    phi_Mn_positive_kNm: float = 0.0
    Mn_negative_kNm: float = 0.0
    Mn_positive_kNm: float = 0.0
    Vu_design_kN: float = 0.0
    stirrup_designation: str = STIRRUP_DESIGNATION
    n_legs: int = 2
    zones: list[StirrupZone] = field(default_factory=list)
    anchorage: dict[str, str] = field(default_factory=dict)     # extremo → "continua", "recta", "gancho 90"
    anchor_length_m: dict[str, float] = field(default_factory=dict)
    entries: list[CalculationTraceEntry] = field(default_factory=list)

    @property
    def status(self) -> CheckStatus:
        return CheckStatus.worst([e.status for e in self.entries]) if self.entries else CheckStatus.PASS

    @property
    def stirrups_label(self) -> str:
        if not self.zones:
            return "—"
        partes = []
        for z in self.zones:
            if z.count <= 0:
                continue
            partes.append(f"{z.name}: 1 @ {_m(z.first_m)}, {max(z.count - 1, 0)} @ {_m(z.spacing_m)} m")
        patas = "" if self.n_legs == 2 else f", {self.n_legs} ramas"
        return f"∅{self.stirrup_designation}{patas} · " + "; ".join(partes)


def _m(v: float) -> str:
    return f"{v:.3f}".rstrip("0").rstrip(".")


def _entrada(scope, id_, desc, sim, sus, valor, unidad, estado, hip, ref, nombre="E.060"):
    return CalculationTraceEntry(id=id_, scope=scope, description=desc, equation_symbolic=sim, equation_substituted=sus,
                                 result_value=valor, result_unit=unidad, status=estado, hypotheses=hip,
                                 code_name=nombre, code_reference=ref)


def detail_beam(*, label: str, b_m: float, h_m: float, cover_m: float, clear_span_m: float, Mu_negative_kNm: float,
                Mu_positive_kNm: float, Vu_analysis_kN: float, fc_MPa: float, fy_MPa: float, fyt_MPa: float,
                rigid: bool, system: str | None, system_declared: bool, Vu_gravity_kN: float | None,
                Vu_seismic_x25_kN: float | None, ends: dict[str, float | None],
                stirrup_designation: str = STIRRUP_DESIGNATION) -> BeamDetail:
    """El detallado de una viga.

    `ends`: por extremo, la longitud disponible para anclar en la zapata (cara de entrada a la cara opuesta menos el
    recubrimiento), o None si las barras siguen por otra viga de la misma línea (continuas a través de la zapata).
    `system`: el sistema declarado en la dirección de la viga (clave de SYSTEM_SECTION); `system_declared` False si
    el proyecto no lo declara. `Vu_gravity_kN`: cortante isostático de las cargas de gravedad amplificadas (9-4), o None
    si no se conoce (modo directo). `Vu_seismic_x25_kN`: cortante con el sismo × 2,5 (§21.4.3.1 b), o None."""
    scope = f"viga {label}"
    st = rebar_by_designation(stirrup_designation)
    dst = st.diameter_mm / 1000.0
    det = BeamDetail(label, b_m, h_m, cover_m, None, None, stirrup_designation=stirrup_designation)
    E = det.entries
    seccion = SYSTEM_SECTION.get(system) if (rigid and system_declared and system) else None
    aplica = rigid and system_declared and seccion is not None

    # --- §21.12.3.3: ¿qué sección rige? -------------------------------------------------------------------------
    if not rigid:
        texto, estado = ("Viga que solo carga (simplemente apoyada entre sus uniones): no recibe flexión de las columnas; "
                         "§21.12.3.3 no aplica. Rige §21.12.3.2."), CheckStatus.INFO
    elif not system_declared or system is None:
        texto, estado = ("Viga rígida que toma flexión de las columnas, pero el proyecto no declara el sistema "
                         "sismorresistente de su dirección: no se sabe si rige §21.4 o §21.5 (§21.12.3.3). Declárelo en "
                         "los datos del proyecto (sistema en X y en Y)."), CheckStatus.NOT_VERIFIED
    elif seccion is None:
        texto, estado = (f"Sistema declarado: {SYSTEM_LABEL[system]}. §21.2 no lo asigna a 21.4 ni a 21.5: rige "
                         "§21.12.3.2 (decisión del proyectista AC-4, 2026-11-20)."), CheckStatus.INFO
    else:
        texto, estado = (f"Sistema declarado: {SYSTEM_LABEL[system]}. §21.12.3.3 remite a {seccion}: dos barras "
                         "continuas por cara, relación de momentos en la cara, cortante por capacidad y confinamiento "
                         "en 2h."), CheckStatus.INFO
    E.append(_entrada(scope, "beam_detail_system", "Exigencias sísmicas de la viga de cimentación (§21.12.3.3)",
                      "rígida y sistema 21.4/21.5 → §21.12.3.3; si no, §21.12.3.2", texto, 0.0, "—", estado,
                      ["La viga rígida de la parrilla toma la flexión de las columnas (E8): se lee como «sometida a "
                       "flexión por las columnas» de §21.12.3.3. La que solo carga no. Lectura del programa.",
                       "El sistema lo declara el proyectista por dirección (AC-3); un sistema distinto en X y en Y es "
                       "posible en E.030."], "E.060 §21.12.3.3, §21.2.4, §21.2.5"))

    # --- Anclaje disponible (§21.12.3.1) -----------------------------------------------------------------------
    discontinuos = {k: v for k, v in ends.items() if v is not None}
    ancla = min(discontinuos.values()) if discontinuos else None

    # --- Barras longitudinales ---------------------------------------------------------------------------------
    top = select_face(Mu_negative_kNm, b_m, h_m, cover_m, dst, fc_MPa, fy_MPa, ancla)
    bottom = select_face(Mu_positive_kNm, b_m, h_m, cover_m, dst, fc_MPa, fy_MPa, ancla)
    if top is None or bottom is None:
        caras = ", ".join(c for c, f in (("superior", top), ("inferior", bottom)) if f is None)
        E.append(_entrada(scope, "beam_bars", "Barras longitudinales de la viga",
                          "n·∅ en ≤ 2 capas con §7.6.1/§7.6.2; φMn ≥ Mu; As ≥ As,min; εt ≥ 0,005; ρ ≤ 0,025",
                          f"cara {caras}: ninguna disposición de 5/8\", 3/4\" o 1\" en hasta dos capas resiste "
                          f"M− = {Mu_negative_kNm:.1f} / M+ = {Mu_positive_kNm:.1f} kN·m con b = {b_m:.2f}, h = {h_m:.2f} m"
                          + (f" y anclaje de {ancla:.2f} m en la zapata" if ancla is not None else ""),
                          0.0, "—", CheckStatus.FAIL, ["Catálogo y capas de la decisión AC-2. La viga debe crecer."],
                          REFERENCE))
        det.top, det.bottom = top, bottom
        return det
    # Relación de momentos de §21.4.4.3 / §21.5.2.2, con las dos caras colocadas.
    ratio = {"§21.4": 1.0 / 3.0, "§21.5": 0.5}.get(seccion) if aplica else None
    for _ in range(2 * MAX_BARS_PER_FACE):
        Mn_neg, eps_neg, _ = nominal_moment(b_m, h_m, fc_MPa, fy_MPa, top, bottom)
        Mn_pos, eps_pos, _ = nominal_moment(b_m, h_m, fc_MPa, fy_MPa, bottom, top)
        cambio = False
        if ratio is not None and Mn_pos < ratio * Mn_neg - 1e-9:
            nuevo = add_bars(bottom, b_m, cover_m, dst)
            if nuevo is not None:
                bottom, cambio = nuevo, True
        if ratio is not None and Mn_neg < 0.25 * max(Mn_neg, Mn_pos) - 1e-9:
            nuevo = add_bars(top, b_m, cover_m, dst)
            if nuevo is not None:
                top, cambio = nuevo, True
        if not cambio:
            break
    det.top, det.bottom = top, bottom
    det.Mn_negative_kNm, det.Mn_positive_kNm = Mn_neg, Mn_pos
    det.phi_Mn_negative_kNm, det.phi_Mn_positive_kNm = PHI_FLEXURE * Mn_neg, PHI_FLEXURE * Mn_pos
    d_neg, d_pos = h_m - top.centroid_m, h_m - bottom.centroid_m
    ok_flex = det.phi_Mn_negative_kNm >= Mu_negative_kNm - 1e-6 and det.phi_Mn_positive_kNm >= Mu_positive_kNm - 1e-6
    E.append(_entrada(scope, "beam_bars", "Barras longitudinales de la viga (continuas, una disposición por cara)",
                      "φMn(n·∅, d real) ≥ Mu; As ≥ As,min(d); εt ≥ 0,005; ρ ≤ 0,025; ≥ 2 barras por cara",
                      f"arriba {top.label}: As = {top.As_m2 * 1e4:.2f} cm², d = {d_neg:.3f} m, φMn− = "
                      f"{det.phi_Mn_negative_kNm:.1f} ≥ Mu− = {Mu_negative_kNm:.1f} kN·m (εt = {eps_neg:.4f}); abajo "
                      f"{bottom.label}: As = {bottom.As_m2 * 1e4:.2f} cm², d = {d_pos:.3f} m, φMn+ = "
                      f"{det.phi_Mn_positive_kNm:.1f} ≥ Mu+ = {Mu_positive_kNm:.1f} kN·m (εt = {eps_pos:.4f}); libre entre "
                      f"barras {top.clear_spacing_m * 1000:.0f} / {bottom.clear_spacing_m * 1000:.0f} mm",
                      max(top.As_m2, bottom.As_m2) * 1e4, "cm²", CheckStatus.PASS if ok_flex else CheckStatus.FAIL,
                      ["Catálogo 5/8\", 3/4\" y 1\"; una capa y dos solo si no cabe (AC-2). Entre las que cumplen: menos "
                       "capas, menor área, menos barras.",
                       "Mn por compatibilidad de deformaciones con las dos caras, cada una en su centroide; εt en la capa "
                       "más alejada. La segunda capa va sobre la primera con 25 mm libres (§7.6.2).",
                       "El tamaño máximo del agregado debe respetar la distancia libre informada (§3.3.2): dato de obra."],
                      "E.060 §7.6.1, §7.6.2, §10.2, §10.5, §21.5.2.1"))
    if ratio is not None:
        ok = Mn_pos >= ratio * Mn_neg - 1e-6 and min(Mn_neg, Mn_pos) >= 0.25 * max(Mn_neg, Mn_pos) - 1e-6
        E.append(_entrada(scope, "beam_moment_ratio", f"Relación de momentos en la cara del nudo ({seccion})",
                          f"Mn+ ≥ {ratio:.3g}·Mn−; Mn en toda sección ≥ 1/4 del máximo",
                          f"Mn+ = {Mn_pos:.1f} ≥ {ratio:.3g}·{Mn_neg:.1f} = {ratio * Mn_neg:.1f} kN·m; mínimo "
                          f"{min(Mn_neg, Mn_pos):.1f} ≥ {0.25 * max(Mn_neg, Mn_pos):.1f}", Mn_pos / Mn_neg if Mn_neg else 0.0,
                          "—", CheckStatus.PASS if ok else CheckStatus.FAIL,
                          ["Barras continuas con la misma disposición en toda la viga: la cara del nudo y cualquier "
                           "sección tienen la misma resistencia."],
                          "E.060 §21.4.4.3" if seccion == "§21.4" else "E.060 §21.5.2.2"))

    # --- Cortante de diseño -------------------------------------------------------------------------------------
    ln = clear_span_m
    Vu = Vu_analysis_kN
    if aplica:
        if Vu_gravity_kN is None:
            E.append(_entrada(scope, "beam_capacity_shear", f"Cortante por capacidad ({seccion})",
                              "Vu ≥ (Mn− + Mn+)/ln + Vg", "sin la composición de las cargas no se separa el cortante de "
                              "gravedad amplificado (modo directo)", 0.0, "kN", CheckStatus.NOT_VERIFIED,
                              ["Dato faltante del proyecto, no hueco de la norma: sin open_tbd."],
                              "E.060 §21.4.3.1" if seccion == "§21.4" else "E.060 §21.5.4.1"))
        elif seccion == "§21.5":
            Vcap = 1.25 * (Mn_neg + Mn_pos) / ln + Vu_gravity_kN
            Vu = max(Vu_analysis_kN, Vcap)
            E.append(_entrada(scope, "beam_capacity_shear", "Cortante de diseño por capacidad (§21.5.4.1)",
                              "Vu = (Mpr− + Mpr+)/ln + Vg; Mpr = 1,25·Mn",
                              f"Vu = (1,25·{Mn_neg:.1f} + 1,25·{Mn_pos:.1f})/{ln:.2f} + {Vu_gravity_kN:.1f} = {Vcap:.1f} kN; "
                              f"del análisis {Vu_analysis_kN:.1f} kN → diseño {Vu:.1f} kN", Vu, "kN", CheckStatus.INFO,
                              ["Mn con las barras colocadas; ln = vano libre entre las caras de las zapatas.",
                               "Vg: cortante isostático de las cargas de gravedad que descansan en la viga y su peso, con "
                               "1,25 (CM + CV) de la combinación 9-4 (§9.2.3). Lectura del programa de «cargas de gravedad "
                               "tributarias amplificadas».",
                               "Se toma el mayor entre el de capacidad y el del análisis."], "E.060 §21.5.4.1"))
        else:
            Va = (Mn_neg + Mn_pos) / ln + Vu_gravity_kN
            Vmin = Va if Vu_seismic_x25_kN is None else min(Va, Vu_seismic_x25_kN)
            Vu = max(Vu_analysis_kN, Vmin)
            E.append(_entrada(scope, "beam_capacity_shear", "Cortante de diseño (§21.4.3.1)",
                              "Vu ≥ min[(Mn− + Mn+)/ln + Vg ; V con sismo × 2,5]",
                              f"(a) ({Mn_neg:.1f} + {Mn_pos:.1f})/{ln:.2f} + {Vu_gravity_kN:.1f} = {Va:.1f} kN; (b) "
                              + (f"{Vu_seismic_x25_kN:.1f} kN" if Vu_seismic_x25_kN is not None else "no calculado")
                              + f" → {Vu:.1f} kN (análisis {Vu_analysis_kN:.1f})", Vu, "kN", CheckStatus.INFO,
                              ["Sin (b), se usa (a): cumple «no menor que el menor» del artículo.",
                               "Vg: 1,25 (CM + CV) de la combinación 9-4 (§9.2.3), isostático entre las uniones."],
                              "E.060 §21.4.3.1"))
    det.Vu_design_kN = Vu

    # --- Estribos -----------------------------------------------------------------------------------------------
    db_min = min(top.db_m, bottom.db_m)
    d_min = min(d_neg, d_pos)
    patas = 2
    if aplica and seccion == "§21.5":
        distancia = b_m - 2.0 * (cover_m + dst) - max(top.db_m, bottom.db_m)
        patas = max(2, math.ceil(distancia / MAX_RESTRAINED_DISTANCE_M - 1e-9) + 1)
    det.n_legs = patas
    corte = check_beam_shear(Vu, b_m, h_m, d_min, fc_MPa, fyt_MPa, stirrup_diameter_mm=st.diameter_mm, n_legs=patas)
    if corte.Vs_exceeds_limit:
        E.append(_entrada(scope, "beam_detail_shear", "Estribos por cortante", "Vs = Vu/φ − Vc ≤ Vs,max",
                          f"Vu = {Vu:.1f} kN: Vs = {corte.Vs_required_kN:.1f} > {corte.Vs_max_kN:.1f} kN", Vu, "kN",
                          CheckStatus.FAIL, ["Ningún estribo lo corrige: la sección debe crecer."], "E.060 §11.5.7.9"))
        return det
    s_corte = corte.layout.spacing_m if corte.layout is not None else math.inf
    s_21_12 = min(min(b_m, h_m), 0.300, 16.0 * db_min)
    if aplica and seccion == "§21.4":
        s_conf = min(max(d_min / 4.0, 0.100), 8.0 * db_min, 24.0 * dst, 0.300)
        s_fuera = 0.5 * d_min
        primero, art_conf, art_fuera = 0.100, "§21.4.4.4", "§21.4.4.5"
    elif aplica:
        s_conf = min(d_min / 4.0, 6.0 * db_min, 0.150)
        s_fuera = 0.5 * d_min
        primero, art_conf, art_fuera = 0.050, "§21.5.3.2", "§21.5.3.4"
    else:
        s_conf = s_fuera = math.inf
        primero, art_conf, art_fuera = 0.050, None, None
    s_out = round_down(min(s_corte, s_21_12, s_fuera))
    s_in = round_down(min(s_corte, s_21_12, s_conf))
    zonas = []
    if aplica:
        L0 = min(2.0 * h_m, ln / 2.0)
        n_in = 1 + math.ceil(max(L0 - primero, 0.0) / s_in - 1e-9)
        medio = max(ln - 2.0 * L0, 0.0)
        n_mid = max(math.ceil(medio / s_out - 1e-9) - 1, 0)
        zonas = [StirrupZone("cada extremo (2h)", L0, primero, s_in, n_in),
                 StirrupZone("centro", medio, s_out if n_mid else 0.0, s_out, n_mid)]
    else:
        n_all = 1 + math.ceil(max(ln - 2.0 * primero, 0.0) / s_out - 1e-9)
        zonas = [StirrupZone("toda la viga", ln, primero, s_out, n_all)]
    det.zones = zonas
    estado_conf = CheckStatus.PASS if aplica or not rigid or (system_declared and seccion is None) else CheckStatus.NOT_VERIFIED
    E.append(_entrada(scope, "beam_stirrups", "Estribos cerrados por zonas",
                      "s ≤ min(cortante, §21.12.3.2" + (f", {art_conf} en 2h, {art_fuera} fuera" if aplica else "") + ")",
                      f"∅{stirrup_designation}, {patas} ramas; cortante s ≤ "
                      + (f"{s_corte:.3f}" if s_corte < math.inf else "sin exigencia") + f" m; §21.12.3.2 s ≤ {s_21_12:.3f} m"
                      + (f"; confinamiento s ≤ {s_conf:.3f} m en {zonas[0].length_m:.2f} m desde cada cara, primero a "
                         f"{primero:.2f} m; fuera s ≤ {s_fuera:.3f} m" if aplica else "")
                      + f" → {det.stirrups_label}", s_in, "m", estado_conf,
                      ["Separaciones redondeadas hacia abajo a 25 mm (constructivo).",
                       f"Estribo de 3/8\": cumple el mínimo de {art_conf or '§21.12.3.2'} para barras de hasta 1\".",
                       "Ganchos sísmicos de 135° con extensión de 8 db, no menor de 75 mm (§21.1).",
                       *(["§21.5.3.3: las ramas verticales restringen barras a no más de 300 mm; si hace falta, grapas "
                          "suplementarias (ramas)."] if aplica and seccion == "§21.5" else []),
                       *([] if estado_conf is not CheckStatus.NOT_VERIFIED else
                         ["Sin el sistema declarado no se sabe si corresponde confinar: estribos solo por §21.12.3.2."])],
                      "E.060 §21.12.3.2" + (f", {art_conf}, {art_fuera}" if aplica else "")))

    # --- Anclaje en las zapatas (§21.12.3.1) --------------------------------------------------------------------
    textos, estado_a = [], CheckStatus.PASS
    for extremo, disponible in ends.items():
        if disponible is None:
            det.anchorage[extremo] = "continua"
            det.anchor_length_m[extremo] = 0.0
            textos.append(f"{extremo}: continúa por la viga siguiente de la línea, a través de la zapata")
            continue
        peor = max((top, bottom), key=lambda f: f.db_m)
        db = peor.db_m
        recta = development_length_eq_12_1(db, fy_MPa, fc_MPa, min(cover_m + dst + db / 2.0, peor.clear_spacing_m / 2.0 + db / 2.0),
                                           psi_t_top_bar(h_m - top.first_layer_m), 1.0, psi_s_bar_size(db)).ld_m
        gancho = hook_development_length(db, fy_MPa, fc_MPa, "90").ldg_m
        if recta <= disponible + 1e-9:
            det.anchorage[extremo], det.anchor_length_m[extremo] = "recta", disponible
            textos.append(f"{extremo}: recta, ld = {recta:.2f} ≤ {disponible:.2f} m")
        elif gancho <= disponible + 1e-9:
            det.anchorage[extremo], det.anchor_length_m[extremo] = "gancho 90", disponible
            textos.append(f"{extremo}: gancho de 90°, ldg = {gancho:.2f} ≤ {disponible:.2f} m (ld recta {recta:.2f} m)")
        else:
            det.anchorage[extremo], det.anchor_length_m[extremo] = "insuficiente", disponible
            estado_a = CheckStatus.FAIL
            textos.append(f"{extremo}: ldg = {gancho:.2f} > {disponible:.2f} m")
    E.append(_entrada(scope, "beam_anchorage", "Anclaje del refuerzo de la viga en las zapatas (§21.12.3.1)",
                      "continua, o ld (recta) / ldg (gancho 90°) ≤ disponible en la zapata",
                      "; ".join(textos) + f" (barra mayor ∅{max((top, bottom), key=lambda f: f.db_m).designation})",
                      0.0, "—", estado_a,
                      ["Disponible: de la cara por la que la viga entra a la zapata hasta la cara opuesta, menos el "
                       "recubrimiento; la viga sigue sobre la zapata hasta esa cara.",
                       "ld por la ec. 12-1 con Ktr = 0 (sin contar estribos) y ψt de barra superior arriba; ldg con "
                       "§12.5.2 sin las reducciones de §12.5.3. Lado seguro.",
                       "Entre dos vigas de una misma línea las barras siguen a través de la zapata: la continuidad entre "
                       "ellas (traslape o barra corrida) no la diseña el programa: los empalmes están fuera de su alcance (AC-6)."],
                      "E.060 §21.12.3.1, §12.2, §12.5"))
    return det
