"""La página de la interfaz se sirve con `Cache-Control: no-cache` (2026-10-24).

Sin esa cabecera el navegador podía seguir mostrando una interfaz anterior tras recompilarla.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from api import server


@pytest.mark.skipif(not server._UI_DIST.is_dir(), reason="sin interfaz compilada (ui/dist)")
def test_la_pagina_se_revalida_en_cada_visita():
    r = TestClient(server.app).get("/")
    assert r.status_code == 200
    assert r.headers["cache-control"] == "no-cache"
