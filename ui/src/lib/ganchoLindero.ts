import type { ConnectedDesignRequest } from "./api";

/**
 * Aviso de presentación (2026-10-23, hallazgo E4): la zapata de lindero sin gancho en la
 * dirección de la viga. No calcula nada —ni ld ni longitudes—: solo mira lo declarado. El
 * cálculo y el diagnóstico con números los hace el motor y llegan en el titular.
 */
export function sinGanchoHaciaLindero(req: Pick<ConnectedDesignRequest, "exterior" | "longitudinal_axis">): boolean {
  const clave = req.longitudinal_axis === "Y" ? "hook_type_y" : "hook_type_x";
  return (req.exterior[clave] ?? "ninguno") === "ninguno";
}

export const AVISO_SIN_GANCHO_LINDERO =
  "Sin gancho en la dirección de la viga: hacia el lindero la barra solo cuenta con el ancho " +
  "de la columna menos el recubrimiento para desarrollarse (E.060 §15.6.2), y con columnas " +
  "habituales la barra recta no cabe. El programa no supone el gancho; si el detalle lo " +
  "admite, declárelo aquí.";
