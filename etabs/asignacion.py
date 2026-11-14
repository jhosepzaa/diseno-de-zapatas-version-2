"""Apoyos de ETABS → elementos del proyecto, por coordenadas (DI-10), y vista previa (C1).

ASIGNACIÓN
    - Columna: los apoyos a menos de la tolerancia del punto del elemento. Una columna llevada al ras
      del lindero ya no está sobre su nudo: guarda su apoyo en `clave_importacion`
      (`etabs:apoyo:N`, `etabs.elementos`) y casa con ESE apoyo, que se le traslada con M + P·Δ.
    - Placa y placa en L (DI-3): los apoyos dentro de su sección, ampliada en la tolerancia.
    - Tolerancia: la declarada en `criterios.tolerancia_asignacion_etabs_m`, o 0,05 m, criterio
      del PROGRAMA (DI-10, decidido), no de la norma.
    - Lo que no casa se informa —«apoyo sin elemento», «elemento sin apoyo»— y nunca se asigna
      al más cercano. Un apoyo que casa con dos elementos es AMBIGUO y no se asigna a ninguno.

SUMA RESPECTO DEL PUNTO DEL ELEMENTO (una sola fórmula para columnas y placas)
    Cada apoyo i, en (x_i, y_i), lleva su carga sobre la zapata (P_i, Mx_i, My_i, Hx_i, Hy_i),
    ya convertida por `etabs.conversion`. Trasladada al punto del elemento (x_e, y_e):

        P  = Σ P_i              Hx = Σ Hx_i              Hy = Σ Hy_i
        Mx = Σ [Mx_i + P_i·(x_i − x_e)]       My = Σ [My_i + P_i·(y_i − y_e)]

    Mx desplaza la resultante a lo largo de X (ex = Mx/P): una P_i a la derecha del punto la
    desplaza hacia +X. Las H no dan momento porque todos los apoyos están al mismo nivel; si
    no lo están, se avisa y no se asigna (el traslado vertical no está modelado).

VISTA PREVIA
    Por elemento: «nuevo» si no tenía cargas, «actualiza» si las tenía (con las dos versiones),
    «sin apoyo» si nada casa. No cambia el proyecto: `aplicar` lo hace, y solo lo llama la
    aceptación del proyectista (DI-12).
"""

from __future__ import annotations

import copy
import math

from engine.units.unit_registry import from_si, to_si
from etabs.conversion import CargaZapata
from etabs.correspondencia import TIPOS, Correspondencia, cargas_por_tipo, referencias_modales
from etabs.lectura import LecturaEtabs
from planta import geometria

TOLERANCIA_PREDETERMINADA_M = 0.05


def _tol_m(proyecto) -> float:
    t = proyecto.criterios.tolerancia_asignacion_etabs_m
    return TOLERANCIA_PREDETERMINADA_M if t is None else to_si(t, "length", proyecto.unidades.length)


def asignar(proyecto, lectura: LecturaEtabs) -> dict:
    u = proyecto.unidades.length
    tol = _tol_m(proyecto)
    from etabs.elementos import CLAVE_APOYO

    candidatos: dict[str, list[str]] = {a.nombre: [] for a in lectura.apoyos}
    nombres = set(candidatos)
    for e in proyecto.elementos:
        xe, ye = to_si(e.x_m, "length", u), to_si(e.y_m, "length", u)
        huellas = [[(to_si(x, "length", u), to_si(y, "length", u)) for x, y in h] for h in e.huellas()]
        for a in lectura.apoyos:
            if e.tipo in ("columna", "apoyo_sin_seccion") and (e.clave_importacion or "").startswith(CLAVE_APOYO) \
                    and e.clave_importacion[len(CLAVE_APOYO):] in nombres:
                casa = a.nombre == e.clave_importacion[len(CLAVE_APOYO):]
            elif e.tipo in ("columna", "apoyo_sin_seccion"):
                casa = math.hypot(a.x_m - xe, a.y_m - ye) <= tol
            else:
                casa = any(_dentro_ampliado((a.x_m, a.y_m), h, tol) for h in huellas)
            if casa:
                candidatos[a.nombre].append(e.id)
    por_elemento: dict[str, list[str]] = {e.id: [] for e in proyecto.elementos}
    ambiguos = {}
    for apoyo, elementos in candidatos.items():
        if len(elementos) == 1:
            por_elemento[elementos[0]].append(apoyo)
        elif len(elementos) > 1:
            ambiguos[apoyo] = elementos
    return {
        "tolerancia_m": tol,
        "criterio": "Tolerancia de asignación: criterio del programa (DI-10), no de la norma.",
        "por_elemento": {k: sorted(v) for k, v in por_elemento.items() if v},
        "apoyos_sin_elemento": sorted(a for a, e in candidatos.items() if not e),
        "elementos_sin_apoyo": sorted(k for k, v in por_elemento.items() if not v),
        "ambiguos": ambiguos,
    }


def _dentro_ampliado(p, rect, tol) -> bool:
    if geometria.punto_en_poligono(p, rect):
        return True
    n = len(rect)
    for i in range(n):
        a, b = rect[i], rect[(i + 1) % n]
        dx, dy = b[0] - a[0], b[1] - a[1]
        l2 = dx * dx + dy * dy
        t = 0.0 if l2 == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2))
        if math.dist(p, (a[0] + t * dx, a[1] + t * dy)) <= tol:
            return True
    return False


def trasladar(cargas: list[tuple[float, float, CargaZapata]], xe: float, ye: float) -> CargaZapata:
    """Suma de cargas de apoyos (x_i, y_i, carga) en el punto (x_e, y_e). SI."""
    P = sum(c.P_kN for _, _, c in cargas)
    return CargaZapata(
        P_kN=P,
        Mx_kNm=sum(c.Mx_kNm + c.P_kN * (x - xe) for x, _, c in cargas),
        My_kNm=sum(c.My_kNm + c.P_kN * (y - ye) for _, y, c in cargas),
        Hx_kN=sum(c.Hx_kN for _, _, c in cargas),
        Hy_kN=sum(c.Hy_kN for _, _, c in cargas),
        torsion_kNm=0.0,
    )


def vista_previa(proyecto, lectura: LecturaEtabs, corr: Correspondencia) -> dict:
    referencias = referencias_modales(lectura, corr)
    asig = asignar(proyecto, lectura)
    apoyos = {a.nombre: a for a in lectura.apoyos}
    un = proyecto.unidades
    elementos = []
    for e in proyecto.elementos:
        nombres = asig["por_elemento"].get(e.id, [])
        fila = {"elemento": e.id, "tipo": e.tipo, "apoyos": nombres}
        if not nombres:
            fila["estado"] = "sin apoyo"
            elementos.append(fila)
            continue
        niveles = {round(apoyos[n].z_m, 6) for n in nombres}
        if len(niveles) > 1:
            fila["estado"] = "no asignable"
            fila["motivo"] = f"Sus apoyos están a distintos niveles {sorted(niveles)}: el traslado vertical no está modelado."
            elementos.append(fila)
            continue
        xe, ye = to_si(e.x_m, "length", un.length), to_si(e.y_m, "length", un.length)
        nuevas = {}
        for tipo in TIPOS:
            if not getattr(corr, tipo):
                continue
            por_apoyo = [(apoyos[n].x_m, apoyos[n].y_m, cargas_por_tipo(lectura, corr, n)[tipo]) for n in nombres]
            c = trasladar(por_apoyo, xe, ye)
            nuevas[tipo] = {
                "tipo": tipo,
                "P_kN": from_si(c.P_kN, "force", un.force),
                "Mx_kNm": from_si(c.Mx_kNm, "moment", un.moment),
                "My_kNm": from_si(c.My_kNm, "moment", un.moment),
                "Hx_kN": from_si(c.Hx_kN, "force", un.force),
                "Hy_kN": from_si(c.Hy_kN, "force", un.force),
                "origen": "etabs",
                "etabs": {"version": lectura.version_etabs.split(".")[0], "archivo": lectura.archivo,
                          "casos": list(getattr(corr, tipo)), "apoyos": list(nombres)},
            }
            modales_tipo = [r for r in referencias if r.startswith(f"{tipo}:")]
            if modales_tipo:
                nuevas[tipo]["etabs"]["referencias_modales"] = modales_tipo
        actuales = [c.model_dump(mode="json") for c in e.cargas]
        fila["estado"] = "actualiza" if actuales else "nuevo"
        fila["cargas_actuales"] = actuales
        fila["cargas_nuevas"] = list(nuevas.values())
        if e.fuera_de_alcance:
            fila["nota"] = "Placa en L: se leen sus cargas, pero no se diseña (P12-10 a P12-13 pendientes)."
        elif e.tipo == "placa":
            fila["nota"] = "Placa rectangular: cargas sumadas respecto de su punto; alcance P12-1. Barra y gancho los declara el proyectista."
        elementos.append(fila)
    return {
        "elementos": elementos,
        "apoyos_sin_elemento": asig["apoyos_sin_elemento"],
        "elementos_sin_apoyo": asig["elementos_sin_apoyo"],
        "ambiguos": asig["ambiguos"],
        "tolerancia_m": asig["tolerancia_m"],
        "criterio": asig["criterio"],
        "correspondencia": corr.model_dump(mode="json"),
        "hipotesis": [
            "Sismo SX y SY a nivel de RESISTENCIA declarado por el proyectista, con P, Mx y My del "
            "mismo vector firmado leído en ETABS. El lector conserva sus valores y no introduce escalamiento (DI-9).",
            "Cargas en la convención del motor (E.050 art. 28.1), convertidas con la regla confirmada en "
            f"ETABS {lectura.version_etabs} (etabs/conversion.py).",
            *referencias,
            *(["Las fuentes modales seleccionadas son resultados de modos individuales. Su selección no "
               "acredita por sí sola que sean las magnitudes finales del sismo de diseño."] if referencias else []),
        ],
    }


def aplicar(proyecto_json: dict, vista: dict, elementos: list[str] | None = None) -> dict:
    """El proyecto con las cargas de la vista previa. Solo tras la aceptación del proyectista."""
    from planta.unidades import regenerar_peticiones

    salida = copy.deepcopy(proyecto_json)
    elegibles = {f["elemento"]: f for f in vista["elementos"] if f["estado"] in ("nuevo", "actualiza")}
    pedidos = list(elegibles) if elementos is None else elementos
    faltan = sorted(set(pedidos) - set(elegibles))
    if faltan:
        raise ValueError(f"Elementos sin cargas de ETABS en la vista previa: {faltan}.")
    for e in salida["elementos"]:
        if e["id"] in pedidos:
            e["cargas"] = copy.deepcopy(elegibles[e["id"]]["cargas_nuevas"])
    return regenerar_peticiones(salida)
