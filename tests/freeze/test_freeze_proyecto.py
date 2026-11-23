"""CONGELAMIENTO DEL PROYECTO EN PLANTA -- fase 10 (2026-11-03).

Requisito que protege este archivo:

    UN PROYECTO EN PLANTA DISEÑADO DE PRINCIPIO A FIN NO CAMBIA DE RESULTADO SIN QUE
    ALGUIEN LO DECIDA.

Los congelamientos de `baseline.json` y `baseline_connected.json` fijan el MOTOR, llamado con
objetos ya construidos. Aquí se fija la cadena completa que recorre la pantalla
«Proyecto en planta»: los grupos se crean con la ruta de la API (`/api/proyecto-planta/grupos/crear`),
la petición de cada grupo se DERIVA de los elementos, del lote y de las plantillas, y la planta se
diseña con `/api/proyecto-planta/disenar`. Una desviación en la derivación, en las unidades, en
los valores por defecto, en la elección de la alternativa o en el estado del proyecto rompe al
menos un caso.

Lo que se congela, con el redondeo de `snapshot.round_sig`:
- `numeros`: los números de la petición derivada de cada grupo, el volumen y la masa de acero de
  la alternativa elegida y las cotas de cada pieza 3D (huellas, fondo y cara superior);
- `estados`: las declaraciones de la petición derivada (modelo de análisis, ganchos, posición de
  la combinada…), la alternativa elegida, su estado y su rótulo, si la búsqueda se truncó, cuántas
  aceptó el motor, el estado del proyecto y los elementos sin diseñar.

No se congela la prosa (notas de búsqueda, pendientes, hipótesis).

REGENERAR LA LÍNEA BASE
-----------------------
Solo con aprobación del proyectista (CLAUDE.md §11), y solo de este archivo:

    FREEZE_REGEN=1 py -3 -m pytest tests/freeze/test_freeze_proyecto.py -q
"""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.server import app
from tests.freeze.snapshot import diff_snapshots, dumps, round_sig

BASELINE = Path(__file__).parent / "baseline_proyecto.json"
REGEN = os.environ.get("FREEZE_REGEN") == "1"
cliente = TestClient(app)


def _col(i: str, x: float, y: float, P: float) -> dict:
    return {"id": i, "tipo": "columna", "seccion": {"forma": "cuadrada", "bx_m": 0.4, "by_m": 0.4},
            "x_m": x, "y_m": y,
            "cargas": [{"tipo": "CM", "P_kN": P, "Mx_kNm": 0, "My_kNm": 0, "Hx_kN": 0, "Hy_kN": 0, "origen": "manual"},
                       {"tipo": "CV", "P_kN": 0.4 * P, "Mx_kNm": 0, "My_kNm": 0, "Hx_kN": 0, "Hy_kN": 0,
                        "origen": "manual"}]}


def _lote(ancho: float, fondo: float) -> dict:
    return {"vertices": [{"x_m": 0, "y_m": 0}, {"x_m": ancho, "y_m": 0},
                         {"x_m": ancho, "y_m": fondo}, {"x_m": 0, "y_m": fondo}]}


# Dos aisladas declaradas en tonf, kgf/cm² y tonf/m³, sin el peso del concreto: es el proyecto
# de prueba de la fase 10 y el del defecto de los valores por defecto con unidad.
P1 = {
    "formato": "zapata-proyecto", "version": 2, "nombre": "P1 dos aisladas en tonf",
    "unidades": {"force": "tonf", "moment": "tonf·m", "pressure": "kgf/cm²", "strength": "kgf/cm²",
                 "length": "m", "unit_weight": "tonf/m³"},
    "materiales": {"fc_MPa": 210.0, "fy_MPa": 4200.0},
    "terreno": {"lote": _lote(14, 12), "perfil_suelo": "S2", "zona_sismica": 4,
                "suelo": {"qadm_kPa": 2.0, "gamma_kNm3": 1.8, "Df_m": 1.5}},
    "elementos": [_col("C1", 4.0, 6.0, 90.0), _col("C2", 10.0, 6.0, 80.0)],
    "criterios": {"holgura_minima_m": 0.1},
    "plantillas": {"aislada": {"search": {"B_min_m": 1.8, "B_max_m": 3.6, "B_step_m": 0.1, "L_min_m": 1.8,
                                          "L_max_m": 3.6, "L_step_m": 0.1, "h_min_m": 0.3, "h_max_m": 1.0,
                                          "h_step_m": 0.05}}},
}
P1_GRUPOS = [("aislada", ["C1"]), ("aislada", ["C2"])]

# Las tres tipologías en un lote, en SI: conectada de lindero (C1-C2), combinada (C3-C4) y
# aislada (C5). La posición de la combinada no se declara: la elige el programa (decisión A del
# 2026-11-03). Rangos explícitos alrededor de la solución de la búsqueda automática, para que
# el caso tarde segundos y no minutos; ninguna solución queda contra un borde.
P2 = {
    "formato": "zapata-proyecto", "version": 2, "nombre": "P2 conectada, combinada y aislada",
    "materiales": {"fc_MPa": 21.0, "fy_MPa": 420.0},
    "terreno": {"lote": _lote(16, 12), "perfil_suelo": "S2", "zona_sismica": 4,
                "suelo": {"qadm_kPa": 200.0, "gamma_kNm3": 18.0, "Df_m": 1.5}},
    "elementos": [_col("C1", 0.25, 6, 600), _col("C2", 5.0, 6, 900), _col("C3", 9.0, 6, 800),
                  _col("C4", 10.8, 6, 700), _col("C5", 14, 2, 500)],
    "criterios": {"holgura_minima_m": 0.1},
    "plantillas": {
        "aislada": {"search": {"B_min_m": 1.4, "B_max_m": 2.4, "B_step_m": 0.1, "L_min_m": 1.8,
                               "L_max_m": 2.8, "L_step_m": 0.1, "h_min_m": 0.3, "h_max_m": 0.7,
                               "h_step_m": 0.05}},
        "combinada": {"top_cover": {"case": "contacto_suelo_barras_grandes", "explicit_mm": None},
                      "search": {"length_min_m": 3.0, "length_max_m": 6.0, "length_step_m": 0.25,
                                 "width_min_m": 1.8, "width_max_m": 3.4, "width_step_m": 0.2,
                                 "h_min_m": 0.45, "h_max_m": 0.75, "h_step_m": 0.05}},
        "conectada": {"analysis_model": "ARTICULADO", "couple_transfer_mode": "EQUILIBRIO_EN_CIMENTACION",
                      "beam": {"b_m": 0.35, "h_m": 0.8, "d_m": 0.72, "support_mode": "SIN_APOYO",
                               "self_weight_mode": "DESPRECIADO"},
                      "exterior": {"hook_type_x": "90", "hook_type_y": "90"},
                      "search": {"ext_long_min_m": 1.0, "ext_long_max_m": 2.0, "ext_long_step_m": 0.5,
                                 "ext_transv_min_m": 3.0, "ext_transv_max_m": 5.0, "ext_transv_step_m": 0.5,
                                 "int_long_min_m": 2.5, "int_long_max_m": 4.5, "int_long_step_m": 0.5,
                                 "int_transv_min_m": 1.5, "int_transv_max_m": 2.5, "int_transv_step_m": 0.5,
                                 "h_min_m": 0.65, "h_max_m": 0.85, "h_step_m": 0.1,
                                 "same_depth_both_footings": True}},
    },
}
P2_GRUPOS = [("conectada", ["C1", "C2"]), ("combinada", ["C3", "C4"]), ("aislada", ["C5"])]

CASOS = {
    "P1_dos_aisladas_tonf": (P1, P1_GRUPOS,
                             "unidades del proyecto y valor por defecto del concreto convertido"),
    "P2_tres_tipologias_si": (P2, P2_GRUPOS,
                              "derivación de la conectada de lindero, de la combinada y de la aislada en un lote"),
}


def _disenar(proyecto: dict, grupos: list) -> dict:
    p = copy.deepcopy(proyecto)
    for tipologia, miembros in grupos:
        r = cliente.post("/api/proyecto-planta/grupos/crear",
                         json={"proyecto": p, "tipologia": tipologia, "miembros": miembros})
        assert r.status_code == 200, r.text[:400]
        p = r.json()["proyecto"]
    for g in p["grupos"]:
        g["aprobacion"] = {"estado": "aprobado", "decidido_en": "2026-11-03T00:00:00Z"}
    r = cliente.post("/api/proyecto-planta/disenar", json={"proyecto": p})
    assert r.status_code == 200, r.text[:400]
    return r.json()


# Textos de la petición que son prosa o rótulo, no declaración.
_PROSA = ("project_name", "source_notes", "description", "name")

# Campos nuevos y aditivos que, sin declarar (None), no deben alterar los casos congelados
# (CLAUDE.md §11, el equivalente de OPTIONAL_WHEN_NONE_FIELDS). Declarados, sí se congelan.
_OPCIONALES_SI_NONE = frozenset({
    "FS_overturning_seismic_required",  # Fase 12, P12-4 B
    "vertical_bar", "vertical_bar_hooked",  # Fase 12, P12-5 A
    "steel_grade",  # M1, 2026-11-23: grado del acero declarado
})


def _hojas(valor, ruta: str, numeros: dict, estados: dict | None = None) -> None:
    """Los números van a `numeros`; con `estados`, las declaraciones (textos, sí/no, None)."""
    if isinstance(valor, dict):
        for k, v in valor.items():
            if k in _PROSA or (v is None and k in _OPCIONALES_SI_NONE):
                continue
            _hojas(v, f"{ruta}.{k}", numeros, estados)
    elif isinstance(valor, list):
        for i, v in enumerate(valor):
            _hojas(v, f"{ruta}[{i}]", numeros, estados)
    elif isinstance(valor, (int, float)) and not isinstance(valor, bool):
        numeros[ruta] = round_sig(float(valor))
    elif estados is not None:
        estados[ruta] = valor


def _instantanea(j: dict) -> dict:
    numeros: dict = {}
    estados: dict = {
        "proyecto.estado_proyecto": j["estado_proyecto"],
        "proyecto.status_label": j["status_label"],
        "proyecto.no_disenados": j["no_disenados"],
        "proyecto.interferencias": len(j["interferencias"]),
    }
    for g in j["proyecto"]["grupos"]:
        gid, d = g["id"], j["grupos"][g["id"]]
        _hojas(g["peticion"], f"{gid}.peticion", numeros, estados)
        for k in ("volumen_concreto_m3", "masa_acero_kg"):
            numeros[f"{gid}.{k}"] = round_sig(d[k])
        for k in ("tipologia", "alternativa", "estado", "status_label", "truncado", "aceptadas_por_el_motor",
                  "descartadas_por_planta", "posicion_en_orden_del_motor"):
            estados[f"{gid}.{k}"] = d[k]
        estados[f"{gid}.miembros"] = g["miembros"]
        for i, pieza in enumerate(j["piezas"][gid]):
            nombre = f"{gid}.piezas[{i}].{pieza['pieza']}" + (f".{pieza['elemento']}" if "elemento" in pieza else "")
            _hojas({k: pieza[k] for k in ("vertices_m", "z_inf_m", "z_sup_m")}, nombre, numeros)
    return {"numeros": numeros, "estados": estados}


@pytest.fixture(scope="module")
def actual() -> dict[str, dict]:
    return {nombre: _instantanea(_disenar(p, grupos)) for nombre, (p, grupos, _) in CASOS.items()}


@pytest.fixture(scope="module")
def esperado() -> dict[str, dict]:
    if not BASELINE.exists():
        pytest.skip("No existe baseline_proyecto.json; regenerar con aprobación (FREEZE_REGEN=1).")
    return json.loads(BASELINE.read_text(encoding="utf-8"))


def test_regenerar_linea_base(actual):
    """No es una verificación: es el mecanismo de regeneración (FREEZE_REGEN=1)."""
    if not REGEN:
        pytest.skip("Regeneración desactivada (definir FREEZE_REGEN=1 para regenerar).")
    BASELINE.write_text(dumps(actual), encoding="utf-8")


def test_la_linea_base_cubre_todos_los_casos(actual, esperado):
    assert sorted(actual) == sorted(esperado)


@pytest.mark.parametrize("nombre", sorted(CASOS))
@pytest.mark.parametrize("seccion", ["numeros", "estados"])
def test_proyecto_congelado(nombre, seccion, actual, esperado):
    """CONTRATO DURO, los dos."""
    lineas = diff_snapshots(esperado[nombre], actual[nombre], seccion)
    assert not lineas, (
        f"Cambió '{seccion}' del proyecto '{nombre}'.\nMecanismo que protege: {CASOS[nombre][2]}\n"
        + "\n".join(lineas)
    )


def test_ningun_caso_es_trivial(actual):
    """Cada grupo tiene alternativa y ninguna búsqueda se truncó: si no, el caso no protege nada."""
    for nombre, snap in actual.items():
        for clave, valor in snap["estados"].items():
            if clave.endswith(".alternativa"):
                assert valor is not None, (nombre, clave)
            if clave.endswith(".truncado"):
                assert valor is False, (nombre, clave)
