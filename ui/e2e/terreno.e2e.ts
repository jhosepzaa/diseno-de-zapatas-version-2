import { expect, test } from "@playwright/test";
import { entrar } from "./apoyo";

/**
 * Pestaña 01 · Terreno (fase 4): tipo de suelo y zona con las tablas de E.030 (2026) que sirve
 * el motor, aviso del art. 65.1, datos del EMS sin valores por defecto y el lote como polígono.
 */
test("terreno: E.030 del motor, sin qa por defecto, lote editable y deshacer", async ({ page }) => {
  await entrar(page, "aislada");
  await page.evaluate(() => localStorage.removeItem("zapata:planta:borrador:v1"));
  await page.reload();
  await page.getByRole("button", { name: "Empezar" }).first().click();
  await page.getByRole("tablist", { name: "Pestañas del proyecto" }).getByRole("tab", { name: /Terreno/ }).click();

  const cinta = page.getByRole("toolbar", { name: "Herramientas de Terreno" });
  await expect(page.getByText(/Faltan datos del proyecto: límite del lote, tipo de suelo, zona sísmica, qa/)).toBeVisible();

  // Los nombres de los perfiles son los de la Tabla Nº 2 de 2026, que entrega el motor.
  await cinta.getByRole("radio", { name: "S2 Suelos rígidos" }).click();
  await cinta.getByRole("radio", { name: "Zona 4" }).click();
  const sitio = page.getByLabel("Parámetros de sitio de E.030");
  await expect(sitio).toContainText("1.10");   // S, Z4 · S2, sin V̄s
  await expect(sitio).toContainText("0.60 s"); // TP
  // Elegir el suelo no fija qa: el campo sigue vacío.
  await expect(page.getByText(/Faltan datos del proyecto:.*qa/)).toBeVisible();

  // S3 en Zona 4: el aviso de E.030 art. 65.1, que solo informa.
  await cinta.getByRole("radio", { name: "S3 Suelos intermedios" }).click();
  await page.getByRole("tab", { name: "Zona", exact: true }).click();
  await expect(page.getByText(/pide elementos de conexión/)).toBeVisible();
  await expect(page.getByText(/Solo informa: no cambia el estado/)).toBeVisible();

  // El lote: forma de partida, vértice añadido y deshacer.
  await cinta.getByRole("button", { name: "Rect.", exact: true }).click();
  await expect(page.getByRole("img", { name: "Límite del terreno de 4 vértices" })).toBeVisible();
  await page.getByRole("button", { name: "Añadir un vértice entre V2 y V3" }).dispatchEvent("pointerdown");
  await expect(page.getByRole("img", { name: "Límite del terreno de 5 vértices" })).toBeVisible();
  await cinta.getByRole("button", { name: "Deshacer", exact: true }).click();
  await expect(page.getByRole("img", { name: "Límite del terreno de 4 vértices" })).toBeVisible();

  // La pestaña 03 sigue siendo el diseño individual, intacto.
  await page.getByRole("tablist", { name: "Pestañas del proyecto" }).getByRole("tab", { name: /Cimentación 3D/ }).click();
  await expect(page.getByRole("toolbar", { name: "Herramientas de Cimentación 3D" })).toBeVisible();
});
