import { describe, expect, it } from "vitest";
import { AVISO_SIN_GANCHO_LINDERO, sinGanchoHaciaLindero } from "./ganchoLindero";

/** E4 (2026-10-23): el aviso mira el gancho de la zapata de lindero en la dirección de la viga. */
const req = (eje: string, x?: "ninguno" | "90" | "180", y?: "ninguno" | "90" | "180") => ({
  longitudinal_axis: eje,
  exterior: { label: "Z1", bx_m: 0.5, by_m: 0.5, combinations: [], hook_type_x: x, hook_type_y: y },
});

describe("aviso de gancho en la zapata de lindero", () => {
  it("sin declarar, o «ninguno», en la dirección de la viga: avisa", () => {
    expect(sinGanchoHaciaLindero(req("X"))).toBe(true);
    expect(sinGanchoHaciaLindero(req("X", "ninguno", "90"))).toBe(true);
    expect(sinGanchoHaciaLindero(req("Y", "90", "ninguno"))).toBe(true);
  });

  it("con gancho en la dirección de la viga: no avisa", () => {
    expect(sinGanchoHaciaLindero(req("X", "90"))).toBe(false);
    expect(sinGanchoHaciaLindero(req("Y", "ninguno", "180"))).toBe(false);
  });

  it("el texto no supone el gancho ni da números: los da el motor", () => {
    expect(AVISO_SIN_GANCHO_LINDERO).toContain("no supone el gancho");
    expect(AVISO_SIN_GANCHO_LINDERO).not.toMatch(/\d+\s*mm/);
  });
});
