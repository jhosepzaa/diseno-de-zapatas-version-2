import { describe, expect, it } from "vitest";
import {
  alasEnL, casosFaltantes, completarConCero, conCarga, duplicar, ejesAutomaticos, enCero, medidasL,
  nuevoElemento, poligonos, rotar90, siguienteId, sinCargas, type ElementoPlanta,
} from "./elementos";

const DEF = { col_b: 0.4, col_h: 0.6, placa_L: 1.5, placa_t: 0.25 };

describe("elementos del proyecto en planta", () => {
  it("los identificadores siguen el tipo y no se repiten", () => {
    const a = nuevoElemento("columna", 0, 0, DEF, []);
    const b = nuevoElemento("columna", 5, 0, DEF, [a]);
    const p = nuevoElemento("placa", 0, 5, DEF, [a, b]);
    const l = nuevoElemento("placa_L", 5, 5, DEF, [a, b, p]);
    expect([a.id, b.id, p.id, l.id]).toEqual(["C1", "C2", "P1", "PL1"]);
    // Si se renombró uno, el siguiente no choca con él.
    expect(siguienteId("columna", [{ ...a, id: "C2" }])).toBe("C3");
  });

  it("la columna rectangular y la cuadrada declaran su forma como la planta", () => {
    expect(nuevoElemento("columna", 0, 0, DEF, []).seccion).toEqual({ forma: "rectangular", bx_m: 0.4, by_m: 0.6, alas: null });
    expect(nuevoElemento("columna", 0, 0, { ...DEF, col_h: 0.4 }, []).seccion.forma).toBe("cuadrada");
  });

  it("las alas de una placa en L se tocan sin solaparse y dan el lado y el espesor", () => {
    const [x, y] = alasEnL(1.5, 0.25);
    // Ala X: de −t/2 a L − t/2 en X. Ala Y: de t/2 a L − t/2 en Y. Se tocan en y = t/2.
    expect(x.cx_m - x.bx_m / 2).toBeCloseTo(-0.125, 12);
    expect(x.cx_m + x.bx_m / 2).toBeCloseTo(1.375, 12);
    expect(x.cy_m + x.by_m / 2).toBeCloseTo(0.125, 12);
    expect(y.cy_m - y.by_m / 2).toBeCloseTo(0.125, 12);
    expect(y.cy_m + y.by_m / 2).toBeCloseTo(1.375, 12);
    expect(medidasL({ forma: "L", bx_m: null, by_m: null, alas: [x, y] })).toEqual({ L: 1.5, t: 0.25 });
  });

  it("girar 90° lleva el lado b al eje Y en el dibujo", () => {
    const c = nuevoElemento("columna", 10, 5, DEF, []);
    const g = rotar90(c);
    expect(g.theta_deg).toBe(90);
    const xs = poligonos(g)[0].map((p) => p.x_m), ys = poligonos(g)[0].map((p) => p.y_m);
    expect(Math.max(...xs) - Math.min(...xs)).toBeCloseTo(0.6, 12); // h, ahora a lo largo de X
    expect(Math.max(...ys) - Math.min(...ys)).toBeCloseTo(0.4, 12); // b, ahora a lo largo de Y
    expect(rotar90(rotar90(rotar90(g))).theta_deg).toBe(0);
  });

  it("duplicar copia sección y cargas con id nuevo, sin compartir objetos", () => {
    const c = conCarga(nuevoElemento("columna", 0, 0, DEF, []), "CM", { P_kN: 90 });
    const d = duplicar(c, [c], 1);
    expect(d.id).toBe("C2");
    expect(d.x_m).toBe(1);
    expect(d.cargas).toEqual(c.cargas);
    d.cargas[0].P_kN = 1;
    expect(c.cargas[0].P_kN).toBe(90);
  });

  it("una carga toda en cero se quita, y sin cargas se avisa", () => {
    let c: ElementoPlanta = nuevoElemento("columna", 0, 0, DEF, []);
    expect(sinCargas(c)).toBe(true);
    c = conCarga(c, "SX", { Mx_kNm: 65 });
    c = conCarga(c, "CM", { P_kN: 100 });
    expect(c.cargas.map((x) => x.tipo)).toEqual(["CM", "SX"]);
    c = conCarga(c, "SX", { Mx_kNm: 0 });
    expect(c.cargas.map((x) => x.tipo)).toEqual(["CM"]);
    expect(sinCargas(c)).toBe(false);
  });

  it("los ejes agrupan posiciones cercanas y se rotulan 1, 2… y A, B…", () => {
    const els = [[0, 0], [0.04, 6], [5, 6], [10, 0]].map(([x, y], i) =>
      ({ ...nuevoElemento("columna", x, y, DEF, []), id: `C${i + 1}` }));
    const e = ejesAutomaticos(els, 0.1);
    expect(e.x.map((a) => [a.pos, a.rotulo])).toEqual([[0, "1"], [5, "2"], [10, "3"]]);
    expect(e.y.map((a) => [a.pos, a.rotulo])).toEqual([[0, "A"], [6, "B"]]);
  });

  it("F11-1: avisa los casos que una columna no declara y otras sí, y los completa en cero solo a pedido", () => {
    const col = (id: string, x: number) => ({ ...nuevoElemento("columna", x, 0, DEF, []), id });
    const a = conCarga(conCarga(col("C1", 0), "CM", { P_kN: 45 }), "CV", { P_kN: 12 });
    let b = conCarga(conCarga(col("C2", 5), "CM", { P_kN: 70 }), "CV", { P_kN: 20 });
    b = conCarga(conCarga(b, "SX", { P_kN: 16 }), "SY", { My_kNm: 4.9 });
    const sin = col("C3", 10);                       // sin cargas: ya tiene su propio aviso
    const placa = { ...nuevoElemento("placa", 12, 0, DEF, []), id: "P1" };
    const els = [a, b, sin, placa];
    expect(casosFaltantes(els)).toEqual({ C1: ["SX", "SY"] });

    const hecho = completarConCero(els);
    const c1 = hecho.find((e) => e.id === "C1")!;
    expect(c1.cargas.map((c) => c.tipo)).toEqual(["CM", "CV", "SX", "SY"]);
    expect(c1.cargas.filter(enCero).map((c) => [c.tipo, c.origen])).toEqual([["SX", "manual"], ["SY", "manual"]]);
    // Lo declarado no cambia, ni la columna sin cargas ni la placa.
    expect(c1.cargas.slice(0, 2)).toEqual(a.cargas);
    expect(hecho.slice(1)).toEqual(els.slice(1));
    expect(casosFaltantes(hecho)).toEqual({});
  });
});
