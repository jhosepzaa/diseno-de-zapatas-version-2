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
    MATERIAL (pedido del proyectista, 2026-11-17): el tipo del material del muro en ETABS decide qué es.
    - albañilería («Masonry») → `muro` (muro de albañilería, MURO_ALBANILERIA del motor);
    - concreto («Concrete») → `placa`;
    - otro material, o materiales distintos en un mismo pier → no se importa, se informa;
    - sin material leído (lecturas archivadas antes de esta regla) → `placa`, como antes, y se avisa.
    Un muro de albañilería en L no se importa: el motor modela muros rectos.
    P12-1 admite la placa rectangular; las placas en L siguen fuera del diseño (P12-10 a P12-13).
    Hipótesis declarada: el largo va de nodo extremo a nodo extremo, sin prolongar medio
    espesor más allá de ellos.

MUROS ENTRE CARAS (decisión del proyectista, 2026-11-12)
    En ETABS un muro llega al EJE de la columna o del muro que lo recibe; en planta eso los
    superpone. La placa rectangular se lleva a las caras, con la misma idea que los paños entre
    caras de la importación F2K/Excel (`planta.importacion`):
    - extremo dentro de una columna → el muro empieza en la cara de la columna;
    - extremo dentro de otro muro continuo (en T) → empieza en la cara de ese muro;
    - esquina en L (cada extremo dentro del otro) → el muro más largo conserva la esquina y el
      otro empieza en su cara; con igual largo, la conserva el de nombre anterior;
    - columna en medio del muro → el muro se parte en dos tramos, `P-1` y `P-2`, que empiezan
      en sus caras.
    La «cara» es el borde de la otra pieza dentro de la banda del espesor del muro: con piezas
    alineadas es su cara; giradas, lo justo para que dejen de superponerse. Una placa en L no
    se recorta (está fuera de alcance), y dos muros que se cruzan sin que ninguno termine en el
    otro siguen informándose como superpuestos. Las cargas no se tocan aquí: los apoyos de
    ETABS se asignan después por coordenadas (`etabs.asignacion`), y el nudo del eje queda
    dentro de una sola pieza.

AL RAS DEL LINDERO (decisión del proyectista, 2026-11-13)
    En ETABS la columna o el muro del borde se modela con su eje SOBRE el lindero; la pieza real
    está hacia adentro, con su cara al ras. Con el lote declarado, una columna o una placa
    rectangular cuyo punto de ETABS está dentro del lote (o sobre su borde) y cuya sección
    sobresale se desplaza perpendicularmente a ese lindero, lo justo para quedar al ras; en una
    esquina, respecto de los dos. Se hace ANTES de llevar los muros a las caras. Si el punto de
    ETABS está fuera del lote, o la pieza no cabe ni desplazada, no se toca y el proyecto la
    rechaza como antes.
    La carga NO se mueve: la columna guarda su apoyo (`clave_importacion = "etabs:apoyo:N"`) y
    `etabs.asignacion` le lleva la reacción desde el nudo de ETABS con M + P·Δ, conservando la
    resultante. Es la misma regla que el traslado de referencia aprobado en la importación
    F2K/Excel (`planta.importacion`).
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
    material: str = ""        # nombre del material del muro en ETABS
    tipo_material: str = ""   # su tipo en ETABS: «Concrete», «Masonry»…; vacío si no se leyó


MATERIAL_ALBANILERIA = "Masonry"
MATERIAL_CONCRETO = "Concrete"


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


def proponer_elementos(geo: GeometriaEtabs, version: str, lote: list[tuple[float, float]] | None = None) -> dict:
    """Elementos del proyecto (JSON v2) desde la geometría de ETABS. Solo PROPONE: los aplica la
    aceptación del proyectista. Coordenadas en m. Con `lote` (vértices en m), lo modelado sobre el eje
    del lindero se lleva al ras (ver el encabezado)."""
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
        elemento = {"id": c.etiqueta, "tipo": "columna", "x_m": c.x_m, "y_m": c.y_m, "theta_deg": theta,
                    "seccion": {"forma": forma, "bx_m": bx, "by_m": by}}
        origen = {"barra": c.nombre, "seccion": c.seccion, "apoyo": c.apoyo}
        corrimiento = _al_ras(_huella(elemento), (c.x_m, c.y_m), lote)
        if corrimiento:
            elemento.update(x_m=c.x_m + corrimiento[0], y_m=c.y_m + corrimiento[1],
                            clave_importacion=f"{CLAVE_APOYO}{c.apoyo}")
            origen["al_ras"] = {"dx_m": corrimiento[0], "dy_m": corrimiento[1], "punto_etabs_m": [c.x_m, c.y_m]}
        elementos.append((elemento, origen))

    sin_material: list[str] = []
    piers: dict[str, list[BordeMuro]] = {}
    for b in geo.bordes:
        piers.setdefault(b.pier, []).append(b)
    # En el orden de los piers: una placa rectangular es un Muro que se lleva a las caras después.
    de_piers: list[tuple[dict, dict] | Muro] = []
    for pier, bordes in sorted(piers.items()):
        espesores = {round(b.espesor_m, 9) for b in bordes}
        if len(espesores) != 1:
            no_importados.append({"etabs": pier, "motivo": f"Espesores distintos en el mismo pier: {sorted(espesores)}."})
            continue
        t = espesores.pop()
        tipos_mat = {b.tipo_material for b in bordes}
        if len(tipos_mat) != 1:
            no_importados.append({"etabs": pier, "motivo": f"Materiales de tipos distintos en el mismo pier: {sorted(tipos_mat)}."})
            continue
        tipo_mat = tipos_mat.pop()
        if tipo_mat not in ("", MATERIAL_CONCRETO, MATERIAL_ALBANILERIA):
            no_importados.append({"etabs": pier, "motivo": f"Muro de material «{tipo_mat}»: el programa modela placas de "
                                  "concreto y muros de albañilería."})
            continue
        tipo = "muro" if tipo_mat == MATERIAL_ALBANILERIA else "placa"
        if not tipo_mat:
            sin_material.append(pier)
        if _colineales(bordes):
            p0, p1, u, largo = _rect_de_recta(bordes)
            muro = Muro(pier, p0, u, largo, t, sorted(b.paño for b in bordes), tipo=tipo,
                        material=bordes[0].material)
            corrimiento = _al_ras(muro.huella(), muro.punto(largo / 2), lote)
            if corrimiento:
                muro = Muro(pier, (p0[0] + corrimiento[0], p0[1] + corrimiento[1]), u, largo, t, muro.paños,
                            al_ras=corrimiento, tipo=tipo, material=muro.material)
            de_piers.append(muro)
            continue
        if tipo == "muro":
            no_importados.append({"etabs": pier, "motivo": "Muro de albañilería que no es recto (en L u otra forma): el "
                                  "motor modela muros rectos. Divídalo en piers rectos en ETABS o dibújelo a mano."})
            continue
        elementos_l = _placa_en_l(pier, bordes, t)
        if elementos_l is None:
            no_importados.append({"etabs": pier, "motivo": "Forma de pier no soportada (ni recta ni en L con esquina común)."})
        else:
            de_piers.append((elementos_l, {"pier": pier, "paños": sorted(b.paño for b in bordes)}))
    columnas = [(e["id"], _huella(e)) for e, _ in elementos]
    tramos = _muros_entre_caras([m for m in de_piers if isinstance(m, Muro)], columnas, no_importados)
    for m in de_piers:
        elementos.extend(tramos[m.pier] if isinstance(m, Muro) else [m])
    ids = [e["id"] for e, _ in elementos]
    if len(set(ids)) != len(ids):
        raise ValueError(f"Identificadores repetidos en la propuesta de ETABS: {sorted({i for i in ids if ids.count(i) > 1})}.")
    return {"elementos": [{"elemento": e, "origen": o} for e, o in elementos],
            "superposiciones": _superposiciones([e for e, _ in elementos]),
            "no_importados": no_importados, "orientacion": motivo,
            "hipotesis": ["Placas: muro centrado en su superficie media, de nodo extremo a nodo extremo.",
                          "Placas entre caras (decisión del proyectista, 2026-11-12): un muro que termina dentro de "
                          "una columna o de otro muro empieza en su cara; en una esquina en L la conserva el muro "
                          "más largo; una columna en medio del muro lo parte en dos tramos.",
                          "Columnas: eje x local = eje 2 de ETABS, bx = T3, by = T2 (confirmado con física).",
                          "Material del muro (pedido del proyectista, 2026-11-17): albañilería de ETABS → muro de "
                          "albañilería; concreto → placa.",
                          *([f"Sin material leído en {', '.join(sin_material)} (lectura anterior a la regla del "
                             "material): se proponen como placas. Vuelva a leer el modelo para distinguirlos."]
                            if sin_material else []),
                          *(["Al ras del lindero (decisión del proyectista, 2026-11-13): lo que ETABS modela con el eje "
                             "sobre el lindero se desplaza hacia adentro hasta quedar al ras. La carga se traslada "
                             "desde el nudo de ETABS con M + P·Δ, conservando la resultante."] if lote else [])]}


# ------------------------------------------------------------- lindero desde el modelo

FRACCION_RECTANGULO = 0.90   # si el contorno escalonado ocupa al menos esto de su caja, el lote se propone rectangular


def _envolvente_escalonada(puntos: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Envolvente ortogonal convexa de los puntos, antihoraria: el menor polígono de lados paralelos a los ejes que
    los contiene y es convexo a lo largo de X y de Y. Para un edificio en L devuelve la L; para uno rectangular, su
    rectángulo. Cuatro escaleras, una por esquina."""
    pts = sorted(set(puntos))

    def escalera(orden, mejora):
        cadena = []
        for p in orden:
            if not cadena or mejora(p[1], cadena[-1][1]):
                cadena.append(p)
        return cadena

    so = escalera(sorted(pts, key=lambda p: (p[0], p[1])), lambda y, ref: y < ref)      # desde la izquierda, bajando
    se = escalera(sorted(pts, key=lambda p: (-p[0], p[1])), lambda y, ref: y < ref)     # desde la derecha, bajando
    ne = escalera(sorted(pts, key=lambda p: (-p[0], -p[1])), lambda y, ref: y > ref)    # desde la derecha, subiendo
    no = escalera(sorted(pts, key=lambda p: (p[0], -p[1])), lambda y, ref: y > ref)     # desde la izquierda, subiendo
    contorno: list[tuple[float, float]] = []

    def agregar(p):
        if not contorno or math.dist(contorno[-1], p) > TOL_GEO_M:
            contorno.append(p)

    # Antihorario. En cada escalera, la esquina entre dos puntos consecutivos es la ENTRANTE: la que deja fuera el
    # rectángulo vacío de esa esquina del edificio.
    for a, b in zip(so, so[1:]):                 # esquina suroeste: avanza y luego baja
        agregar(a)
        agregar((b[0], a[1]))
    agregar(so[-1])
    sube = se[::-1]
    for a, b in zip(sube, sube[1:]):             # sureste: sube y luego avanza
        agregar(a)
        agregar((a[0], b[1]))
    agregar(sube[-1])
    for a, b in zip(ne, ne[1:]):                 # noreste: retrocede y luego sube
        agregar(a)
        agregar((b[0], a[1]))
    agregar(ne[-1])
    baja = no[::-1]
    for a, b in zip(baja, baja[1:]):             # noroeste: baja y luego retrocede
        agregar(a)
        agregar((a[0], b[1]))
    agregar(baja[-1])
    if len(contorno) > 1 and math.dist(contorno[0], contorno[-1]) <= TOL_GEO_M:
        contorno.pop()
    limpio = []
    n = len(contorno)
    for i, p in enumerate(contorno):             # sin vértices alineados
        a, b = contorno[i - 1], contorno[(i + 1) % n]
        if abs((p[0] - a[0]) * (b[1] - p[1]) - (p[1] - a[1]) * (b[0] - p[0])) > TOL_GEO_M:
            limpio.append(p)
    return limpio


def proponer_lote(geo: GeometriaEtabs) -> dict:
    """El lindero que sugiere el modelo: el contorno de los EJES de sus columnas y muros exteriores, en m.

    ETABS suele modelar lo que está contra el lindero con su eje SOBRE el lindero; con este lote, la importación lleva
    cada elemento al ras de su lado (`_al_ras`), en los cuatro lados. Si el contorno escalonado ocupa casi toda su
    caja (falta alguna columna de esquina), se propone el rectángulo; si no, el contorno escalonado (planta en L).
    Es una PROPUESTA de dibujo: el lindero real es un dato del proyectista, que lo corrige en Terreno."""
    from planta import geometria

    puntos = [(c.x_m, c.y_m) for c in geo.columnas] + [p for b in geo.bordes for p in (tuple(b.a), tuple(b.b))]
    if len(puntos) < 3:
        raise ValueError("El modelo no trae bastantes columnas ni muros para proponer un contorno.")
    xs, ys = [p[0] for p in puntos], [p[1] for p in puntos]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    if x1 - x0 <= TOL_GEO_M or y1 - y0 <= TOL_GEO_M:
        raise ValueError("Las columnas y muros del modelo están alineados: no encierran un contorno.")
    caja = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    escalonado = _envolvente_escalonada(puntos)
    usable = len(escalonado) >= 4 and not geometria.defectos_de_poligono(escalonado)
    fraccion = abs(geometria.area_firmada(escalonado)) / ((x1 - x0) * (y1 - y0)) if usable else 1.0
    rectangular = not usable or len(escalonado) == 4 or fraccion >= FRACCION_RECTANGULO
    vertices = caja if rectangular else escalonado
    return {
        "vertices_m": [[round(x, 9), round(y, 9)] for x, y in vertices],
        "forma": "rectangular" if rectangular else "escalonada",
        "area_m2": abs(geometria.area_firmada(vertices)),
        "fraccion_de_la_caja": fraccion,
        "hipotesis": [
            "Contorno de los ejes de las columnas y muros exteriores del modelo de ETABS.",
            "Lo modelado con el eje sobre el lindero se lleva al ras al importar (decisión del 2026-11-13).",
            (f"Rectángulo: el contorno escalonado ocupa el {fraccion * 100:.0f} % de su caja." if rectangular else
             f"Contorno escalonado: ocupa el {fraccion * 100:.0f} % de su caja, menos del "
             f"{FRACCION_RECTANGULO * 100:.0f} %."),
            "Es una propuesta de dibujo, no un dato de propiedad: el lindero lo confirma el proyectista en Terreno.",
        ],
    }


# ------------------------------------------------------------- al ras del lindero

CLAVE_APOYO = "etabs:apoyo:"   # `Elemento.clave_importacion` de una columna que no está sobre su nudo


def _al_ras(huella, punto, lote) -> tuple[float, float] | None:
    """Corrimiento (dx, dy) que deja la huella al ras del lindero, o None si no hay nada que hacer.

    Solo actúa si el punto de ETABS está en el lote cerrado y la huella sobresale. Por cada lado del lote
    frente al punto (su proyección cae sobre el lado), la huella se mueve a lo largo de la normal interior
    lo que sobresale de la recta de ese lado. Se repite hasta tres veces: en una esquina hay dos lados.
    Si después no cabe entera, no se toca."""
    from planta import geometria

    if not lote or len(lote) < 3:
        return None
    poligono = list(lote) if geometria.area_firmada(lote) > 0 else list(reversed(lote))
    if geometria.convexo_dentro_de_poligono(huella, poligono) or not geometria.punto_en_poligono(punto, poligono):
        return None
    escala = max(1.0, max(math.dist(poligono[i], poligono[(i + 1) % len(poligono)]) for i in range(len(poligono))))
    tol = TOL_GEO_M * escala
    dx = dy = 0.0
    for _ in range(3):
        peor = None
        for i, a in enumerate(poligono):
            b = poligono[(i + 1) % len(poligono)]
            largo = math.dist(a, b)
            if largo <= tol:
                continue
            tx, ty = (b[0] - a[0]) / largo, (b[1] - a[1]) / largo
            nx, ny = -ty, tx                                   # normal interior de un polígono antihorario
            a_lo_largo = (punto[0] + dx - a[0]) * tx + (punto[1] + dy - a[1]) * ty
            if a_lo_largo < -tol or a_lo_largo > largo + tol:
                continue                                       # el punto no está frente a este lado
            sale = max(-((x + dx - a[0]) * nx + (y + dy - a[1]) * ny) for x, y in huella)
            if sale > tol and (peor is None or sale > peor[0]):
                peor = (sale, nx, ny)
        if peor is None:
            break
        dx, dy = dx + peor[0] * peor[1], dy + peor[0] * peor[2]
    movida = [(x + dx, y + dy) for x, y in huella]
    if (abs(dx) <= tol and abs(dy) <= tol) or not geometria.convexo_dentro_de_poligono(movida, poligono):
        return None
    return (round(dx, 9), round(dy, 9))


# ------------------------------------------------------------- muros entre caras


@dataclass(frozen=True)
class Muro:
    """Placa rectangular de un pier antes de llevarla a las caras: eje de p0 a p0 + largo·u."""

    pier: str
    p0: tuple[float, float]
    u: tuple[float, float]
    largo: float
    espesor: float
    paños: list[str]
    al_ras: tuple[float, float] | None = None
    tipo: str = "placa"       # «placa» (concreto) o «muro» (albañilería), por el material de ETABS
    material: str = ""

    def punto(self, s: float) -> tuple[float, float]:
        return (self.p0[0] + s * self.u[0], self.p0[1] + s * self.u[1])

    def huella(self) -> list[tuple[float, float]]:
        from planta import geometria

        c = self.punto(self.largo / 2)
        return geometria.rectangulo(c[0], c[1], self.largo, self.espesor, math.degrees(math.atan2(self.u[1], self.u[0])))


def _huella(elemento: dict) -> list[tuple[float, float]]:
    from planta.modelo import Elemento

    (h,) = Elemento.model_validate(elemento).huellas()
    return h


def _semiplano(puntos, signo: float, medio: float):
    """Sutherland-Hodgman contra signo·w ≤ medio, con los puntos en (s, w)."""
    salida = []
    for i, a in enumerate(puntos):
        b = puntos[(i + 1) % len(puntos)]
        fa, fb = signo * a[1] - medio, signo * b[1] - medio
        if fa <= 0:
            salida.append(a)
        if (fa < 0 < fb) or (fb < 0 < fa):
            k = fa / (fa - fb)
            salida.append((a[0] + k * (b[0] - a[0]), a[1] + k * (b[1] - a[1])))
    return salida


def _tramo_ocupado(muro: Muro, poligono, medio: float) -> tuple[float, float] | None:
    """[s_min, s_max] del polígono dentro de la banda |w| ≤ medio del muro, en su eje; None si no la toca.
    Con medio = espesor/2 es lo que hay que quitarle al muro para que deje de superponerse; con medio ≈ 0,
    lo que ocupa sobre la línea del eje."""
    ux, uy = muro.u
    pts = [((x - muro.p0[0]) * ux + (y - muro.p0[1]) * uy, -(x - muro.p0[0]) * uy + (y - muro.p0[1]) * ux)
           for x, y in poligono]
    for signo in (1.0, -1.0):
        pts = _semiplano(pts, signo, medio)
        if not pts:
            return None
    ss = [s for s, _ in pts]
    return min(ss), max(ss)


def _extremos_dentro(muro: Muro, poligono) -> list[float]:
    """Los extremos del eje del muro (s = 0 y s = largo) que caen dentro del polígono cerrado."""
    from planta import geometria

    tol = TOL_GEO_M * max(1.0, muro.largo)
    return [s for s in (0.0, muro.largo) if geometria.punto_en_poligono(muro.punto(s), poligono, tol)]


def _conserva_la_esquina(a: Muro, b: Muro) -> Muro:
    """Esquina en L: el muro más largo; con igual largo, el de nombre anterior."""
    if not math.isclose(a.largo, b.largo, rel_tol=1e-9):
        return a if a.largo > b.largo else b
    return a if a.pier < b.pier else b


def _muros_entre_caras(muros: list[Muro], columnas: list[tuple[str, list]], no_importados: list[dict]) -> dict:
    """Cada muro, llevado a las caras de las columnas y muros que lo reciben (ver el encabezado).
    Devuelve, por pier, la lista de (elemento, origen) de sus tramos, en el orden de su eje."""
    quitar: dict[str, list[tuple[float, float, str]]] = {m.pier: [] for m in muros}
    tol = {m.pier: TOL_GEO_M * max(1.0, m.largo) for m in muros}
    # Columnas que tocan el EJE del muro: en un extremo lo recortan, en medio lo parten.
    for m in muros:
        for cid, h in columnas:
            sobre_eje = _tramo_ocupado(m, h, tol[m.pier])
            if sobre_eje is None or sobre_eje[1] <= tol[m.pier] or sobre_eje[0] >= m.largo - tol[m.pier]:
                continue
            a, b = _tramo_ocupado(m, h, m.espesor / 2)
            quitar[m.pier].append((a, b, cid))
    # Muro contra muro: en T pierde el que termina; en L, el más corto (o el de nombre posterior).
    for i, a in enumerate(muros):
        for b in muros[i + 1:]:
            a_en_b, b_en_a = _extremos_dentro(a, b.huella()), _extremos_dentro(b, a.huella())
            if not a_en_b and not b_en_a:
                continue
            if a_en_b and b_en_a:
                gana = _conserva_la_esquina(a, b)
                pierde = b if gana is a else a
            else:
                pierde, gana = (a, b) if a_en_b else (b, a)
            ocupado = _tramo_ocupado(pierde, gana.huella(), pierde.espesor / 2)
            if ocupado is not None:
                quitar[pierde.pier].append((*ocupado, gana.pier))
    salida = {}
    for m in muros:
        t = tol[m.pier]
        cortes = sorted((max(0.0, a), min(m.largo, b), quien) for a, b, quien in quitar[m.pier] if b > 0 and a < m.largo)
        tramos, s, desde = [], 0.0, None
        for a, b, quien in cortes:
            if a > s + t:
                tramos.append((s, a, desde, quien))
            if b >= s:
                s, desde = b, quien
        if m.largo > s + t:
            tramos.append((s, m.largo, desde, None))
        if not tramos:
            no_importados.append({"etabs": m.pier, "motivo": "El muro queda entero dentro de "
                                  f"{', '.join(sorted({q for _, _, q in cortes}))}: no le queda tramo propio."})
            salida[m.pier] = []
            continue
        theta = round(math.degrees(math.atan2(m.u[1], m.u[0])) % 180.0, 9)
        elementos = []
        for k, (s0, s1, desde, hasta) in enumerate(tramos, 1):
            c = m.punto((s0 + s1) / 2)
            eid = m.pier if len(tramos) == 1 else f"{m.pier}-{k}"
            origen = {"pier": m.pier, "paños": m.paños, "largo_entre_nodos_m": m.largo}
            if m.material:
                origen["material"] = m.material
            if m.al_ras:
                origen["al_ras"] = {"dx_m": m.al_ras[0], "dy_m": m.al_ras[1]}
            if desde or hasta:
                origen["caras"] = {"inicio": desde, "fin": hasta}
            if len(tramos) > 1:
                origen["tramo"] = f"{k} de {len(tramos)}"
            elementos.append(({"id": eid, "tipo": m.tipo, "x_m": c[0], "y_m": c[1], "theta_deg": theta,
                               "seccion": {"forma": "rectangular", "bx_m": s1 - s0, "by_m": m.espesor}}, origen))
        salida[m.pier] = elementos
    return salida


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
