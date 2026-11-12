/**
 * Geometría de DIBUJO del límite del lote (pestaña Terreno, fase 4).
 *
 * Esto no es ingeniería: son las operaciones del editor (formas de partida, ajuste a la
 * rejilla, insertar y quitar vértices) y las medidas que se rotulan sobre el dibujo (lados,
 * área y perímetro). Ningún cálculo del motor lee estos valores.
 *
 * La validez del polígono (simple, sin autointersección) la decide la planta:
 * `planta/geometria.py`, que responde con 422 al abrir o guardar el proyecto. Aquí solo se
 * dibuja.
 *
 * Las coordenadas van en la unidad de longitud del proyecto, como todos los datos.
 */

export interface Vertice { x_m: number; y_m: number }

export type FormaLote = "rect" | "L" | "trapecio";

/** Forma de partida con el frente sobre el eje X y el fondo sobre el eje Y. */
export function formaInicial(forma: FormaLote, frente: number, fondo: number): Vertice[] {
  const r = (v: number) => Math.round(v * 1e6) / 1e6;
  if (forma === "rect") {
    return [{ x_m: 0, y_m: 0 }, { x_m: frente, y_m: 0 }, { x_m: frente, y_m: fondo }, { x_m: 0, y_m: fondo }];
  }
  if (forma === "L") {
    // Esquina recortada en la parte posterior derecha: medio frente por medio fondo.
    return [
      { x_m: 0, y_m: 0 }, { x_m: frente, y_m: 0 }, { x_m: frente, y_m: r(fondo / 2) },
      { x_m: r(frente / 2), y_m: r(fondo / 2) }, { x_m: r(frente / 2), y_m: fondo }, { x_m: 0, y_m: fondo },
    ];
  }
  // Trapecio: el fondo más angosto, recortado un cuarto del frente por cada lado.
  return [
    { x_m: 0, y_m: 0 }, { x_m: frente, y_m: 0 },
    { x_m: r(frente * 0.75), y_m: fondo }, { x_m: r(frente * 0.25), y_m: fondo },
  ];
}

/** Redondea a la rejilla del editor. */
export function ajustar(v: number, paso: number): number {
  return paso > 0 ? Math.round(Math.round(v / paso) * paso * 1e6) / 1e6 : v;
}

/** Área encerrada (fórmula del cordón), en unidades de longitud al cuadrado. */
export function area(v: Vertice[]): number {
  let s = 0;
  for (let i = 0; i < v.length; i++) {
    const a = v[i], b = v[(i + 1) % v.length];
    s += a.x_m * b.y_m - b.x_m * a.y_m;
  }
  return Math.abs(s) / 2;
}

/** Centroide del área (fórmula del cordón): dónde rotular el lote. En un lote en L el centro del
 * rectángulo envolvente cae sobre la esquina entrante; el centroide queda dentro. Con área nula,
 * el promedio de los vértices. */
export function centroide(v: Vertice[]): { x: number; y: number } {
  let a = 0, cx = 0, cy = 0;
  for (let i = 0; i < v.length; i++) {
    const p = v[i], q = v[(i + 1) % v.length];
    const k = p.x_m * q.y_m - q.x_m * p.y_m;
    a += k; cx += (p.x_m + q.x_m) * k; cy += (p.y_m + q.y_m) * k;
  }
  if (Math.abs(a) < 1e-12) {
    const n = Math.max(v.length, 1);
    return { x: v.reduce((s, p) => s + p.x_m, 0) / n, y: v.reduce((s, p) => s + p.y_m, 0) / n };
  }
  return { x: cx / (3 * a), y: cy / (3 * a) };
}

export function lado(v: Vertice[], i: number): number {
  const a = v[i], b = v[(i + 1) % v.length];
  return Math.hypot(b.x_m - a.x_m, b.y_m - a.y_m);
}

export function perimetro(v: Vertice[]): number {
  return v.reduce((s, _, i) => s + lado(v, i), 0);
}

/** Inserta un vértice en el punto medio del lado i (entre el vértice i y el siguiente). */
export function insertarEnLado(v: Vertice[], i: number, paso: number): Vertice[] {
  const a = v[i], b = v[(i + 1) % v.length];
  const nuevo = { x_m: ajustar((a.x_m + b.x_m) / 2, paso), y_m: ajustar((a.y_m + b.y_m) / 2, paso) };
  return [...v.slice(0, i + 1), nuevo, ...v.slice(i + 1)];
}

/** Quita el vértice i. Un polígono necesita al menos tres: por debajo no se quita nada. */
export function quitar(v: Vertice[], i: number): Vertice[] {
  return v.length <= 3 ? v : v.filter((_, j) => j !== i);
}

export function mover(v: Vertice[], i: number, x: number, y: number): Vertice[] {
  return v.map((p, j) => (j === i ? { x_m: x, y_m: y } : p));
}

export function limites(v: Vertice[]): { x0: number; y0: number; x1: number; y1: number } {
  if (v.length === 0) return { x0: 0, y0: 0, x1: 10, y1: 10 };
  return {
    x0: Math.min(...v.map((p) => p.x_m)), y0: Math.min(...v.map((p) => p.y_m)),
    x1: Math.max(...v.map((p) => p.x_m)), y1: Math.max(...v.map((p) => p.y_m)),
  };
}

/** Historial de deshacer y rehacer con un tope de pasos (80, como el diseño). */
export interface Historial<T> { pasado: T[]; presente: T; futuro: T[] }

export const PASOS_HISTORIAL = 80;

export function historial<T>(inicial: T): Historial<T> {
  return { pasado: [], presente: inicial, futuro: [] };
}

export function registrar<T>(h: Historial<T>, nuevo: T): Historial<T> {
  if (nuevo === h.presente) return h;
  return { pasado: [...h.pasado, h.presente].slice(-PASOS_HISTORIAL), presente: nuevo, futuro: [] };
}

export function deshacer<T>(h: Historial<T>): Historial<T> {
  if (h.pasado.length === 0) return h;
  return { pasado: h.pasado.slice(0, -1), presente: h.pasado[h.pasado.length - 1], futuro: [h.presente, ...h.futuro] };
}

export function rehacer<T>(h: Historial<T>): Historial<T> {
  if (h.futuro.length === 0) return h;
  return { pasado: [...h.pasado, h.presente], presente: h.futuro[0], futuro: h.futuro.slice(1) };
}
