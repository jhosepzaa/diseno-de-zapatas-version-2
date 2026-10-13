import { describe, expect, it, vi } from "vitest";
import { abrirMemoria } from "./memoria";

/**
 * Pruebas de TRANSPORTE: cómo se abre la pestaña y qué se escribe en ella. Las respuestas
 * se construyen para la prueba y NO son memorias del motor; la de error reproduce la
 * forma real del 404 de /api/report.
 */
function ventanaFalsa() {
  let html = "";
  return {
    closed: false,
    document: {
      open: () => { html = ""; },
      write: (s: string) => { html += s; },
      close: () => {},
    },
    get html() { return html; },
  };
}

describe("abrirMemoria", () => {
  it("abre la pestaña ANTES de esperar al servidor y envía alternative_id", async () => {
    const win = ventanaFalsa();
    const orden: string[] = [];
    vi.spyOn(window, "open").mockImplementation(() => { orden.push("open"); return win as unknown as Window; });
    const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation(async () => {
      orden.push("fetch");
      return new Response("<html>contenido de prueba</html>", { status: 200 });
    });
    await abrirMemoria("combinada", { project_name: "p" }, "COMB-007");
    expect(orden).toEqual(["open", "fetch"]);
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("/api/report-combined");
    expect(JSON.parse(String((init as RequestInit).body))).toEqual({ project_name: "p", alternative_id: "COMB-007" });
    expect(win.html).toBe("<html>contenido de prueba</html>");
  });

  it("si el navegador bloquea la pestaña lo dice, sin llamar al servidor", async () => {
    vi.spyOn(window, "open").mockReturnValue(null);
    const fetchMock = vi.spyOn(globalThis, "fetch");
    await expect(abrirMemoria("aislada", {}, "ALT-1")).rejects.toThrow(/bloqueó la pestaña/);
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("un error del servidor se escribe en la pestaña y se lanza normalizado", async () => {
    const win = ventanaFalsa();
    vi.spyOn(window, "open").mockReturnValue(win as unknown as Window);
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ detail: "La alternativa ALT-9 no está entre las válidas." }), { status: 404 }),
    );
    await expect(abrirMemoria("aislada", {}, "ALT-9")).rejects.toThrow("La alternativa ALT-9 no está entre las válidas.");
    expect(win.html).toContain("No se pudo generar la memoria");
    expect(win.html).toContain("ALT-9 no está entre las válidas");
  });

  it("la viga no envía alternative_id: su informe no lo admite", async () => {
    vi.spyOn(window, "open").mockReturnValue(ventanaFalsa() as unknown as Window);
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response("<html></html>"));
    await abrirMemoria("viga", { project_name: "v" });
    expect(JSON.parse(String((fetchMock.mock.calls[0][1] as RequestInit).body))).toEqual({ project_name: "v" });
  });
});
