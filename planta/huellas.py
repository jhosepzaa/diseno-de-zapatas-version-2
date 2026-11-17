"""Huellas en planta de una alternativa del motor, en coordenadas del proyecto y en SI (C2).

De dónde sale cada número (nada se supone; si algo fuera ambiguo, se pide a la sesión
principal en vez de suponerlo):

AISLADA
    El motor entrega B (a lo largo de X) y L (a lo largo de Y). La petición declara el
    desplazamiento de la columna respecto del CENTRO de la zapata (`column.offset_x_m`,
    `offset_y_m`). Centro de la zapata = columna − desplazamiento.

COMBINADA
    El motor entrega `length_m` (a lo largo del eje longitudinal), `width_m`,
    `first_column_edge_distance_m` (del borde inicial de la zapata al EJE de la primera
    columna) y `transverse_shift_m` (corrimiento del eje de la zapata respecto de la línea
    de referencia de `transverse_offset_m`). Es lo que hace `build_layout` en
    `engine/optimization/combined_generator.py`: posición de la columna i desde el borde =
    borde + distancia a la primera, y desplazamiento lateral = offset_i − corrimiento.

CONECTADA
    El motor entrega las dimensiones de las dos zapatas. Exterior: su borde está a
    `anchor.face_clearance_m` de la cara de la columna, del lado del lindero
    (`EdgeAnchor.placement_for`), y está centrada sobre su columna en la dirección
    transversal. Interior: centrada sobre su columna en las dos direcciones. Viga: ancho
    `beam.b_m`, centrada sobre el eje de las columnas, entre las caras enfrentadas de las
    zapatas (vano libre, `beam_span_m`); si el vano no es positivo, la viga queda dentro de
    las zapatas y no añade huella. CLAUDE.md §13, «Conectada».
"""

from __future__ import annotations

from dataclasses import dataclass

from engine.units.unit_registry import to_si
from planta import geometria


@dataclass(frozen=True)
class Huella:
    pieza: str                      # "zapata", "zapata_exterior", "zapata_interior", "viga"
    vertices: list[geometria.Punto]  # SI, coordenadas del proyecto, antihorario


def _m(valor: float, unidades) -> float:
    return to_si(valor, "length", unidades.length)


def _rect(cx: float, cy: float, dx: float, dy: float) -> list[geometria.Punto]:
    return geometria.rectangulo(cx, cy, dx, dy)


def huellas_alternativa(proyecto, tipologia: str, miembros: list[str], peticion, fila: dict) -> list[Huella]:
    """`peticion` es la petición EFECTIVA validada (DTO); `fila`, la alternativa del motor (SI)."""
    if tipologia=='doble_lindero':
        from planta.doble_lindero import huellas
        return huellas(proyecto,peticion,fila)
    if tipologia == 'grupo_zapatas':
        from planta.grupo_zapatas import huellas
        return huellas(peticion, fila)
    u = proyecto.unidades
    pos = {m: (_m(proyecto.elemento(m).x_m, u), _m(proyecto.elemento(m).y_m, u)) for m in miembros}

    if tipologia == "aislada":
        x, y = pos[miembros[0]]
        cx = x - _m(peticion.column.offset_x_m, u)
        cy = y - _m(peticion.column.offset_y_m, u)
        return [Huella("zapata", _rect(cx, cy, fila["B_m"], fila["L_m"]))]

    if tipologia in ("combinada", "corrida"):
        eje = fila.get("longitudinal_direction") or peticion.search.longitudinal_direction
        borde = fila.get("first_column_edge_distance_m")
        if borde is None:
            borde_decl = peticion.search.first_column_edge_distance_m
            if borde_decl is None:
                raise ValueError(
                    "La alternativa combinada no trae `first_column_edge_distance_m` y la petición "
                    "tampoco lo declara: no se puede situar la zapata sin suponer."
                )
            borde = _m(borde_decl, u)
        x0, y0 = pos[miembros[0]]
        if tipologia == 'corrida':
            from planta.corrida import columnas
            primero = columnas(proyecto, miembros)[0][0]
            x0, y0 = _m(primero.x, u), _m(primero.y, u)
        s0, t0 = (x0, y0) if eje == "X" else (y0, x0)
        # Línea de referencia transversal: la de la primera columna menos su offset declarado.
        t_ref = t0 - _m(peticion.columns[0].transverse_offset_m, u)
        s_centro = s0 - borde + fila["length_m"] / 2.0
        t_centro = t_ref + fila.get("transverse_shift_m", 0.0)
        if eje == "X":
            return [Huella("zapata", _rect(s_centro, t_centro, fila["length_m"], fila["width_m"]))]
        return [Huella("zapata", _rect(t_centro, s_centro, fila["width_m"], fila["length_m"]))]

    # Conectada
    eje = peticion.longitudinal_axis
    signo = 1.0 if peticion.anchor.edge.endswith("MIN") else -1.0   # hacia el interior
    (xe, ye), (xi, yi) = pos[miembros[0]], pos[miembros[1]]
    ext, inn = peticion.exterior, peticion.interior
    if eje == "X":
        se, te, si = xe, ye, xi
        dim_e_s, dim_e_t = fila["exterior_B_m"], fila["exterior_L_m"]
        dim_i_s, dim_i_t = fila["interior_B_m"], fila["interior_L_m"]
        semi_col_e = _m(ext.bx_m, u) / 2.0
    else:
        se, te, si = ye, xe, yi
        dim_e_s, dim_e_t = fila["exterior_L_m"], fila["exterior_B_m"]
        dim_i_s, dim_i_t = fila["interior_L_m"], fila["interior_B_m"]
        semi_col_e = _m(ext.by_m, u) / 2.0
    borde_lindero = se - signo * (_m(peticion.anchor.face_clearance_m, u) + semi_col_e)
    centro_e = borde_lindero + signo * dim_e_s / 2.0
    cara_e = borde_lindero + signo * dim_e_s           # cara de la exterior hacia el interior
    cara_i = si - signo * dim_i_s / 2.0                # cara de la interior hacia el lindero
    piezas = [("zapata_exterior", centro_e, te, dim_e_s, dim_e_t),
              ("zapata_interior", si, te, dim_i_s, dim_i_t)]
    vano = signo * (cara_i - cara_e)
    if vano > 0:
        piezas.append(("viga", (cara_e + cara_i) / 2.0, te, vano, _m(peticion.beam.b_m, u)))
    salida = []
    for nombre, s_c, t_c, ds, dt in piezas:
        verts = _rect(s_c, t_c, ds, dt) if eje == "X" else _rect(t_c, s_c, dt, ds)
        salida.append(Huella(nombre, verts))
    return salida
