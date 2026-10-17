import type { CombinationDefinitionInput, LoadCaseInput } from "./api";
import { errorDeRespuesta } from "./errores";

/**
 * Cliente del contrato de productividad v1 (ciclo 1 de Codex): propuestas de combinaciones
 * de E.060 §9.2 y documentación servida por HTTP. Tipos tomados del OpenAPI que entregó Codex
 * (`docs/contratos/ciclo1/openapi_productividad.json` de `codex/tarea`); capturas en
 * `src/test/fixtures/ciclo1/`.
 *
 * Lo que aquí NO hay, a propósito:
 *  - ninguna ecuación ni factor: los factores los da el servidor y se copian tal cual;
 *  - ninguna elección de casos por posición o por tipo: la vinculación la hace el usuario;
 *  - ninguna aplicación automática: la propuesta solo entra en el proyecto con una
 *    confirmación expresa (`PropuestaCombinaciones.tsx`).
 *
 * Las rutas son ADITIVAS y existen desde `codex/tarea` @ `aa1c39d`. Contra un servidor que no
 * las tiene (404), los clientes devuelven `null` («no disponible») en lugar de fallar.
 */

const BASE = "/api";

export type TipoCaso = "CM" | "CV" | "CVi" | "CS" | "CE" | "CL" | "CT";
export type NivelAccion = "SERVICIO" | "RESISTENCIA";

export interface PlantillaCarga {
  id: string;
  article: string;
  equation: string;
  expression: string;
  factors_by_kind: Partial<Record<TipoCaso, number>>;
  reversible_kind: TipoCaso | null;
  action_level: NivelAccion | null;
  application: string;
  required_companion: string | null;
  source_pages: number[];
}

export interface CatalogoPlantillas {
  schema_version?: string;
  code?: string;
  source_path?: string;
  source_pages?: number[];
  templates: PlantillaCarga[];
  factors_unit?: string;
  requires_confirmation?: boolean;
  complete_design_set?: boolean;
  note?: string;
}

export interface IdentidadCaso {
  name: string;
  kind: TipoCaso;
  level?: NivelAccion | null;
}

export interface PeticionPropuesta {
  template_id: string;
  name_prefix: string;
  cases: IdentidadCaso[];
  /** Rol de la fórmula → nombres de caso. `CV: []` declara ausencia expresa de carga viva. */
  bindings: Partial<Record<TipoCaso, string[]>>;
}

export interface Propuesta {
  template: PlantillaCarga;
  definitions: CombinationDefinitionInput[];
  unused_case_names: string[];
  explicitly_absent_kinds: string[];
  requires_confirmation?: boolean;
  complete_design_set?: boolean;
  note?: string;
}

export interface DocumentoServido {
  id: string;
  title: string;
  media_type: string;
  url: string;
  available: boolean;
}

export interface CatalogoDocumentacion {
  documents: DocumentoServido[];
  note?: string;
}

async function getONull<T>(ruta: string): Promise<T | null> {
  const res = await fetch(`${BASE}${ruta}`);
  if (res.status === 404) return null;
  if (!res.ok) throw await errorDeRespuesta(res);
  return (await res.json()) as T;
}

/** Catálogo de plantillas, o `null` si el servidor no ofrece la ruta. */
export const obtenerPlantillas = () => getONull<CatalogoPlantillas>("/load-templates");

/** Catálogo de documentación, o `null` si el servidor no ofrece la ruta. */
export const obtenerDocumentacion = () => getONull<CatalogoDocumentacion>("/documentation");

/** Vista previa del servidor. Los 422 se lanzan normalizados, con el campo afectado. */
export async function previsualizarPropuesta(p: PeticionPropuesta): Promise<Propuesta> {
  const res = await fetch(`${BASE}/load-templates/preview`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(p),
  });
  if (!res.ok) throw await errorDeRespuesta(res);
  return (await res.json()) as Propuesta;
}

/**
 * URL de un documento del catálogo, solo si apunta a la propia API de documentación. La UI
 * no abre rutas arbitrarias que vengan en una respuesta.
 */
export function urlDocumento(d: DocumentoServido): string | null {
  return /^\/api\/documentation\/[A-Za-z0-9-]+$/.test(d.url) ? d.url : null;
}

// --- Funciones puras de presentación (sin ingeniería) --------------------------------

/**
 * Identidades `{name, kind, level}` de los casos. El contrato de diseño exige la MISMA
 * estructura en todas las columnas; si no la tienen, no se propone nada y se dice por qué.
 */
export function identidadesDe(casos: LoadCaseInput[][]): { identidades: IdentidadCaso[]; problema: string | null } {
  const primera = casos[0] ?? [];
  const firma = (c: LoadCaseInput) => `${c.name}|${c.kind}|${c.level ?? ""}`;
  const base = primera.map(firma).join(";");
  const distinta = casos.findIndex((col) => col.map(firma).join(";") !== base);
  if (distinta > 0) {
    return { identidades: [], problema: `Los casos de la columna ${distinta + 1} no tienen la misma estructura que los de la primera.` };
  }
  return {
    identidades: primera.map((c) => ({
      name: c.name,
      kind: c.kind as TipoCaso,
      ...(c.level ? { level: c.level as NivelAccion } : {}),
    })),
    problema: null,
  };
}

/** Nombres propuestos que ya existen en el proyecto (o se repiten entre sí). */
export function colisiones(propuestas: CombinationDefinitionInput[], existentes: CombinationDefinitionInput[]): string[] {
  const usados = new Set(existentes.map((d) => d.name));
  const vistos = new Set<string>();
  const choques = new Set<string>();
  for (const d of propuestas) {
    if (usados.has(d.name) || vistos.has(d.name)) choques.add(d.name);
    vistos.add(d.name);
  }
  return [...choques];
}

/** Las definiciones previas se conservan; las revisadas se añaden al final, en su orden. */
export function incorporar(existentes: CombinationDefinitionInput[], revisadas: CombinationDefinitionInput[]): CombinationDefinitionInput[] {
  return [...existentes, ...revisadas.map((d) => ({ ...d, factors: { ...d.factors } }))];
}

/** Roles de la fórmula de una plantilla, en el orden en que los da el servidor. */
export const rolesDe = (p: PlantillaCarga): TipoCaso[] => Object.keys(p.factors_by_kind) as TipoCaso[];

/** CS y CVi admiten un caso (una dirección) por propuesta; CM, CV, CE, CL y CT, varios. */
export const rolDeUnSoloCaso = (rol: TipoCaso) => rol === "CS" || rol === "CVi";
