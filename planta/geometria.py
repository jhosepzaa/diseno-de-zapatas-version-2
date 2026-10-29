"""Geometría exacta en planta: polígono simple, contención y superposición.

NO ES INGENIERÍA. Son predicados geométricos que no dependen de ningún criterio
normativo: ¿el polígono se corta a sí mismo?, ¿esta huella cabe dentro del lote?,
¿dos huellas comparten área? Los usan la validación del proyecto (C0) y, después, la
contención de las alternativas (DI-5) y las interferencias entre grupos (DI-11).

Convenciones:
- Un punto es una tupla `(x, y)` en la unidad de longitud del proyecto. Todas las
  funciones son homogéneas de grado uno en la longitud, de modo que el resultado no
  depende de la unidad.
- `TOL_GEOMETRICA` es solo una tolerancia de REDONDEO numérico. No es una holgura de
  proyecto: la holgura entre cimentaciones la declara el proyectista (DI-11).
- Tocarse no es superponerse: dos rectángulos que comparten un lado, o un vértice,
  tienen intersección de área nula. Una huella apoyada en el lindero está DENTRO.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

Punto = tuple[float, float]

# Tolerancia de redondeo relativa a la escala del problema (la mayor coordenada en juego).
TOL_GEOMETRICA = 1e-9


def _escala(*grupos: Sequence[Punto]) -> float:
    m = max((abs(c) for g in grupos for p in g for c in p), default=1.0)
    return TOL_GEOMETRICA * max(m, 1.0)


def area_firmada(poligono: Sequence[Punto]) -> float:
    """Fórmula del cordón (shoelace). Positiva si los vértices giran antihorario."""
    n = len(poligono)
    return sum(
        poligono[i][0] * poligono[(i + 1) % n][1] - poligono[(i + 1) % n][0] * poligono[i][1]
        for i in range(n)
    ) / 2.0


def perimetro(poligono: Sequence[Punto]) -> float:
    n = len(poligono)
    return sum(math.dist(poligono[i], poligono[(i + 1) % n]) for i in range(n))


def _orientacion(a: Punto, b: Punto, c: Punto) -> float:
    """Producto vectorial (b − a) × (c − a): > 0 si c queda a la izquierda de a→b."""
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _en_caja(a: Punto, b: Punto, p: Punto, tol: float) -> bool:
    return (min(a[0], b[0]) - tol <= p[0] <= max(a[0], b[0]) + tol
            and min(a[1], b[1]) - tol <= p[1] <= max(a[1], b[1]) + tol)


def _sobre_segmento(a: Punto, b: Punto, p: Punto, tol: float) -> bool:
    largo = math.dist(a, b) or 1.0
    return abs(_orientacion(a, b, p)) <= tol * largo and _en_caja(a, b, p, tol)


def segmentos_se_tocan(a: Punto, b: Punto, c: Punto, d: Punto, tol: float | None = None) -> bool:
    """¿Los segmentos cerrados ab y cd tienen algún punto en común?"""
    t = _escala([a, b, c, d]) if tol is None else tol
    o1, o2 = _orientacion(a, b, c), _orientacion(a, b, d)
    o3, o4 = _orientacion(c, d, a), _orientacion(c, d, b)
    lab, lcd = math.dist(a, b) or 1.0, math.dist(c, d) or 1.0
    if ((o1 > t * lab and o2 < -t * lab) or (o1 < -t * lab and o2 > t * lab)) and (
        (o3 > t * lcd and o4 < -t * lcd) or (o3 < -t * lcd and o4 > t * lcd)
    ):
        return True
    return (_sobre_segmento(a, b, c, t) or _sobre_segmento(a, b, d, t)
            or _sobre_segmento(c, d, a, t) or _sobre_segmento(c, d, b, t))


def defectos_de_poligono(poligono: Sequence[Punto]) -> list[str]:
    """Por qué el polígono NO es simple. Lista vacía = polígono simple con área.

    Simple: al menos 3 vértices, sin vértices repetidos, y ningún par de lados no
    adyacentes se toca. Los lados adyacentes solo pueden compartir su vértice común
    (un lado que vuelve sobre el anterior también es autointersección)."""
    n = len(poligono)
    if n < 3:
        return [f"El polígono tiene {n} vértices; hacen falta 3 o más."]
    tol = _escala(poligono)
    defectos: list[str] = []
    for i in range(n):
        for j in range(i + 1, n):
            if math.dist(poligono[i], poligono[j]) <= tol:
                defectos.append(f"Los vértices {i + 1} y {j + 1} coinciden.")
    if defectos:
        return defectos
    for i in range(n):
        a, b = poligono[i], poligono[(i + 1) % n]
        for j in range(i + 1, n):
            c, d = poligono[j], poligono[(j + 1) % n]
            if j == i + 1 or (i == 0 and j == n - 1):
                # Adyacentes: comparten un vértice. Solo es defecto si se SOLAPAN (colineales
                # y en sentidos opuestos), es decir, si el vértice no común de uno cae sobre el otro.
                comun = b if j == i + 1 else a
                otro_ij = a if comun is b else b
                otro_cd = d if comun is c else c
                if _sobre_segmento(c, d, otro_ij, tol) or _sobre_segmento(a, b, otro_cd, tol):
                    defectos.append(f"Los lados {i + 1} y {j + 1} se solapan.")
                continue
            if segmentos_se_tocan(a, b, c, d, tol):
                defectos.append(f"Los lados {i + 1} y {j + 1} se cortan: el polígono se autointersecta.")
    if not defectos and abs(area_firmada(poligono)) <= tol * tol:
        defectos.append("El polígono no encierra área.")
    return defectos


def punto_en_poligono(p: Punto, poligono: Sequence[Punto], tol: float | None = None) -> bool:
    """Polígono CERRADO: un punto sobre el borde está dentro. Regla par-impar."""
    t = _escala(poligono, [p]) if tol is None else tol
    n = len(poligono)
    for i in range(n):
        if _sobre_segmento(poligono[i], poligono[(i + 1) % n], p, t):
            return True
    dentro = False
    for i in range(n):
        a, b = poligono[i], poligono[(i + 1) % n]
        if (a[1] > p[1]) != (b[1] > p[1]):
            x_corte = a[0] + (p[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
            if p[0] < x_corte:
                dentro = not dentro
    return dentro


def rectangulo(cx: float, cy: float, bx: float, by: float, theta_deg: float = 0.0) -> list[Punto]:
    """Vértices antihorarios de un rectángulo de lados bx (eje local x) y by, girado θ."""
    c, s = math.cos(math.radians(theta_deg)), math.sin(math.radians(theta_deg))
    locales = [(-bx / 2, -by / 2), (bx / 2, -by / 2), (bx / 2, by / 2), (-bx / 2, by / 2)]
    return [(cx + x * c - y * s, cy + x * s + y * c) for x, y in locales]


def _es_convexo_antihorario(poligono: Sequence[Punto]) -> bool:
    n = len(poligono)
    return area_firmada(poligono) > 0 and all(
        _orientacion(poligono[i], poligono[(i + 1) % n], poligono[(i + 2) % n]) >= 0 for i in range(n)
    )


def _antihorario(poligono: Sequence[Punto]) -> list[Punto]:
    return list(poligono) if area_firmada(poligono) > 0 else list(reversed(poligono))


def _recorte_segmento_convexo(a: Punto, b: Punto, convexo: Sequence[Punto]) -> tuple[float, float] | None:
    """Cyrus-Beck: el tramo [t0, t1] de a→b dentro del convexo (antihorario), o None."""
    t0, t1 = 0.0, 1.0
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = len(convexo)
    for i in range(n):
        p, q = convexo[i], convexo[(i + 1) % n]
        # Interior a la izquierda de p→q: f(t) = orientación(p, q, a + t·(b − a)) ≥ 0.
        f0 = _orientacion(p, q, a)
        df = (q[0] - p[0]) * dy - (q[1] - p[1]) * dx
        if abs(df) < 1e-300:
            if f0 < 0:
                return None
            continue
        t = -f0 / df
        if df > 0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
        if t0 > t1:
            return None
    return t0, t1


def _dentro_estricto_convexo(p: Punto, convexo: Sequence[Punto], tol: float) -> bool:
    n = len(convexo)
    return all(
        _orientacion(convexo[i], convexo[(i + 1) % n], p) > tol * (math.dist(convexo[i], convexo[(i + 1) % n]) or 1.0)
        for i in range(n)
    )


def vertices_fuera(convexo: Sequence[Punto], poligono: Sequence[Punto]) -> list[int]:
    """Índices de los vértices del convexo que quedan fuera del polígono cerrado."""
    tol = _escala(convexo, poligono)
    return [i for i, p in enumerate(convexo) if not punto_en_poligono(p, poligono, tol)]


def convexo_dentro_de_poligono(convexo: Sequence[Punto], poligono: Sequence[Punto]) -> bool:
    """¿El polígono convexo (una huella rectangular) cabe en el polígono simple cerrado?

    Con un lote no convexo no basta que los vértices estén dentro: una muesca del lote
    puede entrar en la huella entre dos vértices. La prueba exacta tiene tres partes:
    1. todos los vértices de la huella están en el lote cerrado;
    2. ningún lado del lote atraviesa el INTERIOR de la huella;
    3. un punto interior de la huella (su centroide) está dentro del lote.
    Con 1 y 2 el interior de la huella no toca el borde del lote, de modo que está todo
    dentro o todo fuera; 3 decide cuál (una huella que coincide con una muesca tiene sus
    vértices en el borde y está fuera)."""
    huella = _antihorario(convexo)
    if not _es_convexo_antihorario(huella):
        raise ValueError("La huella debe ser un polígono convexo.")
    tol = _escala(huella, poligono)
    if vertices_fuera(huella, poligono):
        return False
    n = len(poligono)
    for i in range(n):
        a, b = poligono[i], poligono[(i + 1) % n]
        tramo = _recorte_segmento_convexo(a, b, huella)
        if tramo is None:
            continue
        t0, t1 = tramo
        if (t1 - t0) * math.dist(a, b) <= tol:
            continue
        medio = (a[0] + (t0 + t1) / 2 * (b[0] - a[0]), a[1] + (t0 + t1) / 2 * (b[1] - a[1]))
        if _dentro_estricto_convexo(medio, huella, tol):
            return False
    cx = sum(p[0] for p in huella) / len(huella)
    cy = sum(p[1] for p in huella) / len(huella)
    return punto_en_poligono((cx, cy), poligono, tol)


def convexos_se_superponen(a: Sequence[Punto], b: Sequence[Punto]) -> bool:
    """¿Dos polígonos convexos comparten ÁREA? Teorema del eje separador.

    Se proyectan los dos sobre la normal de cada lado. Si en algún eje los intervalos
    no se solapan por más que la tolerancia —separados o solo tocándose—, la
    intersección no tiene área."""
    pa, pb = _antihorario(a), _antihorario(b)
    if not (_es_convexo_antihorario(pa) and _es_convexo_antihorario(pb)):
        raise ValueError("Los dos polígonos deben ser convexos.")
    tol = _escala(pa, pb)
    for poligono in (pa, pb):
        n = len(poligono)
        for i in range(n):
            p, q = poligono[i], poligono[(i + 1) % n]
            largo = math.dist(p, q)
            if largo <= tol:
                continue
            nx, ny = (q[1] - p[1]) / largo, -(q[0] - p[0]) / largo
            proy_a = [x * nx + y * ny for x, y in pa]
            proy_b = [x * nx + y * ny for x, y in pb]
            solape = min(max(proy_a), max(proy_b)) - max(min(proy_a), min(proy_b))
            if solape <= tol:
                return False
    return True


def distancia_entre_convexos(a: Sequence[Punto], b: Sequence[Punto]) -> float:
    """Distancia mínima entre dos convexos disjuntos; 0 si se tocan o se superponen.

    Entre dos convexos que no se cortan, la distancia mínima se da entre un vértice de
    uno y un lado del otro."""
    if convexos_se_superponen(a, b):
        return 0.0

    def d_punto_segmento(p: Punto, s0: Punto, s1: Punto) -> float:
        dx, dy = s1[0] - s0[0], s1[1] - s0[1]
        l2 = dx * dx + dy * dy
        t = 0.0 if l2 == 0 else max(0.0, min(1.0, ((p[0] - s0[0]) * dx + (p[1] - s0[1]) * dy) / l2))
        return math.dist(p, (s0[0] + t * dx, s0[1] + t * dy))

    na, nb = len(a), len(b)
    if any(segmentos_se_tocan(a[i], a[(i + 1) % na], b[j], b[(j + 1) % nb]) for i in range(na) for j in range(nb)):
        return 0.0
    return min(
        min(d_punto_segmento(p, b[j], b[(j + 1) % nb]) for p in a for j in range(nb)),
        min(d_punto_segmento(p, a[i], a[(i + 1) % na]) for p in b for i in range(na)),
    )


def distancia_por_rayo(origen: Punto, direccion: Punto, poligono: Sequence[Punto]) -> float | None:
    """Distancia desde `origen` hasta el primer lado del polígono en la `direccion` dada.

    `direccion` no necesita ser unitaria: se normaliza. Con el origen dentro del polígono
    el rayo siempre corta su borde; None si no lo corta (origen fuera y rayo que se aleja).
    Un origen sobre el borde, mirando hacia fuera, da 0."""
    largo = math.hypot(*direccion)
    if largo == 0:
        raise ValueError("La dirección del rayo no puede ser nula.")
    ux, uy = direccion[0] / largo, direccion[1] / largo
    tol = _escala(poligono, [origen])
    mejor: float | None = None
    n = len(poligono)
    for i in range(n):
        a, b = poligono[i], poligono[(i + 1) % n]
        ex, ey = b[0] - a[0], b[1] - a[1]
        den = ux * ey - uy * ex
        wx, wy = a[0] - origen[0], a[1] - origen[1]
        if abs(den) <= 1e-15 * max(math.hypot(ex, ey), 1.0):
            # Lado paralelo al rayo: solo cuenta si es colineal (el rayo corre sobre él).
            if abs(wx * uy - wy * ux) <= tol:
                proy = [wx * ux + wy * uy, (b[0] - origen[0]) * ux + (b[1] - origen[1]) * uy]
                delante = [t for t in proy if t >= -tol]
                if delante:
                    t = max(0.0, min(delante))
                    mejor = t if mejor is None else min(mejor, t)
            continue
        t = (wx * ey - wy * ex) / den          # parámetro sobre el rayo
        s = (wx * uy - wy * ux) / den          # parámetro sobre el lado, en [0, 1]
        if t >= -tol and -1e-12 <= s <= 1 + 1e-12:
            t = max(t, 0.0)
            mejor = t if mejor is None else min(mejor, t)
    return mejor
