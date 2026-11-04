import { expect, test, type Page } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";
import { SALIDA, entrar, registrarMemoria, vigilar } from "./apoyo";

/**
 * Fase 11 · el flujo completo de un proyecto en planta, de un proyecto vacío a la memoria, con
 * una captura por paso (`e2e/salida/flujo_NN_*.png`):
 *   1. terreno: nombre, unidades (tonf, kgf/cm²), lote, suelo de E.030 y datos del EMS, materiales;
 *   2. elementos: una columna de lindero dibujada a mano;
 *   3. cargas: a mano en esa columna y desde ETABS en cuatro columnas del modelo «PLACA 1a»;
 *   4. agrupaciones: sin el agente (reglas R1–R3, selección en la planta) y con el agente;
 *   5. diseño de la planta, con el motor real;
 *   6. escena 3D de todas las cimentaciones;
 *   7. memoria del proyecto, en las unidades del proyecto, y el archivo del proyecto.
 *
 * Lo único que se sustituye:
 * - la LECTURA de ETABS, que necesita ETABS abierto: es la lectura real del modelo, guardada por
 *   la sesión de planta (`tests/etabs/datos/placa1a_lectura.json`); todo lo demás de ETABS son
 *   las rutas reales;
 * - el MODELO de lenguaje del agente: sin clave de API (la pone el proyectista, nunca la prueba),
 *   primero se comprueba el camino real «sin agente» y después se simula en el navegador una
 *   respuesta con una tarjeta «crear grupo». Aceptarla crea el grupo con la ruta real de la
 *   pantalla (`/api/proyecto-planta/grupos/crear`).
 */
const LECTURA = JSON.parse(fs.readFileSync(path.resolve("../tests/etabs/datos/placa1a_lectura.json"), "utf-8"));
const API = "http://localhost:8000";
const DE_ETABS = ["C13", "C14", "C16", "C19"];

let paso = 0;
async function captura(page: Page, nombre: string): Promise<void> {
  paso += 1;
  await page.screenshot({ path: path.join(SALIDA, `flujo_${String(paso).padStart(2, "0")}_${nombre}.png`) });
}

const campo = (page: Page, rotulo: string) => page.locator(".field", { hasText: rotulo }).locator("input, select").first();

test("flujo completo: terreno, elementos, cargas, agrupación, diseño, 3D y memoria", async ({ page }) => {
  test.setTimeout(900_000);
  const problemas = vigilar(page);
  // Una acción que no encuentra su control falla en un minuto, no al agotar el tiempo del test.
  page.setDefaultTimeout(60_000);
  await entrar(page, "aislada");
  await page.evaluate(() => localStorage.clear());
  await page.reload();
  await captura(page, "inicio");
  await page.getByRole("button", { name: "Empezar" }).first().click();
  const pestanas = page.getByRole("tablist", { name: "Pestañas del proyecto" });

  // ---------------------------------------------------------------- 1. Terreno
  await pestanas.getByRole("tab", { name: /Terreno/ }).click();
  const cintaTerreno = page.getByRole("toolbar", { name: "Herramientas de Terreno" });
  await page.getByLabel("Nombre del proyecto").fill("Edificio flujo completo");
  await page.getByLabel("Nombre del proyecto").blur();
  for (const [rotulo, unidad] of [["Fuerza", "tonf"], ["Momento", "tonf·m"], ["Presión del suelo", "kgf/cm²"],
    ["Resistencia (f'c, fy)", "kgf/cm²"], ["Peso unitario", "tonf/m³"]] as const) {
    await campo(page, rotulo).selectOption(unidad);
    await expect(campo(page, rotulo)).toHaveValue(unidad);
  }
  await page.getByLabel("Frente (m)").fill("16");
  await page.getByLabel("Fondo (m)").fill("10");
  await cintaTerreno.getByRole("button", { name: "Rect.", exact: true }).click();
  await expect(page.getByRole("img", { name: "Límite del terreno de 4 vértices" })).toBeVisible();
  await cintaTerreno.getByRole("radio", { name: "S2 Suelos rígidos" }).click();
  await cintaTerreno.getByRole("radio", { name: "Zona 4" }).click();
  await campo(page, "q admisible (kgf/cm²)").fill("2.0");
  await campo(page, "γ del suelo (tonf/m³)").fill("1.8");
  await campo(page, "Df (m)").fill("1.5");
  await campo(page, "f'c (kgf/cm²)").fill("210");
  await campo(page, "fy (kgf/cm²)").fill("4200");
  await expect(page.getByText(/Faltan datos del proyecto/)).toHaveCount(0);
  await captura(page, "terreno");

  // ---------------------------------------------------------------- 2. Elementos, a mano
  await pestanas.getByRole("tab", { name: /Columnas y Placas/ }).click();
  const cintaCol = page.getByRole("toolbar", { name: "Herramientas de Columnas y Placas" });
  await cintaCol.getByRole("button", { name: "Columna", exact: true }).click();
  const planta = page.getByRole("img", { name: /Planta con \d+ elementos/ });
  const caja = (await planta.boundingBox())!;
  await page.mouse.click(caja.x + caja.width * 0.1, caja.y + caja.height * 0.5);
  await page.keyboard.press("Escape");
  await expect(page.getByRole("img", { name: "Planta con 1 elementos" })).toBeVisible();
  // Recién insertada queda elegida; si no, se abre desde la lista.
  if (!(await page.getByLabel("Identificador").isVisible())) await page.locator("button.enlace").first().click();
  await page.getByLabel("Identificador").fill("C1");
  await page.getByLabel("Identificador").blur();
  // Columna de lindero: su cara toca el borde x = 0 del lote.
  await page.getByLabel("X (m)").fill("0.2");
  await page.getByLabel("Y (m)").fill("3.6");
  // Dos campos seguidos: el segundo no puede deshacer el primero.
  await expect(page.getByLabel("X (m)")).toHaveValue("0.2");
  await expect(page.getByLabel("Y (m)")).toHaveValue("3.6");

  // ---------------------------------------------------------------- 3a. Cargas a mano
  await page.getByLabel("P de CM").fill("45");
  await page.getByLabel("P de CV").fill("12");
  await expect(page.getByLabel("Barra de estado")).not.toContainText("sin cargas");
  await captura(page, "columna_a_mano");

  // ---------------------------------------------------------------- 3b. Elementos y cargas desde ETABS
  await page.route("**/api/planta/etabs/leer", async (route) => {
    const r = await page.request.post(`${API}/api/planta/etabs/correspondencia/propuesta`,
      { data: { lectura: LECTURA }, timeout: 60_000 });
    expect(r.ok(), await r.text()).toBe(true);
    const casos = (LECTURA.casos as { nombre: string; tipo: string | null; componentes: unknown[] }[])
      .map((c) => [c.nombre, c.componentes.length ? "Combinación" : (c.tipo ?? "")]);
    await route.fulfill({ json: { lectura: LECTURA, propuesta: await r.json(), resumen: {
      version_etabs: LECTURA.version_etabs, archivo: LECTURA.archivo, apoyos: LECTURA.apoyos.length,
      empotrados: 32, casos, avisos: [] } } });
  });
  await page.getByRole("button", { name: "Volver a la lista" }).click();
  await page.getByRole("button", { name: "Extraer de ETABS 22" }).click();
  await page.getByLabel("Ruta del modelo de ETABS").fill("D:\\Practicas ING AYALA\\MOD 01 1908 V1 PLACA 1a.EDB");
  await page.getByRole("button", { name: "Leer modelo" }).click();
  const lista = page.getByRole("list", { name: "Elementos propuestos desde ETABS" });
  await expect(lista.getByRole("listitem")).toHaveCount(29);
  // Solo cuatro columnas: el resto se desmarca, como lo haría el proyectista.
  for (const item of await lista.getByRole("listitem").all()) {
    const id = (await item.locator("b").textContent())!.trim();
    const marca = item.getByRole("checkbox");
    if ((await marca.isChecked()) !== DE_ETABS.includes(id)) await marca.click();
  }
  await page.getByRole("button", { name: "Importar 4 elementos" }).click();
  await expect(page.getByText("Importados 4 elementos.", { exact: false })).toBeVisible();
  await page.getByRole("button", { name: "Vista previa de las cargas" }).click();
  const aplicar = page.getByRole("button", { name: /^Aplicar cargas a \d+ elementos$/ });
  await expect(aplicar).toBeVisible();
  // C1 es de la prueba, no de ETABS: no tiene apoyo en el modelo y conserva sus cargas a mano.
  const c1 = page.getByRole("checkbox", { name: "Aplicar a C1", exact: true });
  await expect(c1).toBeDisabled();
  await expect(c1).not.toBeChecked();
  await captura(page, "etabs_vista_previa");
  await aplicar.click();
  await expect(page.getByText(/Cargas de ETABS aplicadas a 4 elementos\./)).toBeVisible();
  await page.getByRole("button", { name: "Volver a la lista" }).click();
  await expect(page.getByRole("img", { name: "Planta con 5 elementos" })).toBeVisible();
  await expect(page.getByLabel("Barra de estado")).not.toContainText("sin cargas");

  // F11-1: C1 (a mano) no tiene sismo y las de ETABS sí. Se avisa, y el proyectista lo declara en
  // cero a sabiendas; sin eso, C1 no se podría agrupar con C16.
  await expect(page.getByLabel("Barra de estado")).toContainText("1 con casos incompletos");
  await expect(page.locator(".tabla-elementos")).toContainText("sin SX, SY (otras columnas los declaran)");
  await captura(page, "casos_incompletos");
  await page.getByRole("button", { name: "Completar con cero los casos que faltan" }).click();
  await expect(page.getByText("Declarados en cero: C1 (SX, SY).", { exact: false })).toBeVisible();
  await expect(page.getByLabel("Barra de estado")).not.toContainText("casos incompletos");
  await captura(page, "elementos_con_cargas");

  // ---------------------------------------------------------------- 4a. Sin el agente: el camino real
  await pestanas.getByRole("tab", { name: /Agente/ }).click();
  await expect(page.getByText(/No hay clave de API en el servidor/)).toBeVisible();
  await captura(page, "agente_sin_clave");

  // ---------------------------------------------------------------- 4. Datos de grupo
  await pestanas.getByRole("tab", { name: /Cimentaciones/ }).click();
  const cinta = page.getByRole("toolbar", { name: "Herramientas del proyecto en planta" });
  await expect(cinta).toBeVisible();
  const panel = page.getByRole("complementary", { name: "Grupos y estado del proyecto" });
  // Datos de grupo de la combinada y de la conectada, declarados por el proyectista antes de
  // agrupar: sin ellos ni las reglas ni el agente pueden crear esos grupos.
  await panel.getByRole("tab", { name: "Datos de grupo" }).click();
  await page.getByLabel("Recubrimiento de la cara superior (E.060 §7.7.1)").selectOption({ index: 1 });
  await expect(page.locator(".datos-grupo .panel").filter({ hasText: "Combinada" })).toContainText("Completo.");
  await page.getByLabel("Modelo de análisis").selectOption("ARTICULADO");
  await page.getByLabel("Reparto del par").selectOption("EQUILIBRIO_EN_CIMENTACION");
  await page.getByLabel("Apoyo de la viga").selectOption("SIN_APOYO");
  await page.getByLabel("Peso propio de la viga").selectOption("DESPRECIADO");
  await page.getByLabel("Zapata de lindero, anclaje en X").selectOption("90");
  await page.getByLabel("Zapata de lindero, anclaje en Y").selectOption("90");
  const viga = page.locator(".datos-grupo .fila-3 input");
  await viga.nth(0).fill("0.30");
  await viga.nth(1).fill("0.70");
  await viga.nth(2).fill("0.62");
  await expect(page.locator(".datos-grupo .panel").filter({ hasText: "Conectada" })).toContainText("Completo.");
  await panel.getByRole("tab", { name: "Grupos" }).click();

  // ---------------------------------------------------------------- 4b. Con el agente (respuesta simulada)
  let proyectoDeLaSesion: unknown = null;
  await page.route("**/api/planta/agente/estado", async (route) => {
    const real = await (await route.fetch()).json();
    await route.fulfill({ json: { ...real, disponible: true } });
  });
  await page.route("**/api/planta/agente/sesion", async (route) => {
    proyectoDeLaSesion = route.request().postDataJSON().proyecto;
    await route.continue();
  });
  const tarjeta = {
    id: "T1", estado: "pendiente", creada_en: new Date().toISOString(), respondida_en: null, error: null,
    accion: "crear_grupo", resumen: "Combinar C14 y C19 en una zapata combinada.",
    justificacion: "Están a 2,55 m: sus zapatas aisladas se acercarían demasiado.", lectura_etabs: null,
    correspondencia: null, elementos: null, grupo: null, tipologia: "combinada", miembros: ["C14", "C19"],
    alternativa: null, cambios: null,
  };
  await page.route("**/api/planta/agente/*/mensaje", (route) => route.fulfill({ json: {
    respuesta: "Propongo combinar C14 y C19; el resto puede ir aislado o conectado al lindero.",
    motivo_fin: "end_turn", herramientas: [{ herramienta: "comparar_agrupaciones", entrada: {}, ok: true }],
    tarjetas_nuevas: [tarjeta], uso: {}, proyecto: null } }));
  await page.route("**/api/planta/agente/*/tarjetas/T1", async (route) => {
    // Aceptar aplica la propuesta con la ruta real de la pantalla; el agente la crea aprobada.
    const r = await page.request.post(`${API}/api/proyecto-planta/grupos/crear`, { data: {
      proyecto: proyectoDeLaSesion, tipologia: "combinada", miembros: ["C14", "C19"],
      justificacion: tarjeta.justificacion } });
    expect(r.ok(), await r.text()).toBe(true);
    const p = (await r.json()).proyecto;
    for (const g of p.grupos) {
      g.propuesta.origen = "agente";
      g.aprobacion = { estado: "aprobado", decidido_en: new Date().toISOString() };
    }
    await route.fulfill({ json: { proyecto: p, tarjeta: { ...tarjeta, estado: "aceptada", respondida_en: new Date().toISOString() } } });
  });
  await page.reload();
  await page.getByRole("button", { name: "Empezar" }).first().click();
  await pestanas.getByRole("tab", { name: /Agente/ }).click();
  await page.getByRole("button", { name: "Activar el agente" }).click();
  await page.getByLabel("Mensaje para el agente").fill("¿Cómo agruparías las columnas?");
  await page.getByRole("button", { name: "Enviar" }).click();
  const propuestas = page.getByLabel("Propuestas del agente");
  await expect(propuestas).toContainText("Combinar C14 y C19");
  await captura(page, "agente_tarjeta");
  await propuestas.getByRole("button", { name: "Aceptar" }).click();
  await expect(propuestas).toContainText("Aceptada por el proyectista");

  // ---------------------------------------------------------------- 4c. Sin el agente: reglas y planta
  await pestanas.getByRole("tab", { name: /Cimentaciones/ }).click();
  await expect(cinta).toBeVisible();
  await expect(page.getByRole("button", { name: "Grupo G1" })).toContainText("Combinada");
  await expect(page.getByRole("button", { name: "Grupo G1" })).toContainText("Aprobado");

  await cinta.getByRole("button", { name: "Proponer agrupaciones" }).click();
  await expect(page.getByLabel("Agrupaciones propuestas")).toBeVisible({ timeout: 120_000 });
  await captura(page, "propuestas_r1_r3");

  // C1 y C16 conectadas al lindero; C13 aislada: desde la planta.
  for (const id of ["C1", "C16"]) await page.getByRole("button", { name: `Columna ${id}`, exact: true }).dispatchEvent("pointerdown");
  await cinta.getByRole("button", { name: "Conectada", exact: true }).click();
  await expect(page.getByRole("button", { name: "Grupo G2" })).toBeVisible();
  await page.getByRole("button", { name: "Columna C13", exact: true }).dispatchEvent("pointerdown");
  await cinta.getByRole("button", { name: "Aislada", exact: true }).click();
  await expect(page.getByRole("button", { name: "Grupo G3" })).toContainText("Aislada · C13");
  for (const g of ["G2", "G3"]) {
    const fila = page.getByRole("button", { name: `Grupo ${g}` });
    if ((await fila.getAttribute("aria-pressed")) !== "true") await fila.click();
    await page.getByLabel(`Detalle del grupo ${g}`).getByRole("button", { name: "Aprobar" }).click();
    await expect(fila).toContainText("Aprobado");
  }
  await captura(page, "grupos_aprobados");

  // ---------------------------------------------------------------- 5. Diseño de la planta
  await cinta.getByRole("button", { name: "Diseñar planta" }).click();
  const estado = page.getByLabel("Estado del proyecto", { exact: true });
  await expect(estado).toContainText("m³", { timeout: 600_000 });
  // La conectada no declara la rigidez de la viga (TBD-C1): el proyecto no puede ser CONFORME.
  await expect(estado).toContainText(/NO VERIFICADA|RECHAZADA/);
  await captura(page, "diseno_planta");
  // F11-4: un grupo sin ninguna geometría aceptada dice por qué, con el reparto del motor.
  const filaG2 = page.getByRole("button", { name: "Grupo G2" });
  if ((await filaG2.textContent())?.includes("RECHAZADA")) {
    if ((await filaG2.getAttribute("aria-pressed")) !== "true") await filaG2.click();
    const rechazos = page.getByLabel("Detalle del grupo G2").getByLabel("Rechazos del motor");
    await expect(rechazos).toContainText("Por qué el motor no aceptó ninguna de las");
    await expect(rechazos).toContainText("NO_CUMPLE");
    await rechazos.scrollIntoViewIfNeeded();
    await captura(page, "rechazos_conectada");
  }

  // ---------------------------------------------------------------- 6. 3D
  await cinta.getByRole("tab", { name: "3D" }).click();
  await expect(page.locator(".escena-proyecto canvas")).toBeVisible();
  await page.waitForTimeout(1500);
  await captura(page, "escena_3d");
  await cinta.getByRole("tab", { name: "Planta" }).click();

  // ---------------------------------------------------------------- 7. Memoria y archivo
  const emergente = page.waitForEvent("popup");
  await cinta.getByRole("button", { name: "Memoria del proyecto" }).click();
  const memoria = await emergente;
  await expect(memoria.locator("h2", { hasText: "8. Cuadro de cimentaciones" })).toBeVisible({ timeout: 300_000 });
  const { texto } = await registrarMemoria(memoria, "flujo_completo");
  expect(texto).toContain("Edificio flujo completo");
  expect(texto).toMatch(/kgf\/cm²/);
  expect(texto).toMatch(/ETABS/);
  const desbordes = JSON.parse(fs.readFileSync(path.join(SALIDA, "memoria_flujo_completo_desbordes.json"), "utf-8"));
  expect(desbordes).toEqual([]);
  await memoria.close();

  const descarga = page.waitForEvent("download");
  await page.locator(".cima-header").getByRole("button", { name: /Guardar/ }).click();
  const texto_archivo = fs.readFileSync((await (await descarga).path())!, "utf-8");
  fs.writeFileSync(path.join(SALIDA, "flujo_proyecto.zapata.json"), texto_archivo, "utf-8");
  const archivo = JSON.parse(texto_archivo);
  expect(archivo.borrador).toBeUndefined();
  expect(archivo.grupos.map((g: { tipologia: string }) => g.tipologia)).toEqual(["combinada", "conectada", "aislada"]);
  expect(archivo.grupos[0].propuesta.origen).toBe("agente");
  await captura(page, "guardado");

  expect(problemas).toEqual([]);
});
