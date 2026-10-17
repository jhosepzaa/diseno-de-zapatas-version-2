import { defineConfig, mergeConfig } from "vitest/config";
import viteConfig from "./vite.config";

// Pruebas de la interfaz. Archivo aparte para no tocar la configuración de Vite.
export default mergeConfig(
  viteConfig,
  defineConfig({
    test: {
      environment: "jsdom",
      // Acota recursos en Windows; conserva el timeout y todas las aserciones.
      maxWorkers: 2,
      setupFiles: ["./src/test/setup.ts"],
      include: ["src/**/*.test.{ts,tsx}"],
      css: false,
      restoreMocks: true,
    },
  }),
);
