/**
 * Doble lindero (Fase 13, paso 5): abrir la petición, calcular por su ruta, ver el estado y la memoria.
 * Con la UI y la API reales.
 */
import path from "node:path";
import { expect, test, type Page } from "@playwright/test";
import { vigilar } from "./apoyo";

test.describe.configure({ timeout: 300_000 });

async function abrirPantalla(page: Page): Promise<void> {
  await page.goto("/");
  await expect(page.locator(".cima-header .salud.ok")).toBeVisible();
  await page.getByRole("tab", { name: /03.*Cimentaciones/ }).click();
  const proyecto = page.getByRole("button", { name: "Proyecto en planta" });
  if (await proyecto.count()) await proyecto.click();
  await page.getByRole("button", { name: "Doble lindero" }).click();
  await page.getByRole("button", { name: /Ensayo independiente con JSON/ }).click();
}

test("doble lindero: abre, calcula por su ruta, presenta el estado del motor y abre la memoria", async ({ page, context }) => {
  const problemas = vigilar(page);
  await abrirPantalla(page);
  await expect(page.getByRole("button", { name: "Calcular" })).toBeDisabled();

  await page.getByLabel("Abrir petición de doble lindero").setInputFiles(path.resolve("e2e/fixtures/doble_lindero.json"));
  await expect(page.getByText("Doble lindero de prueba")).toBeVisible();

  const respuesta = page.waitForResponse((r) => r.url().endsWith("/api/design-double-edge"));
  await page.getByRole("button", { name: "Calcular" }).click();
  const r = await respuesta;
  expect(r.status()).toBe(200);
  const j = await r.json();
  expect(j.accepted_count).toBeGreaterThan(0);
  const tabla = page.getByRole("table", { name: "Alternativas" });
  await expect(tabla).toContainText(j.alternatives[0].id);
  await expect(tabla).toContainText(j.alternatives[0].status_label);
  await expect(page.getByText("Vigas de conexión")).toBeVisible();
  // La pantalla no convive con los paneles del diseño individual.
  await expect(page.getByRole("button", { name: "Generar alternativas" })).toHaveCount(0);
  await page.screenshot({ path: "e2e/salida/doble_lindero.png", fullPage: true });

  const pestana = context.waitForEvent("page");
  await tabla.getByRole("button", { name: "Memoria" }).first().click();
  const memoria = await pestana;
  await expect(memoria.locator("body")).toContainText("doble lindero", { timeout: 120_000 });
  await expect(memoria.locator("body")).toContainText(j.alternatives[0].id);
  expect(problemas).toEqual([]);
});

test("doble lindero: un archivo que no es una petición lo dice y no calcula", async ({ page }) => {
  await abrirPantalla(page);
  await page.getByLabel("Abrir petición de doble lindero").setInputFiles({
    name: "otra.json", mimeType: "application/json", buffer: Buffer.from(JSON.stringify({ columns: [] })),
  });
  await expect(page.getByRole("alert")).toContainText("no es una petición de doble lindero");
  await expect(page.getByRole("button", { name: "Calcular" })).toBeDisabled();
});

test("doble lindero: la combinada del extremo de una viga aparece con su largo y su estado", async ({ page }) => {
  const problemas = vigilar(page);
  await abrirPantalla(page);
  await page.getByLabel("Abrir petición de doble lindero").setInputFiles(
    path.resolve("e2e/fixtures/doble_lindero_combinada.json"),
  );
  const respuesta = page.waitForResponse((r) => r.url().endsWith("/api/design-double-edge"));
  await page.getByRole("button", { name: "Calcular" }).click();
  const j = await (await respuesta).json();
  const z = j.alternatives[0].far_lines[0];
  await expect(page.getByText("Combinadas interiores del sistema")).toBeVisible();
  await expect(page.getByRole("cell", { name: `${z.length_m.toFixed(2)} × ${z.width_m.toFixed(2)}` })).toBeVisible();
  await page.screenshot({ path: "e2e/salida/doble_lindero_combinada.png", fullPage: true });
  expect(problemas).toEqual([]);
});

test("doble lindero: los ejes que pasan por una combinada muestran sus dos vanos", async ({ page }) => {
  const problemas = vigilar(page);
  await abrirPantalla(page);
  await page.getByLabel("Abrir petición de doble lindero").setInputFiles(
    path.resolve("e2e/fixtures/doble_lindero_cuatro.json"),
  );
  const respuesta = page.waitForResponse((r) => r.url().endsWith("/api/design-double-edge"));
  await page.getByRole("button", { name: "Calcular" }).click();
  const j = await (await respuesta).json();
  expect(j.alternatives[0].beams.map((v: { label: string }) => v.label)).toEqual(["1/A", "1/E", "2/A", "2/E"]);
  for (const vano of ["1/A", "1/E", "2/A", "2/E"]) {
    await expect(page.getByRole("cell", { name: vano, exact: true })).toBeVisible();
  }
  await expect(page.getByText("Combinadas interiores del sistema")).toBeVisible();
  await page.screenshot({ path: "e2e/salida/doble_lindero_cuatro.png", fullPage: true });
  expect(problemas).toEqual([]);
});
