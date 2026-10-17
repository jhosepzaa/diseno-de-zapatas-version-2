import { defineConfig } from "@playwright/test";

/**
 * Pruebas de navegador de extremo a extremo: UI real contra la API real, sin simulaciones.
 *
 * - Navegador: uno ya instalado en el equipo, de modo que no hace falta descargar los de
 *   Playwright. Por omisión Microsoft Edge (`msedge`); `E2E_CHANNEL=chrome` usa Google Chrome.
 *   El 2026-10-15 Edge dejó de arrancar sin interfaz (sale al instante con código 0) mientras
 *   se instalaba la 155 junto a la 154; Chrome 155 sí arranca
 *   (`docs/validacion_navegador_memorias_2026_10_15.md` §9).
 * - Bloqueador de ventanas emergentes ACTIVO. Playwright lo desactiva por omisión
 *   (`--disable-popup-blocking`); aquí se quita ese argumento para que la memoria de cálculo
 *   se pruebe como la vería un usuario: una pestaña abierta fuera del gesto de clic se bloquea.
 * - Servidores: los mismos de `.claude/launch.json` (API en 8000, Vite en 5173). Si ya están
 *   levantados se reutilizan.
 *
 * Uso, desde `ui/`: `npm run test:e2e`. Capturas y PDF en `e2e/salida/` (no versionado).
 */
export default defineConfig({
  testDir: "./e2e",
  testMatch: /.*\.e2e\.ts$/,
  outputDir: "./e2e/salida/artefactos",
  timeout: 240_000,
  expect: { timeout: 30_000 },
  fullyParallel: false,
  workers: 1,
  reporter: process.env.E2E_REPORT_DIR ? [
    ["list"],
    ["json", { outputFile: `${process.env.E2E_REPORT_DIR}/e2e.json` }],
    ["junit", { outputFile: `${process.env.E2E_REPORT_DIR}/e2e.xml` }],
  ] : [["list"]],
  use: {
    baseURL: process.env.E2E_BASE_URL ?? "http://localhost:5173",
    channel: process.env.E2E_CHANNEL ?? "msedge",
    headless: true,
    viewport: { width: 1440, height: 900 },
    launchOptions: { ignoreDefaultArgs: ["--disable-popup-blocking"] },
    // La traza de Playwright no se graba por omisión: con las 559 filas de la aislada el
    // archivo se corrompe al escribirse y oculta el error real. `E2E_TRACE=1` la activa.
    trace: process.env.E2E_TRACE ? "retain-on-failure" : "off",
  },
  // URL explícita: instancia propia con API y ui/dist; no inicia ni reutiliza otros puertos.
  webServer: process.env.E2E_BASE_URL ? undefined : [
    {
      command: "py -3 -m uvicorn api.server:app --port 8000 --app-dir ..",
      url: "http://127.0.0.1:8000/api/reference",
      reuseExistingServer: true,
      timeout: 120_000,
    },
    {
      command: "npm run dev",
      url: "http://localhost:5173",
      reuseExistingServer: true,
      timeout: 120_000,
    },
  ],
});
