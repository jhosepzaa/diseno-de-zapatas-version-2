import { expect, test } from "@playwright/test";
import { entrar } from "./apoyo";

/**
 * Grilla de ejes de la pestaña Terreno: ayuda de dibujo. Se crea desde el lote, sus separaciones se
 * editan y los vértices que están sobre un eje se mueven con él; el imán pega el arrastre a los ejes.
 */
test("terreno: grilla de ejes, separaciones editables y vértices que siguen a los ejes", async ({ page }) => {
  await entrar(page, "aislada");
  await page.evaluate(() => localStorage.removeItem("zapata:planta:borrador:v1"));
  await page.reload();
  await page.getByRole("tablist", { name: "Pestañas del proyecto" }).getByRole("tab", { name: /Terreno/ }).click();
  const cinta = page.getByRole("toolbar", { name: "Herramientas de Terreno" });
  const lote = page.locator(".terreno-plano polygon.lote");

  // Sin lote, la grilla del lote no se puede crear; con él, un eje por cada vértice.
  await expect(cinta.getByRole("button", { name: "Grilla del lote" })).toBeDisabled();
  await cinta.getByRole("button", { name: "Rect.", exact: true }).click();
  await expect(lote).toHaveAttribute("points", "0,0 14,0 14,-12 0,-12");
  await cinta.getByRole("button", { name: "Grilla del lote" }).click();
  await expect(page.getByLabel("Grilla de 2 por 2 ejes")).toBeVisible();
  const ab = page.getByLabel("Separación entre los ejes A y B");
  await expect(ab).toHaveValue("14");

  // Cambiar una separación mueve los vértices que estaban sobre el eje B; es un solo paso del historial.
  await ab.fill("16.5");
  await ab.press("Enter");
  await expect(lote).toHaveAttribute("points", "0,0 16.5,0 16.5,-12 0,-12");
  await cinta.getByRole("button", { name: "Deshacer", exact: true }).click();
  await expect(lote).toHaveAttribute("points", "0,0 14,0 14,-12 0,-12");
  await expect(ab).toHaveValue("14");
  // Una separación nula no se acepta: el campo vuelve a su valor.
  await ab.fill("0");
  await ab.press("Enter");
  await expect(ab).toHaveValue("14");

  // Un eje más, y el lote no cambia: solo siguen a la grilla los vértices que están sobre un eje.
  await page.getByRole("button", { name: "Añadir un eje vertical" }).click();
  await expect(page.getByLabel("Grilla de 3 por 2 ejes")).toBeVisible();
  await expect(page.getByLabel("Separación entre los ejes B y C")).toHaveValue("14");
  await expect(lote).toHaveAttribute("points", "0,0 14,0 14,-12 0,-12");

  // Encajar: un vértice fuera de los ejes vuelve al más cercano.
  await page.getByRole("tab", { name: "Lote", exact: true }).click();
  await page.getByLabel("X de V2", { exact: true }).fill("13.3");
  await page.getByLabel("X de V2", { exact: true }).press("Enter");
  await expect(lote).toHaveAttribute("points", "0,0 13.3,0 14,-12 0,-12");
  await cinta.getByRole("button", { name: "Encajar lote" }).click();
  await expect(lote).toHaveAttribute("points", "0,0 14,0 14,-12 0,-12");

  // Los ejes se ocultan desde la cinta, y la grilla se recuerda al recargar.
  await cinta.getByRole("button", { name: "Ver ejes" }).click();
  await expect(page.getByLabel(/Grilla de 3 por 2 ejes/)).toHaveCount(0);
  await cinta.getByRole("button", { name: "Ver ejes" }).click();
  await expect(page.getByLabel("Grilla de 3 por 2 ejes")).toBeVisible();
  await page.reload();
  await page.getByRole("tablist", { name: "Pestañas del proyecto" }).getByRole("tab", { name: /Terreno/ }).click();
  await expect(page.getByLabel("Grilla de 3 por 2 ejes")).toBeVisible();

  // Quitar la grilla no toca el lote.
  await page.getByRole("tab", { name: "Grilla", exact: true }).click();
  await page.getByRole("button", { name: "Quitar la grilla" }).click();
  await expect(page.getByLabel(/Grilla de/)).toHaveCount(0);
  await expect(lote).toHaveAttribute("points", "0,0 14,0 14,-12 0,-12");
});

test("terreno: ejes con coordenada negativa amplían el lote detrás del (0, 0) de ETABS", async ({ page }) => {
  await entrar(page, "aislada");
  await page.evaluate(() => localStorage.removeItem("zapata:planta:borrador:v1"));
  await page.reload();
  await page.getByRole("tablist", { name: "Pestañas del proyecto" }).getByRole("tab", { name: /Terreno/ }).click();
  const cinta = page.getByRole("toolbar", { name: "Herramientas de Terreno" });
  const lote = page.locator(".terreno-plano polygon.lote");
  await cinta.getByRole("button", { name: "Rect.", exact: true }).click();
  await cinta.getByRole("button", { name: "Grilla del lote" }).click();

  // Un eje antes del A, a la separación del primer tramo: queda en X = −14 y los rótulos se corren.
  await page.getByRole("button", { name: "Anteponer un eje vertical al primero" }).click();
  await expect(page.getByLabel("Grilla de 3 por 2 ejes")).toBeVisible();
  const a = page.getByLabel("Coordenada X del eje A");
  await expect(a).toHaveValue("-14");
  await expect(page.getByLabel("Coordenada X del eje B")).toHaveValue("0");
  // Su coordenada se escribe a mano; no puede pasar a su vecino.
  await a.fill("-3");
  await a.press("Enter");
  await expect(a).toHaveValue("-3");
  await a.fill("2");
  await a.press("Enter");
  await expect(a).toHaveValue("-3");
  await expect(page.getByLabel("Separación entre los ejes A y B")).toHaveValue("3");

  // El contorno de la grilla pasa a ser el lote, con la parte negativa.
  await page.getByRole("button", { name: "Usar el contorno de la grilla como lote" }).click();
  await expect(lote).toHaveAttribute("points", "-3,0 14,0 14,-12 -3,-12");
});
