"""H2: cuerpo libre de columna de borde; diagnóstico sin cambiar el motor.

py -3 -B docs/analisis/h2_punzonamiento_centroides.py
La reconstrucción de borde uniforme es independiente del motor. Los resultados
propuestos NO alteran ni sustituyen el estado de una verificación existente.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path


def borde_uniforme(bx, by, d, carga, presion, momento=0.0):
    """Datos en un sistema coherente; origen en borde libre X_MIN, columna a bx/2.

    q en fuerza/longitud², Pu en fuerza. Devuelve V y M de la sección crítica
    de tres caras, y propiedades geométricas. No emplea coeficientes normativos.
    """
    largo, ancho = bx + d / 2, by + d
    bo = 2 * largo + ancho
    centroide = (2 * largo * largo / 2 + ancho * largo) / bo
    centroide_area = largo / 2
    x_columna = bx / 2
    alivio = presion * largo * ancho
    vu = carga - alivio
    momento_columna = momento - alivio * (centroide_area - x_columna)
    momento_centroide = (momento + carga * (x_columna - centroide)
                         - alivio * (centroide_area - centroide))
    g = centroide - x_columna
    # Identidad del cambio de centro de momentos; forma Mu - Vu*g de figura 11.12.7.
    assert math.isclose(momento_centroide, momento_columna - vu * g, rel_tol=1e-12, abs_tol=1e-8)
    jc = (2 * (d * largo**3 / 12 + largo * d**3 / 12
               + largo * d * (largo / 2 - centroide)**2)
          + ancho * d * (largo - centroide)**2)
    return {"bo": bo, "longitud_critica": largo, "ancho_critico": ancho,
            "centroide_caras": centroide, "centroide_area": centroide_area,
            "x_columna": x_columna, "g": g, "alivio": alivio, "Vu": vu,
            "M_seccion_sobre_columna": momento_columna,
            "M_seccion_sobre_centroide": momento_centroide,
            "Jc": jc, "c_max": max(centroide, largo - centroide)}


def main():
    raiz = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(raiz))
    sys.path.insert(0, str(raiz / "docs/practica"))
    from e2_traza import resolver
    from engine.units.unit_registry import force_to_kN, length_to_m
    from tests.freeze.cases import CASES, COMBINED_CASES, CONNECTED_CASES
    from tests.freeze.test_freeze_isolated import _evaluate, _solve_combined
    from tests.freeze.test_freeze_connected import _solve

    # Referencia publicada con d=32.5 in y q=1200/(25+1/3)/8 ksf;
    # cálculo en kip e inch. No se adoptan ACI ni sus coeficientes para el motor.
    libro = borde_uniforme(16, 24, 32.5, 480, 1200 / ((25 + 1/3) * 8) / 144)
    salida = {"nota": "Hipótesis H2 en análisis; sin modificación de estados/baselines.",
              "wight_reconstruccion_kip_inch": libro, "wight_motor_e060": [], "inventario": []}
    for h in (3.0, 40 / 12):
        r = resolver(h, 480, 720)
        punching = r.punching[0]
        d = r.d_bottom_m
        B = length_to_m(25 + 1/3, "ft")
        L = length_to_m(8, "ft")
        cargas = force_to_kN(1200, "kip")
        comp = borde_uniforme(length_to_m(16, "in"), length_to_m(24, "in"),
                              d, force_to_kN(480, "kip"), cargas / (B * L))
        assert math.isclose(comp["Vu"], punching.Vu_kN, rel_tol=1e-9)
        # El reparto gamma sigue la expresión YA usada por el motor. Solo diagnóstico.
        gamma_v = 1 - 1 / (1 + (2/3) * math.sqrt(comp["longitud_critica"] / comp["ancho_critico"]))
        v_directo = comp["Vu"] / (comp["bo"] * d) / 1000
        aporte = gamma_v * abs(comp["M_seccion_sobre_centroide"]) * comp["c_max"] / comp["Jc"] / 1000
        capacidad = punching.phi_Vc_kN / (comp["bo"] * d) / 1000
        salida["wight_motor_e060"].append({"h_ft": h, "d_m": d, "cuerpo_libre": comp,
            "gamma_v_existente": gamma_v, "estado_motor_actual": punching.status.value,
            "ratio_motor_actual": punching.ratio,
            "phi_vn_MPa_existente": capacidad, "v_directo_MPa": v_directo,
            "aporte_momento_propuesto_MPa": aporte,
            "ratio_propuesto_diagnostico": (v_directo + aporte) / capacidad})

    def agregar(nombre, scope, punzonamiento):
        if punzonamiento is None or punzonamiento.column_position not in ("borde", "esquina"):
            return
        salida["inventario"].append({"caso": nombre, "scope": scope,
            "posicion": punzonamiento.column_position, "estado_actual": punzonamiento.status.value,
            "momento_declarado_actual": punzonamiento.unbalanced_moment_present})

    for c in CASES:
        agregar(c.name, "aislada", _evaluate(c).punching)
    for c in COMBINED_CASES:
        r = _solve_combined(c)
        for col, p in zip(c.layout.columns, r.punching):
            agregar(c.name, col.label, p)
    for c in CONNECTED_CASES:
        try:
            r = _solve(c)
        except ValueError:
            continue  # rechazo previo a la verificación; no se simula otra aceptación
        agregar(c.name, "zap_ext", r.exterior.punching)
        agregar(c.name, "zap_int", r.interior.punching)
    salida["inventario_nota"] = (
        "Solo casos geométricamente truncados y resueltos del freeze. No es el diff de una "
        "implementación H2 ni cubre microbarridos u otras columnas con campo asimétrico.")
    Path(__file__).with_name("h2_resultados.json").write_text(
        json.dumps(salida, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(salida, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
