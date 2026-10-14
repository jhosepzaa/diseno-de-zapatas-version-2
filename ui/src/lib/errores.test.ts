import { describe, expect, it } from "vitest";
import { errorDeRespuesta, normalizarError } from "./errores";

/**
 * Los cuerpos de error reproducen la FORMA exacta de respuestas reales observadas el
 * 2026-10-13 contra la API local (documentado en docs/contratos_ui_codex.md, UI-D11).
 * Son entradas de transporte, no resultados de ingeniería.
 */
describe("normalizarError", () => {
  it("forma 1 · detail de texto (404 de /api/report con alternative_id inexistente)", () => {
    const e = normalizarError(404, { detail: "La alternativa ALT-NO-EXISTE no está entre las válidas." });
    expect(e).toEqual({
      estado: 404,
      titulo: null,
      mensaje: "La alternativa ALT-NO-EXISTE no está entre las válidas.",
      campos: [],
    });
  });

  it("forma 2 · objeto {error, detail} (422 de validación de dominio)", () => {
    const e = normalizarError(422, { detail: { error: "Datos de entrada inválidos", detail: "Input should be greater than 0" } });
    expect(e.titulo).toBe("Datos de entrada inválidos");
    expect(e.mensaje).toBe("Input should be greater than 0");
  });

  it("forma 3 · lista de Pydantic: conserva la ruta de cada campo sin el prefijo body", () => {
    const e = normalizarError(422, {
      detail: [
        { type: "float_parsing", loc: ["body", "soil", "qadm_kPa"], msg: "Input should be a valid number, unable to parse string as a number" },
        { type: "int_parsing", loc: ["body", "top_n"], msg: "Input should be a valid integer, unable to parse string as an integer" },
      ],
    });
    expect(e.titulo).toBe("La petición no es válida");
    expect(e.campos).toEqual([
      { ruta: "soil.qadm_kPa", mensaje: "Input should be a valid number, unable to parse string as a number" },
      { ruta: "top_n", mensaje: "Input should be a valid integer, unable to parse string as an integer" },
    ]);
    expect(e.mensaje).toContain("soil.qadm_kPa");
  });

  it("sin cuerpo útil no inventa una causa", () => {
    expect(normalizarError(500, null).mensaje).toBe("El servidor respondió 500 sin explicación.");
    expect(normalizarError(502, "Bad Gateway").mensaje).toBe("Bad Gateway");
  });
});

describe("errorDeRespuesta", () => {
  it("lee el cuerpo JSON de una Response", async () => {
    const res = new Response(JSON.stringify({ detail: "texto del servidor" }), { status: 422 });
    const e = await errorDeRespuesta(res);
    expect(e.info.estado).toBe(422);
    expect(e.message).toBe("texto del servidor");
  });

  it("conserva un cuerpo que no es JSON", async () => {
    const e = await errorDeRespuesta(new Response("Internal Server Error", { status: 500 }));
    expect(e.message).toBe("Internal Server Error");
  });
});
