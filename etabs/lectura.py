"""El objeto intermedio de C1: reacciones por apoyo y por caso (DI-7).

Común a las dos vías (API de ETABS 22 y tablas exportadas): las dos producen una
`LecturaEtabs`, y todo lo que viene después —asignación a elementos, correspondencia de
casos, vista previa— trabaja sobre ella sin saber de dónde salió.

Todo en SI: kN, kN·m y m. La vía de la API fija las unidades del modelo en kN-m antes de
leer (`SetPresentUnits`), de modo que no hay factor de conversión en esta capa.

Lo que se guarda es la REACCIÓN tal como la da ETABS (ejes globales, sobre la estructura).
La carga sobre la zapata la da `etabs.conversion.reaccion_a_carga`, que es la única que
convierte, y solo si `etabs.conversion.confirmada` lo permite para esa versión.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from etabs.conversion import CargaZapata, Reaccion, confirmada, reaccion_a_carga
from etabs.elementos import BordeMuro, ColumnaEtabs, GeometriaEtabs


@dataclass(frozen=True)
class Apoyo:
    nombre: str                  # nombre único del punto en ETABS
    x_m: float
    y_m: float
    z_m: float
    restricciones: tuple[bool, bool, bool, bool, bool, bool]   # U1 U2 U3 R1 R2 R3

    @property
    def empotrado(self) -> bool:
        return all(self.restricciones)


@dataclass(frozen=True)
class CasoEtabs:
    nombre: str
    tipo: str          # el que da ETABS: «Linear Static», «Response Spectrum», «Combinación»…
    patron_tipo: str | None = None   # Dead, Live, Quake… si el caso sale de un patrón homónimo
    # Combinación: sus componentes (caso o combinación, factor) y su tipo de combinación de ETABS
    # (0 = suma lineal, 1 = envolvente, 2 = suma absoluta, 3 = SRSS…).
    componentes: tuple[tuple[str, float], ...] = ()
    tipo_combinacion: int | None = None
    # Número de modo de cada componente, en el mismo orden que `componentes`.
    # GetCaseList no lo entrega; GetCaseList_1 sí. Vacío en lecturas antiguas.
    modos_componentes: tuple[int, ...] = ()


@dataclass(frozen=True)
class ValorReaccion:
    """Una fila de reacción. `paso` es «» en un caso estático, y «Max»/«Min» en un espectro
    o una envolvente: ETABS entrega valores SIN SIGNO NI SIMULTANEIDAD en esos casos (DI-9)."""

    paso: str
    reaccion: Reaccion


@dataclass
class LecturaEtabs:
    version_etabs: str
    archivo: str
    via: str                                  # "api22" | "tablas"
    apoyos: list[Apoyo] = field(default_factory=list)
    casos: list[CasoEtabs] = field(default_factory=list)
    # (apoyo, caso) → filas de reacción
    reacciones: dict[tuple[str, str], list[ValorReaccion]] = field(default_factory=dict)
    avisos: list[str] = field(default_factory=list)
    # Reacción en la base que calcula ETABS (tabla «Base Reactions»), y casos contrastados.
    base_etabs: list[dict] = field(default_factory=list)
    base_comprobada: list[str] = field(default_factory=list)
    # Columnas y bordes de muro en la base (importación de elementos, `etabs/elementos.py`).
    geometria: "GeometriaEtabs | None" = None

    def carga(self, apoyo: str, caso: str) -> list[tuple[str, CargaZapata]]:
        """La carga sobre la zapata de un apoyo y un caso. Solo con la conversión confirmada."""
        ok, motivo = confirmada(self.version_etabs.split(".")[0])
        if not ok:
            raise PermissionError(motivo)
        return [(v.paso, reaccion_a_carga(v.reaccion)) for v in self.reacciones.get((apoyo, caso), [])]

    def resumen(self) -> dict:
        return {
            "version_etabs": self.version_etabs, "archivo": self.archivo, "via": self.via,
            "apoyos": len(self.apoyos), "empotrados": sum(a.empotrado for a in self.apoyos),
            "casos": [(c.nombre, c.tipo) for c in self.casos], "avisos": self.avisos,
        }


TOLERANCIA_BASE = 1e-4   # relativa a la mayor componente de la reacción en la base; redondeo de ETABS


def contrastar_base(lectura: LecturaEtabs, casos: list[str]) -> None:
    """Conservación: la suma de las reacciones leídas, con su momento respecto del punto de
    referencia de ETABS, tiene que dar la reacción en la base que ETABS calcula por su cuenta.

    Contrasta a la vez que no falte ningún apoyo, sus coordenadas y los signos de los
    momentos. Solo en casos de un valor: en un espectro o una envolvente las sumas de máximos
    no son el máximo de la suma. Lo que no se pudo contrastar se dice en `avisos`."""
    por_nombre = {a.nombre: a for a in lectura.apoyos}
    lectura.base_comprobada = []
    for fila in lectura.base_etabs:
        caso = fila.get("OutputCase")
        if caso not in casos or (fila.get("StepType") or "Single Value") != "Single Value":
            continue
        x0, y0, z0 = (float(fila[k]) for k in ("X", "Y", "Z"))
        suma = dict.fromkeys(("FX", "FY", "FZ", "MX", "MY", "MZ"), 0.0)
        for (nombre, c), filas in lectura.reacciones.items():
            if c != caso:
                continue
            a = por_nombre[nombre]
            dx, dy, dz = a.x_m - x0, a.y_m - y0, a.z_m - z0
            for v in filas:
                r = v.reaccion
                suma["FX"] += r.F1
                suma["FY"] += r.F2
                suma["FZ"] += r.F3
                suma["MX"] += r.M1 + dy * r.F3 - dz * r.F2
                suma["MY"] += r.M2 + dz * r.F1 - dx * r.F3
                suma["MZ"] += r.M3 + dx * r.F2 - dy * r.F1
        escala = max(1.0, *(abs(float(fila[k])) for k in suma))
        for k, valor in suma.items():
            base = float(fila[k])
            if abs(base - valor) > TOLERANCIA_BASE * escala:
                lectura.avisos.append(f"{caso}: Σ{k} de los apoyos = {valor:.3f} y la base de ETABS da {base:.3f}.")
        lectura.base_comprobada.append(caso)
    estaticos = [c.nombre for c in lectura.casos if c.nombre in casos and c.tipo == "Linear Static"]
    sin = sorted(set(estaticos) - set(lectura.base_comprobada))
    if sin:
        lectura.avisos.append(f"No se pudo contrastar con la reacción en la base: {sin}.")


def a_json(lectura: LecturaEtabs) -> dict:
    """Serialización completa (para guardar una lectura y repetir pruebas sin ETABS)."""
    from dataclasses import asdict

    return {
        "version_etabs": lectura.version_etabs, "archivo": lectura.archivo, "via": lectura.via,
        "apoyos": [asdict(a) for a in lectura.apoyos],
        "casos": [asdict(c) for c in lectura.casos],
        "reacciones": [{"apoyo": a, "caso": c, "paso": v.paso, **asdict(v.reaccion)}
                       for (a, c), vs in lectura.reacciones.items() for v in vs],
        "avisos": lectura.avisos, "base_etabs": lectura.base_etabs, "base_comprobada": lectura.base_comprobada,
        "geometria": None if lectura.geometria is None else {
            "columnas": [asdict(c) for c in lectura.geometria.columnas],
            "bordes": [asdict(b) for b in lectura.geometria.bordes]},
    }


def desde_json(datos: dict) -> LecturaEtabs:
    lectura = LecturaEtabs(datos["version_etabs"], datos["archivo"], datos["via"],
                           apoyos=[Apoyo(**{**a, "restricciones": tuple(a["restricciones"])}) for a in datos["apoyos"]],
                           casos=[CasoEtabs(**{**c, "componentes": tuple(tuple(x) for x in c.get("componentes", ())),
                                               "modos_componentes": tuple(c.get("modos_componentes", ()))})
                                  for c in datos["casos"]],
                           avisos=list(datos["avisos"]), base_etabs=list(datos["base_etabs"]),
                           base_comprobada=list(datos["base_comprobada"]))
    g = datos.get("geometria")
    if g is not None:
        lectura.geometria = GeometriaEtabs(
            columnas=[ColumnaEtabs(**{**c, "matriz": tuple(c["matriz"])}) for c in g["columnas"]],
            bordes=[BordeMuro(**{**b, "a": tuple(b["a"]), "b": tuple(b["b"])}) for b in g["bordes"]])
    for f in datos["reacciones"]:
        r = Reaccion(*(f[k] for k in ("F1", "F2", "F3", "M1", "M2", "M3")))
        lectura.reacciones.setdefault((f["apoyo"], f["caso"]), []).append(ValorReaccion(f["paso"], r))
    return lectura
