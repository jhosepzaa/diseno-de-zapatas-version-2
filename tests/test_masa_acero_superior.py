"""MA B (decisión del proyectista, 2026-11-07): masa del acero superior en un campo aparte.

`steel_mass_kg` sigue siendo la parrilla inferior (orden y búsqueda sin cambios); el acero de la
cara superior va en `top_steel_mass_kg`, None si no hay. A mano: As colocado × (lado − 2·rec) ×
7850 kg/m³, barra recta.
"""

from __future__ import annotations

import pytest

from engine.optimization.metrics import STEEL_DENSITY_KGM3, compute_metrics
from tests.test_escena_acero_superior import _candidato


def test_masa_superior_reconstruida_a_mano():
    c, r = _candidato("17_columna_de_esquina")  # acero superior en X y en Y
    rec = 0.075
    m = compute_metrics(r, c.soil.Df_m, rec)
    sx, sy = r.top_reinforcement.x.rebar, r.top_reinforcement.y.rebar
    esperado = (sx.As_provided_m2 * (r.B_m - 2 * rec) + sy.As_provided_m2 * (r.L_m - 2 * rec)) * 7850.0
    assert STEEL_DENSITY_KGM3 == 7850.0
    assert m.top_steel_mass_kg == pytest.approx(esperado, rel=1e-12)
    # La parrilla inferior no cambia: la superior no se suma a steel_mass_kg.
    inferior = (r.rebar_x.As_provided_m2 * (r.B_m - 2 * rec) + r.rebar_y.As_provided_m2 * (r.L_m - 2 * rec)) * 7850.0
    assert m.steel_mass_kg == pytest.approx(inferior, rel=1e-12)


def test_sin_acero_superior_es_none():
    c, r = _candidato("01_cuadrada_centrada")
    assert compute_metrics(r, c.soil.Df_m, 0.075).top_steel_mass_kg is None
