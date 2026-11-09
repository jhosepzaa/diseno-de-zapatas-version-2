import { expect, test } from "@playwright/test";
import { entrar } from "./apoyo";

/**
 * Pestaña 02 · Columnas y Placas (fase 5): insertar en la planta, cargas por tipo sin combinar,
 * rotar, duplicar, eliminar, deshacer, ejes automáticos y el aviso «sin cargas».
 */
test("columnas y placas: insertar, cargas, editar y deshacer", async ({ page }) => {
  await entrar(page, "aislada");
  await page.evaluate(() => localStorage.removeItem("zapata:planta:borrador:v1"));
  await page.reload();
  await page.getByRole("tab", { name: /03.*Cimentaciones/ }).click();
  const pestanas = page.getByRole("tablist", { name: "Pestañas del proyecto" });

  // Un lote rectangular desde Terreno, para tener dónde poner las columnas.
  await pestanas.getByRole("tab", { name: /Terreno/ }).click();
  await page.getByRole("toolbar", { name: "Herramientas de Terreno" }).getByRole("button", { name: "Rect.", exact: true }).click();

  await pestanas.getByRole("tab", { name: /Columnas y Placas/ }).click();
  const cinta = page.getByRole("toolbar", { name: "Herramientas de Columnas y Placas" });
  const planta = page.getByRole("img", { name: /Planta con \d+ elementos/ });

  // Dos columnas: pulsar sobre la planta con el modo «Columna».
  await cinta.getByRole("button", { name: "Columna", exact: true }).click();
  const caja = (await planta.boundingBox())!;
  await page.mouse.click(caja.x + caja.width * 0.4, caja.y + caja.height * 0.5);
  await page.mouse.click(caja.x + caja.width * 0.6, caja.y + caja.height * 0.5);
  await page.keyboard.press("Escape");
  await expect(page.getByRole("img", { name: "Planta con 2 elementos" })).toBeVisible();
  await expect(page.getByLabel("Barra de estado")).toContainText("2 sin cargas");

  // Cargas por tipo: se guardan tal cual, sin combinar.
  await page.getByRole("button", { name: "Columna C1" }).dispatchEvent("pointerdown");
  await page.getByLabel("P de CM").fill("90");
  await page.getByLabel("P de CV").fill("25");
  await expect(page.getByLabel("Barra de estado")).toContainText("1 sin cargas");

  // Rotar, duplicar, eliminar y deshacer.
  await cinta.getByRole("button", { name: "Rotar 90°" }).click();
  await expect(page.getByLabel("θ (°)")).toHaveValue("90");
  await cinta.getByRole("button", { name: "Duplicar" }).click();
  await expect(page.getByRole("img", { name: "Planta con 3 elementos" })).toBeVisible();
  await cinta.getByRole("button", { name: "Eliminar" }).click();
  await expect(page.getByRole("img", { name: "Planta con 2 elementos" })).toBeVisible();
  await cinta.getByRole("button", { name: "Deshacer" }).click();
  await expect(page.getByRole("img", { name: "Planta con 3 elementos" })).toBeVisible();

  // La placa en L se dibuja pero queda fuera de alcance (DI-3). La rectangular es una columna
  // alargada (P12-1 A) y sí se diseña: no lleva ese aviso.
  await cinta.getByRole("button", { name: "Placa en L", exact: true }).click();
  await page.mouse.click(caja.x + caja.width * 0.5, caja.y + caja.height * 0.3);
  await page.keyboard.press("Escape");
  await expect(page.getByText(/fuera de alcance \(DI-3\)/).first()).toBeVisible();

  // El borrador se recuerda al volver a la pestaña.
  await pestanas.getByRole("tab", { name: /Cimentaciones/ }).click();
  await pestanas.getByRole("tab", { name: /Columnas y Placas/ }).click();
  await expect(page.getByRole("img", { name: "Planta con 4 elementos" })).toBeVisible();
});
