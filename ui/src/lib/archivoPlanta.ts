import type { UnitsInput } from "./api";
import type { ElementoPlanta } from "./elementos";
import { borradorVacio, contenidoDelBorrador, type BorradorPlanta, type MaterialesBorrador } from "./proyectoPlanta";

export { contenidoDelBorrador };

/**
 * El proyecto en planta como ARCHIVO (2026-11-02).
 *
 * Decisiones del proyectista:
 * - se guarda SIEMPRE: si está completo y es válido, como proyecto v2; si no, como borrador v2
 *   con lo que falta. Lo decide la API (`POST /api/proyecto-planta/archivo/preparar`), no esta
 *   pantalla;
 * - un archivo de una sola cimentación (v1) se puede convertir en un proyecto de un grupo;
 * - el guardado es MANUAL: la pantalla avisa de los cambios sin guardar, y la memoria del
 *   navegador sigue siendo el respaldo.
 *
 * El archivo guarda los datos de entrada, no los resultados: al abrirlo se vuelve a diseñar con
 * el motor de ese momento.
 */

/** Lo del archivo v2 que estas pestañas no editan y viaja en `borrador.resto`. */
const PARTES_RESTO = ["grupos", "criterios", "registro", "plantillas", "origen_v1", "revision_lindero"];

/** El borrador de la pantalla a partir de un archivo abierto (v2 o borrador v2). Reemplaza
 * todo: no mezcla con el proyecto que hubiera antes. */
export function borradorDesdeArchivo(p: Record<string, unknown>): BorradorPlanta {
  const vacio = borradorVacio();
  const terreno = (p.terreno ?? {}) as Record<string, unknown>;
  const lote = (terreno.lote as { vertices?: { x_m: number; y_m: number }[] } | null)?.vertices ?? [];
  const materiales = (p.materiales ?? {}) as Partial<MaterialesBorrador>;
  const resto: Record<string, unknown> = {};
  for (const k of PARTES_RESTO) if (p[k] !== undefined && p[k] !== null) resto[k] = p[k];
  return {
    nombre: typeof p.nombre === "string" ? p.nombre : vacio.nombre,
    unidades: { ...vacio.unidades, ...((p.unidades ?? {}) as Partial<UnitsInput>) },
    terreno: {
      lote: lote.map((v) => ({ x_m: v.x_m, y_m: v.y_m })),
      perfil_suelo: (terreno.perfil_suelo as BorradorPlanta["terreno"]["perfil_suelo"]) ?? null,
      zona_sismica: (terreno.zona_sismica as BorradorPlanta["terreno"]["zona_sismica"]) ?? null,
      sistema_x: (terreno.sistema_x as BorradorPlanta["terreno"]["sistema_x"]) ?? null,
      sistema_y: (terreno.sistema_y as BorradorPlanta["terreno"]["sistema_y"]) ?? null,
      vs30_m_s: (terreno.vs30_m_s as number | null) ?? null,
      suelo: { ...vacio.terreno.suelo, ...((terreno.suelo ?? {}) as object) },
    },
    elementos: (Array.isArray(p.elementos) ? p.elementos : []) as ElementoPlanta[],
    materiales: { ...materiales, fc_MPa: materiales.fc_MPa ?? null, fy_MPa: materiales.fy_MPa ?? null },
    resto,
  };
}

/** ¿Tiene algo que valga la pena guardar? Un borrador vacío no avisa de cambios. */
export function tieneDatos(b: BorradorPlanta): boolean {
  return b.elementos.length > 0 || b.terreno.lote.length > 0 || Object.keys(b.resto).length > 0 ||
    b.materiales.fc_MPa != null || b.terreno.suelo.qadm_kPa != null;
}

export function nombreDeArchivoPlanta(nombre: string, borrador: boolean): string {
  const limpio = (nombre || "proyecto").normalize("NFD").replace(/[̀-ͯ]/g, "")
    .replace(/[^\w\s.-]/g, "").trim().replace(/\s+/g, "-").slice(0, 60) || "proyecto";
  return `${limpio}-planta${borrador ? "-borrador" : ""}.zapata.json`;
}

/** Descarga el archivo. El navegador decide dónde se guarda. */
export function descargar(archivo: unknown, nombre: string): void {
  const url = URL.createObjectURL(new Blob([JSON.stringify(archivo, null, 2)], { type: "application/json" }));
  const enlace = document.createElement("a");
  enlace.href = url;
  enlace.download = nombre;
  enlace.click();
  URL.revokeObjectURL(url);
}

// --- Cambios sin guardar ---------------------------------------------------------------
// La firma es el contenido del borrador tal como iría al archivo. Se recuerda la del último
// archivo guardado o abierto; si la de ahora es otra, hay cambios sin guardar.

const CLAVE_FIRMA = "zapata:planta:guardado:v1";

export const firma = (b: BorradorPlanta) => JSON.stringify(contenidoDelBorrador(b));

export function marcarGuardado(b: BorradorPlanta): void {
  try { localStorage.setItem(CLAVE_FIRMA, firma(b)); } catch { /* sin almacenamiento */ }
}

export function sinGuardar(b: BorradorPlanta): boolean {
  if (!tieneDatos(b)) return false;
  try { return localStorage.getItem(CLAVE_FIRMA) !== firma(b); } catch { return true; }
}

// --- Recientes ---------------------------------------------------------------------------
// Los últimos proyectos en planta guardados o abiertos, con su archivo entero: abrir uno es
// abrir ese archivo, validado otra vez por la API.

export interface RecientePlanta {
  id: string;
  nombre: string;
  guardado_en: string;
  borrador: boolean;
  elementos: number;
  grupos: number;
  archivo: Record<string, unknown>;
}

const CLAVE_RECIENTES = "zapata:recientes:planta:v1";
const MAXIMO = 6;

export function leerRecientesPlanta(): RecientePlanta[] {
  try {
    const l = JSON.parse(localStorage.getItem(CLAVE_RECIENTES) ?? "[]");
    return Array.isArray(l) ? l : [];
  } catch {
    return [];
  }
}

function escribir(l: RecientePlanta[]): RecientePlanta[] {
  try { localStorage.setItem(CLAVE_RECIENTES, JSON.stringify(l)); } catch { /* sin almacenamiento */ }
  return l;
}

export function anotarRecientePlanta(archivo: Record<string, unknown>, borrador: boolean): RecientePlanta[] {
  const nombre = String(archivo.nombre ?? "Proyecto sin nombre");
  const r: RecientePlanta = {
    id: nombre.trim() || "(sin nombre)", nombre,
    guardado_en: String(archivo.guardado_en ?? new Date().toISOString()), borrador,
    elementos: Array.isArray(archivo.elementos) ? archivo.elementos.length : 0,
    grupos: Array.isArray(archivo.grupos) ? archivo.grupos.length : 0,
    archivo,
  };
  return escribir([r, ...leerRecientesPlanta().filter((x) => x.id !== r.id)].slice(0, MAXIMO));
}

export function quitarRecientePlanta(id: string): RecientePlanta[] {
  return escribir(leerRecientesPlanta().filter((x) => x.id !== id));
}
