"""Correspondencia de casos de ETABS con CM, CV, SX y SY (DI-9).

LA DECLARA EL PROYECTISTA. `proponer` solo sugiere, con el motivo de cada sugerencia, y
dice cuándo hay varias candidatas en vez de elegir una a ciegas. `validar` comprueba lo
declarado contra el modelo leído:
- que cada nombre exista;
- que sea una carga SIN FACTORIZAR: un caso, o una combinación de suma lineal cuyos
  componentes lleven factor 1. Una combinación factorizada (1,4 CM + 1,7 CV) ya es una
  combinación de diseño, y el motor no factoriza una carga ya combinada (CLAUDE.md §9);
- que ninguna fuente base se cuente dos veces: en un caso modal la identidad incluye
  el modo. Dos modos distintos de «Modal» son fuentes distintas;
- que no haya envolventes, espectros ni sumas no lineales. ETABS los entrega como máximos
  SIN SIGNO de cada componente por separado, y tomarlos juntos como ±S no cubre todas las
  combinaciones de signo. Es una decisión pendiente (DI-9); en esta versión se rechazan.

Los sismos SX y SY entran a nivel de RESISTENCIA (DI-9): son las fuerzas del análisis de
E.030, y el programa forma ±S y reduce al 80 % para el suelo (CLAUDE.md §9).
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from etabs.conversion import CargaZapata, Reaccion, reaccion_a_carga
from etabs.lectura import LecturaEtabs

TIPOS = ("CM", "CV", "SX", "SY")
SUMA_LINEAL = 0


class Correspondencia(BaseModel):
    model_config = ConfigDict(extra="forbid")

    CM: list[str] = Field(min_length=1, description="Casos o combinaciones de ETABS que forman la carga muerta")
    CV: list[str] = Field(default_factory=list)
    SX: list[str] = Field(default_factory=list, description="Sismo en X, a nivel de RESISTENCIA")
    SY: list[str] = Field(default_factory=list, description="Sismo en Y, a nivel de RESISTENCIA")
    declarada_por: str = "proyectista"
    confirmada_en: datetime | None = None


def _caso(lectura: LecturaEtabs, nombre: str):
    for c in lectura.casos:
        if c.nombre == nombre:
            return c
    return None


def fuentes_base(lectura: LecturaEtabs, nombre: str, factor: float = 1.0,
                 _ruta=(), modo: int | None = None) -> list[tuple[str, int | None, float]]:
    """Fuentes con identidad (caso, modo), sin perder selectores de combinaciones anidadas."""
    c = _caso(lectura, nombre)
    if c is None:
        raise ValueError(f"«{nombre}» no existe en el modelo de ETABS.")
    if nombre in _ruta:
        raise ValueError(f"La combinación «{nombre}» se contiene a sí misma.")
    if modo is not None and (type(modo) is not int or modo <= 0):
        raise ValueError(f"«{nombre}» tiene un número de modo inválido: {modo}.")
    if not c.componentes:
        if c.tipo.startswith("Modal") and modo is None:
            raise ValueError(
                f"«{nombre}» es un caso modal sin número de modo identificado. "
                "Vuelva a leer el modelo con el lector actualizado y seleccione una combinación "
                "que especifique el modo; no se suman todos los modos."
            )
        if modo is not None and not c.tipo.startswith("Modal"):
            raise ValueError(f"«{nombre}» no es modal, pero tiene un selector de modo.")
        return [(nombre, modo, factor)]
    if modo is not None:
        raise ValueError(f"«{nombre}» es una combinación y no admite un selector de modo propio.")
    if c.modos_componentes and len(c.modos_componentes) != len(c.componentes):
        raise ValueError(f"«{nombre}»: los números de modo no corresponden a sus componentes; vuelva a leer el modelo.")
    if c.tipo_combinacion != SUMA_LINEAL:
        raise ValueError(
            f"«{nombre}» es una envolvente o una suma no lineal: ETABS da máximos sin signo por "
            "componente. Tomarlos como ±S es una decisión pendiente (DI-9); no se admite."
        )
    salida = []
    for i, (sub, f) in enumerate(c.componentes):
        selector = c.modos_componentes[i] if c.modos_componentes else None
        salida += fuentes_base(lectura, sub, factor * f, _ruta + (nombre,),
                               None if selector == 0 else selector)
    return salida


def casos_base(lectura: LecturaEtabs, nombre: str, factor: float = 1.0, _ruta=()) -> list[tuple[str, float]]:
    """Vista por nombre para propuestas de gravedad. La validación conserva el modo."""
    return [(caso, f) for caso, _, f in fuentes_base(lectura, nombre, factor, _ruta)]


def validar(lectura: LecturaEtabs, corr: Correspondencia) -> list[str]:
    errores, vistos = [], {}
    for tipo in TIPOS:
        for nombre in getattr(corr, tipo):
            try:
                base = fuentes_base(lectura, nombre)
            except ValueError as exc:
                errores.append(f"{tipo}: {exc}")
                continue
            for caso, modo, factor in base:
                c = _caso(lectura, caso)
                if c.tipo == "Response Spectrum":
                    errores.append(f"{tipo}: «{caso}» es un espectro de respuesta: máximos sin signo (DI-9, pendiente).")
                if abs(factor - 1.0) > 1e-12:
                    errores.append(f"{tipo}: «{nombre}» lleva «{caso}» con factor {factor:g}: es una combinación "
                                   "factorizada, no una carga sin factorizar (CLAUDE.md §9).")
                identidad = (caso, modo)
                detalle = f" del modo {modo}" if modo is not None else ""
                if identidad in vistos:
                    errores.append(f"{tipo}: el caso «{caso}»{detalle} ya está en {vistos[identidad]}: se contaría dos veces.")
                vistos[identidad] = tipo
            leidos = {c for (_, c) in lectura.reacciones}
            if nombre not in leidos:
                errores.append(f"{tipo}: no se leyeron las reacciones de «{nombre}».")
            elif any(v.paso not in ("", "Single Value") for (a, c), vs in lectura.reacciones.items()
                     if c == nombre for v in vs):
                errores.append(f"{tipo}: «{nombre}» da máximos y mínimos (envolvente): no se admite.")
    return errores


def referencias_modales(lectura: LecturaEtabs, corr: Correspondencia) -> list[str]:
    """Procedencia de modos individuales, sin certificar sus magnitudes como sismo final."""
    return [f"{tipo}: «{nombre}» usa «{caso}», modo {modo}, factor {factor:g}."
            for tipo in TIPOS for nombre in getattr(corr, tipo)
            for caso, modo, factor in fuentes_base(lectura, nombre) if modo is not None]


def cargas_por_tipo(lectura: LecturaEtabs, corr: Correspondencia, apoyo: str) -> dict[str, CargaZapata]:
    """La carga sobre la zapata de un apoyo, por tipo: suma de sus casos declarados."""
    from etabs.conversion import confirmada

    ok, motivo = confirmada(lectura.version_etabs.split(".")[0])
    if not ok:
        raise PermissionError(motivo)
    errores = validar(lectura, corr)
    if errores:
        raise ValueError(" ".join(errores))
    salida = {}
    for tipo in TIPOS:
        nombres = getattr(corr, tipo)
        if not nombres:
            continue
        suma = [0.0] * 6
        for nombre in nombres:
            for v in lectura.reacciones.get((apoyo, nombre), []):
                r = v.reaccion
                for i, x in enumerate((r.F1, r.F2, r.F3, r.M1, r.M2, r.M3)):
                    suma[i] += x
        salida[tipo] = reaccion_a_carga(Reaccion(*suma))
    return salida


# ------------------------------------------------------------------- propuesta


def _cortante_base(lectura: LecturaEtabs, nombre: str) -> tuple[float, float] | None:
    for f in lectura.base_etabs:
        if f.get("OutputCase") == nombre and (f.get("StepType") or "Single Value") == "Single Value":
            return float(f["FX"]), float(f["FY"])
    return None


def proponer(lectura: LecturaEtabs) -> dict:
    """Una propuesta, con motivo y alternativas. No es la correspondencia: la confirma el proyectista."""
    propuesta: dict[str, list[str]] = {t: [] for t in TIPOS}
    motivos: dict[str, str] = {}
    alternativas: dict[str, list[str]] = {t: [] for t in TIPOS}

    def tipos_de(nombre):
        try:
            return {(_caso(lectura, c).patron_tipo) for c, _ in casos_base(lectura, nombre)}
        except ValueError:
            return set()

    gravedad = {"CM": "Dead", "CV": "Live"}
    for tipo, patron in gravedad.items():
        combos = [c.nombre for c in lectura.casos if c.componentes and c.tipo_combinacion == SUMA_LINEAL
                  and tipos_de(c.nombre) == {patron} and all(abs(f - 1) < 1e-12 for _, f in casos_base(lectura, c.nombre))]
        casos = [c.nombre for c in lectura.casos if not c.componentes and c.patron_tipo == patron
                 and c.tipo == "Linear Static"]
        # La combinación que reúne TODOS los casos de ese tipo, si existe; si no, los casos.
        completa = [n for n in combos if sorted(c for c, _ in casos_base(lectura, n)) == sorted(casos)]
        if completa:
            propuesta[tipo] = [completa[0]]
            motivos[tipo] = f"«{completa[0]}» suma, con factor 1, todos los casos de tipo {patron}: {sorted(casos)}."
        elif casos:
            propuesta[tipo] = sorted(casos)
            motivos[tipo] = f"Todos los casos estáticos lineales de tipo {patron}."
        alternativas[tipo] = sorted(set(combos + casos) - set(propuesta[tipo]))

    sismos = [c.nombre for c in lectura.casos if not c.componentes and c.patron_tipo == "Quake" and c.tipo == "Linear Static"]
    for tipo, eje in (("SX", 0), ("SY", 1)):
        candidatos = []
        for n in sismos:
            v = _cortante_base(lectura, n)
            if v and abs(v[eje]) > 10 * abs(v[1 - eje]):
                candidatos.append(n)
        alternativas[tipo] = candidatos
        if len(candidatos) == 1:
            propuesta[tipo] = candidatos
            motivos[tipo] = f"Único caso sísmico estático cuyo cortante basal va en {'X' if eje == 0 else 'Y'}."
        elif candidatos:
            motivos[tipo] = (f"Varios casos sísmicos estáticos van en {'X' if eje == 0 else 'Y'}: {candidatos}. "
                             "Elige el proyectista; el programa no decide.")
    return {"propuesta": propuesta, "motivos": motivos, "alternativas": alternativas,
            "nota": "Propuesta del programa. La correspondencia la confirma el proyectista (DI-9)."}
