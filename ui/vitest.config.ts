import { defineConfig, mergeConfig } from "vitest/config";
import viteConfig from "./vite.config";

// Pruebas de la interfaz. Archivo aparte para no tocar la configuración de Vite.
export default mergeConfig(
  viteConfig,
  defineConfig({
    test: {
      environment: "jsdom",
      // Acota recursos en Windows; conserva el timeout y todas las aserciones.
      maxWorkers: 1,
      setupFiles: ["./src/test/setup.ts"],
      include: ["src/**/*.test.{ts,tsx}"],
      css: false,
      restoreMocks: true,
      // 2026-10-16: una ejecución tras la suite de Python (máquina cargada) dio 1 fallo que no se
      // reprodujo en 5 ejecuciones más, 2 de ellas con carga simultánea. Las pruebas con muchos
      // clics tardan hasta ~1 s sin carga; el límite por omisión (5 s) deja poco margen.
      testTimeout: 20_000,
    },
  }),
);
