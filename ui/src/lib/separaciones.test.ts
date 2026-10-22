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

describe("problemas de la entrada de separaciones (regla D-3 del motor)", () => {
  it("posiciones correctas: ningún problema", () => {
    expect(problemasDeSeparacion([col("C1", 0), col("C2", 5)], "X")).toEqual([]);
  });

  it("columnas coincidentes o encimadas: error, como el 422 del motor", () => {
    for (const d of [5, 5.3, 4.6]) {
      const p = problemasDeSeparacion([col("C1", 0), col("C2", 5), col("C3", d)], "X");
      const errores = p.filter((x) => x.nivel === "error");
      expect(errores, `C3 a ${d}`).toHaveLength(1);
      expect(errores[0].mensaje).toContain("C2 y C3 se superponen");
    }
  });

  it("caras en contacto: solo aviso; separadas: nada", () => {
    expect(problemasDeSeparacion([col("C1", 0), col("C2", 0.5)], "X")).toEqual([
      { nivel: "aviso", mensaje: "C1 y C2 se tocan: sus caras están en contacto." },
    ]);
    expect(problemasDeSeparacion([col("C1", 0), col("C2", 0.51)], "X")).toEqual([]);
  });

  it("columnas fuera de orden: aviso, no error (el orden no cambia el cálculo)", () => {
    const p = problemasDeSeparacion([col("C1", 0), col("C2", 5), col("C3", 2)], "X");
    expect(p.map((x) => x.nivel)).toEqual(["aviso"]);
    expect(p[0].mensaje).toContain("C3 está antes que C2");
  });

  it("primera columna fuera de 0: error", () => {
    const p = problemasDeSeparacion([col("C1", 1), col("C2", 5)], "X");
    expect(p.map((x) => x.nivel)).toEqual(["error"]);
  });

  it("usa el lado de la dirección longitudinal: 0,30 (X) × 0,80 (Y) con ejes a 0,50 m", () => {
    const c = [col("C1", 0, 0.3, 0.8), col("C2", 0.5, 0.3, 0.8)];
    expect(problemasDeSeparacion(c, "X")).toEqual([]);
    expect(problemasDeSeparacion(c, "Y").map((x) => x.nivel)).toEqual(["error"]);
  });

  it("el desplazamiento transversal separa columnas en el mismo eje longitudinal", () => {
    const lado = (t: number): CombinedColumnInput => ({ ...col("C2", 0), transverse_offset_m: t });
    const a = { ...col("C1", 0), transverse_offset_m: -0.4 };
    expect(problemasDeSeparacion([a, lado(0.4)], "X").filter((x) => x.nivel === "error")).toEqual([]);
    expect(problemasDeSeparacion([{ ...a, transverse_offset_m: -0.2 }, lado(0.2)], "X")
      .filter((x) => x.nivel === "error")).toHaveLength(1);
  });
});
