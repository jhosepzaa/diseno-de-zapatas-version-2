import { describe, expect, it } from "vitest";
import type { CombinedSceneOut, CombinedVisualBarOut, DimensionOut } from "../lib/api";
import { desdeCombinada, textoCota } from "./model";
import { combinada } from "../test/fixtures";

/**
 * `textoCota` conserva el texto del rótulo del motor y sustituye solo el número.
 * Regresión: la expresión regular llevaba un carácter de retroceso (0x08) donde iba `\b`,
 * y los rótulos «1.40 m al eje de C1» se devolvían sin sustituir (el valor en metros del
 * motor quedaba junto a una unidad que podía ser otra).
 */
describe("textoCota con las cotas reales de la escena de la combinada", () => {
  const dims = combinada.respuesta.scene!.dimensions as DimensionOut[];
  const cota = (pred: (d: DimensionOut) => boolean) => dims.find(pred)!;

  it("«<n> m al eje de C1» → «<valor> al eje de C1»", () => {
    const d = cota((x) => /al eje de C1$/.test(x.label));
    expect(textoCota(d, "140 cm", {})).toBe("140 cm al eje de C1");
  });

  it("«<n> m entre ejes» → «<valor> entre ejes»", () => {
    const d = cota((x) => /entre ejes$/.test(x.label));
    expect(textoCota(d, "500 cm", {})).toBe("500 cm entre ejes");
  });

  it("«B = <n> m» → nombre corto con el valor", () => {
    const d = cota((x) => x.label.startsWith("B ="));
    expect(textoCota(d, "950 cm", {})).toBe("B = 950 cm");
  });

  it("un nombre explícito manda sobre el del motor", () => {
    const d = cota((x) => x.label.startsWith("B ="));
    expect(textoCota(d, "9.50 m", { [d.id]: "Largo" })).toBe("Largo = 9.50 m");
  });
});

/**
 * Armado orientativo de la combinada (2026-10-22): el visor dibuja las barras que entrega
 * el motor en `scene.bars`, con la misma conversión de coordenadas que la zapata y las
 * columnas. No las genera ni las mueve.
 */
describe("desdeCombinada con el armado orientativo del motor", () => {
  const base = combinada.respuesta.scene! as CombinedSceneOut;
  const entrada = { Df: 1.5, cargas: [] };
  const fmtL = (m: number) => `${m.toFixed(2)} m`;
  const barra = (group: string, index: number, start: [number, number, number], end: [number, number, number]): CombinedVisualBarOut => ({
    group, index, direction: "X", layer: "inferior", designation: "5/8\"", diameter_m: 0.0159,
    length_m: Math.abs(end[0] - start[0]) || Math.abs(end[1] - start[1]),
    start: { x: start[0], y: start[1], z: start[2] }, end: { x: end[0], y: end[1], z: end[2] },
  });
  const bars = [
    barra("long_inf", 0, [-3, -1, 0.1], [3, -1, 0.1]),
    barra("long_sup", 0, [-3, 1, 0.6], [3, 1, 0.6]),
    barra("franja:C2", 2, [1.5, -1.8, 0.12], [1.5, 1.8, 0.12]),
  ];

  it("sin barras en la escena: nada dibujado y la nota lo explica", () => {
    const m = desdeCombinada({ ...base, bars: [] }, entrada, fmtL);
    expect(m.barras).toEqual([]);
    expect(m.notaArmado).toBeTruthy();
    expect(m.avisoArmado ?? null).toBeNull();
  });

  it("con barras: una por barra del motor, en coordenadas del mundo y con el aviso del motor", () => {
    const m = desdeCombinada({ ...base, longitudinal_direction: "X", bars, bars_note: "Armado orientativo: prueba" }, entrada, fmtL);
    const Df = m.Df;
    expect(m.barras).toHaveLength(3);
    expect(m.barras[0].a).toEqual([-3, 0.1 - Df, 1]);
    expect(m.barras[0].b).toEqual([3, 0.1 - Df, 1]);
    expect(m.barras.map((b) => b.nombre)).toEqual(["Z1_inf_long_1", "Z1_sup_long_1", "Z1_franja_C2_3"]);
    expect(m.barras.every((b) => b.diametro === 0.0159 && !b.estribo)).toBe(true);
    expect(m.notaArmado).toBeNull();
    expect(m.avisoArmado).toBe("Armado orientativo: prueba");
  });

  it("columnas separadas en Y: las barras giran con el modelo", () => {
    const m = desdeCombinada({ ...base, longitudinal_direction: "Y", bars }, entrada, fmtL);
    expect(m.barras[0].a).toEqual([-1, 0.1 - m.Df, -3]);
  });
});
