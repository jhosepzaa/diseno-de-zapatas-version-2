import { describe, expect, it } from "vitest";
import {
  PASOS_HISTORIAL, ajustar, area, centroide, deshacer, formaInicial, historial, insertarEnLado, lado,
  perimetro, quitar, registrar, rehacer,
} from "./lote";

describe("geometría de dibujo del lote", () => {
  it("las formas de partida tienen el frente y el fondo pedidos", () => {
    const r = formaInicial("rect", 14, 12);
    expect(area(r)).toBeCloseTo(168, 9);
    expect(perimetro(r)).toBeCloseTo(52, 9);
    // En L: se recorta un cuarto del rectángulo (medio frente por medio fondo).
    expect(area(formaInicial("L", 14, 12))).toBeCloseTo(168 - 7 * 6, 9);
    // Trapecio: bases 14 y 7, altura 12.
    expect(area(formaInicial("trapecio", 14, 12))).toBeCloseTo(((14 + 7) / 2) * 12, 9);
  });

  it("el rótulo va en el centroide del área, que en una L queda dentro del lote", () => {
    expect(centroide(formaInicial("rect", 14, 12))).toEqual({ x: 7, y: 6 });
    // L de 14 × 12 sin el cuarto posterior derecho: tres cuadrantes de 7 × 6.
    const c = centroide(formaInicial("L", 14, 12));
    expect(c.x).toBeCloseTo((3.5 + 10.5 + 3.5) / 3, 9);
    expect(c.y).toBeCloseTo((3 + 3 + 9) / 3, 9);
    // No depende del sentido de recorrido, y sin área no falla.
    expect(centroide([...formaInicial("L", 14, 12)].reverse()).x).toBeCloseTo(c.x, 9);
    expect(centroide([{ x_m: 0, y_m: 0 }, { x_m: 2, y_m: 0 }])).toEqual({ x: 1, y: 0 });
  });

  it("el área no depende del sentido de recorrido", () => {
    const r = formaInicial("rect", 3, 4);
    expect(area([...r].reverse())).toBeCloseTo(12, 9);
    expect(lado(r, 0)).toBeCloseTo(3, 9);
  });

  it("insertar pone el vértice en el punto medio del lado, ajustado a la rejilla", () => {
    const r = formaInicial("rect", 14, 12);
    const v = insertarEnLado(r, 1, 0.05);
    expect(v).toHaveLength(5);
    expect(v[2]).toEqual({ x_m: 14, y_m: 6 });
    expect(area(v)).toBeCloseTo(168, 9);
  });

  it("nunca deja menos de tres vértices", () => {
    const t = formaInicial("trapecio", 10, 5).slice(0, 3);
    expect(quitar(t, 0)).toBe(t);
    expect(quitar(formaInicial("rect", 2, 2), 0)).toHaveLength(3);
  });

  it("ajustar redondea a la rejilla sin ruido de coma flotante", () => {
    expect(ajustar(3.274, 0.05)).toBe(3.25);
    expect(ajustar(0.1 + 0.2, 0.05)).toBe(0.3);
    expect(ajustar(1.23, 0)).toBe(1.23);
  });
});

describe("historial de deshacer", () => {
  it("deshace y rehace en orden", () => {
    let h = historial(1);
    h = registrar(h, 2);
    h = registrar(h, 3);
    h = deshacer(h);
    expect(h.presente).toBe(2);
    h = rehacer(h);
    expect(h.presente).toBe(3);
    h = deshacer(deshacer(h));
    expect(h.presente).toBe(1);
    expect(deshacer(h)).toBe(h);
  });

  it("un cambio nuevo descarta lo que se podía rehacer", () => {
    let h = registrar(registrar(historial("a"), "b"), "c");
    h = registrar(deshacer(h), "x");
    expect(h.futuro).toEqual([]);
    expect(rehacer(h)).toBe(h);
  });

  it("guarda como mucho 80 pasos", () => {
    let h = historial(0);
    for (let i = 1; i <= 200; i++) h = registrar(h, i);
    expect(h.pasado).toHaveLength(PASOS_HISTORIAL);
    expect(PASOS_HISTORIAL).toBe(80);
  });
});
