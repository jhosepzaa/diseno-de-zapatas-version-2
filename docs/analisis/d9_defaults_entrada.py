"""Audita omisiones de datos técnicos en peticiones reales de las pruebas existentes.

No altera DTO, validaciones, resultados ni baselines. Intercepta TestClient.post solo
para observar el JSON enviado y el HTTP recibido; siempre ejecuta el método original.
"""
from __future__ import annotations

import copy
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from api.server import app  # noqa: E402
from tests.test_e2e_phase3 import PAYLOAD_VIGA  # noqa: E402

CAMPOS = {"soil": ("qadm_kPa", "gamma_kNm3", "Df_m"),
          "materials": ("fc_MPa", "fy_MPa")}
RUTAS = {"/api/design", "/api/design-combined", "/api/design-connected", "/api/design-beam"}


def omitidos(peticion):
    return [f"{bloque}.{campo}" for bloque, campos in CAMPOS.items()
            for campo in campos if campo not in (peticion.get(bloque) or {})]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--salida", default="d9_defaults_resultados.json")
    args = parser.parse_args()
    destino = Path(__file__).parent / args.salida
    if destino.exists():
        raise SystemExit("La evidencia previa no se sobrescribe. Use --salida con otro nombre para medir el contrato actual.")
    cliente = TestClient(app)
    demostraciones = []
    rutas = {"aislada": "/api/design", "combinada": "/api/design-combined",
             "conectada": "/api/design-connected", "viga": "/api/design-beam"}
    for tipo, ruta in rutas.items():
        peticion = (copy.deepcopy(PAYLOAD_VIGA) if tipo == "viga" else json.loads(
            (RAIZ / f"docs/contratos/ejemplos/{tipo}.zapata.json").read_text(encoding="utf-8"))["peticion"])
        for bloque in CAMPOS:
            incompleta = copy.deepcopy(peticion)
            incompleta.pop(bloque, None)
            calculo = cliente.post(ruta, json=incompleta)
            unidades = cliente.post("/api/units/rewrite", json={
                "typology": tipo, "units": peticion.get("units", {}), "request": incompleta})
            demostraciones.append({"tipologia": tipo, "bloque_ausente": bloque,
                "http_design": calculo.status_code, "http_rewrite": unidades.status_code,
                "datos_que_rewrite_rellena": unidades.json().get("request", {}).get(bloque)})

    registro = []
    original = TestClient.post
    class Observador:
        caso = ""
        def pytest_runtest_setup(self, item):
            self.caso = item.nodeid
    observador = Observador()

    def observar(self, url, *args, **kwargs):
        respuesta = original(self, url, *args, **kwargs)
        if str(url) in RUTAS | {"/api/units/rewrite"}:
            cuerpo = kwargs.get("json") or {}
            peticion = cuerpo.get("request", {}) if str(url) == "/api/units/rewrite" else cuerpo
            registro.append({"prueba": observador.caso, "endpoint": str(url),
                             "http": respuesta.status_code, "omitidos": omitidos(peticion)})
        return respuesta

    archivos = ["tests/test_api.py", "tests/test_api_combined_phase2.py",
        "tests/test_api_units_and_ranges.py", "tests/test_unit_conversion_bidirectional.py",
        "tests/test_connected_presentation_phase4e.py", "tests/test_connected_presentation_phase4g.py",
        "tests/test_e2e_phase3.py", "tests/test_contratos_primer_entregable.py"]
    TestClient.post = observar
    try:
        codigo = pytest.main(["-q", "--tb=short", *archivos], plugins=[observador])
    finally:
        TestClient.post = original
    dependientes = [r for r in registro if r["http"] == 200 and r["omitidos"]]
    salida = {"alcance": "Solo estos ocho módulos y llamadas observadas; no estima toda la suite.",
              "pytest_exit_code": codigo, "modulos": archivos, "demostraciones": demostraciones,
              "peticiones_observadas": len(registro), "peticiones_200_incompletas": len(dependientes),
              "pruebas_que_envian_200_incompletos": sorted({r["prueba"] for r in dependientes}),
              "conteo_omision_por_campo": dict(Counter(c for r in dependientes for c in r["omitidos"])),
              "registro": registro}
    destino.write_text(
        json.dumps(salida, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in salida.items() if k not in ("registro", "demostraciones",
          "pruebas_que_envian_200_incompletos")}, ensure_ascii=False, indent=2))
    print("Pruebas distintas con HTTP 200 y omisión:", len(salida["pruebas_que_envian_200_incompletos"]))


if __name__ == "__main__":
    main()
