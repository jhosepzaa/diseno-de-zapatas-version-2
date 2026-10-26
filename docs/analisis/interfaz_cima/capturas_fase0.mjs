// Fase 0 del plan de integración CIMA: capturas de la interfaz ACTUAL, para comparar con el
// diseño nuevo. No es una prueba: solo navega y fotografía.
//
// Uso (con la API en 8000 sirviendo ui/dist), desde ui/:
//   node ../docs/analisis/interfaz_cima/capturas_fase0.mjs
import fs from "node:fs";
import { createRequire } from "node:module";

// El paquete vive en ui/node_modules: se resuelve desde el directorio de trabajo (ui/).
const { chromium } = createRequire(`${process.cwd()}/package.json`)("@playwright/test");

const SALIDA = "../docs/diseno/capturas_actuales";
fs.mkdirSync(SALIDA, { recursive: true });
const BASE = process.env.CAPTURAS_URL ?? "http://localhost:8000";

const navegador = await chromium.launch({ channel: process.env.E2E_CHANNEL ?? "msedge", headless: true });
const pagina = await navegador.newPage({ viewport: { width: 1440, height: 900 } });
const foto = async (nombre) => { await pagina.waitForTimeout(800); await pagina.screenshot({ path: `${SALIDA}/${nombre}.png` }); console.log(nombre); };

await pagina.goto(BASE);
await pagina.evaluate(() => localStorage.clear());
await pagina.reload();
await pagina.getByText("Motor conectado").waitFor();
await foto("01_inicio");

for (const [i, t] of [["Zapata aislada", "aislada"], ["Zapata combinada", "combinada"], ["Zapata conectada", "conectada"]].entries()) {
  await pagina.goto(BASE);
  await pagina.getByText("Motor conectado").waitFor();
  await pagina.locator("article", { hasText: t[0] }).getByRole("button", { name: "Empezar" }).click();
  await foto(`0${i + 2}_${t[1]}_datos`);
  const cerrar = pagina.getByRole("button", { name: "Cerrar datos" });
  if (await cerrar.isVisible()) await cerrar.click();
  await foto(`0${i + 2}_${t[1]}_visor`);
}

// Resultado de la aislada (rápida): visor con la recomendada y dock de resultados.
await pagina.goto(BASE);
await pagina.getByText("Motor conectado").waitFor();
await pagina.locator("article", { hasText: "Zapata aislada" }).getByRole("button", { name: "Empezar" }).click();
const cerrar = pagina.getByRole("button", { name: "Cerrar datos" });
if (await cerrar.isVisible()) await cerrar.click();
await pagina.locator("header").getByRole("button", { name: "Generar alternativas" }).click();
await pagina.locator("header").getByRole("button", { name: "Calculando…" }).waitFor({ state: "detached", timeout: 180_000 });
await foto("05_aislada_resultado");
await pagina.getByRole("tablist", { name: "Contenido del dock" }).getByRole("tab", { name: "Resultados" }).click();
await foto("06_aislada_dock_resultados");

await navegador.close();
