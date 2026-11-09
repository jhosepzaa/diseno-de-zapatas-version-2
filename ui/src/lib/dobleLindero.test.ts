import { describe, expect, it } from "vitest";
import { leerPeticionDoble } from "./dobleLindero";

describe("leerPeticionDoble", () => {
  it("acepta una petición con sus dos líneas y sus vigas, tal cual", () => {
    const p = { line_a: { label: "A", edge: "X_MIN", columns: [] }, line_b: { label: "E", edge: "X_MAX", columns: [] }, beams: [], otra: 1 };
    expect(leerPeticionDoble(JSON.stringify(p))).toEqual(p);
  });

  it("rechaza lo que no es JSON", () => {
    expect(() => leerPeticionDoble("no")).toThrow("JSON válido");
  });

  it("rechaza otra petición, sin intentar adaptarla", () => {
    expect(() => leerPeticionDoble(JSON.stringify({ columns: [] }))).toThrow("no es una petición de doble lindero");
    expect(() => leerPeticionDoble("null")).toThrow("no es una petición de doble lindero");
  });
});
