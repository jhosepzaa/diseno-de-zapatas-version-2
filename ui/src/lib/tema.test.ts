import { describe, expect, it } from "vitest";
import { aplicarTema, temaGuardado } from "./tema";

describe("tema de la interfaz", () => {
  it("es claro por defecto, aunque el sistema esté en oscuro", () => {
    expect(temaGuardado()).toBe("claro");
    aplicarTema(temaGuardado());
    expect(document.documentElement.dataset.theme).toBe("light");
  });

  it("el oscuro se elige a mano y se recuerda", () => {
    aplicarTema("oscuro");
    expect(document.documentElement.dataset.theme).toBe("dark");
    expect(temaGuardado()).toBe("oscuro");
    aplicarTema("claro");
    expect(temaGuardado()).toBe("claro");
  });
});
