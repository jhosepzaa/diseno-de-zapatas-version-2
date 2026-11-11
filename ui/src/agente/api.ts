/**
 * Cliente de las rutas del agente de proyecto (`api/planta_agente.py`).
 *
 * La interfaz no habla con la API de Anthropic: la clave vive en el servidor local y nunca
 * llega al navegador. Aquí solo se tipan y se llaman las rutas propias.
 */

import { errorDeRespuesta } from "../lib/errores";

const BASE = "/api/planta/agente";

export interface EstadoAgente {
  disponible: boolean;
  modelo: string;
  esfuerzo: string;
  respaldo_ante_rechazo: boolean;
  privacidad: string;
  sin_agente: string;
}

export type AccionPropuesta =
  | 'importar_archivos'
  | "declarar_barras"
  | "aplicar_lindero"
  | "aplicar_cargas_etabs"
  | "confirmar_correspondencia"
  | "crear_grupo"
  | "deshacer_grupo"
  | "elegir_alternativa"
  | "cambiar_dato";

export interface TarjetaAgente {
  id: string;
  estado: "pendiente" | "aceptada" | "rechazada";
  creada_en: string;
  respondida_en: string | null;
  error: string | null;
  revision_proyecto: string;
  accion: AccionPropuesta;
  resumen: string;
  justificacion: string;
  lectura_etabs: string | null;
  correspondencia: { CM: string[]; CV: string[]; SX: string[]; SY: string[] } | null;
  elementos: string[] | null;
  grupo: string | null;
  tipologia: "aislada" | "combinada" | "conectada" | null;
  miembros: string[] | null;
  alternativa: string | null;
  cambios: { ruta: string; valor: string | number | boolean | null }[] | null;
  revision_lindero?: string | null;
  detalle_lindero?: Record<string, unknown> | null;
  detalle_importacion?: Record<string, unknown> | null;
  barra_vertical?: string | null;
  gancho_vertical?: boolean | null;
  todos_elementos?: boolean;
}

export interface HerramientaUsada {
  herramienta: string;
  entrada: Record<string, unknown>;
  ok: boolean;
  error?: string;
}

export interface RespuestaAgente {
  respuesta: string;
  motivo_fin: string;
  error_api?: boolean;
  herramientas: HerramientaUsada[];
  tarjetas_nuevas: TarjetaAgente[];
  uso: Record<string, number>;
  proyecto: unknown;
  revision: string;
}

async function json<T>(res: Response): Promise<T> {
  if (!res.ok) throw await errorDeRespuesta(res);
  return (await res.json()) as T;
}

export async function estadoAgente(): Promise<EstadoAgente> {
  return json(await fetch(`${BASE}/estado`));
}

export async function abrirSesion(proyecto: unknown): Promise<{ sesion: string; revision: string }> {
  return json(
    await fetch(`${BASE}/sesion`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ proyecto }),
    }),
  );
}

export async function enviarMensaje(sesion: string, texto: string, revision?: string): Promise<RespuestaAgente> {
  return json(
    await fetch(`${BASE}/${sesion}/mensaje`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ texto, revision }),
    }),
  );
}

export async function herramientaEnCurso(sesion: string): Promise<string | null> {
  const r = await json<{ herramienta: string | null }>(await fetch(`${BASE}/${sesion}/en-curso`));
  return r.herramienta;
}

export async function responderTarjeta(
  sesion: string,
  tarjeta: string,
  aceptar: boolean,
  revision?: string,
): Promise<{ proyecto: unknown; tarjeta: TarjetaAgente; revision: string }> {
  return json(
    await fetch(`${BASE}/${sesion}/tarjetas/${tarjeta}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ aceptar, revision }),
    }),
  );
}

export async function sincronizarProyecto(sesion: string, proyecto: unknown, revision?: string): Promise<{ proyecto: unknown; revision: string }> {
  return json(
    await fetch(`${BASE}/${sesion}/proyecto`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ proyecto, revision }),
    }),
  );
}
