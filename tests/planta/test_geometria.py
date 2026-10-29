"""Geometría en planta (C0). Los valores esperados se reconstruyen a mano, sin el código probado."""

import math

import pytest

from planta import geometria as g

CUADRADO = [(0, 0), (10, 0), (10, 10), (0, 10)]
# Lote en L: un cuadrado de 10 × 10 sin el cuadrante superior derecho (muesca de 5 × 5).
LOTE_L = [(0, 0), (10, 0), (10, 5), (5, 5), (5, 10), (0, 10)]


def test_area_y_perimetro_a_mano():
    # Cuadrado 10 × 10: 100 y 40. L: 100 − 25 = 75; perímetro 10+5+5+5+5+10 = 40.
    assert g.area_firmada(CUADRADO) == 100
    assert g.area_firmada(list(reversed(CUADRADO))) == -100
    assert g.area_firmada(LOTE_L) == 75
    assert g.perimetro(LOTE_L) == 40
    # Trapecio de bases 8 y 4, altura 3: (8 + 4)/2·3 = 18.
    assert g.area_firmada([(0, 0), (8, 0), (6, 3), (2, 3)]) == 18


@pytest.mark.parametrize("poligono,motivo", [
    ([(0, 0), (10, 0)], "vértices"),
    ([(0, 0), (10, 10), (10, 0), (0, 10)], "autointersecta"),        # pajarita
    ([(0, 0), (10, 0), (10, 10), (0, 0.0), (0, 10)], "coinciden"),     # vértice repetido
    ([(0, 0), (10, 0), (5, 0)], "solapan"),                           # lado que vuelve sobre el anterior
    ([(0, 0), (10, 0), (10, 5), (0, 5), (5, 5), (5, 10)], "cortan"),  # un lado toca a otro no adyacente
])
def test_poligonos_no_simples(poligono, motivo):
    defectos = g.defectos_de_poligono(poligono)
    assert defectos and any(motivo in d for d in defectos), defectos


@pytest.mark.parametrize("poligono", [CUADRADO, LOTE_L, [(0, 0), (8, 0), (6, 3), (2, 3)], [(0, 0), (4, 0), (0, 3)]])
def test_poligonos_simples(poligono):
    assert g.defectos_de_poligono(poligono) == []
    assert g.defectos_de_poligono(list(reversed(poligono))) == []


def test_punto_en_poligono_cerrado():
    assert g.punto_en_poligono((2, 2), LOTE_L)
    assert not g.punto_en_poligono((7, 7), LOTE_L)      # en la muesca
    assert g.punto_en_poligono((5, 7), LOTE_L)          # sobre el borde: dentro
    assert g.punto_en_poligono((10, 0), LOTE_L)         # vértice
    assert not g.punto_en_poligono((10.001, 2), LOTE_L)


def test_rectangulo_girado_a_mano():
    # 2 × 1 girado 90° alrededor de (5, 5): el lado de 2 queda vertical.
    r = g.rectangulo(5, 5, 2, 1, 90)
    xs, ys = [p[0] for p in r], [p[1] for p in r]
    assert math.isclose(min(xs), 4.5) and math.isclose(max(xs), 5.5)
    assert math.isclose(min(ys), 4.0) and math.isclose(max(ys), 6.0)
    assert g.area_firmada(r) > 0


def test_contencion_huella_apoyada_en_el_lindero_esta_dentro():
    assert g.convexo_dentro_de_poligono(g.rectangulo(0.5, 0.5, 1, 1), CUADRADO)


def test_contencion_vertice_fuera():
    huella = g.rectangulo(9.8, 5, 1, 1)  # sale 0,3 por el lado x = 10
    assert not g.convexo_dentro_de_poligono(huella, CUADRADO)
    assert g.vertices_fuera(huella, CUADRADO) == [1, 2]


def test_contencion_muesca_entre_vertices():
    """Los cuatro vértices dentro del lote y, aun así, la huella NO cabe.

    Lote con una muesca triangular estrecha que entra por el lado inferior hasta y = 3.
    La huella [1, 9] × [2, 4] tiene sus vértices dentro, pero la muesca le atraviesa
    el interior en x = 5."""
    lote = [(0, 0), (4.9, 0), (5, 3), (5.1, 0), (10, 0), (10, 10), (0, 10)]
    huella = [(1, 2), (9, 2), (9, 4), (1, 4)]
    assert g.vertices_fuera(huella, lote) == []
    assert not g.convexo_dentro_de_poligono(huella, lote)


def test_contencion_huella_que_es_la_muesca():
    """Vértices en el borde, ningún lado del lote por el interior: decide el centroide."""
    assert not g.convexo_dentro_de_poligono([(5, 5), (10, 5), (10, 10), (5, 10)], LOTE_L)
    assert g.convexo_dentro_de_poligono([(0, 5), (5, 5), (5, 10), (0, 10)], LOTE_L)
    # Lote en U: la muesca [3, 7] × [5, 10] tiene sus cuatro vértices SOBRE el borde del
    # lote y ningún lado del lote cruza su interior. Solo el centroide (5; 7,5) dice que está fuera.
    lote_u = [(0, 0), (10, 0), (10, 10), (7, 10), (7, 5), (3, 5), (3, 10), (0, 10)]
    muesca = [(3, 5), (7, 5), (7, 10), (3, 10)]
    assert g.vertices_fuera(muesca, lote_u) == []
    assert not g.convexo_dentro_de_poligono(muesca, lote_u)
    assert g.convexo_dentro_de_poligono([(0, 5), (3, 5), (3, 10), (0, 10)], lote_u)


def test_superposicion_tocarse_no_es_superponerse():
    a = g.rectangulo(0, 0, 2, 2)
    assert not g.convexos_se_superponen(a, g.rectangulo(2, 0, 2, 2))      # comparten un lado
    assert not g.convexos_se_superponen(a, g.rectangulo(2, 2, 2, 2))      # comparten un vértice
    assert g.convexos_se_superponen(a, g.rectangulo(1.999, 0, 2, 2))
    assert not g.convexos_se_superponen(a, g.rectangulo(3, 0, 2, 2))


def test_superposicion_girada_que_los_ejes_no_ven():
    # Cuadrado 2 × 2 girado 45° con centro en (2.3, 0): su vértice izquierdo está en
    # x = 2.3 − √2 = 0.886 < 1, de modo que entra en el cuadrado [−1, 1]².
    assert g.convexos_se_superponen(g.rectangulo(0, 0, 2, 2), g.rectangulo(2.3, 0, 2, 2, 45))
    # Con centro en (2.5, 0) el vértice queda en 1.086: separados.
    assert not g.convexos_se_superponen(g.rectangulo(0, 0, 2, 2), g.rectangulo(2.5, 0, 2, 2, 45))


def test_distancia_entre_convexos_a_mano():
    a = g.rectangulo(0, 0, 2, 2)
    assert math.isclose(g.distancia_entre_convexos(a, g.rectangulo(5, 0, 2, 2)), 3.0)
    # Esquina a esquina: (1, 1) y (4, 5) → √(9 + 16) = 5.
    assert math.isclose(g.distancia_entre_convexos(a, g.rectangulo(5, 6, 2, 2)), 5.0)
    assert g.distancia_entre_convexos(a, g.rectangulo(2, 0, 2, 2)) == 0.0
    assert g.distancia_entre_convexos(a, g.rectangulo(0.5, 0, 2, 2)) == 0.0


def test_resultado_independiente_de_la_unidad():
    """Mismo lote y misma huella en m y en cm: las respuestas no cambian."""
    lote = [(0, 0), (4.9, 0), (5, 3), (5.1, 0), (10, 0), (10, 10), (0, 10)]
    huella = [(1, 2), (9, 2), (9, 4), (1, 4)]
    cm = lambda ps: [(x * 100, y * 100) for x, y in ps]
    assert g.convexo_dentro_de_poligono(cm(huella), cm(lote)) == g.convexo_dentro_de_poligono(huella, lote)
    assert g.defectos_de_poligono(cm(LOTE_L)) == []
