import type { SoilInput, UnitsInput } from "./api";
import type { ElementoPlanta } from "./elementos";
import type { Vertice } from "./lote";
import { UNIDADES_APUNTES } from "./unidadesPredeterminadas";

/**
 * Borrador del proyecto en planta que editan las pestañas 01 Terreno y 02 Columnas y Placas
 * (fases 4 y 5).
 *
 * Es la parte `terreno` del archivo v2 (`planta/modelo.py`, DI-1): lote, perfil, zona y EL
 * suelo del proyecto, uno solo. El archivo v2 completo, con materiales, elementos y grupos,
 * se arma cuando esos datos tengan pantalla; hasta entonces el borrador vive en el navegador.
 *
 * Mientras tanto, la pestaña 03 sigue siendo el diseño individual: el proyecto en planta
 * llega a las cimentaciones en la fase 8.
 *
 * SIN VALORES QUE PAREZCAN DEL SUELO (plan §2, P1). qa, γ y Df empiezan vacíos y son datos del
 * EMS. Perfil y zona empiezan sin elegir. El tipo de suelo no fija qa.
 */

export interface SueloBorrador extends Omit<SoilInput, "qadm_kPa" | "gamma_kNm3" | "Df_m"> {
  qadm_kPa: number | null;
  gamma_kNm3: number | null;
  Df_m: number | null;
}

export interface TerrenoBorrador {
  lote: Vertice[];
  perfil_suelo: "S0" | "S1" | "S2" | "S3" | "S4" | null;
  zona_sismica: 1 | 2 | 3 | 4 | null;
  /** m/s siempre; opcional. Sirve para interpolar S2 y S3 (E.030, nota (*)). */
  vs30_m_s: number | null;
  suelo: SueloBorrador;
}

export interface BorradorPlanta {
  nombre: string;
  unidades: UnitsInput;
  terreno: TerrenoBorrador;
  /** Pestaña 02 (fase 5): columnas, placas y placas en L con sus cargas por tipo. */
  elementos: ElementoPlanta[];
  /** Campos del archivo v2 que no editan Terreno y Columnas: se conservan completos. */
  contenido?: Record<string, unknown>;
}

/** Construye el contrato; la validación y la derivación de peticiones las hace el servidor. */
export function archivoDesdeBorrador(b: BorradorPlanta): Record<string, unknown> {
  return { ...b.contenido, formato: "zapata-proyecto", version: 2, nombre: b.nombre,
    unidades: b.unidades, terreno: { ...b.terreno, lote: { vertices: b.terreno.lote } }, elementos: b.elementos };
}

export function borradorDesdeArchivo(archivo: Record<string, unknown>): BorradorPlanta {
  const { nombre, unidades, terreno, elementos, ...contenido } = archivo;
  delete contenido.formato; delete contenido.version;
  const t = terreno as Omit<TerrenoBorrador, "lote"> & { lote: { vertices: Vertice[] } | null };
  return { nombre: nombre as string, unidades: unidades as UnitsInput,
    terreno: { ...t, lote: t.lote?.vertices ?? [] }, elementos: elementos as ElementoPlanta[], contenido };
}

export function borradorVacio(): BorradorPlanta {
  return {
    nombre: "Proyecto en planta sin nombre",
    unidades: { ...UNIDADES_APUNTES },
    terreno: {
      lote: [],
      perfil_suelo: null,
      zona_sismica: null,
      vs30_m_s: null,
      suelo: {
        qadm_kPa: null, pressure_basis: "BRUTA", gamma_kNm3: null, Df_m: null,
        mu_friction_soil_concrete: null, cohesion_kPa: null,
        FS_sliding_required: null, FS_overturning_required: null,
        use_effective_area_e050_art28: false, qadm_declared_for_effective_area: false,
        allow_temporary_increase_30pct: false, allow_seismic_reduction_80pct: false,
        founded_on_rock: false,
        surcharge_kPa: 0,
        source_notes: "",
      },
    },
    elementos: [],
  };
}

/** Datos del EMS que todavía faltan, en el orden en que se piden en pantalla. */
export function faltantes(b: BorradorPlanta): string[] {
  const t = b.terreno;
  const f: string[] = [];
  if (t.lote.length < 3) f.push("límite del lote");
  if (t.perfil_suelo == null) f.push("tipo de suelo");
  if (t.zona_sismica == null) f.push("zona sísmica");
  if (t.suelo.qadm_kPa == null || t.suelo.qadm_kPa <= 0) f.push("qa");
  if (t.suelo.gamma_kNm3 == null || t.suelo.gamma_kNm3 <= 0) f.push("γ");
  if (t.suelo.Df_m == null || t.suelo.Df_m <= 0) f.push("Df");
  return f;
}

// --- Memoria del navegador ------------------------------------------------------------
// Las mismas reglas que `project.ts`: todo acceso va en try/catch y la pantalla funciona sin
// almacenamiento.

export const CLAVE_PLANTA = "zapata:planta:borrador:v1";

export function recordarPlanta(b: BorradorPlanta): void {
  try {
    localStorage.setItem(CLAVE_PLANTA, JSON.stringify(b));
  } catch {
    /* sin almacenamiento: el borrador vive solo en esta sesión */
  }
}

export function recuperarPlanta(): BorradorPlanta | null {
  try {
    const crudo = localStorage.getItem(CLAVE_PLANTA);
    if (!crudo) return null;
    const b = JSON.parse(crudo) as BorradorPlanta;
    // Lo mínimo para no dejar la pantalla en un estado imposible; lo demás lo valida la planta.
    if (!b || !b.terreno || !Array.isArray(b.terreno.lote) || !b.unidades || !b.terreno.suelo) return null;
    return {
      ...borradorVacio(), ...b,
      terreno: { ...borradorVacio().terreno, ...b.terreno },
      elementos: Array.isArray(b.elementos) ? b.elementos : [],
    };
  } catch {
    return null;
  }
}

export function olvidarPlanta(): void {
  try {
    localStorage.removeItem(CLAVE_PLANTA);
  } catch {
    /* nada que olvidar */
  }
}
