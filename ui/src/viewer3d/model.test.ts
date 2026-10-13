import { describe, expect, it } from "vitest";
import type { DimensionOut } from "../lib/api";
import { textoCota } from "./model";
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
