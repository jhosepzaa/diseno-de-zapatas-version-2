import type { GrupoPlanta, TipologiaPlanta } from "./api";
import type { BorradorPlanta } from "./proyectoPlanta";

/**
 * Grupos de cimentación del proyecto en planta (fase 8), del lado de la pantalla.
 *
 * Solo EDICIÓN del archivo v2: leer y escribir `grupos`, `criterios` y `plantillas`, que el
 * borrador guarda en `resto`, aprobar o rechazar con su fecha y armar las opciones que el
 * proyectista pide comparar. Crear un grupo (derivar su petición) y diseñar los hace la planta
 * (`api/proyecto_planta.py`); ningún número de ingeniería sale de aquí.
 */

export const NOMBRE_TIPOLOGIA_PLANTA: Record<TipologiaPlanta, string> = {
  aislada: "Aislada",
  combinada: "Combinada",
  conectada: "Conectada",
  corrida: "Corrida armada",
  doble_lindero: "Conectada de doble lindero",
  grupo_zapatas: "Zapatas unidas por vigas",
};

export function gruposDe(b: BorradorPlanta): GrupoPlanta[] {
  const g = b.resto.grupos;
  return Array.isArray(g) ? (g as GrupoPlanta[]) : [];
}

export function conGrupos(b: BorradorPlanta, grupos: GrupoPlanta[]): BorradorPlanta {
  return { ...b, resto: { ...b.resto, grupos } };
}

/** Aprobar, rechazar o devolver a pendiente. La fecha la exige el modelo de la planta. */
export function decidir(g: GrupoPlanta, estado: GrupoPlanta["aprobacion"]["estado"], ahora: string): GrupoPlanta {
  return {
    ...g,
    aprobacion: estado === "pendiente"
      ? { estado }
      : { estado, decidido_en: ahora, nota: g.aprobacion.nota ?? "" },
  };
}

/** Los elementos que la planta puede cimentar (columnas) y que no tienen grupo vivo. */
export function sinGrupo(b: BorradorPlanta): string[] {
  const ocupados = new Set(gruposDe(b).filter((g) => g.aprobacion.estado !== "rechazado").flatMap((g) => g.miembros));
  return b.elementos.filter((e) => e.tipo !== "placa_L" && !ocupados.has(e.id)).map((e) => e.id);
}

/** Grupos que nombran un elemento que ya no existe (se borró en la pestaña 02). */
export function gruposHuerfanos(b: BorradorPlanta): string[] {
  const ids = new Set(b.elementos.map((e) => e.id));
  return gruposDe(b).filter((g) => g.miembros.some((m) => !ids.has(m))).map((g) => g.id);
}

/**
 * Las opciones que se comparan para un conjunto de columnas elegido por el proyectista:
 * cada una en su aislada, todas en una combinada (desde dos) y, con exactamente dos, la
 * conectada. Es la enumeración de las tipologías del motor, no una regla de ingeniería:
 * cuál conviene lo dice el comparador de la planta, y lo aprueba el proyectista.
 */
export function opcionesParaComparar(ids: string[]): { tipologia: TipologiaPlanta; miembros: string[] }[][] {
  if (ids.length === 0) return [];
  const opciones: { tipologia: TipologiaPlanta; miembros: string[] }[][] = [
    ids.map((id) => ({ tipologia: "aislada" as const, miembros: [id] })),
  ];
  if (ids.length >= 2) opciones.push([{ tipologia: "combinada", miembros: [...ids] }]);
  if (ids.length === 2) opciones.push([{ tipologia: "conectada", miembros: [...ids] }]);
  return opciones;
}

/** Las tipologías con que se puede crear un grupo con `n` columnas. */
export function tipologiasPosibles(n: number): TipologiaPlanta[] {
  if (n === 1) return ["aislada"];
  if (n === 2) return ["combinada", "conectada"];
  return n > 2 ? ["combinada"] : [];
}

/** Huella de la planta (SI) llevada a la unidad de longitud del proyecto para dibujarla,
 * con el factor `to_si` que entrega el motor (§9 bis). */
export function aUnidadProyecto(vertices_m: [number, number][], aMetro: number): { x_m: number; y_m: number }[] {
  return vertices_m.map(([x, y]) => ({ x_m: x / aMetro, y_m: y / aMetro }));
}

/** Clase visual del estado crudo, la misma de los distintivos del resto de la interfaz. */
export function claseEstado(estado: string | null | undefined): string {
  if (estado === "PASS" || estado === "INFO") return "ok";
  if (estado === "WARNING") return "obs";
  if (estado === "NO VERIFICADO") return "nv";
  if (estado === "FAIL") return "fail";
  return "sin";
}

export type Plantillas = Record<string, Record<string, unknown>>;

/** Lo que falta para crear un grupo de cada tipología. La comprobación final la hace el
 * motor al crear el grupo; esto solo orienta. */
export function faltantesPlantilla(plantillas: Plantillas): Record<TipologiaPlanta, string[]> {
  const comb = plantillas.combinada ?? {};
  const con = plantillas.conectada ?? {};
  const viga = (con.beam ?? {}) as Record<string, unknown>;
  const tc = (comb.top_cover ?? {}) as Record<string, unknown>;
  const f: string[] = [];
  if (!con.analysis_model) f.push("modelo de análisis");
  if (!con.couple_transfer_mode) f.push("reparto del par");
  if (!(Number(viga.b_m) > 0) || !(Number(viga.h_m) > 0) || !(Number(viga.d_m) > 0)) f.push("sección de la viga");
  if (!viga.support_mode) f.push("apoyo de la viga");
  if (!viga.self_weight_mode) f.push("peso propio de la viga");
  if (viga.self_weight_mode === "EXPLICITO" && viga.soffit_above_base_m == null) f.push("z_b de la viga");
  return {
    aislada: [],
    combinada: tc.case || tc.explicit_mm ? [] : ["recubrimiento de la cara superior"],
    conectada: f,
    corrida: (plantillas.corrida?.top_cover as { case?: string; explicit_mm?: number } | undefined)?.case ||
      (plantillas.corrida?.top_cover as { explicit_mm?: number } | undefined)?.explicit_mm ? [] : ["recubrimiento de la cara superior"],
    doble_lindero: [], // el enlace revisa sus declaraciones con el DTO del motor
    grupo_zapatas: [], // lo arma la propuesta de toda la cimentación, con sus supuestos a la vista
  };
}
