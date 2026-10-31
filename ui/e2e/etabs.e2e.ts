import { expect, test } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";
import { entrar } from "./apoyo";

/**
 * Pestaña 02 · lectura de ETABS 22 (fase 6). Abrir ETABS en una prueba no es posible, así que
 * SOLO la lectura se sustituye por la real del modelo «MOD 01 1908 V1 PLACA 1a», guardada por la
 * sesión de planta (`tests/etabs/datos/placa1a_lectura.json`). La propuesta de casos, la de
 * elementos, la asignación, la vista previa y la aplicación son las rutas reales de la API.
 */
const LECTURA = JSON.parse(fs.readFileSync(path.resolve("../tests/etabs/datos/placa1a_lectura.json"), "utf-8"));

test("etabs: leer, importar columnas, elegir casos, vista previa y aplicar cargas", async ({ page }) => {
  test.setTimeout(120_000);
  await entrar(page, "aislada");

  // Lectura sustituida; la propuesta de correspondencia la da la API real.
  await page.route("**/api/planta/etabs/leer", async (route) => {
    // Directo a la API (puerto 8000), sin pasar por el proxy del servidor de desarrollo.
    const r = await page.request.post("http://localhost:8000/api/planta/etabs/correspondencia/propuesta",
      { data: { lectura: LECTURA }, timeout: 60_000 });
    expect(r.ok(), await r.text()).toBe(true);
    const casos = (LECTURA.casos as { nombre: string; tipo: string | null; componentes: unknown[] }[])
      .map((c) => [c.nombre, c.componentes.length ? "Combinación" : (c.tipo ?? "")]);
    await route.fulfill({
      json: {
        lectura: LECTURA, propuesta: await r.json(),
        resumen: { version_etabs: LECTURA.version_etabs, archivo: LECTURA.archivo, apoyos: LECTURA.apoyos.length,
          empotrados: 32, casos, avisos: [] },
      },
    });
  });

  // Un proyecto en planta con lote, suelo y materiales (los pide el archivo v2), sin elementos.
  await page.evaluate(() => {
    localStorage.setItem("zapata:planta:borrador:v1", JSON.stringify({
      nombre: "Edificio PLACA 1a",
      unidades: { force: "tonf", moment: "tonf·m", pressure: "kgf/cm²", strength: "kgf/cm²", length: "m", unit_weight: "tonf/m³" },
      terreno: {
        lote: [{ x_m: -1, y_m: -1 }, { x_m: 20, y_m: -1 }, { x_m: 20, y_m: 30 }, { x_m: -1, y_m: 30 }],
        perfil_suelo: "S2", zona_sismica: 4, vs30_m_s: null,
        suelo: { qadm_kPa: 2.0, pressure_basis: "BRUTA", gamma_kNm3: 1.8, Df_m: 1.5, surcharge_kPa: 0 },
      },
      elementos: [],
      materiales: { fc_MPa: 210, fy_MPa: 4200 },
    }));
  });
  await page.reload();
  await page.getByRole("button", { name: "Empezar" }).first().click();
  await page.getByRole("tablist", { name: "Pestañas del proyecto" }).getByRole("tab", { name: /Columnas y Placas/ }).click();

  await page.getByRole("button", { name: "Extraer de ETABS 22" }).click();
  await page.getByLabel("Ruta del modelo de ETABS").fill("D:\\Practicas ING AYALA\\MOD 01 1908 V1 PLACA 1a.EDB");
  await page.getByRole("button", { name: "Leer modelo" }).click();
  await expect(page.getByText(/92 apoyos \(32 empotrados\)/)).toBeVisible();

  // Elementos: 29 propuestos. Los que se superponen vienen sin marcar; C2, C6 (en L) y P3 no se importan.
  const lista = page.getByRole("list", { name: "Elementos propuestos desde ETABS" });
  await expect(lista.getByRole("listitem")).toHaveCount(29);
  await expect(lista.getByRole("listitem").filter({ hasText: "C3" }).first()).toContainText("se superpone con P1C");
  await expect(lista.getByRole("listitem").filter({ hasText: "C3" }).first().getByRole("checkbox")).not.toBeChecked();
  await expect(page.getByText(/3 no se importan/)).toBeVisible(); // C2 y C6 (en L) y el muro P3
  const importar = page.getByRole("button", { name: /^Importar \d+ elementos$/ });
  const n = Number((await importar.textContent())!.match(/\d+/)![0]);
  expect(n).toBeGreaterThan(0);
  await importar.click();
  await expect(page.getByText(`Importados ${n} elementos.`, { exact: false })).toBeVisible();

  // Correspondencia: la propuesta es la declarada por el proyectista en C1.
  for (const [t, caso] of [["CM", "CM"], ["CV", "CV"], ["SX", "Sismox"], ["SY", "Sismoy"]]) {
    await expect(page.getByRole("button", { name: `Quitar ${caso} de ${t}` })).toBeVisible();
  }
  await page.getByRole("button", { name: "Vista previa de las cargas" }).click();
  const aplicar = page.getByRole("button", { name: /^Aplicar cargas a \d+ elementos$/ });
  await expect(aplicar).toBeVisible();
  await aplicar.click();
  await expect(page.getByText(/Cargas de ETABS aplicadas a \d+ elementos\./)).toBeVisible();

  // De vuelta en la lista: los importados ya tienen cargas.
  await page.getByRole("button", { name: "Volver a la lista" }).click();
  await expect(page.getByRole("img", { name: `Planta con ${n} elementos` })).toBeVisible();
});
