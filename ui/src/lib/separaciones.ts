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

/**
 * Lo que impide o desaconseja calcular con estas posiciones. Es comprobación de la ENTRADA,
 * no verificación de ingeniería:
 *  - error: la primera columna no está en 0, o una separación no es positiva (las columnas
 *    deben ir en orden a lo largo de la zapata);
 *  - aviso: dos ejes consecutivos más cerca que la semisuma de los lados de las columnas en
 *    la dirección longitudinal, es decir, las columnas se tocarían o se solaparían.
 */
export function problemasDeSeparacion(columnas: CombinedColumnInput[], direccion: string): ProblemaSeparacion[] {
  const problemas: ProblemaSeparacion[] = [];
  if (columnas.length > 0 && columnas[0].distance_from_first_m !== 0) {
    problemas.push({ nivel: "error", mensaje: `La primera columna (${columnas[0].label}) es la referencia: su distancia debe ser 0.` });
  }
  const lado = (c: CombinedColumnInput) => (direccion === "Y" ? c.by_m : c.bx_m);
  for (const s of separacionesDe(columnas)) {
    if (!(s.valor > 0)) {
      problemas.push({ nivel: "error", mensaje: `La separación ${s.desde} → ${s.hasta} debe ser mayor que cero: las columnas van en orden a lo largo de la zapata.` });
    } else {
      const minimo = (lado(columnas[s.k - 1]) + lado(columnas[s.k])) / 2;
      if (s.valor <= minimo) {
        problemas.push({ nivel: "aviso", mensaje: `${s.desde} y ${s.hasta} se tocan o se solapan: la separación entre ejes (${s.valor}) no supera la semisuma de sus lados (${redondear(minimo)}).` });
      }
    }
  }
  return problemas;
}

/** Evita arrastrar ruido binario (5.1 − 0.1 = 4.999999…) al restar y sumar distancias. */
function redondear(x: number): number {
  return Math.round(x * 1e6) / 1e6;
}
