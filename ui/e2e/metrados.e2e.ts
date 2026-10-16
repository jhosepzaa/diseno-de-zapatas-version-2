/**
 * Pestaña Metrados con la UI y la API reales: lo que se ve es lo que entregó el motor para
 * cada alternativa aceptada, sin totales, y a 390 px la página no se desplaza en horizontal
 * (la tabla se desplaza dentro de su caja).
 */
import { expect, test } from "@playwright/test";
import { abrirDock, calcular, declararObligatorios, entrar, vigilar } from "./apoyo";

test.describe.configure({ timeout: 900_000 });

test("combinada: una fila por aceptada, valores del motor y sin totales", async ({ page }) => {
  const problemas = vigilar(page);
  const respuesta = page.waitForResponse((r) => r.url().endsWith("/api/design-combined") && r.status() === 200, { timeout: 300_000 });
  await entrar(page, "combinada");
  await declararObligatorios(page, "combinada");
  await calcular(page, "combinada");
  const datos = await (await respuesta).json();
  await abrirDock(page, "Metrados");
  const region = page.getByRole("region", { name: "Metrados por alternativa" });
  const tabla = region.getByRole("table");
  await expect(tabla.locator("tbody tr")).toHaveCount(datos.comparison.length);
  const primera = tabla.locator("tbody tr").first();
  await expect(primera).toContainText(datos.comparison[0].id);
  await expect(primera).toContainText(datos.comparison[0].concrete_volume_m3.toFixed(2));
  await expect(region.getByText(/total/i)).toHaveCount(0);

  await page.screenshot({ path: "e2e/salida/metrados_combinada.png" });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.screenshot({ path: "e2e/salida/metrados_combinada_390.png" });
  const desborde = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(desborde).toBeLessThanOrEqual(0);
  expect(problemas).toEqual([]);
});

test("viga: la pestaña dice que su contrato no trae metrados", async ({ page }) => {
  await entrar(page, "viga");
  await calcular(page, "viga");
  await abrirDock(page, "Metrados");
  await expect(page.getByText(/su contrato no entrega metrados/)).toBeVisible();
});
