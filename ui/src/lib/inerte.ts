/**
 * Atributo `inert` para un elemento de JSX. React 18 no lo trae en sus tipos y lo escribe solo
 * si va como cadena: vacía, porque el atributo es booleano en HTML. Un elemento inerte no recibe
 * foco ni eventos y queda fuera del árbol de accesibilidad.
 */
export const INERTE = { inert: "" } as Record<string, string>;
