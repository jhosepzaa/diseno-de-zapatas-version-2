"""Conversión de signos y ejes de ETABS (DI-10), confirmada con el modelo de respuesta conocida.

Las reacciones de `etabs/confirmaciones/etabs22.json` las dio ETABS 22.0.0 al analizar el modelo
de `etabs/prueba_signos.py`. Lo esperado es estática a mano, escrita aquí sin llamar a la
conversión, de modo que la prueba no es circular."""

import json

import pytest

from etabs import conversion
from etabs.conversion import Reaccion, reaccion_a_carga

GRABADO = json.loads((conversion.CONFIRMACIONES / "etabs22.json").read_text(encoding="utf-8"))


def _r(patron):
    return Reaccion(**GRABADO["reacciones"][patron])


def test_lo_grabado_es_de_etabs_22():
    assert GRABADO["version_etabs"].startswith("22.")


@pytest.mark.parametrize("patron,P,Mx,My,Hx,Hy", [
    # 100 kN hacia abajo a 0,50 m en +X: la resultante se va a +X → Mx = +50.
    ("PEX", 100.0, 50.0, 0.0, 0.0, 0.0),
    # 80 kN a 0,30 m en +Y → My = +24.
    ("PEY", 80.0, 0.0, 24.0, 0.0, 0.0),
    # 10 kN en +X a 3,00 m de altura: empuja la zapata hacia +X y carga el borde +X → Mx = +30.
    ("PHX", 0.0, 30.0, 0.0, 10.0, 0.0),
    ("PHY", 0.0, 0.0, 30.0, 0.0, 10.0),
])
def test_respuesta_conocida_a_mano(patron, P, Mx, My, Hx, Hy):
    c = reaccion_a_carga(_r(patron))
    assert (c.P_kN, c.Mx_kNm, c.My_kNm, c.Hx_kN, c.Hy_kN) == pytest.approx((P, Mx, My, Hx, Hy), abs=1e-6)


def test_la_lectura_solo_se_habilita_con_la_confirmacion():
    ok, motivo = conversion.confirmada("22")
    assert ok and "22.0.0" in motivo
    ok, motivo = conversion.confirmada("16")
    assert not ok and "no se habilita" in motivo


def test_una_conversion_equivocada_no_se_confirma(monkeypatch):
    """Mutación: el error histórico de rótulo (Mx = momento alrededor de X) se detecta."""
    def al_reves(r):
        return conversion.CargaZapata(P_kN=r.F3, Mx_kNm=r.M1, My_kNm=-r.M2, Hx_kN=-r.F1, Hy_kN=-r.F2, torsion_kNm=-r.M3)
    monkeypatch.setattr(conversion, "reaccion_a_carga", al_reves)
    ok, motivo = conversion.confirmada("22")
    assert not ok and "PEX.Mx_kNm" in motivo
