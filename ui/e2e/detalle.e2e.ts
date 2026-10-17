import { expect, test, type Page } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";
async function detail(page: Page) {
  const close = page.getByRole("button", { name: "Cerrar datos" }); if (await close.isVisible()) await close.click();
  await page.getByRole("tab", { name: "C3 / C4", exact: true }).click();
  await page.getByRole("button", { name: "Completo", exact: true }).click();
}
function watch(page: Page) {
  const errors: string[] = [];
  page.on("pageerror", e => errors.push(e.message));
  page.on("console", m => { if (m.type() === "error" || m.type() === "warning") errors.push(m.text()); });
  page.on("response", r => { if (r.status() >= 400 && !r.url().endsWith("favicon.ico")) errors.push(`HTTP ${r.status()} ${r.url()}`); });
  return errors;
}
test("detalle C3 y C4: motor real, memoria, desfase y móvil", async ({ page }) => {
  const errors = watch(page);
  await page.goto("/"); await expect(page.getByText("Motor conectado")).toBeVisible();
  await page.getByRole("button", { name: "Empezar", exact: true }).first().click(); await detail(page);
  await page.getByRole("button", { name: "Usar ejemplo sintético" }).click();
  const c3 = page.waitForResponse(r => r.url().endsWith("/api/column-transfer/check"));
  await page.getByRole("button", { name: "Verificar detalle" }).click();
  const r3 = await c3; expect(r3.status()).toBe(200); const data3 = await r3.json();
  await expect(page.getByRole("region", { name: "Resultado del detalle" })).toContainText(data3.overall_status);
  await page.getByRole("button", { name: "C4 · Sección comercial", exact: true }).click();
  await page.getByRole("button", { name: "Usar ejemplo sintético" }).click();
  const c4 = page.waitForResponse(r => r.url().endsWith("/api/beam-layout/check"));
  await page.getByRole("button", { name: "Verificar detalle" }).click();
  const r4 = await c4; expect(r4.status()).toBe(200); const data4 = await r4.json(); expect(data4.complete_beam_design).toBe(false);
  await expect(page.getByRole("region", { name: "Resultado del detalle" })).toContainText(data4.overall_status);
  await page.getByRole("textbox", { name: "beam.section_id", exact: true }).fill("Editada después del cálculo");
  await expect(page.getByText(/Los datos cambiaron después de esta verificación/)).toBeVisible();
  const original = page.waitForRequest(r => r.url().endsWith("/api/beam-layout/report"));
  const popup = page.waitForEvent("popup"); await page.getByRole("button", { name: "Memoria del detalle calculado" }).click();
  expect((await original).postDataJSON().section_id).toBe(data4.request.section_id);
  const report = await popup; await expect(report).not.toHaveTitle(/Generando memoria/); await expect(report.locator("body")).toContainText(data4.request.section_id); await report.close();
  await page.getByRole("tab", { name: "Resultados", exact: true }).click(); await page.getByRole("tab", { name: "C3 / C4", exact: true }).click();
  await expect(page.getByRole("textbox", { name: "beam.section_id", exact: true })).toHaveValue("Editada después del cálculo");
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
  fs.mkdirSync("e2e/salida", { recursive: true }); await page.screenshot({ path: "e2e/salida/detalle_movil.png", fullPage: true });
  expect(errors).toEqual([]);
});
for (const type of ["aislada", "combinada", "conectada"]) test(`C3 asociación real desde ${type}`, async ({ page }) => {
  const errors = watch(page);
  const input = JSON.parse(fs.readFileSync(path.resolve(`../docs/contratos/c3_c4_ciclo2/${type}_asociada_entrada.json`), "utf-8"));
  await page.goto("/"); await expect(page.getByText("Motor conectado")).toBeVisible();
  await page.locator('input[type="file"]').first().setInputFiles({ name: "proyecto.zapata.json", mimeType: "application/json", buffer: Buffer.from(JSON.stringify({ formato: "zapata-proyecto", version: 1, tipologia: type, peticion: input.source.design })) });
  const calculate = page.locator("header").getByRole("button", { name: type === "aislada" ? "Generar alternativas" : "Calcular", exact: true });
  await expect(calculate).toBeEnabled(); await calculate.click(); await expect(page.locator("header").getByRole("button", { name: "Calculando…" })).toHaveCount(0, { timeout: 180_000 });
  await detail(page);
  await page.locator('.detalle-import input').setInputFiles({ name: "detalle.json", mimeType: "application/json", buffer: Buffer.from(JSON.stringify({ format: "CIMA-detalle-1", mode: "associated", input: input.transfer })) });
  const context = page.waitForResponse(r => r.url().endsWith("/api/column-transfer/association-context"));
  await page.getByRole("button", { name: "Obtener contexto del motor" }).click(); const cr = await context; expect(cr.status()).toBe(200); const ctx = await cr.json();
  const expectedContext = JSON.parse(fs.readFileSync(path.resolve(`../docs/contratos/c3_c4_ciclo2/${type}_contexto_salida.json`), "utf-8"));
  const expectedAlternative = expectedContext.alternatives.find((a: { key: string }) => a.key === input.selection.alternative_key);
  const alt = ctx.alternatives.find((a: { display_id: string }) => a.display_id === expectedAlternative.display_id);
  expect(alt).toBeTruthy();
  const expectedElement = expectedContext.elements.find((e: { key: string }) => e.key === input.selection.element_key);
  const element = ctx.elements.find((e: { label: string }) => e.label === expectedElement.label);
  const supports = alt.supports.filter((s: { element_key: string }) => s.element_key === element.key); expect(supports).toHaveLength(1);
  await page.getByLabel("Alternativa del detalle").selectOption(alt.key); await page.getByLabel("Elemento del detalle").selectOption(element.key); await page.getByLabel("Apoyo del detalle").selectOption(supports[0].key);
  await page.getByRole("button", { name: "Copiar geometría y acciones del apoyo" }).click();
  const result = page.waitForResponse(r => r.url().endsWith("/api/column-transfer/associated/check"));
  await page.getByRole("button", { name: "Verificar detalle" }).click(); const res = await result; expect(res.status()).toBe(200); const body = await res.json(); expect(body.association_status).toBe("PASS"); expect(body.foundation_compliance_assessed).toBe(false);
  await expect(page.getByRole("region", { name: "Resultado del detalle" })).toContainText(body.overall_status); expect(errors).toEqual([]);
});
