import type { MaterialsInput, SoilInput, UnitsInput } from "./api";
import type { ElementoPlanta } from "./elementos";
import { grillaValida, type Grilla } from "./grilla";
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

export type SistemaSismico = "porticos" | "dual" | "muros_estructurales" | "albanileria";

export interface TerrenoBorrador {
  lote: Vertice[];
  perfil_suelo: "S0" | "S1" | "S2" | "S3" | "S4" | null;
  zona_sismica: 1 | 2 | 3 | 4 | null;
  /** Sistema sismorresistente de E.030 en cada dirección (Fase 15, AC-3): decide §21.4 o §21.5 en las vigas de
   * cimentación (E.060 §21.12.3.3). Sin declarar, su confinamiento queda NO VERIFICADO. */
  sistema_x?: SistemaSismico | null;
  sistema_y?: SistemaSismico | null;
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
  /** Materiales del proyecto, en la unidad de resistencia elegida. Sin valor por defecto. */
  materiales: MaterialesBorrador;
  /** Lo del archivo v2 que estas pestañas no editan (grupos, criterios, registro, plantillas).
   * Llega al aceptar una tarjeta del agente y se devuelve tal cual: la pantalla no lo pierde. */
  resto: Record<string, unknown>;
  /** Grilla de ejes de la pestaña Terreno: ayuda de dibujo, en metros. Vive en el navegador; no va
   * al archivo del proyecto ni la lee ningún cálculo (`lib/grilla.ts`). */
  grilla?: Grilla;
}

export interface MaterialesBorrador extends Partial<Omit<MaterialsInput, 'fc_MPa' | 'fy_MPa'>> {
  fc_MPa: number | null;
  fy_MPa: number | null;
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
    materiales: { fc_MPa: null, fy_MPa: null },
    resto: {},
  };
}

/** Datos del terreno que todavía faltan, en el orden en que se piden en pantalla.
 *
 * El tipo de suelo y la zona sísmica de E.030 NO están aquí: son opcionales, porque solo alimentan
 * el aviso del art. 65.1 (DI-6) y ningún cálculo de la cimentación los lee. */
export function faltantes(b: BorradorPlanta): string[] {
  const t = b.terreno;
  const f: string[] = [];
  if (t.lote.length < 3) f.push("límite del lote");
  if (t.suelo.qadm_kPa == null || t.suelo.qadm_kPa <= 0) f.push("qa");
  if (t.suelo.gamma_kNm3 == null || t.suelo.gamma_kNm3 <= 0) f.push("γ");
  if (t.suelo.Df_m == null || t.suelo.Df_m <= 0) f.push("Df");
  return f;
}

// --- Archivo v2 -----------------------------------------------------------------------
// Las rutas de la planta que trabajan sobre el proyecto (las de ETABS, entre otras) reciben el
// archivo v2, que exige lote, suelo y materiales. Se arma solo cuando el proyectista los dio:
// la pantalla no completa datos.

/** Lo que falta para armar el archivo v2, en el orden en que se piden en pantalla. */
export function faltantesProyecto(b: BorradorPlanta): string[] {
  const f = faltantes(b);
  if (b.materiales.fc_MPa == null || b.materiales.fc_MPa <= 0) f.push("f'c");
  if (b.materiales.fy_MPa == null || b.materiales.fy_MPa <= 0) f.push("fy");
  return f;
}

/** El contenido v2 del borrador, completo o no. Es lo que va al archivo: la API decide si es
 * un proyecto o un borrador (`POST /api/proyecto-planta/archivo/preparar`). */
export function contenidoDelBorrador(b: BorradorPlanta): Record<string, unknown> {
  const t = b.terreno;
  return {
    ...b.resto,
    formato: "zapata-proyecto",
    version: 2,
    nombre: b.nombre,
    unidades: b.unidades,
    materiales: { ...b.materiales },
    terreno: {
      lote: { vertices: t.lote.map((v) => ({ x_m: v.x_m, y_m: v.y_m })) },
      perfil_suelo: t.perfil_suelo,
      zona_sismica: t.zona_sismica,
      ...(t.sistema_x ? { sistema_x: t.sistema_x } : {}),
      ...(t.sistema_y ? { sistema_y: t.sistema_y } : {}),
      vs30_m_s: t.vs30_m_s,
      suelo: t.suelo,
    },
    elementos: b.elementos,
  };
}

/** El archivo v2 del borrador, o null si falta algún dato (`faltantesProyecto`). */
export function proyectoV2(b: BorradorPlanta): Record<string, unknown> | null {
  return faltantesProyecto(b).length > 0 ? null : contenidoDelBorrador(b);
}

/** Partes del v2 que el borrador guarda aparte, en `resto`, sin editarlas. */
const PARTES_RESTO = ["grupos", "criterios", "registro", "plantillas", "origen_v1", "revision_lindero"];

/** El borrador con lo que trae un archivo v2 (por ejemplo, el que devuelve una tarjeta del
 * agente aceptada): elementos, lote, suelo y materiales, y el resto tal cual. */
export function desdeProyectoV2(b: BorradorPlanta, p: Record<string, unknown>): BorradorPlanta {
  const terreno = (p.terreno ?? {}) as Record<string, unknown>;
  const lote = (terreno.lote as { vertices?: { x_m: number; y_m: number }[] } | null)?.vertices;
  const materiales = (p.materiales ?? {}) as Partial<MaterialesBorrador>;
  const resto: Record<string, unknown> = {};
  for (const k of PARTES_RESTO) if (p[k] !== undefined) resto[k] = p[k];
  return {
    ...b,
    nombre: typeof p.nombre === "string" ? p.nombre : b.nombre,
    elementos: Array.isArray(p.elementos) ? (p.elementos as ElementoPlanta[]) : b.elementos,
    terreno: {
      ...b.terreno,
      lote: Array.isArray(lote) ? lote.map((v) => ({ x_m: v.x_m, y_m: v.y_m })) : b.terreno.lote,
      suelo: terreno.suelo ? { ...b.terreno.suelo, ...(terreno.suelo as object) } : b.terreno.suelo,
    },
    materiales: {
      ...materiales,
      fc_MPa: materiales.fc_MPa ?? b.materiales.fc_MPa,
      fy_MPa: materiales.fy_MPa ?? b.materiales.fy_MPa,
    },
    resto,
  };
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
      materiales: { ...borradorVacio().materiales, ...(b.materiales ?? {}) },
      resto: b.resto && typeof b.resto === "object" ? b.resto : {},
      grilla: grillaValida(b.grilla) ? b.grilla : undefined,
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
