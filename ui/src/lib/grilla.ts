/**
 * Grilla de ejes de la pestaña Terreno: una AYUDA DE DIBUJO, no un dato de ingeniería.
 *
 * El proyectista coloca ejes verticales (A, B, C…) y horizontales (1, 2, 3…) con las
 * separaciones que quiera, y los vértices del lote se pegan a ellos. Ningún cálculo del motor
 * lee la grilla: lo que entra al diseño es el polígono del lote, que se valida en la planta.
 *
 * Se guarda en METROS, no en la unidad del proyecto: así cambiar de unidades no la toca. La
 * pantalla la lleva a la unidad del proyecto con el factor `to_si` que entrega el motor (§9 bis).
 * Vive en el borrador del navegador; el archivo del proyecto todavía no la guarda.
 */
import type { Vertice } from "./lote";

export interface Grilla {
  /** Posición del eje A y del eje 1, en metros. */
  x0_m: number;
  y0_m: number;
  /** Separaciones entre ejes verticales consecutivos (A–B, B–C…), en metros. */
  tramosX_m: number[];
  /** Separaciones entre ejes horizontales consecutivos (1–2, 2–3…), en metros. */
  tramosY_m: number[];
  visible: boolean;
  /** Al arrastrar un vértice, se pega al eje más cercano. */
  iman: boolean;
  /** Al cambiar una separación, los vértices que estaban sobre un eje se mueven con él. */
  arrastra: boolean;
}

export type EjeGrilla = "x" | "y";

const r6 = (v: number) => Math.round(v * 1e6) / 1e6;

/** Posiciones de los ejes a partir del origen y las separaciones. */
export function posiciones(origen: number, tramos: number[]): number[] {
  const p = [r6(origen)];
  for (const t of tramos) p.push(r6(p[p.length - 1] + t));
  return p;
}

/** Ejes de la grilla en la unidad de longitud del proyecto. */
export function ejesEnUnidad(g: Grilla, aMetro: number): { x: number[]; y: number[] } {
  return {
    x: posiciones(g.x0_m, g.tramosX_m).map((v) => r6(v / aMetro)),
    y: posiciones(g.y0_m, g.tramosY_m).map((v) => r6(v / aMetro)),
  };
}

/** A, B, …, Z, AA, AB… para los ejes verticales. */
export function rotuloX(i: number): string {
  let s = "", n = i;
  do { s = String.fromCharCode(65 + (n % 26)) + s; n = Math.floor(n / 26) - 1; } while (n >= 0);
  return s;
}

/** 1, 2, 3… para los ejes horizontales. */
export function rotuloY(i: number): string {
  return String(i + 1);
}

export function grillaRegular(nX: number, dX_m: number, nY: number, dY_m: number, x0_m = 0, y0_m = 0): Grilla {
  return {
    x0_m, y0_m,
    tramosX_m: Array.from({ length: Math.max(0, Math.floor(nX)) }, () => dX_m),
    tramosY_m: Array.from({ length: Math.max(0, Math.floor(nY)) }, () => dY_m),
    visible: true, iman: true, arrastra: true,
  };
}

function distintos(valores: number[], tol: number): number[] {
  const orden = [...valores].sort((a, b) => a - b);
  const salida: number[] = [];
  for (const v of orden) if (salida.length === 0 || v - salida[salida.length - 1] > tol) salida.push(v);
  return salida;
}

/** Un eje por cada coordenada distinta de los vértices del lote: la grilla que ya encaja. */
export function grillaDesdeLote(lote: Vertice[], aMetro: number): Grilla | null {
  if (lote.length < 3) return null;
  const xs = distintos(lote.map((p) => r6(p.x_m * aMetro)), 1e-4);
  const ys = distintos(lote.map((p) => r6(p.y_m * aMetro)), 1e-4);
  const tramos = (v: number[]) => v.slice(1).map((p, i) => r6(p - v[i]));
  return {
    x0_m: xs[0], y0_m: ys[0], tramosX_m: tramos(xs), tramosY_m: tramos(ys),
    visible: true, iman: true, arrastra: true,
  };
}

/** El eje más cercano a `v` dentro de la tolerancia, o null. */
export function ejeCercano(v: number, ejes: number[], tolerancia: number): { i: number; pos: number } | null {
  let mejor: { i: number; pos: number } | null = null;
  ejes.forEach((pos, i) => {
    const d = Math.abs(pos - v);
    if (d <= tolerancia && (mejor === null || d < Math.abs(mejor.pos - v))) mejor = { i, pos };
  });
  return mejor;
}

/** Los vértices que estaban sobre el eje i de `antes` pasan al eje i de `despues`. */
export function seguirEjes(lote: Vertice[], antes: number[], despues: number[], eje: EjeGrilla, tol: number): Vertice[] {
  const n = Math.min(antes.length, despues.length);
  let cambio = false;
  const nuevo = lote.map((p) => {
    const v = eje === "x" ? p.x_m : p.y_m;
    for (let i = 0; i < n; i++) {
      if (Math.abs(antes[i] - v) <= tol && antes[i] !== despues[i]) {
        cambio = true;
        return eje === "x" ? { ...p, x_m: despues[i] } : { ...p, y_m: despues[i] };
      }
    }
    return p;
  });
  return cambio ? nuevo : lote;
}

/** Cada coordenada de cada vértice va a su eje más cercano. Sin ejes en una dirección, no se toca. */
export function encajarLote(lote: Vertice[], ejes: { x: number[]; y: number[] }): Vertice[] {
  const cerca = (v: number, e: number[]) => (e.length ? e.reduce((m, p) => (Math.abs(p - v) < Math.abs(m - v) ? p : m)) : v);
  let cambio = false;
  const nuevo = lote.map((p) => {
    const x = cerca(p.x_m, ejes.x), y = cerca(p.y_m, ejes.y);
    if (x === p.x_m && y === p.y_m) return p;
    cambio = true;
    return { x_m: x, y_m: y };
  });
  return cambio ? nuevo : lote;
}

const clave = (eje: EjeGrilla) => (eje === "x" ? "tramosX_m" : "tramosY_m") as "tramosX_m" | "tramosY_m";

export function cambiarTramo(g: Grilla, eje: EjeGrilla, i: number, valor_m: number): Grilla {
  if (!(valor_m > 0)) return g;
  const k = clave(eje);
  if (g[k][i] === valor_m) return g;
  return { ...g, [k]: g[k].map((t, j) => (j === i ? r6(valor_m) : t)) };
}

/** Añade un eje al final, a la separación del último tramo (o a `porDefecto_m` si no hay ninguno). */
export function anadirTramo(g: Grilla, eje: EjeGrilla, porDefecto_m: number): Grilla {
  const k = clave(eje);
  return { ...g, [k]: [...g[k], g[k].length ? g[k][g[k].length - 1] : porDefecto_m] };
}

/** Lleva el eje `i` a la coordenada `pos_m` (puede ser negativa) sin mover los demás: cambian las dos separaciones
 * vecinas. Los ejes no se cruzan: si `pos_m` no queda entre el anterior y el siguiente, devuelve null. */
export function moverEje(g: Grilla, eje: EjeGrilla, i: number, pos_m: number): Grilla | null {
  if (!Number.isFinite(pos_m)) return null;
  const k = clave(eje);
  const p = posiciones(eje === "x" ? g.x0_m : g.y0_m, g[k]);
  if (i < 0 || i >= p.length) return null;
  const v = r6(pos_m);
  if ((i > 0 && !(v > p[i - 1])) || (i < p.length - 1 && !(v < p[i + 1]))) return null;
  if (v === p[i]) return g;
  p[i] = v;
  const tramos = p.slice(1).map((q, j) => r6(q - p[j]));
  return eje === "x" ? { ...g, x0_m: p[0], tramosX_m: tramos } : { ...g, y0_m: p[0], tramosY_m: tramos };
}

/** Añade un eje ANTES del primero, a la separación del primer tramo (o a `porDefecto_m`). El origen baja y puede
 * quedar negativo: así se amplía el terreno hacia atrás del punto (0, 0) que trae ETABS. Los rótulos se corren. */
export function anadirTramoAlInicio(g: Grilla, eje: EjeGrilla, porDefecto_m: number): Grilla {
  const k = clave(eje);
  const t = g[k].length ? g[k][0] : porDefecto_m;
  return eje === "x"
    ? { ...g, x0_m: r6(g.x0_m - t), tramosX_m: [t, ...g.tramosX_m] }
    : { ...g, y0_m: r6(g.y0_m - t), tramosY_m: [t, ...g.tramosY_m] };
}

/** Quita el primer eje: el origen pasa al segundo. */
export function quitarPrimerTramo(g: Grilla, eje: EjeGrilla): Grilla {
  const k = clave(eje);
  if (!g[k].length) return g;
  const t = g[k][0];
  return eje === "x"
    ? { ...g, x0_m: r6(g.x0_m + t), tramosX_m: g.tramosX_m.slice(1) }
    : { ...g, y0_m: r6(g.y0_m + t), tramosY_m: g.tramosY_m.slice(1) };
}

/** Quita el último eje. */
export function quitarTramo(g: Grilla, eje: EjeGrilla): Grilla {
  const k = clave(eje);
  return g[k].length ? { ...g, [k]: g[k].slice(0, -1) } : g;
}

/** Lo mínimo para aceptar una grilla recuperada del navegador. */
export function grillaValida(g: unknown): g is Grilla {
  if (!g || typeof g !== "object") return false;
  const x = g as Record<string, unknown>;
  const lista = (v: unknown) => Array.isArray(v) && v.every((t) => typeof t === "number" && t > 0);
  return typeof x.x0_m === "number" && typeof x.y0_m === "number" && lista(x.tramosX_m) && lista(x.tramosY_m);
}
