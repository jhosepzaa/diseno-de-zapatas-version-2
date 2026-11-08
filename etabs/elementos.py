"""Columnas y placas del proyecto a partir de la geometría de ETABS (importación, C1).

COLUMNAS (objetos de barra verticales que llegan a un apoyo)
    Regla de orientación, confirmada con física en `etabs/prueba_secciones.py`:
    el eje x LOCAL del elemento del proyecto es el eje 2 local de la barra de ETABS, y la
    sección es `bx = T3` (a lo largo del eje 2) y `by = T2` (a lo largo del eje 3);
    `theta_deg` es el ángulo del eje 2 desde +X. La regla no se usa mientras
    `orientacion_confirmada` no la confirme en esa versión de ETABS.
    Las secciones que no son rectangulares (en L, en T, circulares…) NO se importan: el motor
    modela columnas rectangulares y convertir una L en otra cosa sería decidir por el
    proyectista. Se informan con sus apoyos.

PLACAS (paños de muro con etiqueta de pier que tocan un apoyo)
    De cada paño se toma su borde inferior (los dos puntos a la cota de los apoyos). Un pier:
    - con todos sus bordes sobre UNA recta → placa rectangular: largo de extremo a extremo,
      espesor el del muro, centrada en la recta (el muro de ETABS es su superficie media);
    - con bordes sobre DOS rectas perpendiculares que se cortan en un extremo común → placa en
      L, con su punto en la esquina y un ala por recta;
    - cualquier otra forma, o espesores distintos en un mismo pier → no se importa, se informa.
    P12-1 admite la placa rectangular; las placas en L siguen fuera del diseño (P12-10 a P12-13).
    Hipótesis declarada: el largo va de nodo extremo a nodo extremo, sin prolongar medio
    espesor más allá de ellos.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field

from etabs.conversion import CONFIRMACIONES

TOL_GEO_M = 1e-6          # redondeo numérico, no una holgura
TOL_CONFIRMACION = 0.03   # el voladizo de prueba frente a Timoshenko; las dos hipótesis difieren 4×


@dataclass(frozen=True)
class ColumnaEtabs:
    nombre: str            # nombre único de la barra
    etiqueta: str          # rótulo (p. ej. C12)
    apoyo: str
    x_m: float
    y_m: float
    seccion: str
    tipo_seccion: str      # «Rectangular», «Concrete_L»…
    T3_m: float | None
    T2_m: float | None
    matriz: tuple[float, ...]   # local → global, por filas (GetTransformationMatrix)


@dataclass(frozen=True)
class BordeMuro:
    pier: str
    paño: str
    espesor_m: float
    a: tuple[float, float]
    b: tuple[float, float]


@dataclass
class GeometriaEtabs:
    columnas: list[ColumnaEtabs] = field(default_factory=list)
    bordes: list[BordeMuro] = field(default_factory=list)


def seccion_columna(T3: float, T2: float, matriz) -> tuple[float, float, float]:
    """(bx, by, theta_deg) del elemento del proyecto. El eje 2 local es la columna 2 de la matriz."""
    e2x, e2y = matriz[1], matriz[4]
    theta = math.degrees(math.atan2(e2y, e2x)) % 360.0
    return T3, T2, round(theta, 9)


def orientacion_confirmada(version: str) -> tuple[bool, str]:
    archivo = CONFIRMACIONES / f"etabs{version}_secciones.json"
    if not archivo.exists():
        return False, f"La orientación de las secciones no está confirmada en ETABS {version}: no se importan columnas."
    d = json.loads(archivo.read_text(encoding="utf-8"))
    G = d["E"] / (2 * (1 + d["nu"]))
    errores = []
    for nombre, r in d["resultados"].items():
        bx, by, theta = seccion_columna(d["T3"], d["T2"], r["matriz"])
        giro = round(theta / 90.0) % 2
        if abs(theta - round(theta / 90.0) * 90.0) > 1e-6:
            errores.append(f"{nombre}: eje 2 a {theta}°, no múltiplo de 90°.")
            continue
        largo_x, largo_y = (bx, by) if giro == 0 else (by, bx)   # dimensiones a lo largo de X e Y globales
        inercia = largo_y * largo_x ** 3 / 12.0                   # flexión con la carga en X
        area = largo_x * largo_y
        esperado = d["F"] * d["H"] ** 3 / (3 * d["E"] * inercia) + d["F"] * d["H"] / (5 / 6 * G * area)
        if abs(r["U1"] - esperado) > TOL_CONFIRMACION * esperado:
            errores.append(f"{nombre}: ETABS da U1 = {r['U1']:.6g} m y la regla predice {esperado:.6g} m.")
    if errores:
        return False, "La regla de orientación NO coincide con el modelo de prueba: " + " ".join(errores)
    return True, f"Confirmada con voladizos de prueba en ETABS {d['version_etabs']} el {d['fecha']}."


# ------------------------------------------------------------------ propuesta


def _colineales(bordes: list[BordeMuro]) -> bool:
    (ax, ay), (bx, by) = bordes[0].a, bordes[0].b
    dx, dy = bx - ax, by - ay
    largo = math.hypot(dx, dy)
    for br in bordes:
        for px, py in (br.a, br.b):
            if abs((px - ax) * dy - (py - ay) * dx) / largo > TOL_GEO_M * max(1.0, largo):
                return False
    return True


def _rect_de_recta(bordes: list[BordeMuro]):
    """Extremos, dirección unitaria y largo de un conjunto de bordes colineales."""
    (ax, ay), (bx, by) = bordes[0].a, bordes[0].b
    largo0 = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / largo0, (by - ay) / largo0
    ts = [((px - ax) * ux + (py - ay) * uy) for br in bordes for px, py in (br.a, br.b)]
    t0, t1 = min(ts), max(ts)
    p0 = (ax + t0 * ux, ay + t0 * uy)
    p1 = (ax + t1 * ux, ay + t1 * uy)
    return p0, p1, (ux, uy), t1 - t0


def proponer_elementos(geo: GeometriaEtabs, version: str) -> dict:
    """Elementos del proyecto (JSON v2) desde la geometría de ETABS. Solo PROPONE: los aplica la
    aceptación del proyectista. Coordenadas en m."""
    elementos, no_importados = [], []
    ok, motivo = orientacion_confirmada(version)
    for c in geo.columnas:
        if not ok:
            no_importados.append({"etabs": c.etiqueta, "motivo": motivo})
            continue
        if c.tipo_seccion != "Rectangular" or c.T3_m is None:
            no_importados.append({"etabs": c.etiqueta, "apoyo": c.apoyo, "motivo":
                                  f"Sección «{c.seccion}» ({c.tipo_seccion}): el motor modela columnas rectangulares. "
                                  "Dibújela a mano o decida cómo representarla; el programa no la convierte."})
            continue
        bx, by, theta = seccion_columna(c.T3_m, c.T2_m, c.matriz)
        forma = "cuadrada" if math.isclose(bx, by, rel_tol=1e-12) else "rectangular"
        elementos.append(({"id": c.etiqueta, "tipo": "columna", "x_m": c.x_m, "y_m": c.y_m, "theta_deg": theta,
                           "seccion": {"forma": forma, "bx_m": bx, "by_m": by}},
                          {"barra": c.nombre, "seccion": c.seccion, "apoyo": c.apoyo}))

    piers: dict[str, list[BordeMuro]] = {}
    for b in geo.bordes:
        piers.setdefault(b.pier, []).append(b)
    for pier, bordes in sorted(piers.items()):
        espesores = {round(b.espesor_m, 9) for b in bordes}
        if len(espesores) != 1:
            no_importados.append({"etabs": pier, "motivo": f"Espesores distintos en el mismo pier: {sorted(espesores)}."})
            continue
        t = espesores.pop()
        if _colineales(bordes):
            p0, p1, (ux, uy), largo = _rect_de_recta(bordes)
            theta = round(math.degrees(math.atan2(uy, ux)) % 180.0, 9)
            elementos.append(({"id": pier, "tipo": "placa", "x_m": (p0[0] + p1[0]) / 2, "y_m": (p0[1] + p1[1]) / 2,
                               "theta_deg": theta, "seccion": {"forma": "rectangular", "bx_m": largo, "by_m": t}},
                              {"pier": pier, "paños": sorted(b.paño for b in bordes)}))
            continue
        elementos_l = _placa_en_l(pier, bordes, t)
        if elementos_l is None:
            no_importados.append({"etabs": pier, "motivo": "Forma de pier no soportada (ni recta ni en L con esquina común)."})
        else:
            elementos.append((elementos_l, {"pier": pier, "paños": sorted(b.paño for b in bordes)}))
    return {"elementos": [{"elemento": e, "origen": o} for e, o in elementos],
            "superposiciones": _superposiciones([e for e, _ in elementos]),
            "no_importados": no_importados, "orientacion": motivo,
            "hipotesis": ["Placas: largo de nodo extremo a nodo extremo y muro centrado en su superficie media.",
                          "Columnas: eje x local = eje 2 de ETABS, bx = T3, by = T2 (confirmado con física)."]}


def _placa_en_l(pier: str, bordes: list[BordeMuro], t: float) -> dict | None:
    """Dos rectas perpendiculares con un extremo común → placa en L con el punto en la esquina."""
    grupos: list[list[BordeMuro]] = []
    for b in bordes:
        for g in grupos:
            if _colineales(g + [b]):
                g.append(b)
                break
        else:
            grupos.append([b])
    if len(grupos) != 2:
        return None
    (p0, p1, u, l1), (q0, q1, v, l2) = (_rect_de_recta(g) for g in grupos)
    if abs(u[0] * v[0] + u[1] * v[1]) > 1e-6:
        return None
    comunes = [(a, b) for a in (p0, p1) for b in (q0, q1) if math.dist(a, b) <= TOL_GEO_M * max(1.0, l1, l2)]
    if len(comunes) != 1:
        return None
    esquina = comunes[0][0]
    # Ejes locales del elemento: x a lo largo de la primera recta, desde la esquina hacia afuera.
    lejos_1 = p1 if esquina == p0 else p0
    lejos_2 = q1 if math.dist(comunes[0][1], q0) <= TOL_GEO_M * max(1.0, l2) else q0
    ux, uy = (lejos_1[0] - esquina[0]) / l1, (lejos_1[1] - esquina[1]) / l1
    theta = math.degrees(math.atan2(uy, ux)) % 360.0
    vx, vy = (lejos_2[0] - esquina[0]) / l2, (lejos_2[1] - esquina[1]) / l2
    # Componente local y de la segunda recta: +1 o −1 según el giro.
    sentido = 1.0 if (ux * vy - uy * vx) > 0 else -1.0
    return {"id": pier, "tipo": "placa_L", "x_m": esquina[0], "y_m": esquina[1], "theta_deg": round(theta, 9),
            "seccion": {"forma": "L", "alas": [
                {"cx_m": l1 / 2, "cy_m": 0.0, "bx_m": l1, "by_m": t},
                {"cx_m": 0.0, "cy_m": sentido * l2 / 2, "bx_m": t, "by_m": l2}]}}


def _superposiciones(elementos: list[dict]) -> list[list[str]]:
    """Pares de elementos propuestos que se superponen en planta. En un edificio real los muros se
    cruzan y una columna puede quedar embebida en el extremo de un muro; el proyecto no admite
    elementos superpuestos (C0), de modo que el proyectista elige qué importar."""
    from planta import geometria
    from planta.modelo import Elemento

    modelos = [Elemento.model_validate(e) for e in elementos]
    pares = []
    for i, a in enumerate(modelos):
        for b in modelos[i + 1:]:
            if any(geometria.convexos_se_superponen(ha, hb) for ha in a.huellas() for hb in b.huellas()):
                pares.append([a.id, b.id])
    return pares


def a_unidades(elemento: dict, longitud: str) -> dict:
    """El elemento propuesto (en m) en la unidad de longitud del proyecto. Una sola tabla."""
    from engine.units.unit_registry import from_si

    def m(v):
        return from_si(v, "length", longitud)

    salida = {**elemento, "x_m": m(elemento["x_m"]), "y_m": m(elemento["y_m"])}
    sec = dict(elemento["seccion"])
    for k in ("bx_m", "by_m"):
        if sec.get(k) is not None:
            sec[k] = m(sec[k])
    if sec.get("alas"):
        sec["alas"] = [{k: m(v) for k, v in ala.items()} for ala in sec["alas"]]
    salida["seccion"] = sec
    return salida


def aplicar_elementos(proyecto_json: dict, propuesta: dict, ids: list[str]) -> dict:
    """Añade al proyecto los elementos elegidos por el proyectista. Un id que ya existe no se pisa."""
    import copy

    from planta import modelo

    por_id = {f["elemento"]["id"]: f["elemento"] for f in propuesta["elementos"]}
    faltan = sorted(set(ids) - set(por_id))
    if faltan:
        raise ValueError(f"No están en la propuesta: {faltan}.")
    salida = copy.deepcopy(proyecto_json)
    existentes = {e["id"] for e in salida.get("elementos", [])}
    repetidos = sorted(set(ids) & existentes)
    if repetidos:
        raise ValueError(f"Ya existen en el proyecto y no se reemplazan: {repetidos}.")
    longitud = (salida.get("unidades") or {}).get("length", "m")
    salida.setdefault("elementos", []).extend(a_unidades(por_id[i], longitud) for i in ids)
    return modelo.guardar(modelo.abrir(salida))
