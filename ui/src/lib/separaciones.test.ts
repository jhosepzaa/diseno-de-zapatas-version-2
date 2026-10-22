import { describe, expect, it } from "vitest";
import type { CombinedColumnInput } from "./api";
import { conSeparacion, distanciaParaNueva, problemasDeSeparacion, separacionesDe } from "./separaciones";

function col(label: string, d: number, bx = 0.5, by = 0.5): CombinedColumnInput {
  return { label, shape: "RECTANGULAR", bx_m: bx, by_m: by, distance_from_first_m: d, transverse_offset_m: 0, combinations: [] };
}

describe("separación entre ejes ↔ distancia a la primera columna", () => {
  it("separacionesDe da la diferencia entre ejes consecutivos, sin ruido binario", () => {
    const s = separacionesDe([col("C1", 0), col("C2", 5.1), col("C3", 9.2)]);
    expect(s).toEqual([
      { k: 1, desde: "C1", hasta: "C2", valor: 5.1 },
      { k: 2, desde: "C2", hasta: "C3", valor: 4.1 },
    ]);
  });

  it("una sola columna no tiene separaciones", () => {
    expect(separacionesDe([col("C1", 0)])).toEqual([]);
  });

  it("conSeparacion desplaza esa columna y las siguientes; las demás separaciones no cambian", () => {
    const antes = [col("C1", 0), col("C2", 5), col("C3", 9)];
    const despues = conSeparacion(antes, 1, 6.2);
    expect(despues.map((c) => c.distance_from_first_m)).toEqual([0, 6.2, 10.2]);
    expect(separacionesDe(despues).map((s) => s.valor)).toEqual([6.2, 4]);
    // No muta la entrada.
    expect(antes.map((c) => c.distance_from_first_m)).toEqual([0, 5, 9]);
  });

  it("conSeparacion con un índice fuera de rango devuelve las columnas tal cual", () => {
    const c = [col("C1", 0), col("C2", 5)];
    expect(conSeparacion(c, 0, 3)).toBe(c);
    expect(conSeparacion(c, 2, 3)).toBe(c);
  });

  it("distanciaParaNueva repite la última separación, o usa la de defecto", () => {
    expect(distanciaParaNueva([], 5)).toBe(0);
    expect(distanciaParaNueva([col("C1", 0)], 5)).toBe(5);
    expect(distanciaParaNueva([col("C1", 0), col("C2", 6.2)], 5)).toBe(12.4);
    expect(distanciaParaNueva([col("C1", 0), col("C2", 0)], 5)).toBe(5);
  });
});

describe("problemas de la entrada de separaciones", () => {
  it("posiciones correctas: ningún problema", () => {
    expect(problemasDeSeparacion([col("C1", 0), col("C2", 5)], "X")).toEqual([]);
  });

  it("separación nula o negativa: error", () => {
    const p = problemasDeSeparacion([col("C1", 0), col("C2", 5), col("C3", 5)], "X");
    expect(p).toHaveLength(1);
    expect(p[0].nivel).toBe("error");
    expect(p[0].mensaje).toContain("C2 → C3");
    expect(problemasDeSeparacion([col("C1", 0), col("C2", -1)], "X")[0].nivel).toBe("error");
  });

  it("primera columna fuera de 0: error", () => {
    const p = problemasDeSeparacion([col("C1", 1), col("C2", 5)], "X");
    expect(p.map((x) => x.nivel)).toEqual(["error"]);
  });

  it("columnas que se tocan o solapan: aviso, con el lado de la dirección longitudinal", () => {
    // bx = 0.3 y by = 0.8: en X la semisuma es 0.3, en Y 0.8.
    const c = [col("C1", 0, 0.3, 0.8), col("C2", 0.5, 0.3, 0.8)];
    expect(problemasDeSeparacion(c, "X")).toEqual([]);
    const enY = problemasDeSeparacion(c, "Y");
    expect(enY).toHaveLength(1);
    expect(enY[0].nivel).toBe("aviso");
    // Justo tocándose también avisa.
    expect(problemasDeSeparacion([col("C1", 0), col("C2", 0.5)], "X")[0].nivel).toBe("aviso");
  });
});
