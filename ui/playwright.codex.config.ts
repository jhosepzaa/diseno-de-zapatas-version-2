import { defineConfig } from "@playwright/test";
// Requiere una instancia propia y revisada de API + ui/dist; nunca reutiliza puertos ajenos.
export default defineConfig({ testDir: "./e2e", testMatch: /detalle\.e2e\.ts$/, outputDir: "./e2e/salida/detalle", timeout: 240_000, workers: 1,
  reporter: [["list"]], use: { baseURL: process.env.E2E_BASE_URL ?? "http://127.0.0.1:8026", channel: "chrome", headless: true, viewport: { width: 1440, height: 900 }, launchOptions: { ignoreDefaultArgs: ["--disable-popup-blocking"] } } });
