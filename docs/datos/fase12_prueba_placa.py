"""Prueba del motor con una placa rectangular de 3,00 × 0,25 m (Fase 12, análisis, 2026-11-03).

Datos SINTÉTICOS, sin relación con ninguna obra. Reproduce la tabla de
`docs/fase12_analisis_cimentacion_placas.md` §5. No cambia nada: solo llama a la API.

Uso, desde la raíz:  py -3 docs/datos/fase12_prueba_placa.py
(El `if __name__` es obligatorio en Windows: la búsqueda de la aislada usa procesos.)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def peticion(Mx_sismo_kNm: float, area_efectiva: bool = False) -> dict:
    return {
        "project_name": "placa sintetica",
        "units": {"force": "kN", "moment": "kN·m", "pressure": "kPa", "strength": "MPa", "length": "m",
                  "unit_weight": "kN/m³"},
        "column": {"shape": "rectangular", "bx_m": 3.0, "by_m": 0.25},
        "materials": {"fc_MPa": 21.0, "fy_MPa": 420.0},
        "soil": {"qadm_kPa": 300.0, "gamma_kNm3": 18.0, "Df_m": 1.5, "allow_temporary_increase_30pct": True,
                 "use_effective_area_e050_art28": area_efectiva},
        "search": {"B_min_m": 3.4, "B_max_m": 6.0, "B_step_m": 0.2, "L_min_m": 1.0, "L_max_m": 3.0, "L_step_m": 0.2,
                   "max_LB_ratio": 10.0, "h_min_m": 0.5, "h_max_m": 1.0, "h_step_m": 0.1},
        "combination_set": "E060_E030",
        "load_cases": [
            {"name": "CM", "kind": "CM", "P_kN": 700.0},
            {"name": "CV", "kind": "CV", "P_kN": 150.0},
            {"name": "SX", "kind": "CS", "level": "RESISTENCIA", "P_kN": 60.0, "Mx_kNm": Mx_sismo_kNm},
            {"name": "SY", "kind": "CS", "level": "RESISTENCIA", "P_kN": 10.0, "My_kNm": 20.0},
        ],
    }


def main() -> None:
    from fastapi.testclient import TestClient
    from api.server import app

    cliente = TestClient(app)
    for Mx, efectiva in [(0.0, False), (600.0, False), (1500.0, False), (1500.0, True)]:
        j = cliente.post("/api/design", json=peticion(Mx, efectiva)).json()
        s = j["summary"]
        print(f"\nMx sismo = {Mx} kN·m, área efectiva = {efectiva}: evaluadas {s['n_evaluated']}, aceptadas {s['n_valid']}")
        if j["top"]:
            t = j["top"][0]
            print(f"  primera: {t['B_m']} × {t['L_m']} × {t['h_m']} m, {t['status_label']}, "
                  f"{t['concrete_volume_m3']:.2f} m³, punzonamiento gobierna ec. {t['punching_governing_equation']}")
        for g in j["discarded"][:3]:
            print(f"  descarte ({g['count']}): {g['reason'][:110]}")


if __name__ == "__main__":
    main()
