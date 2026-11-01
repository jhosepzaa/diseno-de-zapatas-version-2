import { errorDeRespuesta } from "../lib/errores";

export type Archivo = Record<string, unknown>;
export type TipologiaPlanta = "aislada" | "combinada" | "conectada";
export interface GrupoPlanta {
  id: string; tipologia: TipologiaPlanta; miembros: string[];
  aprobacion: { estado: string }; peticion: Archivo; alternativa_elegida: string | null;
}
export interface ResultadoGrupo {
  miembros: string[]; alternativa: string | null; status_label: string | null;
  volumen_concreto_m3: number | null; masa_acero_kg: number | null;
  motivos: string[]; datos_faltantes: string[]; error_motor: unknown;
  fuera_de_alcance: string | null; truncado: boolean; traza: Archivo[]; open_tbds?: string[];
}
export interface DisenoPlanta {
  grupos: Record<string, ResultadoGrupo>; status_label: string | null;
  pendientes: string[]; no_disenados: Record<string, string>; interferencias: Archivo[];
  aviso_e030_65_1: { motivo: string; efecto: string };
}
export interface Comparacion {
  opciones: { opcion: number; status_label: string | null; volumen_concreto_m3: number | null;
    masa_acero_kg: number | null; grupos: ResultadoGrupo[]; interferencias: Archivo[] }[];
  criterio_de_orden: string; orden_del_motor: number[];
}
export interface Correspondencia { CM: string[]; CV: string[]; SX: string[]; SY: string[] }
export interface Candidatas {
  candidatas: { id: string; regla: string; tipologia: TipologiaPlanta; miembros: string[]; motivo: string; fuera_de_alcance: string | null }[];
  umbrales_faltantes: string[]; notas: string[];
}
export interface LecturaServidor {
  lectura: Archivo;
  resumen: { archivo: string; version_etabs: string; apoyos: number; avisos: string[]; casos: [string, string][] };
  propuesta: { propuesta: Correspondencia; motivos: Record<string, string> };
}
export interface PropuestaElementos {
  elementos: { elemento: { id: string; tipo: string; x_m: number; y_m: number; theta_deg: number }; origen: Archivo }[];
  superposiciones: string[][]; no_importados: { etabs: string; motivo: string }[];
}
export interface VistaCargas {
  elementos: { elemento: string; estado: string; cargas_actuales?: Archivo[]; cargas_nuevas?: Archivo[]; motivo?: string; nota?: string }[];
  apoyos_sin_elemento: string[]; elementos_sin_apoyo: string[]; ambiguos: Record<string, string[]>;
  hipotesis: string[];
}

export async function postPlanta<T>(ruta: string, cuerpo: unknown): Promise<T> {
  const r = await fetch(`/api/planta/${ruta}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(cuerpo) });
  if (!r.ok) throw await errorDeRespuesta(r);
  return r.json() as Promise<T>;
}

export async function regenerarArchivo(archivo: Archivo): Promise<Archivo> {
  const m = (archivo.materiales ?? {}) as Archivo;
  if (['fc_MPa', 'fy_MPa', 'concrete_unit_weight_kNm3'].some(k => typeof m[k] !== 'number' || !Number.isFinite(m[k]) || (m[k] as number) <= 0)) {
    throw new Error("Declare f'c, fy y el peso unitario del concreto en los datos del proyecto.");
  }
  return postPlanta<Archivo>('proyecto/regenerar', archivo);
}

export function descargarArchivo(archivo: Archivo): void {
  const url = URL.createObjectURL(new Blob([JSON.stringify(archivo, null, 2)], { type: "application/json" }));
  const a = document.createElement("a");
  a.href = url; a.download = "proyecto-planta.zapata.json"; a.click(); URL.revokeObjectURL(url);
}
