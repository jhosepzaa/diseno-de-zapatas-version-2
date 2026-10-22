/**
 * Recorrido de navegador de las cuatro capacidades, con la UI y la API reales.
 *
 * Por cada tipología: entrar con el ejemplo, declarar lo que el programa no supone, calcular,
 * comprobar el resumen y que la consola quede limpia, y abrir la memoria de cálculo por los
 * DOS caminos que ofrece la interfaz —el comparador y el botón de la vista de resultados— con
 * el bloqueador de ventanas emergentes activo (`playwright.config.ts`). Cada memoria se
 * guarda en pantalla, con medios de impresión y en PDF A4 (`e2e/salida/`) para revisarla.
 *
 * Lo que se exige de la memoria: que se abra en una pestaña nueva, que sea la de la
 * alternativa pedida y que no presente como conforme lo que el motor no declara conforme.
 */
import { expect, test, type Page } from "@playwright/test";
import {
  abrirDock, abrirMemoriaCon, abrirProyecto, calcular, declararObligatorios, entrar, guardarTexto, registrarMemoria, vigilar,
} from "./apoyo";

test.describe.configure({ timeout: 900_000 });

async function memoriaDesdeComparador(page: Page, id: string): Promise<Page> {
  await abrirDock(page, "Alternativas");
  await page.locator(".cmp-lista li", { hasText: id }).getByRole("checkbox").check();
  const boton = page.locator(".cmp-tabla th", { hasText: id }).getByRole("button", { name: "Memoria" });
  return abrirMemoriaCon(page, () => boton.click());
}

test("aislada: cálculo, comparador y memoria", async ({ page }) => {
  const problemas = vigilar(page);
  await entrar(page, "aislada");
  await calcular(page, "aislada");
  await abrirDock(page, "Resultados");
  const dock = page.locator("section.dock");
  await expect(dock).toContainText(/\d+ geometrías · \d+ alternativas/);
  guardarTexto("aislada_resumen.txt", await dock.innerText());

  await test.step("memoria de ALT-001 desde el comparador", async () => {
    const v = await memoriaDesdeComparador(page, "ALT-001");
    const { texto } = await registrarMemoria(v, "aislada_ALT-001_comparador");
    expect(texto).toContain("ALT-001");
    await v.close();
  });

  await test.step("memoria desde la vista de resultados", async () => {
    await abrirDock(page, "Resultados");
    const boton = page.getByRole("button", { name: /^Generar memoria de ALT-\d+/ });
    const id = (await boton.innerText()).match(/ALT-\d+/)![0];
    const v = await abrirMemoriaCon(page, () => boton.click());
    const { texto } = await registrarMemoria(v, `aislada_${id}_vista`);
    expect(texto).toContain(id);
    await v.close();
  });

  expect(problemas).toEqual([]);
});

test("combinada: cálculo, comparador y memoria de COMB-008", async ({ page }) => {
  const problemas = vigilar(page);
  await entrar(page, "combinada");
  await declararObligatorios(page, "combinada");
  await calcular(page, "combinada");
  await abrirDock(page, "Resultados");
  const dock = page.locator("section.dock");
  await expect(dock).toContainText(/\d+ evaluadas · \d+ aceptadas, de ellas \d+ conformes/);
  guardarTexto("combinada_resumen.txt", await dock.innerText());

  await test.step("visor principal: cualquier alternativa del Top-N, con su armado orientativo", async () => {
    // 2026-10-22: la vista 3D salió de Resultados; el visor principal elige la alternativa.
    await expect(page.locator("section.dock canvas")).toHaveCount(0);
    // El dock «Completo» tapa el visor: se oculta para mirarlo, como haría el usuario.
    await page.getByRole("button", { name: "Ocultar", exact: true }).click();
    const visor = page.locator("main .cima-view").first();
    const selector = page.getByRole("combobox", { name: "Alternativa en el modelo" });
    const opciones = await selector.locator("option").allTextContents();
    expect(opciones.length).toBeGreaterThan(1);
    expect(opciones[0]).toContain("recomendada");
    const id = opciones[1].split(" · ")[0];
    await selector.selectOption("1");
    await expect(visor.locator(".steps .ep.on")).toHaveText(id);
    await expect(visor).toHaveAttribute("data-model-ready", "true");
    expect(Number(await visor.getAttribute("data-steel-segments"))).toBeGreaterThan(0);
    await expect(visor.getByText("Armado orientativo", { exact: true })).toBeVisible();
    const props = page.getByRole("complementary", { name: "Propiedades" });
    await expect(props).toContainText(id);
    await expect(props).toContainText(`Alternativa 2 de ${opciones.length}`);
    await visor.screenshot({ path: "e2e/salida/combinada_visor_alternativa_2.png" });
  });

  await test.step("COMB-008 desde el comparador", async () => {
    const v = await memoriaDesdeComparador(page, "COMB-008");
    await expect(v).toHaveTitle(/COMB-008/);
    const { texto } = await registrarMemoria(v, "combinada_COMB-008_comparador");
    expect(texto).toContain("COMB-008");
    await v.close();
  });

  await test.step("COMB-008 desde su tarjeta en la vista de resultados", async () => {
    await abrirDock(page, "Resultados");
    const boton = page.locator(".combo-card", { hasText: "COMB-008" }).getByRole("button", { name: "Memoria" });
    const v = await abrirMemoriaCon(page, () => boton.click());
    await expect(v).toHaveTitle(/COMB-008/);
    await registrarMemoria(v, "combinada_COMB-008_tarjeta");
    await v.close();
  });

  expect(problemas).toEqual([]);
});

test("conectada: proyecto Aragón P2 abierto desde archivo, comparador y memoria", async ({ page }) => {
  // El ejemplo de la conectada no trae las declaraciones de modelación (no tienen valor por
  // omisión) y, declaradas de cualquier modo, no garantiza ternas aceptadas. Se usa el
  // proyecto real de la carpeta `proyectos/`, el mismo que generó la fixture de Vitest:
  // CUERPO_RIGIDO, sin declarar la rigidez de §15.2.6 → todo NO VERIFICADO (TBD-C1).
  const problemas = vigilar(page);
  await abrirProyecto(page, "../proyectos/Aragon-CR2-problema-2-conectada.zapata.json");
  await calcular(page, "conectada");
  await abrirDock(page, "Resultados");
  const dock = page.locator("section.dock");
  guardarTexto("conectada_resumen.txt", await dock.innerText());
  // Sin la declaración de §15.2.6 ninguna terna puede ser conforme (TBD-C1).
  await expect(dock).toContainText(/NO VERIFICAD/);

  await abrirDock(page, "Alternativas");
  const primera = page.locator(".cmp-lista li").first();
  const id = (await primera.innerText()).match(/CONN-\d+/)![0];

  await test.step(`${id} desde el comparador`, async () => {
    const v = await memoriaDesdeComparador(page, id);
    const { texto } = await registrarMemoria(v, `conectada_${id}_comparador`);
    expect(texto).toContain(id);
    expect(texto).toMatch(/NO VERIFICAD/);
    await v.close();
  });

  await test.step(`${id} desde la tabla de la vista de resultados`, async () => {
    await abrirDock(page, "Resultados");
    const boton = page.locator("tr", { hasText: id }).getByRole("button", { name: "Memoria" }).first();
    const v = await abrirMemoriaCon(page, () => boton.click());
    await registrarMemoria(v, `conectada_${id}_tabla`);
    await v.close();
  });

  expect(problemas).toEqual([]);
});

test("viga: diseño y memoria imprimible", async ({ page }) => {
  const problemas = vigilar(page);
  await entrar(page, "viga");
  await calcular(page, "viga");
  await abrirDock(page, "Resultados");
  const dock = page.locator("section.dock");
  await expect(dock).toContainText("Estado");
  guardarTexto("viga_resumen.txt", await dock.innerText());

  await test.step("memoria desde la vista de resultados", async () => {
    await page.getByRole("button", { name: /^Memoria de cálculo \(\d+\)/ }).click();
    const boton = page.getByRole("button", { name: "Abrir memoria de cálculo imprimible" });
    const v = await abrirMemoriaCon(page, () => boton.click());
    await registrarMemoria(v, "viga_vista");
    await v.close();
  });

  expect(problemas).toEqual([]);
});
