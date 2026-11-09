import { expect, type Page } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

export type Tipologia = "aislada" | "combinada" | "conectada" | "viga";

export const SALIDA = path.resolve("e2e/salida");
fs.mkdirSync(SALIDA, { recursive: true });

/**
 * Problemas de la página: errores y avisos de consola, excepciones y respuestas HTTP ≥ 400.
 * 404 admitidos: el favicon, que el servidor de desarrollo no publica, y las rutas OPCIONALES
 * del contrato de productividad (`/api/documentation`, `/api/load-templates`). La UI las sondea
 * para saber si el servidor las ofrece; contra una API que no las tiene, el 404 es la respuesta
 * esperada y la pantalla lo dice (`lib/productividad.ts`).
 */
const OPCIONALES_404 = [/\/favicon\.ico$/, /\/api\/documentation$/, /\/api\/load-templates$/];

export function vigilar(page: Page): string[] {
  const problemas: string[] = [];
  page.on("console", (m) => {
    if ((m.type() === "error" || m.type() === "warning") && !/Failed to load resource/.test(m.text())) {
      problemas.push(`${m.type()}: ${m.text()}`);
    }
  });
  page.on("pageerror", (e) => problemas.push(`pageerror: ${e.message}`));
  page.on("response", (r) => {
    if (r.status() >= 400 && !(r.status() === 404 && OPCIONALES_404.some((x) => x.test(r.url())))) problemas.push(`HTTP ${r.status()} ${r.url()}`);
  });
  return problemas;
}

/** La cinta de herramientas de la pestaña 03 (fase 2): ahí están el tipo de cimentación, Datos,
 * Guardar, Abrir y el botón de cálculo, que antes vivían en la cabecera. */
export const cinta = (page: Page) => page.getByRole("toolbar", { name: "Herramientas de Cimentaciones" });

/** Desde el espacio de trabajo, entra en el diseño individual. */
export async function entrar(page: Page, t: Tipologia): Promise<void> {
  await page.goto("/");
  await expect(page.locator(".cima-header .salud.ok")).toBeVisible();
  await page.getByRole("tab", { name: /03.*Cimentaciones/ }).click();
  const proyecto = page.getByRole("button", { name: "Diseño individual", exact: true });
  if (await proyecto.count()) await proyecto.click();
  await page.getByRole("tablist", { name: "Tipo de cimentación", exact: true }).getByRole("tab", { name: { aislada: "Aislada", combinada: "Combinada", conectada: "Conectada", viga: "Viga" }[t], exact: true }).click();
  await expect(page.getByText("Datos de ejemplo", { exact: true }).first()).toBeVisible();
}

/** Abre un archivo individual desde el menú del espacio de trabajo. */
export async function abrirProyecto(page: Page, ruta: string): Promise<void> {
  await page.goto("/");
  await expect(page.locator(".cima-header .salud.ok")).toBeVisible();
  await page.getByText("Archivos recientes", { exact: true }).click();
  await page.getByLabel("Abrir archivo de cimentación o proyecto", { exact: true }).setInputFiles(path.resolve(ruta));
  await expect(cinta(page).getByRole("button", { name: "Calcular" })).toBeVisible();
}

async function elegir(page: Page, etiqueta: string, valor: string | { index: number }): Promise<void> {
  const campo = page.locator(".combo-field", { hasText: etiqueta }).locator("select").first();
  await campo.selectOption(valor);
}

/**
 * Datos que el ejemplo deja sin declarar a propósito: el programa no los supone. La prueba los
 * declara como lo haría el proyectista. En la conectada la rigidez (§15.2.6) se deja SIN
 * declarar: el resultado debe quedar NO VERIFICADO, y eso también se comprueba.
 */
export async function declararObligatorios(page: Page, t: Tipologia): Promise<void> {
  if (t === "combinada") {
    await elegir(page, "Condición de exposición", { index: 1 });
  } else if (t === "conectada") {
    await elegir(page, "Modelo de análisis", "ARTICULADO");
    await elegir(page, "Reparto del par", "EQUILIBRIO_EN_CIMENTACION");
    await elegir(page, "Apoyo de la viga", "SIN_APOYO");
    await elegir(page, "Peso propio de la viga", "EN_CARGAS_DE_COLUMNA");
  }
}

export async function cerrarDatos(page: Page): Promise<void> {
  // Cerrado, el cajón es `inert`: su botón sigue «visible» para Playwright pero no se puede
  // pulsar. Se mira si está abierto.
  const abierto = page.locator("aside.cajon.abierto");
  if (await abierto.count()) await abierto.getByRole("button", { name: "Cerrar datos" }).click();
}

const TEXTO_CALCULAR: Record<Tipologia, string> = {
  aislada: "Generar alternativas", combinada: "Calcular", conectada: "Calcular", viga: "Diseñar viga",
};

/** Pulsa el botón de cálculo de la cinta y espera a que el motor responda. */
export async function calcular(page: Page, t: Tipologia): Promise<void> {
  await cerrarDatos(page);
  const boton = cinta(page).getByRole("button", { name: TEXTO_CALCULAR[t] });
  await expect(boton).toBeEnabled();
  await boton.click();
  await expect(cinta(page).getByRole("button", { name: "Calculando…" })).toHaveCount(0, { timeout: 300_000 });
}

export async function abrirDock(page: Page, pestana: "Resultados" | "Alternativas" | "Metrados" | "Traza"): Promise<void> {
  await page.getByRole("tablist", { name: "Contenido del dock" }).getByRole("tab", { name: pestana }).click();
  const completo = page.getByRole("button", { name: "Completo", exact: true });
  if (await completo.isVisible()) await completo.click();
}

export function guardarTexto(nombre: string, texto: string): void {
  fs.writeFileSync(path.join(SALIDA, nombre), texto, "utf-8");
}

/**
 * Pulsa un control que debe abrir la memoria en una pestaña nueva y devuelve esa pestaña ya
 * con el informe del motor. Falla si el navegador no abre ninguna (bloqueo de emergentes) o si
 * la pestaña se queda en el aviso de error.
 */
export async function abrirMemoriaCon(page: Page, pulsar: () => Promise<void>): Promise<Page> {
  const [ventana] = await Promise.all([
    page.waitForEvent("popup", { timeout: 15_000 }),
    pulsar(),
  ]);
  await expect(ventana).not.toHaveTitle(/Generando memoria/, { timeout: 300_000 });
  await expect(ventana).not.toHaveTitle(/Memoria no generada/);
  return ventana;
}

/** Ancho útil de un A4 con los márgenes predeterminados de Ctrl+P, unos 10 mm (190 mm a 96 ppp). */
export const ANCHO_UTIL_A4_PX = Math.round((190 / 25.4) * 96);

/**
 * Elementos que, con medios de impresión y el ancho útil de un A4, se salen por la derecha
 * de la página o desbordan su propia caja. En el PDF eso es texto cortado.
 */
export async function desbordesDeImpresion(ventana: Page): Promise<{ etiqueta: string; texto: string; exceso_px: number }[]> {
  await ventana.emulateMedia({ media: "print" });
  await ventana.setViewportSize({ width: ANCHO_UTIL_A4_PX, height: 1000 });
  // Esperar dos fotogramas: medir justo después de `pdf()` y del cambio de tamaño leía la
  // maquetación anterior y daba falsos desbordes (16 px en un rótulo SVG que sí cabe).
  await ventana.evaluate(() => new Promise<void>((r) => requestAnimationFrame(() => requestAnimationFrame(() => r()))));
  return ventana.evaluate(() => {
    const ancho = document.documentElement.clientWidth;
    const fuera: { etiqueta: string; texto: string; exceso_px: number }[] = [];
    // El documento entero: cualquier desplazamiento horizontal es contenido fuera del papel.
    const doc = document.documentElement.scrollWidth - ancho;
    if (doc > 0.5) fuera.push({ etiqueta: "documento", texto: "ancho del documento mayor que la página", exceso_px: Math.round(doc) });
    for (const el of Array.from(document.body.querySelectorAll<Element>("*"))) {
      const contenedorHtml = el instanceof HTMLElement && el.children.length > 0 && !["PRE", "CODE", "TD", "TH"].includes(el.tagName);
      if (contenedorHtml) continue;
      const r = el.getBoundingClientRect();
      if (r.width === 0) continue;
      // `scrollWidth` solo tiene sentido en cajas HTML: en un <text> de SVG Chrome lo da mayor
      // que `clientWidth` por el saliente de los glifos aunque el texto quepa (falso positivo).
      const propio = el instanceof HTMLElement ? el.scrollWidth - el.clientWidth : 0;
      const exceso = Math.max(r.right - ancho, propio);
      if (exceso > 1) {
        const clase = el.getAttribute("class");
        fuera.push({ etiqueta: el.tagName.toLowerCase() + (clase ? `.${clase.split(" ")[0]}` : ""),
          texto: (el.textContent ?? "").trim().slice(0, 90), exceso_px: Math.round(exceso) });
      }
    }
    return fuera;
  });
}

/**
 * Captura en pantalla, captura con medios de impresión, PDF A4, HTML y desbordes de
 * impresión de una memoria abierta.
 */
export async function registrarMemoria(ventana: Page, nombre: string): Promise<{ texto: string }> {
  await ventana.setViewportSize({ width: 1100, height: 1400 });
  await ventana.screenshot({ path: path.join(SALIDA, `memoria_${nombre}_pantalla.png`) });
  guardarTexto(`memoria_${nombre}.html`, await ventana.content());
  await ventana.emulateMedia({ media: "print" });
  await ventana.screenshot({ path: path.join(SALIDA, `memoria_${nombre}_impresion.png`), fullPage: true });
  await ventana.pdf({ path: path.join(SALIDA, `memoria_${nombre}.pdf`), format: "A4", printBackground: true, preferCSSPageSize: true });
  const desbordes = await desbordesDeImpresion(ventana);
  guardarTexto(`memoria_${nombre}_desbordes.json`, JSON.stringify(desbordes, null, 1));
  await ventana.emulateMedia({ media: "screen" });
  await ventana.setViewportSize({ width: 1100, height: 1400 });
  const texto = await ventana.locator("body").innerText();
  guardarTexto(`memoria_${nombre}.txt`, texto);
  return { texto };
}
