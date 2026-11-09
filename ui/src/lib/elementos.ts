/**
 * Elementos del proyecto en planta (pestaña 02 · Columnas y Placas, fase 5).
 *
 * La forma es la de `Elemento` en `planta/modelo.py`: id, tipo, sección en ejes locales,
 * punto (x, y), giro θ y cargas por tipo CM, CV, SX y SY. Así el borrador se convierte en el
 * archivo v2 sin traducir nada.
 *
 * Aquí solo hay operaciones de EDICIÓN (insertar, rotar, duplicar, quitar) y la geometría de
 * DIBUJO (los rectángulos girados que se pintan y los ejes que se rotulan). Ningún cálculo los
 * lee. Las verificaciones de lote y de superposición las hace la planta: `planta/geometria.py`.
 */

import type { Vertice } from "./lote";

export type TipoElemento = "columna" | "placa" | "placa_L" | "muro" | "apoyo_sin_seccion";
export type TipoCarga = "CM" | "CV" | "SX" | "SY";
export const TIPOS_CARGA: TipoCarga[] = ["CM", "CV", "SX", "SY"];

export interface Rectangulo { cx_m: number; cy_m: number; bx_m: number; by_m: number }

export interface SeccionElemento {
  forma: "rectangular" | "cuadrada" | "L" | "sin_seccion";
  bx_m: number | null;
  by_m: number | null;
  /** Solo en la placa en L: sus dos alas, en ejes locales respecto del punto del elemento. */
  alas: Rectangulo[] | null;
}

export interface CargaElemento {
  tipo: TipoCarga;
  P_kN: number; Mx_kNm: number; My_kNm: number; Hx_kN: number; Hy_kN: number;
  /** «etabs» cuando la escribió la lectura de ETABS (`/api/planta/etabs/aplicar`). */
  origen: "manual" | "etabs" | "archivo";
  archivo?: { fuentes: Record<string,string>[]; casos: string[]; apoyos: string[]; leido_en: string; referencia: string } | null;
  etabs?: { version: string; archivo: string; casos: string[]; apoyos: string[] } | null;
}

export interface ElementoPlanta {
  id: string;
  tipo: TipoElemento;
  seccion: SeccionElemento;
  x_m: number;
  y_m: number;
  theta_deg: number;
  cargas: CargaElemento[];
  /** P12-5: declaraciones del proyectista; no se infieren de ETABS ni de la geometría. */
  vertical_bar?: string | null;
  vertical_bar_hooked?: boolean | null;
  tension_punching_declared?: boolean;
  confinado?: boolean | null;
  linea_fuente?: string | null;
  clave_importacion?: string | null;
}

/** Sección con la que nace un elemento nuevo. Es solo el punto de partida del dibujo: el
 * proyectista la cambia en el panel del elemento. */
export interface SeccionPorDefecto { col_b: number; col_h: number; placa_L: number; placa_t: number }

const PREFIJO: Record<TipoElemento, string> = { columna: "C", placa: "P", placa_L: "PL", muro: "M", apoyo_sin_seccion: "A" };

export function siguienteId(tipo: TipoElemento, existentes: ElementoPlanta[]): string {
  const pre = PREFIJO[tipo];
  const usados = new Set(existentes.map((e) => e.id));
  let n = 1 + existentes.filter((e) => e.tipo === tipo).length;
  while (usados.has(`${pre}${n}`)) n++;
  return `${pre}${n}`;
}

/** Las dos alas de una placa en L de lado L y espesor t, con el punto en el centro de la
 * esquina. Se tocan sin solaparse, como pide `Seccion` de la planta. */
export function alasEnL(L: number, t: number): Rectangulo[] {
  return [
    { cx_m: (L - t) / 2, cy_m: 0, bx_m: L, by_m: t },
    { cx_m: 0, cy_m: L / 2, bx_m: t, by_m: L - t },
  ];
}

/** Lado y espesor de una placa en L, leídos de sus alas (las de `alasEnL`). */
export function medidasL(s: SeccionElemento): { L: number; t: number } | null {
  if (s.forma !== "L" || !s.alas || s.alas.length !== 2) return null;
  return { L: s.alas[0].bx_m, t: s.alas[0].by_m };
}

export function seccionDe(tipo: TipoElemento, d: SeccionPorDefecto): SeccionElemento {
  if (tipo === "columna") {
    return { forma: d.col_b === d.col_h ? "cuadrada" : "rectangular", bx_m: d.col_b, by_m: d.col_h, alas: null };
  }
  if (tipo === "apoyo_sin_seccion") return { forma: "sin_seccion", bx_m: 0, by_m: 0, alas: null };
  if (tipo === "placa" || tipo === "muro") return { forma: "rectangular", bx_m: d.placa_L, by_m: d.placa_t, alas: null };
  return { forma: "L", bx_m: null, by_m: null, alas: alasEnL(d.placa_L, d.placa_t) };
}

export function nuevoElemento(
  tipo: TipoElemento, x: number, y: number, d: SeccionPorDefecto, existentes: ElementoPlanta[],
): ElementoPlanta {
  return { id: siguienteId(tipo, existentes), tipo, seccion: seccionDe(tipo, d), x_m: x, y_m: y, theta_deg: 0, cargas: [] };
}

export function rotar90(e: ElementoPlanta): ElementoPlanta {
  return { ...e, theta_deg: (e.theta_deg + 90) % 360 };
}

/** Copia con id nuevo, corrida `dx` a lo largo de X para que no caiga encima. */
export function duplicar(e: ElementoPlanta, existentes: ElementoPlanta[], dx: number): ElementoPlanta {
  return {
    ...e,
    id: siguienteId(e.tipo, existentes),
    x_m: Math.round((e.x_m + dx) * 1e6) / 1e6,
    cargas: e.cargas.map((c) => ({ ...c })),
    seccion: { ...e.seccion, alas: e.seccion.alas ? e.seccion.alas.map((a) => ({ ...a })) : null },
  };
}

/** Rectángulos de la sección en coordenadas del proyecto, para dibujar. */
export function poligonos(e: ElementoPlanta): Vertice[][] {
  if (e.tipo === "apoyo_sin_seccion") return [];
  const t = (e.theta_deg * Math.PI) / 180, c = Math.cos(t), s = Math.sin(t);
  const rects: Rectangulo[] = e.seccion.forma === "L"
    ? (e.seccion.alas ?? [])
    : [{ cx_m: 0, cy_m: 0, bx_m: e.seccion.bx_m ?? 0, by_m: e.seccion.by_m ?? 0 }];
  return rects.map((r) =>
    [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([sx, sy]) => {
      const lx = r.cx_m + (sx * r.bx_m) / 2, ly = r.cy_m + (sy * r.by_m) / 2;
      return { x_m: e.x_m + lx * c - ly * s, y_m: e.y_m + lx * s + ly * c };
    }),
  );
}

export function carga(e: ElementoPlanta, tipo: TipoCarga): CargaElemento | undefined {
  return e.cargas.find((c) => c.tipo === tipo);
}

/** Sustituye (o crea) la carga de un tipo. Una carga toda en cero se quita: «sin carga».
 * Una carga de ETABS que se edita a mano pasa a ser manual: ya no es la que leyó ETABS. */
export function conCarga(e: ElementoPlanta, tipo: TipoCarga, patch: Partial<CargaElemento>): ElementoPlanta {
  const previa = carga(e, tipo) ?? { tipo, P_kN: 0, Mx_kNm: 0, My_kNm: 0, Hx_kN: 0, Hy_kN: 0, origen: "manual" as const };
  const nueva: CargaElemento = { ...previa, ...patch, origen: "manual", etabs: null, archivo: null };
  const vacia = !nueva.P_kN && !nueva.Mx_kNm && !nueva.My_kNm && !nueva.Hx_kN && !nueva.Hy_kN;
  const resto = e.cargas.filter((c) => c.tipo !== tipo);
  const cargas = vacia ? resto : [...resto, nueva];
  cargas.sort((a, b) => TIPOS_CARGA.indexOf(a.tipo) - TIPOS_CARGA.indexOf(b.tipo));
  return { ...e, cargas };
}

export function sinCargas(e: ElementoPlanta): boolean {
  return e.cargas.length === 0;
}

/** Una carga declarada con todos sus valores en cero. `conCarga` no la deja así (la quita);
 * solo la escribe `completarConCero`, a pedido del proyectista. */
export function enCero(c: CargaElemento): boolean {
  return !c.P_kN && !c.Mx_kNm && !c.My_kNm && !c.Hx_kN && !c.Hy_kN;
}

/**
 * Casos de carga que le faltan a cada COLUMNA con cargas frente a los que declara alguna otra
 * columna del proyecto (F11-1, decisión del proyectista A + B, 2026-11-03).
 *
 * Un grupo exige los mismos casos en todas sus columnas: el conjunto de combinaciones del
 * programa los pide «aunque alguno valga cero» (`api/schemas.py`). Una columna escrita a mano
 * con CM y CV junto a otra de ETABS con CM, CV, SX y SY no se podía agrupar, y el aviso llegaba
 * recién al crear el grupo. Una columna SIN cargas no entra aquí: le faltan todas, y eso ya es
 * el aviso «sin cargas».
 */
export function casosFaltantes(elementos: ElementoPlanta[]): Record<string, TipoCarga[]> {
  const conCargas = elementos.filter((e) => e.tipo !== "placa_L" && !sinCargas(e));
  const todos = new Set(conCargas.flatMap((e) => e.cargas.map((c) => c.tipo)));
  const faltan: Record<string, TipoCarga[]> = {};
  for (const e of conCargas) {
    const propios = new Set(e.cargas.map((c) => c.tipo));
    const f = TIPOS_CARGA.filter((t) => todos.has(t) && !propios.has(t));
    if (f.length) faltan[e.id] = f;
  }
  return faltan;
}

/** Declara en CERO, como cargas manuales, los casos de `casosFaltantes`. Lo decide el
 * proyectista con un botón: el programa nunca toma por cero un caso que no se escribió. */
export function completarConCero(elementos: ElementoPlanta[]): ElementoPlanta[] {
  const faltan = casosFaltantes(elementos);
  return elementos.map((e) => {
    const f = faltan[e.id];
    if (!f) return e;
    const cargas = [...e.cargas, ...f.map((tipo) => ({
      tipo, P_kN: 0, Mx_kNm: 0, My_kNm: 0, Hx_kN: 0, Hy_kN: 0, origen: "manual" as const, etabs: null,
    }))];
    cargas.sort((a, b) => TIPOS_CARGA.indexOf(a.tipo) - TIPOS_CARGA.indexOf(b.tipo));
    return { ...e, cargas };
  });
}

/** Ejes automáticos: las posiciones distintas de los elementos, agrupando las que caen a menos
 * de `tol`. Numerados en X (1, 2, 3…) y con letras en Y (A, B, C…), de abajo hacia arriba. */
export function ejesAutomaticos(elementos: ElementoPlanta[], tol: number): { x: { pos: number; rotulo: string }[]; y: { pos: number; rotulo: string }[] } {
  const agrupar = (vals: number[]) => {
    const orden = [...vals].sort((a, b) => a - b);
    const grupos: number[][] = [];
    for (const v of orden) {
      const g = grupos[grupos.length - 1];
      if (g && v - g[g.length - 1] <= tol) g.push(v);
      else grupos.push([v]);
    }
    return grupos.map((g) => g[0]);
  };
  const letra = (i: number) => (i < 26 ? String.fromCharCode(65 + i) : `${String.fromCharCode(65 + Math.floor(i / 26) - 1)}${String.fromCharCode(65 + (i % 26))}`);
  return {
    x: agrupar(elementos.map((e) => e.x_m)).map((pos, i) => ({ pos, rotulo: String(i + 1) })),
    y: agrupar(elementos.map((e) => e.y_m)).map((pos, i) => ({ pos, rotulo: letra(i) })),
  };
}

export function textoSeccion(e: ElementoPlanta): string {
  if (e.tipo === "apoyo_sin_seccion") return "sin sección (carga)";
  const f = (v: number | null | undefined) => (v == null ? "—" : v.toFixed(2));
  if (e.seccion.forma === "L") {
    const m = medidasL(e.seccion);
    return m ? `L ${f(m.L)} × ${f(m.L)} × ${f(m.t)}` : "L";
  }
  return `${f(e.seccion.bx_m)} × ${f(e.seccion.by_m)}`;
}

export const NOMBRE_TIPO: Record<TipoElemento, string> = { columna: "Columna", placa: "Placa", placa_L: "Placa en L", muro: "Muro de albañilería", apoyo_sin_seccion: "Apoyo sin sección" };
