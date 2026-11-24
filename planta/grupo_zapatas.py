"""Sistema de zapatas unidas por vigas en X y en Y (E7 a E9) para la propuesta de toda la cimentación.

Qué hace
--------
Lee los elementos del proyecto y arma, con reglas fijas, los sistemas que el motor resuelve con
`/api/design-footing-group`: qué zapata lleva cada columna, qué vigas las unen y sobre qué descansan los muros y los
apoyos sin sección. No calcula: las cargas pasan tal como están y el motor hace la estática.

Reglas (heurística de PROPUESTA, declarada; criterio en `docs/criterios_diseno_para_agente.md` §2.5)
- **Zapata bajo muro (D13-1).** Una línea de muro de un solo paño con una columna en cada extremo es una sola pieza:
  una zapata bajo el muro y sus dos columnas.
- **R-A · apoyo sin sección.** Descansa en una viga entre sus dos columnas vecinas en línea.
- **R-M · muro entre columnas.** Los demás paños con columna en cada extremo descansan en una viga entre ellas.
- **R-L · lindero.** Cada columna al ras de un lado del lote lleva una viga perpendicular a ese lado, hacia la
  siguiente columna de su línea; si esa línea llega a otra columna al ras del lado opuesto, se une el eje entero (E1).
  Desde el 2026-11-19 (decisión del proyectista) vale igual para la columna de la FILA EXTERIOR del edificio que no toca
  el lote —su cara sobre el contorno de todos los elementos, con terreno libre hasta el lado del lote—: la viga no
  servía solo al lindero, también ata esa fila a la parrilla. Su zapata se evalúa en dos posiciones, centrada en la
  columna y al ras del lote con la columna retirada (`clearance`), y queda la de menor volumen (`ordering`).
- **R-T · tracción.** Una columna que el sismo pone en tracción (0,9·CM − |S| < 0) se une a sus vecinas en línea, a
  los dos lados y en las dos direcciones.
- **Núcleo (decisión A del proyectista, 2026-11-17).** Dos zapatas bajo muro que las reglas unirían por DOS pares de
  columnas distintos (p. ej. MY4 y MY5 con C19–C22 y C20–C21) son un núcleo: se funden en una sola zapata combinada bajo
  los muros y sus columnas. Con dos vigas rígidas entre las mismas dos piezas el reparto del momento entre ellas no
  tiene solución única, y con una sola la pieza queda atada por un extremo y cabecea (las vigas no toman torsión, E7).
- Entre dos zapatas, una sola viga: dos vigas paralelas entre las mismas dos piezas rígidas son redundantes.

Supuestos que pone cuando el proyecto no los declara (autorizados, rotulados SUPUESTO en la traza de planta)
- viga de 0,25 × 0,50 m de partida, con peralte efectivo estimado, que la búsqueda del motor hace crecer;
- viga sin apoyo en el suelo, peso propio EXPLÍCITO con el fondo en la base común;
- ganchos de 90° en las parrillas, recubrimiento superior de 50 mm;
- barra vertical de la excepción aprobada (`planta.barras`).
NO supone las declaraciones del proyectista: la rigidez de E.060 §15.2.6 y el punzonamiento con la columna en
tracción (L9) quedan sin declarar hasta que él las marque en la plantilla `grupo_zapatas`.
"""
from __future__ import annotations

import copy
import math
from dataclasses import dataclass, field

from engine.results.calculation_trace import CalculationTraceEntry
from engine.results.status import CheckStatus
from engine.units.unit_registry import from_si, to_si
from planta.derivacion import DerivacionImposible, _casos_api
from planta.ejes_total import bordes
from planta.verificaciones import lote_si, secciones_si

TIPOLOGIA = "grupo_zapatas"
TOL_LINEA_M = 0.06            # columnas «en línea»: sus ejes no se separan más (dibujo)
TOL_EXTREMO_M = 0.10          # un muro «llega» a una columna si su extremo queda a menos de esto de su sección
ESBELTEZ_MURO = 4.0           # una placa con largo ≥ 4·espesor que llega a columnas en sus extremos se trata como muro
DISTANCIA_MAXIMA_VIGA_M = 7.5  # más allá no se propone una viga entre dos columnas (heurística de propuesta)
LARGO_MAXIMO_EJE_RIGIDO_M = 40.0  # un eje entre dos linderos opuestos se une entero hasta este largo (ídem)
REFERENCIA = "docs/criterios_diseno_para_agente.md"

VIGA_INICIAL = dict(b_m=0.25, h_m=0.50)          # la del ejemplo de referencia; la búsqueda la hace crecer
RECUBRIMIENTO_VIGA_M, ESTRIBO_M, BARRA_VIGA_MM = 0.075, 0.0095, 15.9   # catálogo preliminar del 2026-11-12
RECUBRIMIENTO_SUPERIOR_MM = 50.0
BUSQUEDA = dict(side_min_m=0.80, side_max_m=4.00, side_step_m=0.10, h_min_m=0.50, h_max_m=1.20, h_step_m=0.10,
                max_iterations=600, grow_beams=True, beam_h_step_m=0.10, beam_h_max_m=1.20, beam_b_step_m=0.05,
                beam_b_max_m=0.60, beam_h_min_m=0.50, prune=True, prune_max_solves=260)
_LONGITUDES_BUSQUEDA = ("side_min_m", "side_max_m", "side_step_m", "h_min_m", "h_max_m", "h_step_m", "beam_h_step_m",
                        "beam_h_max_m", "beam_b_step_m", "beam_b_max_m", "beam_h_min_m")


@dataclass
class Nodo:
    """Una columna en SI, con la zapata a la que pertenece."""

    id: str
    x: float
    y: float
    bx: float
    by: float
    lados: list[str]
    traccion: bool
    zapata: str = ""
    # Lados del lote frente a los que la columna está en la fila exterior del edificio sin tocarlo: lado → holgura (m)
    # de su cara al lote. Desde el 2026-11-19 también llevan la viga de R-L.
    perimetro: dict[str, float] = field(default_factory=dict)

    @property
    def lados_rl(self) -> list[str]:
        return self.lados + [l for l in sorted(self.perimetro) if l not in self.lados]


@dataclass
class Sistema:
    miembros: list[str]
    zapatas: list[dict] = field(default_factory=list)
    vigas: list[dict] = field(default_factory=list)
    cargas: list[dict] = field(default_factory=list)
    reglas: list[str] = field(default_factory=list)


def _dims(e, u):
    giro = e.theta_deg % 180.0
    bx, by = to_si(e.seccion.bx_m, "length", u), to_si(e.seccion.by_m, "length", u)
    if math.isclose(giro, 90.0, abs_tol=1e-9):
        bx, by = by, bx
    elif not (math.isclose(giro, 0.0, abs_tol=1e-9) or math.isclose(giro, 180.0, abs_tol=1e-9)):
        return None
    return bx, by


def _P(e, tipo):
    return next((c.P_kN for c in e.cargas if c.tipo == tipo), 0.0)


def _en_traccion(e) -> bool:
    sismo = max((abs(c.P_kN) for c in e.cargas if c.tipo in ("SX", "SY")), default=0.0)
    return sismo > 0.0 and 0.9 * _P(e, "CM") - sismo < 0.0


def fila_exterior(proyecto) -> dict[str, dict[str, float]]:
    """Por elemento: los lados del lote frente a los que está en la FILA EXTERIOR del edificio sin tocar el lote, con la
    holgura (m) de su cara al lado del lote.

    Fila exterior: su cara queda sobre el contorno de todos los elementos del proyecto (a menos de TOL_LINEA_M). Solo
    cuenta un lado RECTO del lote, el mismo que `bordes` exige para el lindero. Regla de la propuesta, no norma."""
    lote = lote_si(proyecto)
    if not lote:
        return {}
    puntos = {e.id: [v for h in secciones_si(proyecto, e) for v in h] for e in proyecto.elementos}
    todos = [v for ps in puntos.values() for v in ps]
    if not todos:
        return {}
    xs, ys = [q[0] for q in lote], [q[1] for q in lote]
    limites = dict(X_MIN=min(xs), X_MAX=max(xs), Y_MIN=min(ys), Y_MAX=max(ys))
    contorno = dict(X_MIN=min(v[0] for v in todos), X_MAX=max(v[0] for v in todos),
                    Y_MIN=min(v[1] for v in todos), Y_MAX=max(v[1] for v in todos))
    salida: dict[str, dict[str, float]] = {}
    for lado, limite in limites.items():
        eje = 0 if lado[0] == "X" else 1
        recto = any(math.isclose(a[eje], limite, abs_tol=1e-9) and math.isclose(b[eje], limite, abs_tol=1e-9)
                    for a, b in zip(lote, lote[1:] + lote[:1]))
        holgura_contorno = abs(contorno[lado] - limite)
        if not recto or holgura_contorno <= 1e-9:
            continue
        for id_, ps in puntos.items():
            if not ps:
                continue
            cara = min(v[eje] for v in ps) if lado.endswith("MIN") else max(v[eje] for v in ps)
            if abs(cara - contorno[lado]) <= TOL_LINEA_M:
                salida.setdefault(id_, {})[lado] = abs(cara - limite)
    return salida


def sistemas(proyecto, ocupados: set[str] = frozenset()) -> tuple[list[Sistema], dict[str, str]]:
    """Los sistemas de zapatas y vigas del proyecto, y los elementos que las reglas dejan fuera con su motivo."""
    u = proyecto.unidades.length
    fuera: dict[str, str] = {}
    nodos: dict[str, Nodo] = {}
    def nodo(e):
        d = _dims(e, u)
        if d is None:
            fuera[e.id] = "Elemento girado respecto de los ejes: el grupo de zapatas modela columnas alineadas."
            return
        nodos[e.id] = Nodo(e.id, to_si(e.x_m, "length", u), to_si(e.y_m, "length", u), d[0], d[1],
                           bordes(proyecto, e), _en_traccion(e), zapata=e.id, perimetro=dict(exterior.get(e.id, {})))

    activos = [e for e in proyecto.elementos if e.id not in ocupados and e.cargas]
    exterior = fila_exterior(proyecto)
    for e in activos:
        if e.tipo == "columna":
            nodo(e)

    def cerca(px, py):
        """La columna cuya sección queda a menos de TOL_EXTREMO_M del punto, o None."""
        cand = [(max(abs(px - n.x) - n.bx / 2, 0.0) + max(abs(py - n.y) - n.by / 2, 0.0), n.id) for n in nodos.values()]
        d, k = min(cand, default=(math.inf, None))
        return k if d <= TOL_EXTREMO_M else None

    # --- Muros: sus columnas de extremo -------------------------------------------------------------------
    # Un muro de albañilería, o una PLACA esbelta que llega a columnas por sus dos extremos (así llegan los muros desde
    # ETABS antes de declararlos: «MY1-1», «MY1-2»…), es un muro para estas reglas. Una placa suelta es una columna
    # alargada (P12-1) y lleva su propia zapata.
    muros = {}
    for e in activos:
        if e.tipo not in ("muro", "placa"):
            continue
        d = _dims(e, u)
        if d is None:
            fuera[e.id] = "Muro girado respecto de los ejes: fuera del alcance del grupo de zapatas."
            continue
        x, y = to_si(e.x_m, "length", u), to_si(e.y_m, "length", u)
        eje = "Y" if d[1] >= d[0] else "X"
        medio = max(d) / 2
        ext = [cerca(x + (s * medio if eje == "X" else 0.0), y + (s * medio if eje == "Y" else 0.0)) for s in (-1, 1)]
        es_muro = e.tipo == "muro" or (max(d) >= ESBELTEZ_MURO * min(d) and None not in ext and ext[0] != ext[1])
        if es_muro:
            muros[e.id] = dict(e=e, x=x, y=y, bx=d[0], by=d[1], eje=eje, ext=ext)
        else:
            nodo(e)
    por_linea: dict[str, list[str]] = {}
    for k, m in muros.items():
        # Sin línea de origen (lo que trae ETABS), los tramos de una misma recta forman la línea.
        clave = m["e"].linea_fuente or (m["eje"], round(m["x"] if m["eje"] == "Y" else m["y"], 2))
        m["linea"] = clave
        por_linea.setdefault(clave, []).append(k)

    zapatas: dict[str, dict] = {k: dict(label=k, principal=k, miembros=[k], pieza=False) for k in nodos}
    cargas: list[dict] = []
    vigas: list[tuple[str, str, str]] = []      # (columna a, columna b, regla), en orden de prioridad

    def vecino(k, eje, sentido):
        n = nodos[k]
        a, b = ("x", "y") if eje == "X" else ("y", "x")
        cand = [(abs(getattr(o, a) - getattr(n, a)), o.id) for o in nodos.values()
                if o.zapata != n.zapata and abs(getattr(o, b) - getattr(n, b)) <= TOL_LINEA_M
                and (getattr(o, a) - getattr(n, a)) * sentido > TOL_LINEA_M
                and abs(getattr(o, a) - getattr(n, a)) <= DISTANCIA_MAXIMA_VIGA_M]
        return min(cand)[1] if cand else None

    # --- Zapata bajo muro: línea de un solo paño con columna en cada extremo -----------------------------
    sobre_viga = []
    for k, m in muros.items():
        a, b = m["ext"]
        if a is None or b is None or a == b:
            fuera[k] = ("Muro sin columna en uno de sus extremos: no descansa en una viga entre columnas. "
                        "Requiere un cimiento corrido propio (/api/design-plain-strip), que este botón aún no enlaza.")
            continue
        if len(por_linea[m["linea"]]) == 1:
            na, nb = nodos[a], nodos[b]
            # Sección de la pieza: centrada en el muro, hasta la cara exterior de la columna más alejada.
            if m["eje"] == "Y":
                medio = max(abs(n.y - m["y"]) + n.by / 2 for n in (na, nb))
                bx, by = m["bx"], 2 * medio
            else:
                medio = max(abs(n.x - m["x"]) + n.bx / 2 for n in (na, nb))
                bx, by = 2 * medio, m["by"]
            lados = sorted({l for n in (na, nb) for l in n.lados})
            zapatas[k] = dict(label=k, principal=k, miembros=[a, k, b], pieza=True, x=m["x"], y=m["y"], bx=bx, by=by,
                              lados=lados, perimetro=sorted({l for n in (na, nb) for l in n.perimetro} - set(lados)))
            for c in (a, b):
                zapatas.pop(c, None)
                nodos[c].zapata = k
                cargas.append(dict(label=c, footing=k, x=nodos[c].x, y=nodos[c].y, kind="PUNTUAL"))
        else:
            sobre_viga.append(k)

    # --- R-A: apoyos sin sección, sobre una viga entre sus dos vecinas en línea ---------------------------
    for e in proyecto.elementos:
        if e.tipo != "apoyo_sin_seccion" or e.id in ocupados or not e.cargas:
            continue
        x, y = to_si(e.x_m, "length", u), to_si(e.y_m, "length", u)
        mejor = None
        for eje in ("X", "Y"):
            a, b = ("x", "y") if eje == "X" else ("y", "x")
            p, q = (x, y) if eje == "X" else (y, x)
            izq = [(p - getattr(n, a), n.id) for n in nodos.values() if abs(getattr(n, b) - q) <= TOL_LINEA_M and p - getattr(n, a) > 0]
            der = [(getattr(n, a) - p, n.id) for n in nodos.values() if abs(getattr(n, b) - q) <= TOL_LINEA_M and getattr(n, a) - p > 0]
            if izq and der and min(izq)[0] + min(der)[0] <= DISTANCIA_MAXIMA_VIGA_M:
                if mejor is None or min(izq)[0] + min(der)[0] < mejor[0]:
                    mejor = (min(izq)[0] + min(der)[0], min(izq)[1], min(der)[1])
        if mejor is None or nodos[mejor[1]].zapata == nodos[mejor[2]].zapata:
            fuera[e.id] = "Apoyo sin sección sin dos columnas en línea entre las que tender una viga."
            continue
        vigas.append((mejor[1], mejor[2], "R-A"))
        cargas.append(dict(label=e.id, sobre=(mejor[1], mejor[2]), x=x, y=y, kind="PUNTUAL"))
    # --- R-M: muros de líneas de varios paños ---------------------------------------------------------------
    for k in sobre_viga:
        a, b = muros[k]["ext"]
        vigas.append((a, b, "R-M"))
        cargas.append(dict(label=k, sobre=(a, b), x=muros[k]["x"], y=muros[k]["y"], kind="UNIFORME"))
    # --- R-L y R-T -------------------------------------------------------------------------------------------
    def lindero(k, n, lado, fin, destino):
        """Viga de R-L desde k, perpendicular a `lado`, y el eje entero (E1) si la línea llega al lado opuesto.
        `fin(nodo)`: los lados con los que la línea se considera llegada al opuesto."""
        eje, sentido = lado[0], (1 if lado.endswith("MIN") else -1)
        v = vecino(k, eje, sentido)
        if v:
            destino.append((k, v, "R-L"))
        # E1, «viga por eje»: si la línea llega a otra columna al ras del lado opuesto, el eje se une entero, para
        # que el par del sismo entre los dos linderos lo resista todo el ancho y no cada mitad por su cuenta.
        cadena, actual = [], v
        opuesto = eje + ("_MAX" if lado.endswith("MIN") else "_MIN")
        while actual is not None and opuesto not in fin(nodos[actual]):
            siguiente = vecino(actual, eje, sentido)
            if siguiente is not None:
                cadena.append((actual, siguiente, "R-L"))
            actual = siguiente
        # Tope declarado del largo de un eje que se propone como un solo cuerpo rígido.
        if actual is not None and math.hypot(nodos[actual].x - n.x, nodos[actual].y - n.y) <= LARGO_MAXIMO_EJE_RIGIDO_M:
            destino.extend(cadena)

    def traccion(destino):
        for k, n in sorted(nodos.items()):
            if n.traccion:
                for eje in ("X", "Y"):
                    for sentido in (-1, 1):
                        v = vecino(k, eje, sentido)
                        if v:
                            destino.append((k, v, "R-T"))

    # Fila exterior del edificio que no toca el lote (2026-11-19): lleva la viga de R-L si su zapata YA pertenece a un
    # sistema por otra regla (lindero, muro o tracción). La viga ata esa fila a la parrilla, como cuando el lote llegaba
    # hasta ella. Un edificio sin sistema (terreno libre alrededor, sin muros ni tracción) no gana vigas por esto. La
    # pertenencia se calcula antes, para que esas vigas entren en el mismo orden que si el lote llegara a la fila: entre
    # dos zapatas queda la primera viga, y su columna de llegada no debe depender de la ampliación del lote.
    previas = list(vigas)
    for k, n in sorted(nodos.items()):
        for lado in n.lados:
            lindero(k, n, lado, lambda o: o.lados, previas)
    traccion(previas)
    en_sistema = {nodos[c].zapata for a, b, _ in previas for c in (a, b)}
    for k, n in sorted(nodos.items()):
        for lado in (n.lados_rl if n.zapata in en_sistema else n.lados):
            lindero(k, n, lado, (lambda o: o.lados) if lado in n.lados else (lambda o: o.lados_rl), vigas)
    traccion(vigas)

    # --- Núcleo: piezas que las reglas unirían por dos pares de columnas distintos, una sola zapata ---------
    pares_cols: dict[frozenset, set[frozenset]] = {}
    for a, b, _ in vigas:
        za, zb = nodos[a].zapata, nodos[b].zapata
        alineadas = (abs(nodos[a].x - nodos[b].x) <= TOL_LINEA_M) != (abs(nodos[a].y - nodos[b].y) <= TOL_LINEA_M)
        if za != zb and alineadas and zapatas[za]["pieza"] and zapatas[zb]["pieza"]:
            pares_cols.setdefault(frozenset((za, zb)), set()).add(frozenset((a, b)))
    jefe = {k: k for k in zapatas}

    def cabeza(k):
        while jefe[k] != k:
            k = jefe[k]
        return k

    for par, cols in sorted(pares_cols.items(), key=lambda kv: sorted(kv[0])):
        if len(cols) >= 2:
            a, b = sorted(cabeza(k) for k in par)
            if a != b:
                jefe[b] = a
    nucleos: dict[str, list[str]] = {}
    for k in sorted(zapatas):
        if cabeza(k) != k or any(cabeza(o) == k and o != k for o in zapatas):
            nucleos.setdefault(cabeza(k), []).append(k)
    for k, piezas in nucleos.items():
        rects = []
        for p in piezas:
            z = zapatas[p]
            rects.append((z["x"] - z["bx"] / 2, z["x"] + z["bx"] / 2, z["y"] - z["by"] / 2, z["y"] + z["by"] / 2))
            for m in z["miembros"]:
                if m in nodos:
                    n = nodos[m]
                    rects.append((n.x - n.bx / 2, n.x + n.bx / 2, n.y - n.by / 2, n.y + n.by / 2))
        x0, x1 = min(r[0] for r in rects), max(r[1] for r in rects)
        y0, y1 = min(r[2] for r in rects), max(r[3] for r in rects)
        muros_nucleo = [p for p in piezas]
        interior = [[p, zapatas[p]["x"], zapatas[p]["y"], zapatas[p]["bx"], zapatas[p]["by"]] for p in piezas]
        miembros_ = sorted({m for p in piezas for m in zapatas[p]["miembros"]})
        lados_ = sorted({l for p in piezas for l in zapatas[p]["lados"]})
        perimetro_ = sorted({l for p in piezas for l in zapatas[p].get("perimetro", [])} - set(lados_))
        for p in piezas:
            if p != k:
                zapatas.pop(p)
                # El muro de la pieza fundida carga la zapata del núcleo en su posición.
                cargas.append(dict(label=p, footing=k, x=muros[p]["x"], y=muros[p]["y"], kind="PUNTUAL"))
        zapatas[k] = dict(label=k, principal=k, miembros=miembros_, pieza=True, x=(x0 + x1) / 2, y=(y0 + y1) / 2,
                          bx=x1 - x0, by=y1 - y0, lados=lados_, perimetro=perimetro_, nucleo=muros_nucleo,
                          interior=interior)
        for m in miembros_:
            if m in nodos:
                nodos[m].zapata = k
        for c in cargas:
            if c.get("footing") in piezas:
                c["footing"] = k

    # --- Una viga por par de zapatas; la primera según la prioridad de las reglas ---------------------------
    unicas: dict[frozenset, tuple[str, str, str]] = {}
    reglas_del_par: dict[frozenset, set[str]] = {}
    for a, b, regla in vigas:
        za, zb = nodos[a].zapata, nodos[b].zapata
        alineadas = (abs(nodos[a].x - nodos[b].x) <= TOL_LINEA_M) != (abs(nodos[a].y - nodos[b].y) <= TOL_LINEA_M)
        if za == zb or not alineadas:
            continue
        unicas.setdefault(frozenset((za, zb)), (a, b, regla))
        reglas_del_par.setdefault(frozenset((za, zb)), set()).add(regla)
    # Una viga que solo existe para cargar (R-M, R-A) trabaja simplemente apoyada; si además la pide el lindero o la
    # tracción, es una viga de conexión, rígida.
    rigida = {par: bool(rs - {"R-M", "R-A"}) for par, rs in reglas_del_par.items()}
    # Una carga sobre una viga que no quedó (había otra entre las mismas dos zapatas) pasa a la que quedó si está
    # en su línea; si no, a la zapata más cercana de las dos.
    for c in cargas:
        if "sobre" not in c:
            continue
        a, b = c.pop("sobre")
        za, zb = nodos[a].zapata, nodos[b].zapata
        if za == zb:
            c["footing"] = za
            continue
        va, vb, _ = unicas[frozenset((za, zb))]
        if {va, vb} == {a, b}:
            c["beam"] = _etiqueta_viga(va, vb)
        else:
            cerca_ = min((a, b), key=lambda k: math.hypot(nodos[k].x - c["x"], nodos[k].y - c["y"]))
            c["footing"] = nodos[cerca_].zapata

    # --- Componentes -----------------------------------------------------------------------------------------
    padre = {k: k for k in zapatas}

    def raiz(k):
        while padre[k] != k:
            k = padre[k]
        return k

    for par in unicas:
        a, b = tuple(par)
        padre[raiz(a)] = raiz(b)
    grupos: dict[str, list[str]] = {}
    for k in zapatas:
        grupos.setdefault(raiz(k), []).append(k)
    salida = []
    for etiquetas in grupos.values():
        if len(etiquetas) < 2:
            z = zapatas[etiquetas[0]]
            if z["pieza"]:
                for m in z["miembros"]:
                    fuera[m] = "Zapata bajo muro sin vigas hacia otras zapatas: no forma un sistema."
            continue
        s = Sistema(miembros=[])
        for k in sorted(etiquetas):
            z = zapatas[k]
            if not z["pieza"]:
                n = nodos[k]
                z = dict(z, x=n.x, y=n.y, bx=n.bx, by=n.by, lados=n.lados,
                         perimetro=[l for l in sorted(n.perimetro) if l not in n.lados])
            s.zapatas.append(z)
            s.miembros += z["miembros"]
        for par, (a, b, regla) in sorted(unicas.items(), key=lambda kv: _etiqueta_viga(kv[1][0], kv[1][1])):
            if nodos[a].zapata in etiquetas:
                s.vigas.append(dict(label=_etiqueta_viga(a, b), a=nodos[a].zapata, b=nodos[b].zapata, rigid=rigida[par],
                                    joint_a=(nodos[a].x, nodos[a].y), joint_b=(nodos[b].x, nodos[b].y),
                                    regla="+".join(sorted(reglas_del_par[par]))))
        for c in cargas:
            destino = c.get("footing") or next((v["a"] for v in s.vigas if v["label"] == c.get("beam")), None)
            if destino in etiquetas:
                s.cargas.append(c)
                if c["label"] not in s.miembros:
                    s.miembros.append(c["label"])
        s.reglas = sorted({r for v in s.vigas for r in v["regla"].split("+")}
                          | ({"D13-1"} if any(z["pieza"] for z in s.zapatas) else set()))
        s.miembros = sorted(s.miembros)
        salida.append(s)
    salida.sort(key=lambda s: s.miembros)
    return salida, fuera


def _etiqueta_viga(a: str, b: str) -> str:
    return f"V {a}-{b}"


# ------------------------------------------------------------------ petición


def plantilla(proyecto) -> dict:
    return copy.deepcopy(proyecto.plantillas.get(TIPOLOGIA, {}))


def base_de_sistema(proyecto, s: Sistema) -> dict:
    """La parte del grupo que no se deriva de los elementos: su topología y las declaraciones de la plantilla."""
    base = dict(plantilla=plantilla(proyecto))
    base["sistema"] = dict(
        zapatas=[dict(label=z["label"], miembros=z["miembros"], pieza=z["pieza"],
                      **({"nucleo": z["nucleo"], "caja": [z["x"], z["y"], z["bx"], z["by"]], "interior": z["interior"]}
                         if z.get("nucleo") else {}),
                      **({"perimetro": list(z["perimetro"])} if z.get("perimetro") else {}))
                 for z in s.zapatas],
        vigas=[dict(label=v["label"], a=v["a"], b=v["b"], joint_a=list(v["joint_a"]), joint_b=list(v["joint_b"]),
                    regla=v["regla"], rigid=v["rigid"]) for v in s.vigas],
        cargas=[{k: c[k] for k in ("label", "footing", "beam", "kind") if c.get(k) is not None} for c in s.cargas],
    )
    return base


def con_fila_exterior(base: dict) -> bool:
    """¿Hay zapatas en la fila exterior del edificio que no tocan el lote? Entonces se evalúan dos posiciones."""
    return any(z.get("perimetro") for z in (base.get("sistema") or {}).get("zapatas", []))


def posicion_al_lote(base: dict, al_lote: bool) -> dict:
    """La misma base con las zapatas de la fila exterior centradas (False) o al ras del lote (True)."""
    nueva = copy.deepcopy(base)
    nueva["sistema"]["al_lote"] = bool(al_lote)
    return nueva


def miembros(base: dict) -> list[str]:
    sis = base.get("sistema") or {}
    ids = [m for z in sis.get("zapatas", []) for m in z["miembros"]] + [c["label"] for c in sis.get("cargas", [])]
    return sorted(set(ids))


def derivar(proyecto, seleccion: list[str], base: dict) -> dict:
    """La petición de `/api/design-footing-group`, en las unidades del proyecto."""
    from planta.barras import efectivos

    sis = base.get("sistema")
    if not sis:
        raise DerivacionImposible("El grupo de zapatas no tiene su sistema (zapatas, vigas y cargas): propóngalo de nuevo.")
    if sorted(seleccion) != miembros(base):
        raise DerivacionImposible("Los miembros no coinciden con las zapatas y cargas del sistema.")
    u = proyecto.unidades.length
    L = lambda v: from_si(v, "length", u)  # noqa: E731
    lote = lote_si(proyecto)
    plant = base.get("plantilla") or {}
    declarada = bool(plant.get("stiffness_declared"))
    traccion = bool(plant.get("tension_punching_declared"))
    ganchos = plant.get("hooks") or dict(hook_type_x="90", hook_type_y="90", top_hook_type_x="90", top_hook_type_y="90")

    def casos(id_):
        c = _casos_api(proyecto.elemento(id_))
        if c is None:
            raise DerivacionImposible(f"{id_} no tiene cargas por tipo.")
        return c

    zapatas = []
    principal_como_carga = []
    for z in sis["zapatas"]:
        interiores = []
        e = proyecto.elemento(z["label"])
        propios = casos(z["label"])
        if z.get("nucleo"):
            # Sección del núcleo: la caja de sus muros y columnas (decisión A, 2026-11-17). La carga del muro principal se
            # traslada al centro de la caja con su momento (E.050 art. 28.1: Mx = P·dx, My = P·dy); los otros muros y las
            # columnas llegan como cargas sobre la zapata, cada una en su posición.
            x, y, bx, by = z["caja"]
            # TBD-C18: cada carga en su posición real, para verificar los planos entre los muros. La zapata no lleva carga
            # propia; el muro principal llega como carga sobre ella, como el otro muro y las columnas.
            marca = MARCA_COLUMNA_PRINCIPAL if e.tipo == "columna" else MARCA_MURO_PRINCIPAL
            principal_como_carga.append(dict(label=z["label"] + marca, x_m=e.x_m, y_m=e.y_m,
                                             kind="PUNTUAL", load_cases=copy.deepcopy(propios), footing=z["label"]))
            for c in propios:
                c.update(P_kN=0.0, Mx_kNm=0.0, My_kNm=0.0, Hx_kN=0.0, Hy_kN=0.0)
            interiores = [dict(label=p, x_m=L(px), y_m=L(py), bx_m=L(pbx), by_m=L(pby),
                               element_type=proyecto.elemento(p).tipo_motor) for p, px, py, pbx, pby in z["interior"]]
            cols = [proyecto.elemento(m) for m in z["miembros"] if proyecto.elemento(m).tipo == "columna"]
            lados = sorted({l for c in cols for l in bordes(proyecto, c)})
            barra = efectivos(cols[0])
            tipo = "PLACA"               # la caja es una sección maciza equivalente; ver la traza del núcleo
        elif z["pieza"]:
            d = _dims(e, u)
            x, y = to_si(e.x_m, "length", u), to_si(e.y_m, "length", u)
            cols = [proyecto.elemento(m) for m in z["miembros"] if m != z["label"]]
            eje = "Y" if d[1] >= d[0] else "X"
            medios = []
            for c in cols:
                dc = _dims(c, u)
                cx, cy = to_si(c.x_m, "length", u), to_si(c.y_m, "length", u)
                medios.append(abs(cy - y) + dc[1] / 2 if eje == "Y" else abs(cx - x) + dc[0] / 2)
            bx, by = (d[0], 2 * max(medios)) if eje == "Y" else (2 * max(medios), d[1])
            lados = sorted({l for c in cols for l in bordes(proyecto, c)})
            barra = efectivos(cols[0])
            tipo = e.tipo_motor          # MURO_ALBANILERIA o PLACA: cada uno con su sección crítica
        else:
            d = _dims(e, u)
            x, y, bx, by = to_si(e.x_m, "length", u), to_si(e.y_m, "length", u), d[0], d[1]
            lados = bordes(proyecto, e)
            barra = efectivos(e)
            tipo = e.tipo_motor
        bordes_ = dict(edge_x="MIN" if "X_MIN" in lados else "MAX" if "X_MAX" in lados else None,
                       edge_y="MIN" if "Y_MIN" in lados else "MAX" if "Y_MAX" in lados else None,
                       clearance_x_m=0.0, clearance_y_m=0.0)
        if sis.get("al_lote") and lote:
            # Fila exterior al ras del lote (2026-11-19): la cara de la columna (o de la caja) queda a `clearance` del
            # lado del lote, que es el borde de la zapata.
            qx, qy = [q[0] for q in lote], [q[1] for q in lote]
            for lado in z.get("perimetro", []):
                eje = lado[0].lower()
                if bordes_["edge_" + eje] is not None:
                    continue
                if lado == "X_MIN":
                    h = x - bx / 2 - min(qx)
                elif lado == "X_MAX":
                    h = max(qx) - (x + bx / 2)
                elif lado == "Y_MIN":
                    h = y - by / 2 - min(qy)
                else:
                    h = max(qy) - (y + by / 2)
                bordes_.update({"edge_" + eje: lado[2:], "clearance_" + eje + "_m": L(max(h, 0.0))})
        dims = z.get("dims")
        zapatas.append(dict(
            **({"B_m": L(dims[0]), "L_m": L(dims[1]), "h_m": L(dims[2])} if dims else {}),
            label=z["label"], element_type=tipo, shape="rectangular", bx_m=L(bx), by_m=L(by), x_m=L(x), y_m=L(y),
            **bordes_,
            vertical_bar=barra["vertical_bar"], vertical_bar_hooked=barra["vertical_bar_hooked"],
            tension_punching_declared=traccion or any(proyecto.elemento(m).tension_punching_declared for m in z["miembros"]),
            beam_takes_flexure=not z["pieza"], load_cases=propios, inner_elements=interiores, **ganchos,
        ))
    viga = _viga(plant, u, declarada)
    vigas = [dict(label=v["label"], a=v["a"], b=v["b"], rigid=v.get("rigid", True), a_x_m=L(v["joint_a"][0]),
                  a_y_m=L(v["joint_a"][1]), b_x_m=L(v["joint_b"][0]), b_y_m=L(v["joint_b"][1]),
                  **({"beam": {**viga, "b_m": L(v["seccion"][0]), "h_m": L(v["seccion"][1]), "d_m": L(v["seccion"][2])}}
                     if v.get("seccion") else {})) for v in sis["vigas"]]
    extras = []
    for c in sis["cargas"]:
        e = proyecto.elemento(c["label"])
        extras.append(dict(label=c["label"], x_m=e.x_m, y_m=e.y_m, kind=c["kind"], load_cases=casos(c["label"]),
                           **({"footing": c["footing"]} if c.get("footing") else {"beam": c["beam"]})))
    extras += principal_como_carga
    busqueda = dict(BUSQUEDA)
    for k in _LONGITUDES_BUSQUEDA:
        busqueda[k] = L(busqueda[k])
    busqueda.update(plant.get("search") or {})
    salida = dict(
        project_name=proyecto.nombre, combination_set="E060_E030", label="Sistema " + "+".join(z["label"] for z in sis["zapatas"])[:60],
        footings=zapatas, beams=vigas, extra_loads=extras, beam=viga,
        materials=proyecto.materiales.model_dump(mode="json", exclude_unset=True),
        soil=proyecto.terreno.suelo.model_dump(mode="json", exclude_unset=True),
        units=proyecto.unidades.model_dump(mode="json"),
        top_cover=plant.get("top_cover") or {"explicit_mm": RECUBRIMIENTO_SUPERIOR_MM}, search=busqueda,
    )
    if plant.get("factored_uplift_declared") or base.get("despegue_en_resistencia"):
        salida["uplift_rejection"] = "SERVICIO"
    # Fase 15 (AC-3): el sistema sismorresistente de cada dirección, dato del proyecto; sin él, NO VERIFICADO.
    # Solución A (2026-11-24): si la fusión AC-7 colapsaría el sistema, sus vigas cortas no pueden ser elementos de §21.4
    # ni de §21.5; el sistema se evalúa sin esa exigencia, que queda NO VERIFICADA como sin declarar.
    for eje in ("x", "y"):
        if getattr(proyecto.terreno, "sistema_" + eje, None) and not base.get(SIN_EXIGENCIA_SISMICA):
            salida["lateral_system_" + eje] = getattr(proyecto.terreno, "sistema_" + eje)
    if lote:
        xs, ys = [p[0] for p in lote], [p[1] for p in lote]
        salida.update(lot_x_min_m=L(min(xs)), lot_x_max_m=L(max(xs)), lot_y_min_m=L(min(ys)), lot_y_max_m=L(max(ys)))
    return {**salida, "sistema": copy.deepcopy(sis), "plantilla": copy.deepcopy(plant),
            **({"despegue_en_resistencia": True} if base.get("despegue_en_resistencia") else {}),
            **({SIN_EXIGENCIA_SISMICA: True} if base.get(SIN_EXIGENCIA_SISMICA) else {})}


def _viga(plant: dict, u: str, declarada: bool) -> dict:
    v = dict(plant.get("beam") or {})
    if "b_m" not in v or "h_m" not in v:
        v.update(b_m=from_si(VIGA_INICIAL["b_m"], "length", u), h_m=from_si(VIGA_INICIAL["h_m"], "length", u))
    if "d_m" not in v:
        from engine.beam.beam_depth_search import effective_depth_m

        h = to_si(v["h_m"], "length", u)
        v["d_m"] = from_si(effective_depth_m(h, RECUBRIMIENTO_VIGA_M, ESTRIBO_M, BARRA_VIGA_MM), "length", u)
    v.setdefault("support_mode", "SIN_APOYO")
    if "self_weight_mode" not in v:
        v.update(self_weight_mode="EXPLICITO", soffit_above_base_m=0.0)
    v["stiffness_declaration"] = "DECLARADA_POR_PROYECTISTA" if declarada else v.get("stiffness_declaration", "NO_EVALUADA")
    return v


CAMPOS_DE_PLANTA = ("sistema", "plantilla", "despegue_en_resistencia", "vigas_cortas_sin_exigencia_sismica")
MARCA_MURO_PRINCIPAL = " (muro)"   # la carga del muro principal de un núcleo, sobre su propia zapata
MARCA_COLUMNA_PRINCIPAL = " (columna)"   # ídem, cuando la zapata fundida (AC-7) es la de una columna
VANO_MINIMO_EN_PERALTES = 4.0      # E.060 §21.5.1.2: ℓn ≥ 4h; AC-7 lo aplica también en §21.4 (decisión del proyectista)
MAX_FUSIONES = 4                   # rondas de fusión por sistema (tope de la propuesta)


def vigas_cortas(proyecto, respuesta: dict | None) -> list[tuple[str, str, str]]:
    """(zapata, zapata, motivo) de las vigas RÍGIDAS con vano libre menor que 4h en una dirección donde el sistema
    declarado remite a §21.4 o §21.5 (AC-7, 2026-11-20). Sin respuesta o sin sistema declarado, ninguna."""
    from engine.beam.beam_detailing import SYSTEM_SECTION

    if not respuesta:
        return []
    salida = []
    for v in respuesta.get("beams", []):
        sistema = getattr(proyecto.terreno, "sistema_" + v["axis"].lower(), None)
        if not v.get("rigid", True) or not sistema or SYSTEM_SECTION.get(sistema) is None:
            continue
        if v["free_span_m"] < VANO_MINIMO_EN_PERALTES * v["h_m"] - 1e-9:
            salida.append((v["a"], v["b"], f"{v['label']}: ℓn = {v['free_span_m']:.2f} m < 4h = "
                                            f"{VANO_MINIMO_EN_PERALTES * v['h_m']:.2f} m ({SYSTEM_SECTION[sistema]})"))
    return salida


def fundir(proyecto, base: dict, pares: list[tuple[str, str, str]]) -> dict:
    """La base con cada par de zapatas fundido en una zapata combinada, como el núcleo: su caja envuelve las secciones de
    lo que contenía, su elemento principal llega como carga sobre ella y lo demás también, cada uno en su posición; los
    elementos de dentro se verifican entre sí (TBD-C18). La viga entre ellas desaparece; las que salían de ellas salen
    de la zapata fundida (entre dos zapatas, una sola viga). AC-7, decisión del proyectista (2026-11-20)."""
    u = proyecto.unidades.length
    nueva = copy.deepcopy(base)
    sis = nueva["sistema"]
    por = {z["label"]: z for z in sis["zapatas"]}
    jefe = {k: k for k in por}

    def cabeza(k):
        while jefe[k] != k:
            k = jefe[k]
        return k

    for a, b, _ in pares:
        ra, rb = sorted((cabeza(a), cabeza(b)))
        if ra != rb:
            jefe[rb] = ra
    grupos: dict[str, list[str]] = {}
    for k in por:
        grupos.setdefault(cabeza(k), []).append(k)

    def interior_de(z):
        if z.get("interior"):
            return [list(i) for i in z["interior"]]
        e = proyecto.elemento(z["label"])
        if z["pieza"]:
            d = _dims(e, u)
            x, y = to_si(e.x_m, "length", u), to_si(e.y_m, "length", u)
            cols = [proyecto.elemento(m) for m in z["miembros"] if m != z["label"]]
            eje = "Y" if d[1] >= d[0] else "X"
            medio = max((abs(to_si(c.y_m if eje == "Y" else c.x_m, "length", u) - (y if eje == "Y" else x))
                         + _dims(c, u)[1 if eje == "Y" else 0] / 2) for c in cols)
            return [[z["label"], x, y, d[0] if eje == "Y" else 2 * medio, 2 * medio if eje == "Y" else d[1]]]
        d = _dims(e, u)
        return [[z["label"], to_si(e.x_m, "length", u), to_si(e.y_m, "length", u), d[0], d[1]]]

    zapatas, cargas = [], [dict(c) for c in sis["cargas"]]
    for k, etiquetas in grupos.items():
        if len(etiquetas) == 1:
            zapatas.append(por[k])
            continue
        interior = [i for et in sorted(etiquetas) for i in interior_de(por[et])]
        x0 = min(i[1] - i[3] / 2 for i in interior)
        x1 = max(i[1] + i[3] / 2 for i in interior)
        y0 = min(i[2] - i[4] / 2 for i in interior)
        y1 = max(i[2] + i[4] / 2 for i in interior)
        miembros_ = sorted({m for et in etiquetas for m in por[et]["miembros"]})
        previos = [n for et in etiquetas for n in (por[et].get("nucleo") or [et])]
        for et in etiquetas:
            if et != k:
                # Su elemento principal pasa a ser una carga sobre la zapata fundida, en su posición.
                cargas.append(dict(label=et, footing=k, kind="PUNTUAL"))
        zapatas.append(dict(label=k, miembros=miembros_, pieza=True, nucleo=previos, caja=[(x0 + x1) / 2, (y0 + y1) / 2,
                                                                                          x1 - x0, y1 - y0],
                            interior=interior,
                            fusion=[m for et in etiquetas for m in por[et].get("fusion", [])]
                            + [m for a, b, m in pares if cabeza(a) == k],
                            **({"perimetro": sorted({l for et in etiquetas for l in por[et].get("perimetro", [])})}
                               if any(por[et].get("perimetro") for et in etiquetas) else {})))
    vigas, vistos = [], set()
    for v in sis["vigas"]:
        a, b = cabeza(v["a"]), cabeza(v["b"])
        if a == b:
            # La viga queda dentro de la zapata fundida: lo que cargaba pasa a la zapata.
            for c in cargas:
                if c.get("beam") == v["label"]:
                    c.pop("beam")
                    c["footing"] = a
            continue
        par = frozenset((a, b))
        if par in vistos:
            for c in cargas:
                if c.get("beam") == v["label"]:
                    c.pop("beam")
                    c["footing"] = a
            continue
        vistos.add(par)
        vigas.append(dict(v, a=a, b=b))
    for c in cargas:
        if c.get("footing"):
            c["footing"] = cabeza(c["footing"])
    sis.update(zapatas=zapatas, vigas=vigas, cargas=cargas)
    return nueva


SIN_EXIGENCIA_SISMICA = "vigas_cortas_sin_exigencia_sismica"  # marca de la base (solución A, 2026-11-24)

PLATEA_MOTIVO = (
    "El sistema quedaría con una sola zapata y sin vigas: la fusión de vigas cortas (AC-7) une todas las zapatas. "
    "Eso es una losa de cimentación (platea), que el programa todavía no modela."
)


def colapsa(base: dict) -> bool:
    """¿La base deja el sistema con menos de dos zapatas o sin vigas? (lo que el motor del grupo no puede resolver)."""
    sis = base.get("sistema") or {}
    return len(sis.get("zapatas") or []) < 2 or not (sis.get("vigas") or [])


def _area_poligono(puntos) -> float:
    return abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(puntos, puntos[1:] + puntos[:1]))) / 2.0


def traza_platea(proyecto, fila: dict | None, cortas: list[tuple[str, str, str]], clave: str) -> CalculationTraceEntry:
    """Solución A (decisión del proyectista, 2026-11-24): la fusión AC-7 uniría todo el sistema en una sola zapata. No se
    funde; se entrega el sistema con sus vigas y esta entrada NO VERIFICADA nombra las vigas cortas y cuánto del lote
    cubren las zapatas, porque la solución que corresponde es probablemente una platea."""
    lote = lote_si(proyecto)
    area_lote = _area_poligono(lote) if lote else None
    area_zap = sum(z["B_m"] * z["L_m"] for z in (fila or {}).get("footings", []) if z.get("B_m") and z.get("L_m"))
    cobertura = (f"las zapatas cubren {area_zap:.1f} m² de {area_lote:.1f} m² del lote "
                 f"({100 * area_zap / area_lote:.0f} %)" if area_lote and area_zap else
                 "no se pudo medir qué parte del lote cubren las zapatas")
    return CalculationTraceEntry(
        id=f"{clave}.ac7_platea", scope="proyecto",
        description="Vigas cortas (AC-7) sin fundir: el sistema funcionaría como una losa de cimentación",
        equation_symbolic="ℓn < 4h en todas las vigas que unirían las zapatas → una sola zapata (platea)",
        equation_substituted=f"{len(cortas)} vigas cortas; {cobertura}. " + "; ".join(m for _, _, m in cortas)[:900],
        result_value=float(len(cortas)), result_unit="vigas cortas",
        hypotheses=[
            "Decisión del proyectista (2026-11-24, solución A): si la fusión AC-7 dejaría el sistema en una sola zapata, "
            "no se funde. Se entrega el sistema de zapatas y vigas, y las vigas cortas quedan NO VERIFICADAS: con "
            "ℓn < 4h no pueden ser elementos de §21.4 ni de §21.5 (E.060 §21.12.3.3, AC-7).",
            "Con las zapatas casi tocándose, la cimentación trabaja como una losa: la solución que corresponde es "
            "probablemente una platea, que el programa todavía no modela (solución B, pendiente de decisión).",
        ],
        code_name="E.060", code_reference="§21.12.3.3; §21.5.1.2 (AC-7)",
        status=CheckStatus.NOT_VERIFIED,
    )


def peticion_del_motor(peticion: dict) -> dict:
    """La petición sin los campos que son de la planta (la topología y las declaraciones de la plantilla)."""
    return {k: v for k, v in peticion.items() if k not in CAMPOS_DE_PLANTA}


def fijar_geometria(peticion: dict, fila: dict) -> dict:
    """La petición con la geometría que halló la búsqueda guardada en su sistema (SI): las dimensiones de cada zapata
    y la sección de cada viga. Con ella, evaluar el grupo otra vez es VERIFICAR esa geometría, no volver a buscarla:
    el mismo resultado cada vez, y en un instante. Para buscar de nuevo, se propone otra vez."""
    salida = copy.deepcopy(peticion)
    dims = {z["label"]: [z["B_m"], z["L_m"], z["h_m"]] for z in fila["footings"]}
    d_de = {v["label"]: v for v in fila["beams"]}
    comun = salida["beam"]
    for z in salida["sistema"]["zapatas"]:
        z["dims"] = dims[z["label"]]
    for v in salida["sistema"]["vigas"]:
        b = d_de[v["label"]]
        # d acompaña a h con el mismo descuento que la sección de partida (recubrimiento, estribo y media barra).
        v["seccion"] = [b["b_m"], b["h_m"], b["h_m"] - (RECUBRIMIENTO_VIGA_M + ESTRIBO_M + BARRA_VIGA_MM / 2000.0)
                        if "d_m" not in (salida.get("plantilla") or {}).get("beam", {}) else
                        b["h_m"] - (to_si(comun["h_m"], "length", salida["units"]["length"])
                                    - to_si(comun["d_m"], "length", salida["units"]["length"]))]
    return salida


def trazas(proyecto, base: dict, clave: str) -> list[CalculationTraceEntry]:
    """Los supuestos que la propuesta puso por el proyectista, cada uno a la vista."""
    plant = base.get("plantilla") or {}
    confirmados = bool(plant.get("supuestos_confirmados"))
    estado = CheckStatus.INFO if confirmados else CheckStatus.NOT_VERIFIED
    nota = ("Confirmado por el proyectista en la plantilla del sistema." if confirmados
            else "Supuesto de la propuesta: confírmelo o declare su valor para que deje de contar como pendiente.")
    sup = []
    viga = plant.get("beam") or {}
    if "b_m" not in viga:
        sup.append(("viga", "sección de viga de partida 0,25 × 0,50 m; la búsqueda del motor la hace crecer si no cumple",
                    CheckStatus.INFO))
    if "support_mode" not in viga:
        sup.append(("apoyo", "viga SIN_APOYO: no se cuenta la reacción del suelo bajo la viga; exige el detalle "
                             "constructivo que lo permita", estado))
    if "self_weight_mode" not in viga:
        sup.append(("peso", "peso propio de las vigas EXPLÍCITO, con su fondo en la base común de las zapatas", CheckStatus.INFO))
    if not plant.get("hooks"):
        sup.append(("ganchos", "ganchos de 90° en las parrillas inferior y superior de todas las zapatas", estado))
    if not plant.get("top_cover"):
        sup.append(("recubrimiento", f"recubrimiento de la cara superior {RECUBRIMIENTO_SUPERIOR_MM:g} mm (E.060 §7.7.1 b)", estado))
    if base.get("despegue_en_resistencia") or plant.get("factored_uplift_declared"):
        declarado = bool(plant.get("factored_uplift_declared"))
        sup.append(("despegue", "E10: contacto total exigido en las combinaciones de SERVICIO; en las de RESISTENCIA se admite el "
                    "despegue parcial de una zapata, resuelto con su campo de diseño unilateral y su acero superior, como "
                    "en la zapata aislada. Con el criterio estricto (ninguna zapata despega en ninguna combinación) la "
                    "búsqueda no halló geometría. " + ("Declarado por el proyectista." if declarado else
                    "Es una decisión del proyectista: declárela en la plantilla del sistema o revise la propuesta."),
                    CheckStatus.INFO if declarado else CheckStatus.NOT_VERIFIED))
    nucleos = [CalculationTraceEntry(
        id=f"planta.grupo_zapatas.fusion_{z['label']}", scope=clave,
        description=f"Zapata combinada {z['label']}: fusión de {', '.join(z['nucleo'])} por vigas cortas (AC-7)",
        equation_symbolic="viga rígida con ℓn < 4h en dirección de §21.4 o §21.5 → las dos zapatas se funden",
        equation_substituted="; ".join(z["fusion"]), result_value=0.0, result_unit="—", status=CheckStatus.INFO,
        hypotheses=["Decisión del proyectista AC-7 (2026-11-20): E.060 §21.5.1.2 exige ℓn ≥ 4h a las vigas de pórticos y "
                    "duales; con la viga tan corta, las zapatas casi se tocan y se funden en una combinada en vez de "
                    "unirse por una viga que no cumpliría. En §21.4 se aplica igual por decisión del proyectista.",
                    "Cada elemento llega a la zapata en su posición real; los planos entre ellos se verifican "
                    "(TBD-C18, entradas `inner_*`)."],
        code_name="N/A (regla de la propuesta)", code_reference="E.060 §21.5.1.2; " + REFERENCIA)
        for z in (base.get("sistema") or {}).get("zapatas", []) if z.get("fusion")] + [CalculationTraceEntry(
        id=f"planta.grupo_zapatas.nucleo_{z['label']}", scope=clave,
        description=f"Núcleo {z['label']}: una zapata combinada bajo los muros {', '.join(z['nucleo'])}",
        equation_symbolic="decisión A: dos zapatas bajo muro unidas por dos pares de columnas → una sola zapata",
        equation_substituted=f"zapata combinada bajo {', '.join(z['miembros'])}; elementos interiores: "
                             f"{', '.join(p[0] for p in z.get('interior', []))}",
        result_value=0.0, result_unit="—", status=CheckStatus.INFO,
        hypotheses=["Decisión A del proyectista (2026-11-17): el núcleo lleva una sola zapata combinada bajo sus muros y "
                    "columnas. Regla del programa para reconocerlo, no norma.",
                    "Hacia afuera, la zapata se diseña con la caja de muros y columnas como sección. Entre los muros, el "
                    "motor verifica los planos interiores (E.060 §15.4.1: flexión inferior y superior y cortante) y el "
                    "punzonamiento de cada muro con sus columnas (entradas `inner_*` de la traza del motor, TBD-C18).",
                    "Cada carga entra en su posición real: la zapata no lleva carga propia y su muro principal llega como "
                    "carga sobre ella."],
        code_name="N/A (regla de la propuesta)", code_reference=REFERENCIA) for z in (base.get("sistema") or {}).get("zapatas", [])
        if z.get("nucleo") and not z.get("fusion")]
    sis = base.get("sistema") or {}
    exteriores = [z for z in sis.get("zapatas", []) if z.get("perimetro")]
    if exteriores:
        al_lote = bool(sis.get("al_lote"))
        nucleos.append(CalculationTraceEntry(
            id="planta.grupo_zapatas.fila_exterior", scope=clave,
            description="Fila exterior del edificio sin tocar el lote: vigas de R-L y posición de sus zapatas",
            equation_symbolic="columna de la fila exterior → viga hacia la fila siguiente; zapata centrada o al ras del "
                              "lote: la de menor volumen",
            equation_substituted=", ".join(f"{z['label']} ({', '.join(z['perimetro'])})" for z in exteriores)
                                 + (": al ras del lote, con la columna retirada" if al_lote else ": centradas en su columna"),
            result_value=0.0, result_unit="—", status=CheckStatus.INFO,
            hypotheses=["Decisión del proyectista (2026-11-19): la columna de la fila exterior del edificio lleva la viga "
                        "de R-L aunque el lote se haya ampliado y ya no la toque; esa viga también ata la fila a la "
                        "parrilla. Regla del programa, no norma.",
                        "Se evalúan las dos posiciones de su zapata —centrada en la columna y al ras del lote con la "
                        "columna retirada— y queda la de menor volumen de concreto (criterio único de orden). Esta "
                        "alternativa es la " + ("del ras del lote." if al_lote else "centrada.")],
            code_name="N/A (regla de la propuesta)", code_reference=REFERENCIA))
    return nucleos + [CalculationTraceEntry(
        id=f"planta.grupo_zapatas.supuesto_{k}", scope=clave, description=f"SUPUESTO · {k}",
        equation_symbolic="valor adoptado por la propuesta cuando el proyecto no lo declara",
        equation_substituted=texto, result_value=0.0, result_unit="—", status=e,
        hypotheses=["Autorizado por el proyectista: la propuesta puede asumir valores, rotulados como supuestos.",
                    texto[0].upper() + texto[1:] + ". " + nota],
        code_name="N/A (supuesto de la propuesta)", code_reference=REFERENCIA) for k, texto, e in sup]


def huellas(peticion, fila: dict):
    """Zapatas y vigas de la respuesta del motor (SI), como huellas de planta."""
    from planta import geometria
    from planta.huellas import Huella

    salida = [Huella("zapata_" + f["label"], geometria.rectangulo(f["center_x_m"], f["center_y_m"], f["B_m"], f["L_m"]))
              for f in fila["footings"]]
    for v in fila["beams"]:
        largo = abs(v["end_x_m"] - v["start_x_m"]) + abs(v["end_y_m"] - v["start_y_m"])
        if largo <= 1e-9:
            continue
        cx, cy = (v["start_x_m"] + v["end_x_m"]) / 2, (v["start_y_m"] + v["end_y_m"]) / 2
        dx, dy = (largo, v["b_m"]) if v["axis"] == "X" else (v["b_m"], largo)
        salida.append(Huella("viga_" + v["label"], geometria.rectangulo(cx, cy, dx, dy)))
    return salida
