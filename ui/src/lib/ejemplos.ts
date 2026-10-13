/**
 * ¿La petición sigue siendo exactamente la de ejemplo? Comparación literal de contenido:
 * en cuanto el usuario cambia un dato —o las unidades— deja de serlo.
 *
 * Los datos de ejemplo viven en `App.tsx` (`DEFAULT_*`): una prueba de la conectada
 * comprueba allí que las declaraciones de modelación arrancan vacías.
 */
export function coincideConEjemplo(ejemplo: unknown, peticion: unknown): boolean {
  return JSON.stringify(peticion) === JSON.stringify(ejemplo);
}
