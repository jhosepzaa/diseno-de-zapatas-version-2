import assert from "node:assert/strict";
import test from "node:test";
import { errorDeRespuesta, normalizarError } from "../ui/src/lib/errores.ts";
import { build } from "../ui/node_modules/esbuild/lib/main.js";

test("conserva errores de texto y de objeto del servidor", async () => {
  assert.equal(normalizarError(422, { detail: "Combinación incompatible" }).mensaje, "Combinación incompatible");
  const error = await errorDeRespuesta(new Response(JSON.stringify({
    detail: { error: "Datos inválidos", detail: "Use un solo modo de cargas" },
  }), { status: 422 }));
  assert.equal(error.message, "Datos inválidos: Use un solo modo de cargas");
});

test("conserva todos los mensajes de validación con la ubicación de campo", () => {
  const error = normalizarError(422, { detail: [
    { loc: ["body", "columns", 0, "bx_m"], msg: "Input should be greater than 0", input: "dato privado" },
    { loc: ["body", "beam", "support_mode"], msg: "Field required" },
  ] });
  assert.deepEqual(error.campos.map((campo) => campo.ruta), ["columns.0.bx_m", "beam.support_mode"]);
  assert.equal(error.mensaje, "columns.0.bx_m: Input should be greater than 0 · beam.support_mode: Field required");
  assert.ok(!error.mensaje.includes("dato privado"));
});

test("un objeto desconocido no se presenta como object Object", () => {
  assert.equal(normalizarError(500, { otro: 1 }).mensaje, "El servidor respondió 500 sin explicación.");
  assert.equal(normalizarError(500, null).mensaje, "El servidor respondió 500 sin explicación.");
});

test("respuestas no JSON conservan el texto y el estado HTTP", async () => {
  const error = await errorDeRespuesta(new Response("Servidor no disponible", { status: 503 }));
  assert.equal(error.message, "Servidor no disponible");
  assert.equal(error.info.estado, 503);
});

test("abrir un proyecto rechazado conserva el campo y el estado de la API", async (contexto) => {
  const compilado = await build({
    entryPoints: [new URL("../ui/src/lib/project.ts", import.meta.url).pathname.slice(1)],
    bundle: true, write: false, format: "esm", platform: "node",
  });
  const cliente = await import(`data:text/javascript;base64,${Buffer.from(compilado.outputFiles[0].text).toString("base64")}`);
  contexto.mock.method(globalThis, "fetch", async () => new Response(JSON.stringify({ detail: [{
    loc: ["body", "request", "soil", "qadm_kPa"], msg: "Field required", type: "missing",
  }] }), { status: 422 }));
  const archivo = new File([JSON.stringify({
    formato: "zapata-proyecto", version: 1, tipologia: "aislada", peticion: {},
  })], "incompleto.zapata.json");
  await assert.rejects(cliente.abrirProyecto(archivo), (error) => {
    assert.equal(error.name, "ErrorDeApi");
    assert.equal(error.info.estado, 422);
    assert.equal(error.info.campos[0].ruta, "request.soil.qadm_kPa");
    return true;
  });
});
