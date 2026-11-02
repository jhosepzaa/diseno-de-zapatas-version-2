import { expect, test } from "@playwright/test";
import { entrar, vigilar } from "./apoyo";

/**
 * Pestaña 03 · Proyecto en planta (fase 8): datos de grupo, propuestas de las reglas,
 * grupos creados desde la planta, aprobación, diseño de la planta con el motor real, estado
 * del proyecto, escena 3D y paso de un grupo al diseño individual.
 */
test("proyecto en planta: agrupar, aprobar, diseñar y abrir un grupo", async ({ page }) => {
  test.setTimeout(240_000);
  const problemas = vigilar(page);
  await entrar(page, "aislada");

  // Cuatro columnas en un lote de 14 × 12 m, con suelo, materiales y criterios declarados.
  await page.evaluate(() => {
    const cargas = (P: number) => [
      { tipo: "CM", P_kN: P, Mx_kNm: 0, My_kNm: 0, Hx_kN: 0, Hy_kN: 0, origen: "manual" },
      { tipo: "CV", P_kN: 0.4 * P, Mx_kNm: 0, My_kNm: 0, Hx_kN: 0, Hy_kN: 0, origen: "manual" },
    ];
    const col = (id: string, x: number, y: number, P: number) => ({
      id, tipo: "columna", seccion: { forma: "cuadrada", bx_m: 0.4, by_m: 0.4, alas: null },
      x_m: x, y_m: y, theta_deg: 0, cargas: cargas(P),
    });
    localStorage.setItem("zapata:planta:borrador:v1", JSON.stringify({
      nombre: "Edificio E2E",
      unidades: { force: "kN", moment: "kN·m", pressure: "kPa", strength: "MPa", length: "m", unit_weight: "kN/m³" },
      terreno: {
        lote: [{ x_m: 0, y_m: 0 }, { x_m: 14, y_m: 0 }, { x_m: 14, y_m: 12 }, { x_m: 0, y_m: 12 }],
        perfil_suelo: "S2", zona_sismica: 4, vs30_m_s: null,
        suelo: { qadm_kPa: 200, pressure_basis: "BRUTA", gamma_kNm3: 18, Df_m: 1.5, surcharge_kPa: 0 },
      },
      elementos: [col("C1", 0.25, 6, 600), col("C2", 5, 6, 900), col("C3", 9, 6, 800), col("C4", 11.5, 2, 500)],
      materiales: { fc_MPa: 21, fy_MPa: 420 },
      resto: { criterios: { holgura_minima_m: 0.1, distancia_busqueda_vecino_m: 8 } },
    }));
  });
  await page.reload();
  await page.getByRole("button", { name: "Empezar" }).first().click();

  // Con columnas en el proyecto, la pestaña 03 abre el proyecto en planta.
  const cinta = page.getByRole("toolbar", { name: "Herramientas del proyecto en planta" });
  await expect(cinta).toBeVisible();

  // Datos de grupo de la conectada: sin ellos no se crea, y se dice qué falta.
  const panel = page.getByRole("complementary", { name: "Grupos y estado del proyecto" });
  await panel.getByRole("tab", { name: "Datos de grupo" }).click();
  await expect(page.getByText(/Falta declarar: modelo de análisis/)).toBeVisible();
  await page.getByLabel("Modelo de análisis").selectOption("ARTICULADO");
  await page.getByLabel("Reparto del par").selectOption("EQUILIBRIO_EN_CIMENTACION");
  await page.getByLabel("Apoyo de la viga").selectOption("SIN_APOYO");
  await page.getByLabel("Peso propio de la viga").selectOption("DESPRECIADO");
  await page.getByLabel("Zapata de lindero, anclaje en X").selectOption("90");
  await page.getByLabel("Zapata de lindero, anclaje en Y").selectOption("90");
  const viga = page.locator(".datos-grupo .fila-3 input");
  await viga.nth(0).fill("0.35");
  await viga.nth(1).fill("0.8");
  await viga.nth(2).fill("0.72");
  await expect(page.locator(".datos-grupo .panel").filter({ hasText: "Conectada" })).toContainText("Completo.");
  await panel.getByRole("tab", { name: "Grupos" }).click();

  // Las reglas proponen; el grupo se crea pendiente.
  await cinta.getByRole("button", { name: "Proponer agrupaciones" }).click();
  const propuestas = page.getByLabel("Agrupaciones propuestas");
  await expect(propuestas).toContainText("R2", { timeout: 90_000 });
  await propuestas.getByRole("listitem").filter({ hasText: "Conectada" }).getByRole("button", { name: "Crear grupo" }).click();
  await expect(page.getByRole("button", { name: "Grupo G1" })).toContainText("Pendiente");

  // C3 y C4: aisladas, desde la planta.
  for (const [id, g] of [["C3", "G2"], ["C4", "G3"]]) {
    await page.getByRole("button", { name: `Columna ${id}` }).dispatchEvent("pointerdown");
    await cinta.getByRole("button", { name: "Aislada", exact: true }).click();
    // Al terminar de crear se limpia la selección: se espera antes de elegir la siguiente.
    await expect(page.getByRole("button", { name: `Grupo ${g}` })).toBeVisible();
  }
  await expect(page.getByRole("button", { name: "Grupo G3" })).toContainText("Aislada · C4");

  // Aprobar cada grupo y diseñar la planta.
  for (const g of ["G1", "G2", "G3"]) {
    const fila = page.getByRole("button", { name: `Grupo ${g}` });
    if ((await fila.getAttribute("aria-pressed")) !== "true") await fila.click();
    await page.getByLabel(`Detalle del grupo ${g}`).getByRole("button", { name: "Aprobar" }).click();
    await expect(fila).toContainText("Aprobado");
  }
  await cinta.getByRole("button", { name: "Diseñar planta" }).click();
  const estado = page.getByLabel("Estado del proyecto", { exact: true });
  await expect(estado).toContainText("m³", { timeout: 120_000 });
  // La conectada queda NO VERIFICADA (TBD-C1 sin declarar) y con ella el proyecto.
  await expect(estado).toContainText("NO VERIFICADA");
  await expect(page.getByRole("button", { name: "Grupo G2" })).toContainText("CONFORME");
  await expect(page.getByRole("button", { name: /Cimentación G1 viga/ })).toBeVisible();

  // La memoria del proyecto, en una pestaña nueva, en las unidades del proyecto (fase 10).
  const emergente = page.waitForEvent("popup");
  await cinta.getByRole("button", { name: "Memoria del proyecto" }).click();
  const memoria = await emergente;
  await expect(memoria.locator("h2", { hasText: "8. Cuadro de cimentaciones" })).toBeVisible({ timeout: 120_000 });
  await expect(memoria.locator("body")).toContainText("Cimentaciones superficiales de concreto armado");
  await expect(memoria.locator("body")).toContainText("Estado del proyecto: NO VERIFICADA");
  await expect(memoria.locator("svg[aria-label='Planta de cimentaciones']")).toBeVisible();
  await memoria.close();

  // Todas las cimentaciones en una sola escena 3D.
  await cinta.getByRole("tab", { name: "3D" }).click();
  await expect(page.locator(".escena-proyecto canvas")).toBeVisible();
  await cinta.getByRole("tab", { name: "Planta" }).click();

  // Un grupo abierto en el diseño individual, con el nombre del proyecto y del grupo.
  await page.getByRole("button", { name: "Grupo G2" }).click();
  await page.getByLabel("Detalle del grupo G2").getByRole("button", { name: "Ver en el diseño individual" }).click();
  await expect(page.getByRole("toolbar", { name: "Herramientas de Cimentación 3D" })).toBeVisible();
  await expect(page.locator(".cima-header")).toContainText("Edificio E2E · G2 (aislada C3)");

  // Al volver, el diseño de la planta sigue ahí.
  await page.getByRole("button", { name: "Proyecto en planta" }).click();
  await expect(page.getByLabel("Estado del proyecto", { exact: true })).toContainText("NO VERIFICADA");

  expect(problemas).toEqual([]);
});
