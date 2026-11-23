"""La petición de un grupo, DERIVADA de sus elementos, del proyecto y del lote (C2).

UNA SOLA FUENTE DE VERDAD (revisión de C0, nota 1)
    Lo que describe a los elementos —sección, posición relativa y cargas por tipo— vive en
    los elementos. Lo que describe al proyecto —suelo, materiales y unidades— vive en el
    proyecto. Los linderos salen del lote. La petición de cada grupo guarda SOLO lo que es
    del grupo: la búsqueda, los ganchos, la viga y las declaraciones de la conectada.

    `partes_derivadas` calcula lo que la petición TIENE que decir sobre los elementos y el
    lote. `diferencias` compara eso con la petición guardada, y el proyecto da 422 si no
    casan: nunca se elige una de las dos en silencio. `peticion_efectiva` escribe las
    partes derivadas sobre la petición del grupo; es la que se manda al motor.

ALCANCE DE ESTA VERSIÓN (no es ingeniería, es geometría que todavía no se resuelve)
    - Los ejes del grupo son los del proyecto. Un grupo girado exige proyectar los momentos
      (DI-10), con su prueba de respuesta conocida: queda para cuando se haga.
    - Una columna girada respecto de esos ejes solo se admite con θ múltiplo de 90°: el
      motor modela columnas alineadas con la zapata.
    - En la conectada las dos columnas tienen que estar sobre una misma recta paralela a X
      o a Y: el motor modela las dos zapatas centradas sobre el eje de la viga.

LINDEROS DESDE EL LOTE (DI-5)
    Rayos desde el CENTRO de cada columna, a lo largo de los ejes del grupo, hasta el
    polígono; la holgura es la distancia del rayo menos la media dimensión de la columna,
    que es lo que `SiteLimits` llama «cara de la columna al lindero». Los rayos solo ACOTAN
    la búsqueda: con un lindero inclinado una esquina de la huella puede salir aunque el
    rayo central quede dentro, y eso lo decide la verificación exacta de contención
    (`planta.verificaciones`). Es heurística de búsqueda, declarada en la traza.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel

from planta import geometria

# Redondeo numérico al comparar números derivados con los guardados (no es una tolerancia
# de proyecto): relativo a la magnitud, con un piso absoluto.
_TOL_REL = 1e-9


class DerivacionImposible(ValueError):
    """El grupo no puede describirse con la petición de su tipología en esta versión."""


@dataclass(frozen=True)
class ColumnaEnEjes:
    id: str
    forma: str
    bx: float            # a lo largo de X del grupo
    by: float            # a lo largo de Y del grupo
    x: float
    y: float
    casos: list[dict] | None   # load_cases de la API, o None si el elemento no tiene cargas
    element_type: str = "COLUMNA"
    vertical_bar: str | None = None
    vertical_bar_hooked: bool | None = None
    tension_punching_declared: bool = False


@dataclass
class Partes:
    """Lo que la petición tiene que decir: rutas → valor. Una ruta es una tupla de claves."""

    valores: dict[tuple, Any] = field(default_factory=dict)
    # Comparaciones RELATIVAS: la petición puede referir posiciones a otra recta (la línea
    # de referencia transversal de la combinada es un dato del grupo).
    relativas: list[tuple[str, list[float]]] = field(default_factory=list)
    notas: list[str] = field(default_factory=list)


def _iguales(a: Any, b: Any) -> bool:
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        return math.isclose(a, b, rel_tol=_TOL_REL, abs_tol=_TOL_REL)
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_iguales(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_iguales(x, y) for x, y in zip(a, b))
    return a == b


# ------------------------------------------------------------------ elementos


def _casos_api(elemento) -> list[dict] | None:
    from planta.modelo import CASO_API_POR_TIPO

    if not elemento.cargas:
        return None
    orden = {"CM": 0, "CV": 1, "SX": 2, "SY": 3}
    casos = []
    for c in sorted(elemento.cargas, key=lambda c: orden[c.tipo]):
        kind, level = CASO_API_POR_TIPO[c.tipo]
        casos.append({"name": c.tipo, "kind": kind, "level": level, "P_kN": c.P_kN,
                      "Mx_kNm": c.Mx_kNm, "My_kNm": c.My_kNm, "Hx_kN": c.Hx_kN, "Hy_kN": c.Hy_kN})
    return casos


def columnas_en_ejes(proyecto, miembros: list[str]) -> list[ColumnaEnEjes]:
    salida = []
    for id_ in miembros:
        e = proyecto.elemento(id_)
        if e.fuera_de_alcance:
            raise DerivacionImposible(f"{id_} es una placa en L: fuera de alcance; P12-10 a P12-13 pendientes.")
        giro = e.theta_deg % 180.0
        if math.isclose(giro, 0.0, abs_tol=1e-9) or math.isclose(giro, 180.0, abs_tol=1e-9):
            bx, by = e.seccion.bx_m, e.seccion.by_m
        elif math.isclose(giro, 90.0, abs_tol=1e-9):
            bx, by = e.seccion.by_m, e.seccion.bx_m
        else:
            raise DerivacionImposible(
                f"La columna {id_} está girada {e.theta_deg}° respecto de los ejes del grupo: el "
                "motor modela columnas alineadas con la zapata (θ múltiplo de 90°)."
            )
        forma = "cuadrada" if e.tipo != 'apoyo_sin_seccion' and math.isclose(bx, by, rel_tol=1e-12) else "rectangular"
        salida.append(ColumnaEnEjes(id_, forma, bx, by, e.x_m, e.y_m, _casos_api(e),
                                   e.tipo_motor,
                                   e.vertical_bar, e.vertical_bar_hooked, e.tension_punching_declared))
    con = [c for c in salida if c.casos is not None]
    if con and len(con) != len(salida):
        sin = [c.id for c in salida if c.casos is None]
        raise DerivacionImposible(f"Los elementos {sin} no tienen cargas por tipo y los demás del grupo sí.")
    if con and len({tuple(k["name"] for k in c.casos) for c in con}) != 1:
        raise DerivacionImposible(
            "Todas las columnas de un grupo deben declarar los mismos tipos de carga (E060_E030): "
            + "; ".join(f"{c.id}: {[k['name'] for k in c.casos]}" for c in con)
        )
    return salida


def _seccion(prefijo: tuple, c: ColumnaEnEjes, partes: Partes) -> None:
    partes.valores[prefijo + ("element_type",)] = c.element_type
    partes.valores[prefijo + ("vertical_bar",)] = c.vertical_bar
    partes.valores[prefijo + ("vertical_bar_hooked",)] = c.vertical_bar_hooked
    partes.valores[prefijo + ("tension_punching_declared",)] = c.tension_punching_declared
    partes.valores[prefijo + ("shape",)] = c.forma
    partes.valores[prefijo + ("bx_m",)] = c.bx
    partes.valores[prefijo + ("by_m",)] = c.by


def _cargas(prefijo: tuple, c: ColumnaEnEjes, partes: Partes) -> None:
    if c.casos is not None:
        partes.valores[prefijo + ("load_cases",)] = c.casos


# ---------------------------------------------------------------------- lote


def _rayo(proyecto, x: float, y: float, dx: float, dy: float) -> float | None:
    if proyecto.terreno.lote is None:
        return None
    return geometria.distancia_por_rayo((x, y), (dx, dy), proyecto.terreno.lote.puntos())


def _semi(c: ColumnaEnEjes, eje: str) -> float:
    return (c.bx if eje == "X" else c.by) / 2.0


def _coord(c: ColumnaEnEjes, eje: str) -> float:
    return c.x if eje == "X" else c.y


def _dir(eje: str, signo: float) -> tuple[float, float]:
    return (signo, 0.0) if eje == "X" else (0.0, signo)


def _holgura_lateral(proyecto, cols: list[ColumnaEnEjes], eje_t: str, signo: float, partes: Partes) -> float | None:
    """Lindero lateral más restrictivo, como holgura desde la cara más saliente (SiteLimits)."""
    lineas = []
    for c in cols:
        d = _rayo(proyecto, c.x, c.y, *_dir(eje_t, signo))
        if d is None:
            return None
        lineas.append(_coord(c, eje_t) + signo * d)
    linea = min(lineas) if signo > 0 else max(lineas)
    cara = max(_coord(c, eje_t) + _semi(c, eje_t) for c in cols) if signo > 0 else \
        min(_coord(c, eje_t) - _semi(c, eje_t) for c in cols)
    holgura = signo * (linea - cara)
    if holgura < 0:
        partes.notas.append(
            "Un lindero lateral inclinado queda, frente a otra columna, por dentro de la cara más "
            "saliente: la holgura lateral se toma 0 y la contención exacta decide."
        )
        holgura = 0.0
    return holgura


def _holgura_frontal(proyecto, c: ColumnaEnEjes, eje: str, signo: float) -> float | None:
    d = _rayo(proyecto, c.x, c.y, *_dir(eje, signo))
    return None if d is None else max(d - _semi(c, eje), 0.0)


# -------------------------------------------------------------- por tipología


def _eje_combinada(peticion: dict) -> str:
    return (peticion.get("search") or {}).get("longitudinal_direction", "X")


def partes_derivadas(proyecto, tipologia: str, miembros: list[str], peticion: dict) -> Partes:
    """Lo que la petición del grupo tiene que decir de sus elementos y del lote."""
    if tipologia == 'doble_lindero':
        from planta.doble_lindero import derivar
        return Partes(valores={():derivar(proyecto,miembros,peticion)})
    if tipologia == 'grupo_zapatas':
        from planta.grupo_zapatas import derivar
        return Partes(valores={(): derivar(proyecto, miembros, peticion)})
    strip = {}
    if tipologia == 'corrida':
        from planta.corrida import columnas
        cols, strip = columnas(proyecto, miembros)
        if not strip and not ((peticion.get('strip') or {}).get('wall_label') and
                              (peticion.get('strip') or {}).get('wall_thickness_m')):
            raise DerivacionImposible('Declare el muro y su espesor; no se supone el espesor del contrato individual.')
    else:
        cols = columnas_en_ejes(proyecto, miembros)
    if tipologia not in ('combinada', 'corrida') and any(c.element_type == 'APOYO_SIN_SECCION' for c in cols):
        raise DerivacionImposible('El apoyo sin sección solo se admite en una combinada (S1 A).')
    partes = Partes()
    hay_cargas = cols[0].casos is not None
    if hay_cargas:
        partes.valores[("combination_set",)] = "E060_E030"
    lote = proyecto.terreno.lote is not None

    if tipologia == "aislada":
        _seccion(("column",), cols[0], partes)
        _cargas((), cols[0], partes)
        return partes

    if tipologia in ("combinada", "corrida"):
        eje = _eje_combinada(peticion)
        if strip:
            eje = strip['eje']
            partes.valores[('search', 'longitudinal_direction')] = eje
            for k, v in strip.items():
                if k != 'eje':
                    partes.valores[('strip', k)] = v
        eje_t = "Y" if eje == "X" else "X"
        s = [_coord(c, eje) for c in cols]
        if any(b < a - _TOL_REL * max(1.0, abs(a)) for a, b in zip(s, s[1:])):
            raise DerivacionImposible(
                f"Los miembros de la combinada van en el orden de su coordenada {eje}: "
                f"{[c.id for c in sorted(cols, key=lambda c: _coord(c, eje))]}."
            )
        for i, c in enumerate(cols):
            pre = ("columns", i)
            partes.valores[pre + ("label",)] = c.id
            _seccion(pre, c, partes)
            partes.valores[pre + ("distance_from_first_m",)] = s[i] - s[0]
            _cargas(pre, c, partes)
        partes.relativas.append(("columns.transverse_offset_m", [_coord(c, eje_t) for c in cols]))
        if lote:
            partes.valores[("site_limits",)] = {
                "start_clearance_m": _holgura_frontal(proyecto, cols[0], eje, -1.0),
                "end_clearance_m": _holgura_frontal(proyecto, cols[-1], eje, +1.0),
                "side_neg_clearance_m": _holgura_lateral(proyecto, cols, eje_t, -1.0, partes),
                "side_pos_clearance_m": _holgura_lateral(proyecto, cols, eje_t, +1.0, partes),
            }
        return partes

    # Conectada: [exterior, interior], sobre una recta paralela a X o a Y.
    ext, inn = cols
    dx, dy = inn.x - ext.x, inn.y - ext.y
    escala = max(1.0, abs(dx), abs(dy))
    if abs(dy) <= _TOL_REL * escala and abs(dx) > 0:
        eje, d = "X", dx
    elif abs(dx) <= _TOL_REL * escala and abs(dy) > 0:
        eje, d = "Y", dy
    else:
        raise DerivacionImposible(
            f"Las columnas {ext.id} y {inn.id} no están sobre una recta paralela a X o a Y: el motor "
            "modela las dos zapatas centradas sobre el eje de la viga."
        )
    eje_t = "Y" if eje == "X" else "X"
    signo = 1.0 if d > 0 else -1.0    # hacia el interior
    for nombre, c in (("exterior", ext), ("interior", inn)):
        partes.valores[(nombre, "label")] = c.id
        _seccion((nombre,), c, partes)
        _cargas((nombre,), c, partes)
    partes.valores[("longitudinal_axis",)] = eje
    partes.valores[("axis_distance_m",)] = abs(d)
    partes.valores[("anchor", "edge")] = f"{eje}_{'MIN' if signo > 0 else 'MAX'}"
    if lote:
        partes.valores[("anchor", "face_clearance_m")] = _holgura_frontal(proyecto, ext, eje, -signo)
        partes.valores[("site_limits",)] = {
            "start_clearance_m": None,
            "end_clearance_m": _holgura_frontal(proyecto, inn, eje, signo),
            "side_neg_clearance_m": _holgura_lateral(proyecto, cols, eje_t, -1.0, partes),
            "side_pos_clearance_m": _holgura_lateral(proyecto, cols, eje_t, +1.0, partes),
        }
    return partes


# ------------------------------------------------------- comparar y escribir


def _leer(modelo: Any, ruta: tuple) -> Any:
    v = modelo
    for k in ruta:
        if isinstance(k, int):
            v = v[k]
        elif isinstance(v, BaseModel):
            v = getattr(v, k)
        else:
            v = v.get(k) if isinstance(v, dict) else None
        if isinstance(v, BaseModel) and k == ruta[-1]:
            v = v.model_dump()
    return v


def _casos_comparables(valor) -> list[dict] | None:
    if valor is None:
        return None
    claves = ("name", "kind", "level", "P_kN", "Mx_kNm", "My_kNm", "Hx_kN", "Hy_kN")
    return [{k: (c.get(k) if isinstance(c, dict) else getattr(c, k)) for k in claves} for c in valor]


def diferencias(proyecto, tipologia: str, miembros: list[str], peticion: dict, validada: BaseModel) -> list[str]:
    """En qué no casa la petición guardada con lo que dicen sus elementos y el lote."""
    if tipologia == 'doble_lindero':
        from planta.doble_lindero import derivar
        try:
            esperado = derivar(proyecto,miembros,peticion)
        except (DerivacionImposible,KeyError) as exc:
            return [str(exc)]
        return [] if _iguales(esperado,peticion) else ['La petición doble no coincide con las líneas, conexiones, cargas, suelo o cruces del proyecto.']
    if tipologia == 'grupo_zapatas':
        from planta.grupo_zapatas import derivar
        try:
            esperado = derivar(proyecto, miembros, peticion)
        except (DerivacionImposible, KeyError) as exc:
            return [str(exc)]
        return [] if _iguales(esperado, peticion) else ['La petición del grupo de zapatas no coincide con sus elementos, cargas, suelo o lote.']
    try:
        partes = partes_derivadas(proyecto, tipologia, miembros, peticion)
    except DerivacionImposible as exc:
        return [str(exc)]
    errores = []
    if tipologia == 'corrida':
        from planta.corrida import columnas
        if len(validada.columns) != len(columnas(proyecto, miembros)[0]):
            errores.append('columns: número de nudos distinto del archivo fuente.')
    for ruta, esperado in partes.valores.items():
        try:
            guardado = _leer(validada, ruta)
        except (IndexError, KeyError, AttributeError):
            guardado = None
        if ruta[-1] == "load_cases":
            guardado, esperado_cmp = _casos_comparables(guardado), _casos_comparables(esperado)
        else:
            esperado_cmp = esperado
        if tipologia == 'corrida' and ruta[0] == 'columns' and ruta[-1] == 'shape' and validada.columns[ruta[1]].element_type == 'APOYO_SIN_SECCION':
            continue  # carga sin sección: el tag de forma del v1 no describe geometría
        # Compatibilidad de archivos anteriores: None conserva la omisión original.
        # La petición regenerada admite el supuesto aprobado, sin heredar otro valor
        # de una plantilla ni permitir contradecir la declaración explícita del elemento.
        if tipologia != 'corrida' and esperado is None and ruta[-1] in ('vertical_bar','vertical_bar_hooked'):
            from planta.barras import efectivos
            i=ruta[1] if ruta[0]=='columns' else 1 if ruta[0]=='interior' else 0
            efectivo=efectivos(proyecto.elemento(miembros[i]))[ruta[-1]]
            if _iguales(guardado,efectivo):
                continue
        if not _iguales(guardado, esperado_cmp):
            errores.append(f"{'.'.join(map(str, ruta))}: la petición dice {guardado!r} y los elementos o el lote {esperado_cmp!r}")
    for nombre, coords in partes.relativas:
        guardados = [c.transverse_offset_m for c in validada.columns]
        if len(guardados) == len(coords) and not all(
            _iguales(g - guardados[0], c - coords[0]) for g, c in zip(guardados, coords)
        ):
            errores.append(f"{nombre}: las posiciones transversales relativas no casan con las de los elementos")
    return errores


def peticion_efectiva(proyecto, tipologia: str, miembros: list[str], base: dict) -> dict:
    """La petición del grupo con las partes derivadas escritas encima. Es la que va al motor.

    `base` aporta lo que es del grupo (búsqueda, ganchos, viga, declaraciones). Suelo,
    materiales y unidades salen del proyecto. Si falta una declaración obligatoria, la
    validación del DTO lo dirá. La excepción aprobada de barra supuesta se aplica al final."""
    if tipologia == 'doble_lindero':
        from planta.doble_lindero import derivar
        return derivar(proyecto,miembros,base)
    if tipologia == 'grupo_zapatas':
        from planta.grupo_zapatas import derivar
        return derivar(proyecto, miembros, base)
    import copy

    partes = partes_derivadas(proyecto, tipologia, miembros, base)
    salida = copy.deepcopy(base)
    # Solo lo que el proyecto declara: lo que el validador de la API deriva (la reducción
    # sísmica que activa `combination_set`) no se escribe como si fuera un dato.
    salida["soil"] = proyecto.terreno.suelo.model_dump(mode="json", exclude_unset=True)
    salida["materials"] = proyecto.materiales.model_dump(mode="json", exclude_unset=True)
    salida["units"] = proyecto.unidades.model_dump(mode="json")
    if tipologia in ("combinada", "corrida"):
        # Decisión A (2026-11-03): una posición no declarada la elige el programa.
        # Se escribe antes de validar el DTO, cuyo defecto histórico sigue siendo 0,25 m.
        busqueda = salida.setdefault("search", {})
        if isinstance(busqueda, dict):
            busqueda.setdefault("first_column_edge_distance_m", None)
        columnas = salida.get("columns") or []
        coords = dict(partes.relativas)["columns.transverse_offset_m"]
        salida["columns"] = [dict(columnas[i]) if i < len(columnas) else {} for i in range(len(coords))]
        # La línea de referencia transversal es del grupo: se conserva la de la petición
        # guardada. Sin petición previa, la de la primera columna.
        if len(columnas) == len(coords):
            referencia = columnas[0].get("transverse_offset_m", 0.0) - coords[0]
        else:
            referencia = -coords[0]
        for i, c in enumerate(coords):
            salida["columns"][i]["transverse_offset_m"] = c + referencia
    for ruta, valor in partes.valores.items():
        destino = salida
        for k in ruta[:-1]:
            if isinstance(k, int):
                destino = destino[k]
            else:
                destino = destino.setdefault(k, {})
        if ruta[-1]=='tension_punching_declared' and valor is False:
            # L9 ausente significa «no declarado», igual que el DTO. No añadir un
            # campo a archivos históricos ni conservar un True que ya fue retirado.
            if destino.get(ruta[-1]) is True:
                destino.pop(ruta[-1])
            continue
        destino[ruta[-1]] = valor
    if partes.valores.get(("combination_set",)) == "E060_E030":
        salida.pop("combinations", None)
        for c in ([salida.get("column")] if tipologia == "aislada" else
                  salida.get("columns", []) if tipologia in ("combinada", "corrida") else
                  [salida.get("exterior"), salida.get("interior")]):
            if isinstance(c, dict):
                c.pop("combinations", None)
        salida.pop("combination_definitions", None)
    # M5 (2026-11-23): gancho de 90° supuesto en la parrilla inferior donde el grupo no lo declara.
    from planta.ganchos import completar as completar_ganchos
    completar_ganchos(tipologia, salida, base)
    from planta.barras import efectivos
    if tipologia == 'corrida':
        return salida  # barras resueltas en las columnas físicas; ningún anclaje por nudo
    columnas = ([salida['column']] if tipologia == 'aislada' else salida['columns'] if tipologia == 'combinada'
                else [salida['exterior'],salida['interior']])
    for id_, columna in zip(miembros,columnas):
        barra = efectivos(proyecto.elemento(id_))
        columna['vertical_bar'] = barra['vertical_bar']
        columna['vertical_bar_hooked'] = barra['vertical_bar_hooked']
    return salida
