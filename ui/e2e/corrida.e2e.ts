/**
 * Zapata corrida (Fase 13): se abre un proyecto con el muro y sus nudos, se conserva el muro al abrir,
 * se calcula por `/design-strip` y la memoria se rotula como corrida. Con la UI y la API reales.
 */
import { expect, test } from "@playwright/test";
import { abrirDock, abrirMemoriaCon, abrirProyecto, calcular, vigilar } from "./apoyo";

test.describe.configure({ timeout: 300_000 });

test("corrida: abrir, calcular por su ruta, sin cajas nulas y memoria propia", async ({ page }) => {
  const problemas = vigilar(page);
  const rutas: string[] = [];
  page.on("request", (r) => {
    if (r.method() === "POST" && /design-(strip|combined)/.test(r.url())) rutas.push(new URL(r.url()).pathname);
  });

  await abrirProyecto(page, "e2e/fixtures/corrida.zapata.json");
  // El muro sobrevive a abrir el archivo: la reescritura de unidades usa el contrato de la corrida.
  await page.getByRole("button", { name: "Datos", exact: true }).first().click();
  await expect(page.getByLabel(/Diseñar como zapata corrida/)).toBeChecked();
  await expect(page.getByLabel("Muro", { exact: true })).toHaveValue("A");

  await calcular(page, "combinada");
  expect(rutas).toContain("/api/design-strip");
  expect(rutas).not.toContain("/api/design-combined");

  await abrirDock(page, "Alternativas");
  await expect(page.locator(".cmp-lista li").first()).toContainText("CONFORME");
  await page.locator(".cmp-lista li").first().getByRole("checkbox").check();
  const memoria = await abrirMemoriaCon(page, () =>
    page.locator(".cmp-tabla th").getByRole("button", { name: "Memoria" }).first().click(),
  );
  await expect(memoria.locator("body")).toContainText("Zapata corrida");
  await expect(memoria.locator("body")).toContainText("por metro");
  await expect(memoria.locator("body")).not.toContainText("Ancho de las franjas");
  expect(problemas).toEqual([]);
});
