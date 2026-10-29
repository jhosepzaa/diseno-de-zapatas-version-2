import type { UnitsInput } from "./api";

/**
 * Unidades por defecto (2026-10-27): las de los apuntes de Aragón CR2, de donde salen los
 * ejemplos. Son una preferencia de entrada y presentación; el motor calcula en SI
 * (CLAUDE.md §9 bis). Las usan las pantallas de diseño individual y el proyecto en planta.
 */
export const UNIDADES_APUNTES: UnitsInput = {
  force: "tonf", moment: "tonf·m", pressure: "kgf/cm²",
  strength: "kgf/cm²", length: "m", unit_weight: "tonf/m³",
};
