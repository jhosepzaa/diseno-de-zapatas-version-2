/**
 * Contrato de productividad v1 contra una API REAL que lo ofrezca (`codex/tarea` @ `aa1c39d`
 * o posterior). Si el servidor no tiene las rutas, las pruebas se SALTAN diciendo por qué:
 * la API de `claude/tarea` todavía no las incluye.
 *
 * 1. Inicio: los cuatro manuales del catálogo se abren en pestaña nueva con su MIME.
 * 2. Aislada por casos: se pide la propuesta de la ec. 9-1, se vincula a mano, se confirma
 *    y la combinación añadida llega al endpoint de diseño, que responde 200.
 */
import { expect, test, type APIRequestContext } from "@playwright/test";
import { calcular, cerrarDatos, entrar, vigilar } from "./apoyo";

const API = process.env.E2E_API_URL ?? "http://127.0.0.1:8000";
const ofrece = async (request: APIRequestContext, ruta: string) => (await request.get(`${API}${ruta}`)).status() === 200;

test.describe.configure({ timeout: 900_000 });

test("Inicio: los manuales del catálogo se abren en pestaña nueva", async ({ page, request }) => {
  test.skip(!(await ofrece(request, "/api/documentation")), "el servidor no ofrece /api/documentation");
  const problemas = vigilar(page);
  const catalogo = await (await request.get(`${API}/api/documentation`)).json();
  await page.goto("/");
  await page.getByText("Archivos recientes", { exact: true }).click();
  const seccion = page.locator(".docs-rejilla");
  await expect(seccion.getByRole("link")).toHaveCount(catalogo.documents.filter((d: { available: boolean }) => d.available).length);
  await expect(seccion).toContainText(/registros históricos/);
  for (const d of catalogo.documents.filter((x: { available: boolean }) => x.available)) {
    const r = await request.get(`${API}${d.url}`);
    expect(r.status()).toBe(200);
    expect(r.headers()["content-type"]).toContain(d.media_type);
    expect(r.headers()["content-disposition"]).toMatch(/^inline/);
  }
  const html = catalogo.documents.find((d: { media_type: string; available: boolean }) => d.media_type === "text/html" && d.available);
  const [ventana] = await Promise.all([
    page.waitForEvent("popup"),
    seccion.locator(`a[href="${html.url}"]`).click(),
  ]);
  await ventana.waitForLoadState();
  expect(ventana.url()).toContain(html.url);
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
  expect(problemas).toEqual([]);
});

test("aislada por casos: propuesta 9-1 revisada, confirmada y enviada al diseño", async ({ page, request }) => {
  test.skip(!(await ofrece(request, "/api/load-templates")), "el servidor no ofrece /api/load-templates");
  const problemas = vigilar(page);
  await entrar(page, "aislada");
  await page.locator(".combo-field", { hasText: "Modo de cargas" }).locator("select").first().selectOption("casos");
  // Los casos iniciales del modo por casos vienen en cero; con P = 0 el motor responde 500
  // (defecto previo de la API, anotado para Codex). Se declaran cargas como el proyectista.
  for (const [caso, P] of [["CM", "300"], ["CV", "150"]] as const) {
    const tarjeta = page.locator(".combo-card").filter({ has: page.locator(`input[aria-label="Nombre del caso"][value="${caso}"]`) });
    await tarjeta.locator(".combo-field", { hasText: /^P \(/ }).locator("input").fill(P);
  }
  const combinaciones = page.getByLabel("Nombre de la combinación");
  const antes = await combinaciones.count();
  expect(antes).toBeGreaterThan(0);

  await page.getByRole("button", { name: /Proponer combinaciones/ }).click();
  const panel = page.getByRole("region", { name: "Propuesta de combinaciones" });
  await panel.getByLabel("Ecuación").selectOption("e060-9-1");
  await panel.getByRole("checkbox", { name: "CM", exact: true }).check();
  await panel.getByRole("checkbox", { name: "CV", exact: true }).check();
  await panel.getByLabel("Prefijo de los nombres").fill("P");
  await panel.getByRole("button", { name: "Ver propuesta del motor" }).click();
  await expect(panel.getByLabel("Nombre de la propuesta 1")).toHaveValue("P / 9-1");
  await expect(panel.getByLabel("Factor de CM en P / 9-1")).toHaveValue("1.4");
  await expect(panel.getByLabel("Factor de CV en P / 9-1")).toHaveValue("1.7");

  // Sin confirmar no se añade; al confirmar, una sola definición más.
  await expect(panel.getByRole("button", { name: "Añadir 1 definición" })).toBeDisabled();
  await panel.getByRole("checkbox", { name: /He revisado/ }).check();
  await panel.getByRole("button", { name: "Añadir 1 definición" }).click();
  await expect(combinaciones).toHaveCount(antes + 1);
  await expect(combinaciones.last()).toHaveValue("P / 9-1");

  // La petición de diseño lleva la definición añadida y el motor la acepta.
  const diseno = page.waitForRequest((r) => r.url().endsWith("/api/design") && r.method() === "POST");
  const respuesta = page.waitForResponse((r) => r.url().endsWith("/api/design"), { timeout: 300_000 });
  await cerrarDatos(page);
  await calcular(page, "aislada");
  const cuerpo = (await diseno).postDataJSON();
  expect(cuerpo.combination_definitions.map((d: { name: string }) => d.name)).toContain("P / 9-1");
  const def = cuerpo.combination_definitions.find((d: { name: string }) => d.name === "P / 9-1");
  expect(def).toMatchObject({ type: "FACTORIZADA", factors: { CM: 1.4, CV: 1.7 } });
  expect((await respuesta).status()).toBe(200);
  expect(problemas).toEqual([]);
});
