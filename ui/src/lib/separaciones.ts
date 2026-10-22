import type { CombinedColumnInput } from "./api";

/**
 * Separación entre ejes de columnas consecutivas de la zapata combinada.
 *
 * El contrato de la API sitúa cada columna por su DISTANCIA A LA PRIMERA
 * (`distance_from_first_m`, en la unidad de longitud de la petición). El proyectista piensa
 * en la SEPARACIÓN entre ejes consecutivos («C1 → C2: 5,00 m»). Aquí solo se traduce entre
 * las dos formas del mismo dato: no hay ingeniería ni cambia el contrato.
 *
 *   separación(k) = d(k) − d(k−1)        para k = 1 … n−1
 *
 * Editar una separación desplaza esa columna y todas las siguientes la misma cantidad, de
 * modo que las demás separaciones no cambian.
 */

export interface Separacion {
  /** Índice de la columna de llegada: la separación va de la columna k−1 a la k. */
  k: number;
  desde: string;
  hasta: string;
  valor: number;
}

export function separacionesDe(columnas: CombinedColumnInput[]): Separacion[] {
  return columnas.slice(1).map((c, i) => ({
    k: i + 1,
    desde: columnas[i].label,
    hasta: c.label,
    valor: redondear(c.distance_from_first_m - columnas[i].distance_from_first_m),
  }));
}

/** Nueva lista de columnas con la separación k−1 → k igual a `valor`. */
export function conSeparacion(columnas: CombinedColumnInput[], k: number, valor: number): CombinedColumnInput[] {
  if (k < 1 || k >= columnas.length) return columnas;
  const delta = valor - (columnas[k].distance_from_first_m - columnas[k - 1].distance_from_first_m);
  return columnas.map((c, j) => (j >= k ? { ...c, distance_from_first_m: redondear(c.distance_from_first_m + delta) } : c));
}

/** Distancia a la primera para una columna nueva añadida al final: repite la última separación. */
export function distanciaParaNueva(columnas: CombinedColumnInput[], porDefecto: number): number {
  const n = columnas.length;
  if (n === 0) return 0;
  if (n === 1) return redondear(columnas[0].distance_from_first_m + porDefecto);
  const ultima = columnas[n - 1].distance_from_first_m - columnas[n - 2].distance_from_first_m;
  return redondear(columnas[n - 1].distance_from_first_m + (ultima > 0 ? ultima : porDefecto));
}

export interface ProblemaSeparacion {
  nivel: "error" | "aviso";
  mensaje: string;
}

/** Por debajo de esto, dos caras se TOCAN: la misma tolerancia que el motor. */
const TOL = 1e-9;

/**
 * Lo que impide o desaconseja calcular con estas posiciones. Es comprobación de la ENTRADA,
 * no verificación de ingeniería, y refleja la regla del motor (D-3 de la ronda del
 * 2026-10-22, `engine/domain/combined_layout.py`, `footprints_overlap`), que es la que
 * manda: si las huellas se superponen el motor responde 422 igualmente.
 *  - error: la primera columna no está en 0, o las HUELLAS de dos columnas se superponen
 *    (con su desplazamiento transversal: dos columnas en el mismo eje pero separadas en
 *    sentido transversal no se superponen);
 *  - aviso: dos columnas que se tocan, o una columna antes que la anterior. El orden no
 *    cambia el cálculo, pero la separación se lee mejor en orden.
 */
export function problemasDeSeparacion(columnas: CombinedColumnInput[], direccion: string): ProblemaSeparacion[] {
  const problemas: ProblemaSeparacion[] = [];
  if (columnas.length > 0 && columnas[0].distance_from_first_m !== 0) {
    problemas.push({ nivel: "error", mensaje: `La primera columna (${columnas[0].label}) es la referencia: su distancia debe ser 0.` });
  }
  for (const s of separacionesDe(columnas)) {
    if (s.valor < 0) {
      problemas.push({ nivel: "aviso", mensaje: `${s.hasta} está antes que ${s.desde} (separación ${s.valor}). El orden no cambia el cálculo, pero conviene numerarlas en orden.` });
    }
  }
  // Semilados a lo largo de la dirección longitudinal y de la transversal.
  const semi = (c: CombinedColumnInput) =>
    direccion === "Y" ? [c.by_m / 2, c.bx_m / 2] : [c.bx_m / 2, c.by_m / 2];
  for (let i = 0; i < columnas.length; i++) {
    for (let j = i + 1; j < columnas.length; j++) {
      const a = columnas[i], b = columnas[j];
      const [al, at] = semi(a), [bl, bt] = semi(b);
      const holguraL = al + bl - Math.abs(a.distance_from_first_m - b.distance_from_first_m);
      const holguraT = at + bt - Math.abs((a.transverse_offset_m ?? 0) - (b.transverse_offset_m ?? 0));
      if (holguraL > TOL && holguraT > TOL) {
        problemas.push({ nivel: "error", mensaje: `${a.label} y ${b.label} se superponen: sus secciones ocupan el mismo espacio en planta. Separe sus ejes o desplácelas en sentido transversal (tocarse sí se admite).` });
      } else if (holguraL >= -TOL && holguraT >= -TOL) {
        problemas.push({ nivel: "aviso", mensaje: `${a.label} y ${b.label} se tocan: sus caras están en contacto.` });
      }
    }
  }
  return problemas;
}

/** Evita arrastrar ruido binario (5.1 − 0.1 = 4.999999…) al restar y sumar distancias. */
function redondear(x: number): number {
  return Math.round(x * 1e6) / 1e6;
}
