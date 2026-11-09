import { expect, test } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";
import { abrirDock, calcular, vigilar, type Tipologia } from "./apoyo";
for (const type of ["aislada", "combinada", "conectada", "viga"] as Tipologia[]) {
  test(`${type}: traza real y adaptación móvil`, async ({ page }) => {
    const problems = vigilar(page);
    const source = type === "viga"
      ? JSON.parse(fs.readFileSync(path.resolve("src/test/fixtures/viga.json"), "utf-8")).peticion
      : JSON.parse(fs.readFileSync(path.resolve(`../docs/contratos/c3_c4_ciclo2/${type}_contexto_entrada.json`), "utf-8")).design;
    await page.goto("/"); await expect(page.locator(".cima-header .salud.ok")).toBeVisible();
    await page.locator('input[type="file"]').first().setInputFiles({ name: `${type}.zapata.json`, mimeType: "application/json", buffer: Buffer.from(JSON.stringify({ formato: "zapata-proyecto", version: 1, tipologia: type, peticion: source })) });
    await calcular(page, type); await abrirDock(page, "Traza");
    const trace = page.locator(".explorador"); await expect(trace).toContainText(/entradas · valores en SI/);
    await expect(page.getByRole("searchbox", { name: "Buscar en la traza" })).toBeVisible();
    await page.getByRole("searchbox", { name: "Buscar en la traza" }).fill("E.060"); await expect(trace).toContainText("E.060");
    await page.getByRole("searchbox", { name: "Buscar en la traza" }).clear();
    for (const width of [390, 768]) {
      await page.setViewportSize({ width, height: 900 });
      expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
      await page.screenshot({ path: `e2e/salida/${type}_traza_${width}.png`, fullPage: true });
    }
    expect(problems).toEqual([]);
  });
}

test("aislada: casos sin acciones muestran el rechazo del motor sin error interno", async ({ page }) => {
  const exceptions: string[] = []; page.on("pageerror", error => exceptions.push(error.message));
  const data = JSON.parse(fs.readFileSync(path.resolve("../docs/analisis/integracion_2026_10_16/r1_casos_peticion.json"), "utf-8"));
  await page.goto("/"); await expect(page.locator(".cima-header .salud.ok")).toBeVisible();
  await page.locator('input[type="file"]').first().setInputFiles({ name: "sin-acciones.zapata.json", mimeType: "application/json", buffer: Buffer.from(JSON.stringify({ formato: "zapata-proyecto", version: 1, tipologia: "aislada", peticion: data })) });
  const response = page.waitForResponse(r => r.url().endsWith("/api/design"));
  await calcular(page, "aislada"); expect((await response).status()).toBe(422);
  await expect(page.getByRole("alert")).toContainText(/La carga vertical total debe ser positiva/);
  await expect(page.getByRole("alert")).toBeVisible();
  await expect(page.getByText("Internal Server Error", { exact: true })).toHaveCount(0);
  expect(exceptions).toEqual([]);
});
