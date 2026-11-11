import { errorDeRespuesta } from "./errores";

/**
 * Doble lindero (Fase 13, paso 5): cliente de las dos rutas del motor. El contrato completo de la
 * petición vive en `api/schemas.py`; aquí viaja tal cual, porque la pantalla la abre de un archivo
 * y no la edita: no reproduce ninguna ecuación ni completa ningún dato.
 */

export interface PeticionDobleLindero {
  project_name?: string;
  line_a: { label: string; edge: string; columns: unknown[] };
  line_b: { label: string; edge: string; columns: unknown[] };
  beams: { label: string; far_footing?: unknown; crossings?: unknown[] }[];
  [campo: string]: unknown;
}

export interface VigaDoble {
  label: string;
  clear_span_m: number;
  Mu_negative_kNm: number;
  Vu_kN: number;
  As_negative_m2: number;
  As_positive_m2: number;
  status: string;
  status_label: string;
}

export interface ZapataDoble {
  label: string;
  B_m: number;
  L_m: number;
  h_m: number;
  status: string;
  status_label: string;
}

export interface VerificacionDoble {
  scope: string | null;
  id: string;
  description: string;
  status: string;
  open_tbd: string | null;
}

export interface CombinadaLejana {
  label: string;
  length_m: number;
  width_m: number;
  h_m: number;
  start_to_first_column_m: number | null;
  status: string;
  status_label: string;
}

export interface AlternativaDoble {
  id: string;
  width_a_m: number;
  width_b_m: number;
  h_a_m: number;
  h_b_m: number;
  concrete_volume_m3: number;
  steel_mass_kg: number;
  status: string;
  status_label: string;
  beams: VigaDoble[];
  far_footings: ZapataDoble[];
  /** V3: combinadas interiores, al final de una viga o en medio de un eje (ausente en respuestas anteriores). */
  far_lines?: CombinadaLejana[];
  not_conforming: VerificacionDoble[];
  discard_reasons: string[];
}

export interface RespuestaDobleLindero {
  evaluated_count: number;
  discarded_count: number;
  unresolved_count: number;
  accepted_count: number;
  truncated: boolean;
  search_note: string;
  discard_summary: Record<string, number>;
  alternatives: AlternativaDoble[];
}

/** Lo mínimo para saber que el archivo es una petición de doble lindero. El resto lo valida el motor. */
export function leerPeticionDoble(texto: string): PeticionDobleLindero {
  let datos: unknown;
  try {
    datos = JSON.parse(texto);
  } catch {
    throw new Error("El archivo no es un JSON válido.");
  }
  const p = datos as Partial<PeticionDobleLindero> | null;
  if (!p || typeof p !== "object" || !p.line_a || !p.line_b || !Array.isArray(p.beams)) {
    throw new Error("El archivo no es una petición de doble lindero: faltan line_a, line_b o beams.");
  }
  return p as PeticionDobleLindero;
}

export async function disenarDobleLindero(peticion: PeticionDobleLindero): Promise<RespuestaDobleLindero> {
  const res = await fetch("/api/design-double-edge", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(peticion),
  });
  if (!res.ok) throw await errorDeRespuesta(res);
  return res.json();
}

/** Abre la pestaña en el mismo clic: el informe repite la búsqueda, y al esperar el navegador la bloquea. */
export async function abrirMemoriaDoble(peticion: PeticionDobleLindero, alternativa: string): Promise<void> {
  const win = window.open("", "_blank");
  if (!win) {
    throw new Error("El navegador bloqueó la pestaña nueva. Permita las ventanas emergentes de esta página.");
  }
  win.document.write(`<!doctype html><html lang="es"><meta charset="utf-8"><title>Generando memoria…</title>
<p style="font:14px system-ui;margin:48px">Generando la memoria: el motor repite la búsqueda con esta petición, y puede tardar.</p></html>`);
  win.document.close();
  try {
    const res = await fetch("/api/report-double-edge", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...peticion, alternative_id: alternativa }),
    });
    if (!res.ok) throw await errorDeRespuesta(res);
    const html = await res.text();
    win.document.open();
    win.document.write(html);
    win.document.close();
  } catch (e) {
    if (!win.closed) win.close();
    throw e;
  }
}
