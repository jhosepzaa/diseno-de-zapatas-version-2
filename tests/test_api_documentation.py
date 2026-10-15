"""Documentación accesible sin exponer la carpeta del proyecto."""
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.server import app
from api import productivity


def test_catalogo_solo_enumera_los_cuatro_documentos_permitidos():
    response = TestClient(app).get("/api/documentation")
    assert response.status_code == 200
    docs = response.json()["documents"]
    assert {x["id"] for x in docs} == {"manual", "manual-pdf", "guia", "guia-pdf"}
    assert all(x["available"] for x in docs)
    assert all(x["url"] == f'/api/documentation/{x["id"]}' for x in docs)


@pytest.mark.parametrize("id,file,media", [
    ("manual", "manual_usuario.html", "text/html"),
    ("guia", "guia_de_uso.html", "text/html"),
    ("manual-pdf", "Manual de uso - Zapatas E060.pdf", "application/pdf"),
    ("guia-pdf", "Guia de uso - Zapatas E060.pdf", "application/pdf"),
])
def test_documento_servido_es_literal_e_inline(id, file, media):
    response = TestClient(app).get(f"/api/documentation/{id}")
    assert response.status_code == 200
    assert response.content == (Path(__file__).resolve().parents[1] / "docs" / file).read_bytes()
    assert response.headers["content-type"].startswith(media)
    assert response.headers["content-disposition"].startswith("inline;")


@pytest.mark.parametrize("path", ["CLAUDE.md", "estado_proyecto.md", "..%2FCLAUDE.md", "%2e%2e%2fapi%2fserver.py"])
def test_no_hay_acceso_por_ruta_a_otros_archivos(path):
    assert TestClient(app).get(f"/api/documentation/{path}").status_code in (404, 422)


def test_documento_ausente_se_informa_sin_buscar_otro(monkeypatch, tmp_path):
    monkeypatch.setattr(productivity, "_DOCS", tmp_path)
    client = TestClient(app)
    assert not any(x["available"] for x in client.get("/api/documentation").json()["documents"])
    assert client.get("/api/documentation/manual").status_code == 404
