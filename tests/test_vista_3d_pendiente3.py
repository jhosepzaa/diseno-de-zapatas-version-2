"""Pendiente 3 — vista 3D de la combinada y de la conectada, ahora en el VISOR PRINCIPAL.

Historia:
- 2026-09-18: la combinada y la conectada ganaron una vista 3D en Resultados
  (`CombinedScene3D`, `ConnectedScene3D`, sobre el visor genérico `BoxScene3D`), sin armado.
- 2026-10-22, decisión del proyectista: la vista 3D sale de Resultados y la COMBINADA se ve en
  el visor principal, que deja elegir cualquier alternativa del Top-N, con armado ORIENTATIVO
  (`engine/visualization/combined_visual_rebar.py`).
- 2026-10-23, fase 5, decisión del proyectista: lo mismo con la CONECTADA. Las parrillas de las
  zapatas salen del cálculo y la viga es orientativa de 3/4"
  (`tests/test_connected_escena_acero.py`). `ConnectedScene3D` y `BoxScene3D` se eliminaron.

Lo que estos tests siguen protegiendo, ya sobre el visor principal:
- **la visualización muestra datos ya calculados y NUNCA los recalcula**: el adaptador
  (`ui/src/viewer3d/model.ts`) lee los mismos DTO que el esquema 2D, y no contiene
  ingeniería;
- **el estado viaja con el dibujo**: el panel de propiedades muestra el rótulo, el aviso de
  «no conforme» de la combinada y los pendientes abiertos de la conectada;
- la vista 3D no vuelve a duplicarse en Resultados, y el esquema 2D sigue ahí.
"""

from __future__ import annotations

import io
import pathlib

from engine.integration.typology_catalog import CATALOG

UI = pathlib.Path("ui/src")


def _fuente(ruta: str) -> str:
    return io.open(UI / ruta, encoding="utf-8").read()


def _montado(ruta: str, componente: str) -> bool:
    """¿Se RENDERIZA el componente, o solo aparece nombrado? Importarlo o dejarlo
    comentado no lo monta: la línea tiene que ser JSX vivo. Lo detectó una mutación."""
    for linea in _fuente(ruta).splitlines():
        limpia = linea.strip()
        if limpia.startswith(("//", "{/*", "*", "/*")):
            continue
        if f"<{componente}" in limpia:
            return True
    return False


# =========================================================================
# 1. La vista 3D vive en el visor principal, no en Resultados
# =========================================================================


def test_los_visores_de_resultados_ya_no_existen():
    for nombre in ("CombinedScene3D.tsx", "ConnectedScene3D.tsx", "BoxScene3D.tsx"):
        assert not (UI / "components" / nombre).exists(), nombre


def test_resultados_no_monta_ningun_3d_y_conserva_el_esquema_2d():
    for vista in ("components/CombinedResultsView.tsx", "components/ConnectedResultsView.tsx"):
        fuente = _fuente(vista)
        assert "Scene3D" not in fuente and "<Canvas" not in fuente, vista
        assert not _montado(vista, "FoundationViewer"), vista
    assert _montado("components/CombinedResultsView.tsx", "CombinedFootingDiagram")
    assert _montado("components/ConnectedResultsView.tsx", "ConnectedSystemDiagram")


def test_el_visor_principal_ofrece_el_top_n_de_las_dos_tipologias():
    app = _fuente("App.tsx")
    assert "alternativas: alternativasCombinada(" in app and "onSeleccion: setSelCombinada" in app
    assert "alternativas: alternativasConectada(" in app and "onSeleccion: setSelConectada" in app


# =========================================================================
# 2. El adaptador lee el DTO del motor y no recalcula
# =========================================================================


def test_el_adaptador_usa_los_mismos_dto_que_el_esquema_2d():
    modelo = _fuente("viewer3d/model.ts")
    assert "CombinedSceneOut" in modelo and "ConnectedSceneOut" in modelo
    for usado in ("s.footing", "s.columns", "s.dimensions", "s.status_label", "s.scope_note",
                  "s.exterior_footing", "s.interior_footing", "s.beam", "s.exterior_column",
                  "s.interior_column", "s.bars", "s.bars_note"):
        assert usado in modelo, usado


def test_el_adaptador_no_contiene_ingenieria():
    modelo = _fuente("viewer3d/model.ts")
    for prohibido in ("qadm", "As_", "phi", "0.85", "Mu_"):
        assert prohibido not in modelo, prohibido


# =========================================================================
# 3. El estado viaja con el dibujo
# =========================================================================


def test_las_propiedades_muestran_estado_aviso_y_pendientes():
    """Un dibujo limpio se lee como un diseño conforme: el estado tiene que verse."""
    datos = _fuente("viewer3d/datos.ts")
    assert "escena?.status_label" in datos, "rótulo de la combinada"
    assert "escena?.status_note" in datos, "aviso de «no conforme» de la combinada"
    assert "escena?.open_tbds" in datos and "Pendientes abiertos" in datos, "TBD de la conectada"
    assert "alt?.status_label" in datos


# =========================================================================
# 4. El catálogo
# =========================================================================


def test_el_catalogo_declara_la_vista_3d_en_las_tres_tipologias():
    for t in CATALOG.typologies:
        assert t.capabilities["vista_3d"] is True, t.id
        assert t.capabilities["esquema_2d"] is True, t.id


def test_la_diferencia_de_presentacion_queda_cerrada():
    dif = {k.id: k for k in CATALOG.known_differences}
    assert dif["PRESENTACION_COMBINADA"].resolution is not None
