"""Trayectorias del acero del sistema de zapatas y vigas, para dibujarlo en 3D (Fase 15, 2026-11-20).

Propuesta GEOMÉTRICA con la distribución A del 17-10-2026 (`docs/decision_armado_visual_2026_10_17.md`): conserva el
número y el diámetro de cada armado del motor y reparte las barras uniformemente entre los recubrimientos. No es un plano
de construcción ni cambia ningún resultado.

Coordenadas: x, y de la planta del proyecto (SI) y z desde la base común de las zapatas (z = 0), hacia arriba.
Convenciones de dibujo (no de cálculo): la parrilla inferior en X va debajo de la de Y; los ganchos no se dibujan; la
viga apoya su fondo en la base común y su eje en la línea de sus uniones.
"""
from __future__ import annotations

from engine.visualization.steel_detail import SteelPath

TOP_COVER_DEFAULT_M = 0.050


def _repartir(a: float, b: float, n: int) -> list[float]:
    if n <= 1:
        return [(a + b) / 2.0]
    return [a + (b - a) * i / (n - 1) for i in range(n)]


def _barra(paths, id_, grupo, designacion, db, p, q):
    largo = sum((q[i] - p[i]) ** 2 for i in range(3)) ** 0.5
    paths.append(SteelPath(id=id_, group=grupo, designation=designacion, diameter_m=db, points=[p, q], length_m=largo))


def group_steel_paths(result, cover_m: float) -> list[SteelPath]:
    from engine.foundation.footing_group import _puntos

    paths: list[SteelPath] = []
    for k, c in result.footings.items():
        h, g = result.footprints[k], result.geometry[k]
        x0, x1 = h.xc_m - h.Bx_m / 2 + cover_m, h.xc_m + h.Bx_m / 2 - cover_m
        y0, y1 = h.yc_m - h.Ly_m / 2 + cover_m, h.yc_m + h.Ly_m / 2 - cover_m
        dbx = c.rebar_x.diameter_mm / 1000.0 if c.rebar_x else 0.0
        if c.rebar_x:
            z = cover_m + dbx / 2
            for i, y in enumerate(_repartir(y0 + dbx / 2, y1 - dbx / 2, c.rebar_x.n_bars)):
                _barra(paths, f"{k}:inf_x:{i}", f"zapata {k} · inferior X", c.rebar_x.bar_designation, dbx, (x0, y, z), (x1, y, z))
        if c.rebar_y:
            dby = c.rebar_y.diameter_mm / 1000.0
            z = cover_m + dbx + dby / 2
            for i, x in enumerate(_repartir(x0 + dby / 2, x1 - dby / 2, c.rebar_y.n_bars)):
                _barra(paths, f"{k}:inf_y:{i}", f"zapata {k} · inferior Y", c.rebar_y.bar_designation, dby, (x, y0, z), (x, y1, z))
        sup = getattr(c, "top_reinforcement", None)
        for eje in ("x", "y"):
            r = getattr(sup, eje, None) if sup is not None else None
            if r is None or r.rebar is None:
                continue
            db = r.rebar.diameter_mm / 1000.0
            tapa = (r.cover_mm / 1000.0) if r.cover_mm else TOP_COVER_DEFAULT_M
            z = g.h_m - tapa - db / 2 - (db if eje == "y" else 0.0)
            grupo = f"zapata {k} · superior {eje.upper()}"
            if eje == "x":
                for i, y in enumerate(_repartir(y0 + db / 2, y1 - db / 2, r.rebar.n_bars)):
                    _barra(paths, f"{k}:sup_x:{i}", grupo, r.rebar.bar_designation, db, (x0, y, z), (x1, y, z))
            else:
                for i, x in enumerate(_repartir(x0 + db / 2, x1 - db / 2, r.rebar.n_bars)):
                    _barra(paths, f"{k}:sup_y:{i}", grupo, r.rebar.bar_designation, db, (x, y0, z), (x, y1, z))
        for eje, sel, ancho in (result.extra or {}).get("inner_top_bars", {}).get(k, []):
            db = sel.diameter_mm / 1000.0
            z = g.h_m - TOP_COVER_DEFAULT_M - db / 2
            grupo = f"zapata {k} · superior entre elementos {eje}"
            if eje == "X":
                lo, hi = max(h.yc_m - ancho / 2, y0), min(h.yc_m + ancho / 2, y1)
                for i, y in enumerate(_repartir(lo, hi, sel.n_bars)):
                    _barra(paths, f"{k}:int_x:{i}", grupo, sel.bar_designation, db, (x0, y, z), (x1, y, z))
            else:
                lo, hi = max(h.xc_m - ancho / 2, x0), min(h.xc_m + ancho / 2, x1)
                for i, x in enumerate(_repartir(lo, hi, sel.n_bars)):
                    _barra(paths, f"{k}:int_y:{i}", grupo, sel.bar_designation, db, (x, y0, z), (x, y1, z))
    vigas = {v.label: v for v in result.layout.beams}
    for b in result.beams:
        det = b.detail
        if det is None or det.top is None or det.bottom is None:
            continue
        v = vigas[b.label]
        xa, ya, xb, yb = _puntos(result.layout, v)
        en_x = b.axis == "X"
        sa, sb = (xa, xb) if en_x else (ya, yb)
        perp = ya if en_x else xa
        sentido = 1.0 if sb >= sa else -1.0
        # Extremos de las barras: atraviesan cada zapata de extremo hasta su cara opuesta, menos el recubrimiento.
        ha, hb = result.footprints[v.a], result.footprints[v.b]
        ca, la = (ha.xc_m, ha.Bx_m) if en_x else (ha.yc_m, ha.Ly_m)
        cb, lb = (hb.xc_m, hb.Bx_m) if en_x else (hb.yc_m, hb.Ly_m)
        s_ini = ca - sentido * (la / 2 - cover_m)
        s_fin = cb + sentido * (lb / 2 - cover_m)

        def punto(s, t, z):
            return (s, perp + t, z) if en_x else (perp + t, s, z)

        ancho_util = det.b_m / 2 - det.cover_m
        dst = 0.009525
        for cara, fb in (("inferior", det.bottom), ("superior", det.top)):
            for capa, n in enumerate(fb.layers):
                z_cara = fb.first_layer_m + capa * fb.layer_pitch_m
                z = z_cara if cara == "inferior" else det.h_m - z_cara
                tope = ancho_util - dst - fb.db_m / 2
                for i, t in enumerate(_repartir(-tope, tope, n)):
                    _barra(paths, f"{b.label}:{cara}:{capa}:{i}", f"viga {b.label} · {cara}", fb.designation, fb.db_m,
                           punto(s_ini, t, z), punto(s_fin, t, z))
        # Estribos en el vano libre, por zonas.
        s0 = sa + sentido * b.start_m
        largo = max(b.end_m - b.start_m, 0.0)
        posiciones = []
        if len(det.zones) == 2:
            ext, cen = det.zones
            for j in range(ext.count):
                d = ext.first_m + j * ext.spacing_m
                posiciones += [d, largo - d]
            posiciones += [ext.length_m + (j + 1) * cen.spacing_m for j in range(cen.count)]
        elif det.zones:
            z0 = det.zones[0]
            posiciones = [z0.first_m + j * z0.spacing_m for j in range(z0.count)]
        e = ancho_util - dst / 2
        zb, zt = det.cover_m + dst / 2, det.h_m - det.cover_m - dst / 2
        for j, d in enumerate(sorted(p for p in posiciones if 0.0 <= p <= largo + 1e-9)):
            s = s0 + sentido * d
            pts = [punto(s, -e, zb), punto(s, e, zb), punto(s, e, zt), punto(s, -e, zt), punto(s, -e, zb)]
            paths.append(SteelPath(id=f"{b.label}:estribo:{j}", group=f"viga {b.label} · estribos",
                                   designation=det.stirrup_designation, diameter_m=dst, points=pts,
                                   length_m=4 * e + 2 * (zt - zb), termination="estribo cerrado; ganchos no dibujados"))
    return paths
