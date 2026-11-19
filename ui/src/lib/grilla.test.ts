import { describe, expect, it } from "vitest";
import {
  anadirTramo, cambiarTramo, ejeCercano, ejesEnUnidad, encajarLote, grillaDesdeLote, grillaRegular, grillaValida,
  anadirTramoAlInicio, moverEje, posiciones, quitarPrimerTramo, quitarTramo, rotuloX, rotuloY, seguirEjes,
} from "./grilla";

const RECT = [{ x_m: 0, y_m: 0 }, { x_m: 14, y_m: 0 }, { x_m: 14, y_m: 12 }, { x_m: 0, y_m: 12 }];

describe("grilla del terreno", () => {
  it("las posiciones son el origen más las separaciones acumuladas", () => {
    expect(posiciones(1, [3.5, 3.5, 4])).toEqual([1, 4.5, 8, 12]);
    expect(posiciones(0, [])).toEqual([0]);
  });

  it("rotula los ejes verticales con letras y los horizontales con números", () => {
    expect([0, 1, 25, 26, 27].map(rotuloX)).toEqual(["A", "B", "Z", "AA", "AB"]);
    expect(rotuloY(0)).toBe("1");
  });

  it("se guarda en metros y se lleva a la unidad del proyecto", () => {
    const g = grillaRegular(2, 3.5, 1, 4);
    expect(ejesEnUnidad(g, 1)).toEqual({ x: [0, 3.5, 7], y: [0, 4] });
    expect(ejesEnUnidad(g, 0.01)).toEqual({ x: [0, 350, 700], y: [0, 400] }); // proyecto en cm
  });

  it("la grilla desde el lote pasa por todos sus vértices", () => {
    const L = [{ x_m: 0, y_m: 0 }, { x_m: 14, y_m: 0 }, { x_m: 14, y_m: 6 }, { x_m: 7, y_m: 6 }, { x_m: 7, y_m: 12 }, { x_m: 0, y_m: 12 }];
    const g = grillaDesdeLote(L, 1)!;
    expect(ejesEnUnidad(g, 1)).toEqual({ x: [0, 7, 14], y: [0, 6, 12] });
    expect(grillaDesdeLote(L.slice(0, 2), 1)).toBeNull();
    // Con el proyecto en cm la grilla sigue en metros.
    expect(grillaDesdeLote(L.map((p) => ({ x_m: p.x_m * 100, y_m: p.y_m * 100 })), 0.01)!.tramosX_m).toEqual([7, 7]);
  });

  it("el imán elige el eje más cercano solo dentro de la tolerancia", () => {
    expect(ejeCercano(3.4, [0, 3.5, 7], 0.2)).toEqual({ i: 1, pos: 3.5 });
    expect(ejeCercano(3.0, [0, 3.5, 7], 0.2)).toBeNull();
    expect(ejeCercano(1.75, [0, 3.5], 2)).toEqual({ i: 0, pos: 0 }); // empate: el primero
  });

  it("al cambiar una separación, los vértices sobre un eje se mueven con él y los demás no", () => {
    const g = grillaRegular(1, 14, 1, 12);
    const g2 = cambiarTramo(g, "x", 0, 15);
    const lote = seguirEjes(RECT, ejesEnUnidad(g, 1).x, ejesEnUnidad(g2, 1).x, "x", 1e-3);
    expect(lote.map((p) => p.x_m)).toEqual([0, 15, 15, 0]);
    expect(lote.map((p) => p.y_m)).toEqual([0, 0, 12, 12]);
    // Un vértice fuera de los ejes no se toca, y sin cambios se devuelve el mismo lote.
    const suelto = [...RECT, { x_m: 5.2, y_m: 3 }];
    expect(seguirEjes(suelto, [0, 14], [0, 15], "x", 1e-3)[4]).toEqual({ x_m: 5.2, y_m: 3 });
    expect(seguirEjes(RECT, [0, 14], [0, 14], "x", 1e-3)).toBe(RECT);
  });

  it("encajar lleva cada vértice a su eje más cercano", () => {
    const torcido = [{ x_m: 0.2, y_m: -0.1 }, { x_m: 13.6, y_m: 0.3 }, { x_m: 14.4, y_m: 11.8 }, { x_m: -0.3, y_m: 12.2 }];
    expect(encajarLote(torcido, { x: [0, 14], y: [0, 12] })).toEqual(RECT);
    expect(encajarLote(RECT, { x: [0, 14], y: [0, 12] })).toBe(RECT);
    expect(encajarLote(torcido, { x: [], y: [0, 12] }).map((p) => p.x_m)).toEqual(torcido.map((p) => p.x_m));
  });

  it("añadir y quitar ejes, y no aceptar separaciones nulas o negativas", () => {
    const g = grillaRegular(2, 3.5, 0, 4);
    expect(anadirTramo(g, "x", 5).tramosX_m).toEqual([3.5, 3.5, 3.5]);
    expect(anadirTramo(g, "y", 5).tramosY_m).toEqual([5]);
    expect(quitarTramo(g, "x").tramosX_m).toEqual([3.5]);
    expect(quitarTramo(g, "y")).toBe(g);
    expect(cambiarTramo(g, "x", 0, 0)).toBe(g);
    expect(cambiarTramo(g, "x", 0, -2)).toBe(g);
  });

  it("una grilla recuperada del navegador se comprueba antes de usarla", () => {
    expect(grillaValida(grillaRegular(2, 3, 2, 3))).toBe(true);
    expect(grillaValida({ x0_m: 0, y0_m: 0, tramosX_m: [3, -1], tramosY_m: [] })).toBe(false);
    expect(grillaValida(null)).toBe(false);
  });

  it("un eje se lleva a una coordenada propia, también negativa, sin mover los demás", () => {
    const g = grillaRegular(2, 4, 1, 5);                         // X: 0, 4, 8
    const a = moverEje(g, "x", 0, -2.5)!;                        // el eje A sale detrás del (0, 0) de ETABS
    expect(ejesEnUnidad(a, 1).x).toEqual([-2.5, 4, 8]);
    expect(a.x0_m).toBe(-2.5);
    expect(ejesEnUnidad(moverEje(g, "x", 1, 5)!, 1).x).toEqual([0, 5, 8]);
    // Los ejes no se cruzan ni se superponen: el valor se rechaza.
    expect(moverEje(g, "x", 1, 8)).toBeNull();
    expect(moverEje(g, "x", 0, 4)).toBeNull();
    expect(moverEje(g, "x", 3, 1)).toBeNull();
  });

  it("se añaden y quitan ejes antes del primero; el origen puede quedar negativo", () => {
    const g = grillaRegular(2, 4, 1, 5);
    const a = anadirTramoAlInicio(g, "x", 3);
    expect(ejesEnUnidad(a, 1).x).toEqual([-4, 0, 4, 8]);        // a la separación del primer tramo
    expect(ejesEnUnidad(anadirTramoAlInicio(grillaRegular(0, 4, 0, 5), "y", 3), 1).y).toEqual([-3, 0]);
    expect(ejesEnUnidad(quitarPrimerTramo(a, "x"), 1).x).toEqual([0, 4, 8]);
    expect(grillaValida(a)).toBe(true);
  });
});
