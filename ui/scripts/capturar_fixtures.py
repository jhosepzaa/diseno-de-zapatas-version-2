"""Captura RESPUESTAS REALES de la API para las pruebas de la interfaz.

Las pruebas de la UI no usan resultados inventados: usan lo que el motor devolvió a una
petición concreta, guardado con su procedencia (petición, commit, versión de la API y
fecha). Si el motor cambia, se vuelven a capturar y las pruebas dicen qué cambió.

Uso, desde la raíz del repositorio:

    py -3 ui/scripts/capturar_fixtures.py

Solo LEE el motor (lo llama en proceso con el TestClient de FastAPI, como
`tests/test_api.py`). No escribe nada fuera de `ui/src/test/fixtures/`.

Las peticiones son los datos de EJEMPLO del programa (`ui/src/App.tsx`, `DEFAULT_*`),
transcritos aquí, salvo:
  - combinada: el ejemplo NO declara el recubrimiento superior (obligatorio, sin valor
    por omisión). Para capturar se declara «contacto_suelo_barras_grandes» y la
    procedencia lo dice. Es una declaración para la prueba, no una recomendación.
  - conectada: el proyecto del repositorio `proyectos/Aragon-CR2-problema-2-conectada
    .zapata.json`, que sí declara el modelo.
"""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from fastapi.testclient import TestClient  # noqa: E402

from api.server import app  # noqa: E402

DESTINO = RAIZ / "ui" / "src" / "test" / "fixtures"

UNIDADES_SI = {
    "force": "kN", "moment": "kN·m", "pressure": "kPa",
    "strength": "MPa", "length": "m", "unit_weight": "kN/m³",
}
SUELO = {
    "pressure_basis": "BRUTA", "gamma_kNm3": 18,
    "mu_friction_soil_concrete": None, "cohesion_kPa": None,
    "FS_sliding_required": None, "FS_overturning_required": None,
    "use_effective_area_e050_art28": False, "qadm_declared_for_effective_area": False,
    "allow_temporary_increase_30pct": False, "allow_seismic_reduction_80pct": False,
    "founded_on_rock": False, "source_notes": "",
}
MATERIALES = {"fc_MPa": 21, "fy_MPa": 420, "bar_type": "corrugada", "concrete_unit_weight_kNm3": 24}


def combo(nombre, tipo, P, M):
    return {"name": nombre, "type": tipo, "P_kN": P, "Mx_kNm": M, "My_kNm": 0,
            "Hx_kN": 0, "Hy_kN": 0, "includes_seismic_loads": False, "includes_wind_loads": False}


AISLADA = {
    "project_name": "Zapata aislada — ejemplo",
    "column": {"shape": "cuadrada", "bx_m": 0.4, "by_m": 0.4},
    "materials": MATERIALES,
    "soil": {**SUELO, "qadm_kPa": 150, "Df_m": 1.2},
    "search": {
        "B_min_m": None, "B_max_m": None, "B_step_m": 0.1,
        "L_min_m": None, "L_max_m": None, "L_step_m": 0.1,
        "max_LB_ratio": 2.0, "h_min_m": None, "h_max_m": None, "h_step_m": 0.05,
        "cover_override_mm": None, "hook_type_x": "ninguno", "hook_type_y": "ninguno",
    },
    "units": UNIDADES_SI,
    "weights": {"w_concrete_volume": 0.35, "w_steel_mass": 0.3,
                "w_max_dimension": 0.2, "w_constructive_complexity": 0.15},
    "combinations": [
        {"name": "S1", "type": "SERVICIO", "P_kN": 450, "Mx_kNm": 40, "My_kNm": 25, "Hx_kN": 0, "Hy_kN": 0, "includes_seismic_loads": False, "includes_wind_loads": False},
        {"name": "S2", "type": "SERVICIO", "P_kN": 380, "Mx_kNm": 75, "My_kNm": 20, "Hx_kN": 0, "Hy_kN": 0, "includes_seismic_loads": True, "includes_wind_loads": False},
        {"name": "U1", "type": "FACTORIZADA", "P_kN": 630, "Mx_kNm": 56, "My_kNm": 35, "Hx_kN": 0, "Hy_kN": 0, "includes_seismic_loads": False, "includes_wind_loads": False},
        {"name": "U2", "type": "FACTORIZADA", "P_kN": 520, "Mx_kNm": 110, "My_kNm": 28, "Hx_kN": 0, "Hy_kN": 0, "includes_seismic_loads": True, "includes_wind_loads": False},
    ],
    "top_n": 5,
    "min_depth_interpretation": "EFFECTIVE_DEPTH",
}

COMBINADA = {
    "project_name": "Zapata combinada sin nombre",
    "columns": [
        {"label": "C1", "shape": "cuadrada", "bx_m": 0.5, "by_m": 0.5,
         "distance_from_first_m": 0, "transverse_offset_m": 0,
         "combinations": [combo("S1", "SERVICIO", 1078, 83), combo("U1", "FACTORIZADA", 1563, 120)]},
        {"label": "C2", "shape": "cuadrada", "bx_m": 0.5, "by_m": 0.5,
         "distance_from_first_m": 5, "transverse_offset_m": 0,
         "combinations": [combo("S1", "SERVICIO", 2157, -24.5), combo("U1", "FACTORIZADA", 3128, -35.5)]},
    ],
    "materials": MATERIALES,
    "soil": {**SUELO, "qadm_kPa": 150, "Df_m": 1.5},
    "search": {
        "length_min_m": 6.8, "length_max_m": 7.8, "length_step_m": 0.2,
        "width_min_m": 3.6, "width_max_m": 4.4, "width_step_m": 0.2,
        "h_min_m": 0.65, "h_max_m": 0.95, "h_step_m": 0.05,
        "first_column_edge_distance_m": None, "longitudinal_direction": "X", "auto_ranges": True,
    },
    "top_cover": {"case": "contacto_suelo_barras_grandes", "explicit_mm": None},
    "units": UNIDADES_SI,
    "top_n": 5,
}

VIGA = {
    "project_name": "Viga de conexion VC-1",
    "b_m": 0.35, "h_m": 1.2, "d_m": 1.1, "clear_span_m": 5.5,
    "Mu_negative_kNm": 1379, "Mu_positive_kNm": 300, "Vu_kN": 220, "sum_Pu_kN": 1240,
    "longitudinal_db_mm": 25.4, "stirrup_diameter_mm": 9.525, "n_legs": 2, "fyt_MPa": None,
    "materials": MATERIALES,
    "soil": {**SUELO, "qadm_kPa": 150, "Df_m": 1.5},
    "seismic": {"soil_profile": None, "seismic_zone": None,
                "part_of_lateral_force_system": False, "lateral_system": None},
    "units": UNIDADES_SI,
}


def commit() -> str:
    try:
        return subprocess.run(["git", "-C", str(RAIZ), "rev-parse", "HEAD"],
                              capture_output=True, text=True, check=True).stdout.strip()
    except Exception:  # noqa: BLE001
        return "desconocido"


def main() -> None:
    DESTINO.mkdir(parents=True, exist_ok=True)
    cliente = TestClient(app)
    conectada = json.loads((RAIZ / "proyectos" / "Aragon-CR2-problema-2-conectada.zapata.json")
                           .read_text(encoding="utf-8"))["peticion"]
    casos = [
        ("aislada", "POST", "/api/design", AISLADA, "datos de ejemplo del programa"),
        ("combinada", "POST", "/api/design-combined", COMBINADA,
         "datos de ejemplo del programa + recubrimiento superior declarado para la captura"),
        ("conectada", "POST", "/api/design-connected", conectada,
         "proyectos/Aragon-CR2-problema-2-conectada.zapata.json"),
        ("viga", "POST", "/api/design-beam", VIGA, "datos de ejemplo del programa (Aragón §3.6)"),
        ("catalogo", "GET", "/api/typologies", None, "catálogo del motor"),
        ("referencia", "GET", "/api/reference", None, "referencia del motor"),
    ]
    sello = {"commit": commit(), "api_version": app.version,
             "capturado_en": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    for nombre, metodo, ruta, peticion, origen in casos:
        r = cliente.post(ruta, json=peticion) if metodo == "POST" else cliente.get(ruta)
        if r.status_code != 200:
            raise SystemExit(f"{ruta} respondió {r.status_code}: {r.text[:400]}")
        contenido = {
            "_procedencia": {**sello, "endpoint": f"{metodo} {ruta}", "origen_de_la_peticion": origen,
                             "nota": "Respuesta REAL del motor. No editar a mano: regenerar con el script."},
            "peticion": peticion,
            "respuesta": r.json(),
        }
        archivo = DESTINO / f"{nombre}.json"
        archivo.write_text(json.dumps(contenido, ensure_ascii=False, separators=(",", ":")),
                           encoding="utf-8", newline="\n")
        print(f"{archivo.relative_to(RAIZ)}: {archivo.stat().st_size // 1024} kB")


if __name__ == "__main__":
    main()
