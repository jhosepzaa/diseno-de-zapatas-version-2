"""Ejemplos de integración desde fixtures existentes; no fija nuevos criterios.

py -3 -B docs/contratos/generar_ejemplos.py
Los archivos guardan peticiones del formato existente zapata-proyecto v1.
Las respuestas son muestras para integración, no contratos congelados.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from fastapi.testclient import TestClient  # noqa: E402
from api import schemas  # noqa: E402
from api.server import app  # noqa: E402
from tests.test_api import _request as aislada  # noqa: E402
from tests.test_api_combined_phase2 import _request as combinada  # noqa: E402
from tests.test_connected_presentation_phase4e import _peticion as conectada  # noqa: E402

MODELOS = {"aislada": schemas.DesignRequest, "combinada": schemas.CombinedDesignRequest,
           "conectada": schemas.ConnectedDesignRequest}
RUTAS = {"aislada": "/api/design", "combinada": "/api/design-combined",
         "conectada": "/api/design-connected"}


def escribir(destino: Path, contenido):
    destino.write_text(json.dumps(contenido, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    cliente = TestClient(app)
    destino = Path(__file__).parent / "ejemplos"
    destino.mkdir(exist_ok=True)
    manifest = {"fecha": "2026-10-13", "version_api": app.version,
                "nota": "Datos sintéticos de fixtures; no son un EMS ni una memoria de proyecto real.",
                "ejemplos": {}}
    for tipo, fabrica in (("aislada", aislada), ("combinada", combinada), ("conectada", conectada)):
        peticion = copy.deepcopy(fabrica())
        peticion["project_name"] = f"Demostración de contrato - {tipo}"
        peticion.setdefault("soil", {})["source_notes"] = (
            "Datos sintéticos de tests para demostrar el contrato; no usar como parámetros de obra.")
        # Normaliza los defaults EXISTENTES del DTO; no crea otra fuente de parámetros.
        peticion = MODELOS[tipo].model_validate(peticion).model_dump(mode="json")
        respuesta = cliente.post(RUTAS[tipo], json=peticion)
        assert respuesta.status_code == 200, respuesta.text
        datos = respuesta.json()
        alternativas = datos["accepted"] if tipo == "conectada" else datos["top"]
        assert alternativas, tipo
        mejor = alternativas[0]
        # Fijar la planta ya encontrada acota el ejemplo y conserva la misma mecánica.
        s = peticion["search"]
        if tipo == "aislada":
            pares = {"B": mejor["B_m"], "L": mejor["L_m"], "h": mejor["h_m"]}
        elif tipo == "combinada":
            pares = {"length": mejor["length_m"], "width": mejor["width_m"], "h": mejor["h_m"]}
        else:
            pares = {"ext_long": mejor["exterior_B_m"], "ext_transv": mejor["exterior_L_m"],
                     "int_long": mejor["interior_B_m"], "int_transv": mejor["interior_L_m"]}
            s["h_min_m"] = min(mejor["exterior_h_m"], mejor["interior_h_m"])
            s["h_max_m"] = max(mejor["exterior_h_m"], mejor["interior_h_m"])
        for eje, numero in pares.items():
            s[f"{eje}_min_m"] = numero
            s[f"{eje}_max_m"] = numero
        peticion["top_n"] = 1
        datos = cliente.post(RUTAS[tipo], json=peticion)
        assert datos.status_code == 200, datos.text
        respuesta = datos.json()
        ejemplo = {"formato": "zapata-proyecto", "version": 1, "tipologia": tipo,
                   "guardado_en": "2026-10-13T00:00:00-05:00", "peticion": peticion}
        escribir(destino / f"{tipo}.zapata.json", ejemplo)
        escribir(destino / f"{tipo}.respuesta.json", respuesta)
        manifest["ejemplos"][tipo] = {"design_endpoint": RUTAS[tipo],
            "report_endpoint": RUTAS[tipo].replace("design", "report"),
            "project_file": f"{tipo}.zapata.json", "response_example": f"{tipo}.respuesta.json",
            "input_schema": MODELOS[tipo].__name__,
            "fixture_source": {"aislada": "tests/test_api.py", "combinada": "tests/test_api_combined_phase2.py",
                               "conectada": "tests/test_connected_presentation_phase4e.py"}[tipo]}
        print(tipo, "HTTP 200", "alternativa", (respuesta.get("accepted") or respuesta.get("top"))[0]["id"])
    escribir(destino / "manifest.json", manifest)


if __name__ == "__main__":
    main()
