/**
 * Impresión de las memorias, sin pasar por el recorrido de la UI: se piden a la API real con
 * las peticiones de las fixtures (las mismas que capturó `ui/scripts/capturar_fixtures.py`),
 * se cargan en Edge y se miden con medios de impresión al ancho útil de un A4.
 *
 * Es una prueba de DIAGNÓSTICO de presentación: el HTML lo redacta el motor
 * (`engine/reports/`), que esta rama no modifica. Lo que desborda se registra en
 * `e2e/salida/impresion_desbordes.json` y se anota como anotación de la prueba; no la hace
 * fallar, porque corregirlo no es de la interfaz. Sí falla si la memoria no se genera o no es
 * la de la alternativa pedida.
 */
import { expect, test } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";
import { SALIDA, desbordesDeImpresion, guardarTexto } from "./apoyo";

const API = process.env.E2E_API_URL ?? "http://127.0.0.1:8000";
const fixture = (n: string) => JSON.parse(fs.readFileSync(path.resolve(`src/test/fixtures/${n}.json`), "utf-8")).peticion;

const CASOS = [
  { nombre: "aislada_ALT-001", ruta: "/api/report", peticion: () => ({ ...fixture("aislada"), alternative_id: "ALT-001" }), id: "ALT-001" },
  { nombre: "combinada_COMB-008", ruta: "/api/report-combined", peticion: () => ({ ...fixture("combinada"), alternative_id: "COMB-008" }), id: "COMB-008" },
  { nombre: "viga", ruta: "/api/report-beam", peticion: () => fixture("viga"), id: null },
  { nombre: "conectada_recomendada", ruta: "/api/report-connected", peticion: () => ({ ...fixture("conectada"), alternative_id: null }), id: null },
];

test.describe.configure({ timeout: 900_000 });

const resumen: Record<string, unknown> = {};

for (const c of CASOS) {
  test(`impresión A4 de la memoria ${c.nombre}`, async ({ page, request }) => {
    const r = await request.post(`${API}${c.ruta}`, { data: c.peticion(), timeout: 800_000 });
    expect(r.status()).toBe(200);
    const html = await r.text();
    guardarTexto(`api_memoria_${c.nombre}.html`, html);
    await page.setContent(html, { waitUntil: "load" });
    if (c.id) await expect(page.locator("body")).toContainText(c.id);
    await page.emulateMedia({ media: "print" });
    await page.pdf({ path: path.join(SALIDA, `api_memoria_${c.nombre}.pdf`), format: "A4", printBackground: true, preferCSSPageSize: true });
    const reglas = await page.evaluate(() =>
      Array.from(document.styleSheets).flatMap((s) => Array.from(s.cssRules).map((x) => x.cssText))
        .filter((t) => /@media print|@page|page-break|break-inside/.test(t)).length);
    const desbordes = await desbordesDeImpresion(page);
    resumen[c.nombre] = { reglas_de_impresion: reglas, desbordes: desbordes.length, ejemplos: desbordes.slice(0, 6) };
    guardarTexto("impresion_desbordes.json", JSON.stringify(resumen, null, 1));
    test.info().annotations.push({ type: "impresión", description: `${c.nombre}: ${reglas} reglas de impresión, ${desbordes.length} elementos desbordan A4` });
  });
}
