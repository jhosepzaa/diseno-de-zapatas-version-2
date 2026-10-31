/**
 * Tema de la interfaz (2026-10-31). Por decisión del proyectista se ve en tema CLARO, aunque el
 * sistema esté en oscuro. El oscuro sigue disponible con el botón de la cabecera, y la elección
 * se recuerda en este navegador (una preferencia de quien mira, no un dato del proyecto).
 *
 * El CSS ya define los dos temas por tokens: `data-theme` en la raíz manda sobre el sistema.
 */

export type Tema = "claro" | "oscuro";

const CLAVE = "zapata:tema";

export function temaGuardado(): Tema {
  try {
    return localStorage.getItem(CLAVE) === "oscuro" ? "oscuro" : "claro";
  } catch {
    return "claro";
  }
}

export function aplicarTema(t: Tema): void {
  document.documentElement.dataset.theme = t === "oscuro" ? "dark" : "light";
  try {
    localStorage.setItem(CLAVE, t);
  } catch {
    /* sin almacenamiento: el tema vale para esta sesión */
  }
}
