"""Captura contratos nuevos, por TestClient o HTTP real; no escribe baselines.

Desde la raíz: py -3 -B docs/contratos/ciclo1/generar_ejemplos.py
HTTP: añadir --base-url http://127.0.0.1:8015
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url")
    args = parser.parse_args()
    if args.base_url:
        def request(method, path, payload=None):
            data = None if payload is None else json.dumps(payload).encode("utf-8")
            req = Request(args.base_url.rstrip("/") + path, data=data,
                          headers={"Content-Type": "application/json"}, method=method)
            try:
                with urlopen(req, timeout=30) as res:
                    return res.status, json.loads(res.read())
            except HTTPError as error:
                return error.code, json.loads(error.read())
    else:
        from fastapi.testclient import TestClient
        from api.server import app
        client = TestClient(app)
        def request(method, path, payload=None):
            res = client.request(method, path, json=payload)
            return res.status_code, res.json()

    output = Path(__file__).resolve().parent
    def save(filename, value):
        (output / filename).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    catalogues = {}
    for path, filename in [("/api/load-templates", "catalogo_plantillas.json"),
                           ("/api/documentation", "catalogo_documentacion.json")]:
        status, body = request("GET", path)
        assert status == 200, (path, status, body)
        catalogues[path] = body
        save(filename, body)

    document_files = {"manual": "manual_usuario.html", "guia": "guia_de_uso.html",
                      "manual-pdf": "Manual de uso - Zapatas E060.pdf",
                      "guia-pdf": "Guia de uso - Zapatas E060.pdf"}
    files_proof = []
    for document in catalogues["/api/documentation"]["documents"]:
        assert document["available"]
        if args.base_url:
            with urlopen(args.base_url.rstrip("/") + document["url"], timeout=30) as res:
                status, headers, content = res.status, dict(res.headers), res.read()
        else:
            res = client.get(document["url"])
            status, headers, content = res.status_code, dict(res.headers), res.content
        headers = {key.lower(): value for key, value in headers.items()}
        assert status == 200 and headers["content-type"].startswith(document["media_type"])
        assert headers["content-disposition"].startswith("inline;")
        assert content == (ROOT / "docs" / document_files[document["id"]]).read_bytes()
        files_proof.append({"id": document["id"], "status_code": status,
                            "content_type": headers["content-type"],
                            "content_disposition": headers["content-disposition"],
                            "bytes": len(content), "sha256": hashlib.sha256(content).hexdigest(),
                            "matches_repository_bytes": True})
    save("documentos_http.json", files_proof)

    for level, template, stem in [("RESISTENCIA", "e060-9-4", "sismo_resistencia"),
                                  ("SERVICIO", "e060-9-4a", "sismo_servicio")]:
        payload = {"template_id": template, "name_prefix": "U-X",
                   "cases": [{"name": "D", "kind": "CM"}, {"name": "L", "kind": "CV"},
                             {"name": "EX", "kind": "CS", "level": level}],
                   "bindings": {"CM": ["D"], "CV": ["L"], "CS": ["EX"]}}
        status, body = request("POST", "/api/load-templates/preview", payload)
        assert status == 200 and len(body["definitions"]) == 2, (status, body)
        assert body["requires_confirmation"] and not body["complete_design_set"]
        save(stem + ".json", {"request": payload, "status_code": status, "response": body})
    payload["template_id"] = "e060-9-4"
    status, body = request("POST", "/api/load-templates/preview", payload)
    assert status == 422 and body["detail"][0]["loc"] == ["body", "bindings", "CS"]
    save("error_nivel.json", {"request": payload, "status_code": status, "response": body})

    status, schema = request("GET", "/openapi.json")
    assert status == 200
    paths = {path: value for path, value in schema["paths"].items()
             if path.startswith(("/api/load-templates", "/api/documentation"))}
    used = set()
    def collect(value):
        if isinstance(value, dict):
            if "$ref" in value:
                name = value["$ref"].split("/")[-1]
                if name not in used:
                    used.add(name)
                    collect(schema["components"]["schemas"][name])
            for item in value.values():
                collect(item)
        elif isinstance(value, list):
            for item in value:
                collect(item)
    collect(paths)
    save("openapi_productividad.json", {"openapi": schema["openapi"], "info": schema["info"],
                                       "paths": paths, "components": {"schemas": {
                                           name: schema["components"]["schemas"][name] for name in sorted(used)}}})
    source = ROOT / "docs/normativa/fuentes/e.060-concreto-armado-sencico.pdf"
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    save("procedencia.json", {"commit": commit, "transport": args.base_url or "FastAPI TestClient",
                             "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                             "source_pages": [54, 55], "purpose": "Contratos nuevos; no son baselines de ingeniería"})
    print("Contratos capturados: dos catálogos, dos propuestas, error 422 y OpenAPI.")


if __name__ == "__main__":
    main()
