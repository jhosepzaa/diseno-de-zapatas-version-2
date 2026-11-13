import { expect, test } from "@playwright/test";
import { entrar } from "./apoyo";

/**
 * Pestaña 01 · Terreno (fase 4): datos del EMS sin valores por defecto, el lote como polígono y,
 * opcionales, tipo de suelo y zona para el aviso de E.030 art. 65.1. S, TP, TL y V̄s30 no se
 * muestran: la cimentación no los usa. La grilla de ejes tiene su prueba en terreno_grilla.e2e.ts.
 */
test("terreno: E.030 del motor, sin qa por defecto, lote editable y deshacer", async ({ page }) => {
  await entrar(page, "aislada");
  await page.evaluate(() => localStorage.removeItem("zapata:planta:borrador:v1"));
  await page.reload();
  await page.getByRole("tab", { name: /03.*Cimentaciones/ }).click();
  await page.getByRole("tablist", { name: "Pestañas del proyecto" }).getByRole("tab", { name: /Terreno/ }).click();

  const cinta = page.getByRole("toolbar", { name: "Herramientas de Terreno" });
  // Tipo de suelo y zona son opcionales: no figuran entre lo que falta.
  await expect(page.getByText("Faltan datos del proyecto: límite del lote, qa, γ, Df.")).toBeVisible();
  // Lo que la cimentación no usa ya no está en la pestaña.
  await expect(page.getByLabel("Parámetros de sitio de E.030")).toHaveCount(0);
  await expect(page.getByText(/V̄s30/)).toHaveCount(0);

  // Los nombres de los perfiles son los de la Tabla Nº 2 de 2026, que entrega el motor.
  await page.getByRole("radio", { name: "S2 Suelos rígidos" }).click();
  await page.getByRole("radio", { name: "Zona 4" }).click();
  // Elegir el suelo no fija qa: el campo sigue vacío.
  await expect(page.getByText(/Faltan datos del proyecto:.*qa/)).toBeVisible();

  // S3 en Zona 4: el aviso de E.030 art. 65.1, que solo informa.
  await page.getByRole("radio", { name: "S3 Suelos intermedios" }).click();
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
  await page.getByRole("tablist", { name: "Pestañas del proyecto" }).getByRole("tab", { name: /Cimentaciones/ }).click();
  await expect(page.getByRole("toolbar", { name: "Herramientas de Cimentaciones" })).toBeVisible();
});
