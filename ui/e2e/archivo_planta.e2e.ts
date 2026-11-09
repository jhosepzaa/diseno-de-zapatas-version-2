import { expect, test } from "@playwright/test";
import fs from "node:fs";
import { entrar, vigilar } from "./apoyo";

/**
 * Archivo del proyecto en planta (2026-11-02): guardar a medias como borrador, completarlo,
 * abrirlo, guardarlo completo, recientes en Inicio y convertir un diseño individual en
 * proyecto. Con los archivos reales que descarga el navegador.
 */
test("archivo del proyecto en planta: borrador, abrir, completo, recientes y convertir", async ({ page }) => {
  test.setTimeout(180_000);
  const problemas = vigilar(page);
  await entrar(page, "aislada");
  await page.evaluate(() => {
    localStorage.clear();
    localStorage.setItem("zapata:planta:borrador:v1", JSON.stringify({
      nombre: "Edificio E2E archivo",
      unidades: { force: "kN", moment: "kN·m", pressure: "kPa", strength: "MPa", length: "m", unit_weight: "kN/m³" },
      terreno: {
        lote: [{ x_m: 0, y_m: 0 }, { x_m: 14, y_m: 0 }, { x_m: 14, y_m: 12 }, { x_m: 0, y_m: 12 }],
        perfil_suelo: "S2", zona_sismica: 4, vs30_m_s: null,
        suelo: { qadm_kPa: null, pressure_basis: "BRUTA", gamma_kNm3: 18, Df_m: 1.5, surcharge_kPa: 0 },
      },
      elementos: [{ id: "C1", tipo: "columna", seccion: { forma: "cuadrada", bx_m: 0.4, by_m: 0.4, alas: null },
        x_m: 5, y_m: 6, theta_deg: 0, cargas: [{ tipo: "CM", P_kN: 900, Mx_kNm: 0, My_kNm: 0, Hx_kN: 0, Hy_kN: 0, origen: "manual" }] }],
      materiales: { fc_MPa: 21, fy_MPa: null },
      resto: {},
    }));
  });
  await page.reload();
  await page.getByRole("tab", { name: /03.*Cimentaciones/ }).click();
  const cabecera = page.locator(".cima-header");
  await expect(cabecera.getByText("● Sin guardar")).toBeVisible();

  // 1. A medias: se guarda como borrador y dice qué falta.
  let descarga = page.waitForEvent("download");
  await cabecera.getByRole("button", { name: /Guardar/ }).click();
  const borrador = await (await descarga).path();
  await expect(page.locator(".aviso-flotante")).toContainText("Guardado como BORRADOR");
  await expect(page.locator(".aviso-flotante")).toContainText("Falta: qa, fy.");
  await expect(cabecera.getByText("● Sin guardar")).toHaveCount(0);
  const archivo = JSON.parse(fs.readFileSync(borrador!, "utf-8"));
  expect(archivo.borrador).toBe(true);
  expect(archivo.faltantes).toEqual(["qa", "fy"]);

  // 2. Completado fuera del programa y abierto: va directo a las cimentaciones.
  archivo.terreno.suelo.qadm_kPa = 200;
  archivo.materiales.fy_MPa = 420;
  page.on("dialog", (d) => d.accept());
  await page.locator('input[aria-label="Abrir un proyecto en planta"]').setInputFiles({
    name: "completado.zapata.json", mimeType: "application/json", buffer: Buffer.from(JSON.stringify(archivo)),
  });
  await expect(page.locator(".aviso-flotante")).toContainText("«completado.zapata.json» abierto.");
  await expect(page.getByRole("toolbar", { name: "Herramientas del proyecto en planta" })).toBeVisible();

  // Abierto, el proyecto coincide con su archivo: no hay cambios sin guardar.
  await expect(cabecera.getByText("● Sin guardar")).toHaveCount(0);
  // 3. Guardado de nuevo: ahora es un proyecto completo.
  descarga = page.waitForEvent("download");
  await cabecera.getByRole("button", { name: /Guardar/ }).click();
  const completo = JSON.parse(fs.readFileSync((await (await descarga).path())!, "utf-8"));
  expect(completo.borrador).toBeUndefined();
  expect((await descarga).suggestedFilename()).toBe("Edificio-E2E-archivo-planta.zapata.json");
  await expect(page.locator(".aviso-flotante")).toContainText("Proyecto guardado.");

  // 4. Recientes en Inicio.
  await page.locator(".cima-header .brand-btn").click();
  await page.getByText("Archivos recientes", { exact: true }).click();
  const recientes = page.getByLabel("Proyectos en planta recientes");
  await expect(recientes).toContainText("Edificio E2E archivo");
  await expect(recientes).toContainText("completo");
  await page.getByText("Archivos recientes", { exact: true }).click();

  // 5. Un diseño individual convertido en proyecto de un grupo; falta el lote.
  await page.getByRole("tab", { name: /03.*Cimentaciones/ }).click();
  await page.getByRole("tablist", { name: "Pestañas del proyecto" }).getByRole("tab", { name: /Cimentaciones/ }).click();
  await page.getByRole("button", { name: "Diseño individual" }).click();
  await page.getByRole("button", { name: "Convertir en proyecto" }).click();
  await expect(page.locator(".aviso-flotante")).toContainText("convertido en un proyecto de un grupo");
  await expect(page.locator(".aviso-flotante")).toContainText("Falta: límite del lote.");
  await expect(page.getByRole("toolbar", { name: "Herramientas de Terreno" })).toBeVisible();

  expect(problemas).toEqual([]);
});
