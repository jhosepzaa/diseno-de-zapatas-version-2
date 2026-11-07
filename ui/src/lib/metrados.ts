import type {
  CombinedDesignResponse,
  ConnectedDesignResponse,
  DesignResponse,
  Tipologia,
} from "./api";

/**
 * Metrados por alternativa, LEÍDOS de lo que entrega el motor. Nada más.
 *
 * Reglas (CLAUDE.md §2 y §9 bis):
 *  - no se calcula nada: ni sumas, ni productos, ni conversiones de unidad. Volumen (m³),
 *    masa (kg) y área de huella (m²) se muestran en la unidad en que llegan, como ya hace
 *    el comparador; las longitudes las formatea la vista con el formateador de la petición;
 *  - un dato que el contrato no trae para una tipología queda `null` y la vista lo dice;
 *    no se rellena con un cálculo de la interfaz;
 *  - no hay despiece: el motor no entrega un contrato de barras (longitudes, formas,
 *    empalmes). Se añadirá cuando exista.
 *
 * Lo que cada métrica INCLUYE (p. ej., si el acero de la conectada lleva anclajes o
 * estribos de la viga) está escrito en el motor, no en el contrato: hasta que la API lo
 * publique (UI-D13 en `docs/contratos_ui_codex.md`) la interfaz no lo redacta por su cuenta.
 */

export type CampoMetrado = "concreto_m3" | "acero_kg" | "acero_superior_kg" | "acero_total_kg" | "area_huella_m2" | "excavacion_m3" | "longitud_sistema_m" | "vano_viga_m";

export interface FilaMetrado {
  id: string;
  /** CheckStatus crudo del motor (el que usan los criterios). */
  estado: string;
  /** Rótulo del vocabulario único, si el contrato de la tipología lo entrega. */
  rotulo: string | null;
  valores: Record<CampoMetrado, number | null>;
}

export interface Columna {
  campo: CampoMetrado;
  titulo: string;
  /** Unidad tal como llega del motor. `"longitud"` = la formatea la vista con sus unidades. */
  unidad: "m³" | "kg" | "m²" | "longitud";
  /** Nombre del campo del DTO de donde sale, para que la vista lo cite. */
  origen: string;
  /** Si el contrato no lo trae en todas las filas, por qué. */
  nota?: string;
}

export interface Metrados {
  tipologia: Tipologia;
  /** De qué lista del contrato salen las filas, en el orden en que la entrega el motor. */
  fuente: string;
  columnas: Columna[];
  filas: FilaMetrado[];
  /** Campos que el contrato de esta tipología NO entrega. */
  noEntregados: { titulo: string; motivo: string }[];
}

const vacio = (): Record<CampoMetrado, number | null> => ({
  concreto_m3: null, acero_kg: null, acero_superior_kg: null, acero_total_kg: null,
  area_huella_m2: null, excavacion_m3: null,
  longitud_sistema_m: null, vano_viga_m: null,
});

const NO_ENTREGA = "el contrato de esta tipología no lo entrega";

/** MA B (2026-11-07): el acero superior que NO entra en `steel_mass_kg`, y el total. Es una suma
 *  de dos números que entrega el motor, no un cálculo de ingeniería. */
const acero = (base: number, superior: number | null | undefined) => ({
  acero_kg: base,
  acero_superior_kg: superior ?? null,
  acero_total_kg: base + (superior ?? 0),
});
const COLUMNAS_ACERO_SUP: Columna[] = [
  { campo: "acero_superior_kg", titulo: "Acero superior", unidad: "kg", origen: "top_steel_mass_kg",
    nota: "vacío: no hay acero superior fuera del contabilizado arriba" },
  { campo: "acero_total_kg", titulo: "Acero inferior + superior", unidad: "kg", origen: "steel_mass_kg + top_steel_mass_kg" },
];

export function metradosAislada(d: DesignResponse): Metrados {
  // `table` trae TODAS las aceptadas con concreto y acero; el área y la excavación solo
  // vienen en el detalle (`top`). Se cruzan por id, sin calcular nada.
  const detalle = new Map(d.top.map((a) => [a.id, a]));
  const filas = d.table.map((r) => {
    const a = detalle.get(r.id);
    return {
      id: r.id,
      estado: r.status,
      rotulo: (r as typeof r & { status_label?: string }).status_label ?? null,
      valores: {
        ...vacio(),
        concreto_m3: r.concrete_volume_m3,
        ...acero(r.steel_mass_kg, r.top_steel_mass_kg),
        area_huella_m2: a ? a.footing_area_m2 : null,
        excavacion_m3: a ? a.excavation_volume_m3 : null,
      },
    };
  });
  const nota = `solo en el detalle de las ${d.top.length} mejores (lista top)`;
  return {
    tipologia: "aislada",
    fuente: "listas table (todas las aceptadas) y top (detalle)",
    columnas: [
      { campo: "concreto_m3", titulo: "Concreto", unidad: "m³", origen: "concrete_volume_m3" },
      { campo: "acero_kg", titulo: "Acero (parrilla inferior)", unidad: "kg", origen: "steel_mass_kg" },
      ...COLUMNAS_ACERO_SUP,
      { campo: "area_huella_m2", titulo: "Área de huella", unidad: "m²", origen: "footing_area_m2", nota },
      { campo: "excavacion_m3", titulo: "Excavación", unidad: "m³", origen: "excavation_volume_m3", nota },
    ],
    filas,
    noEntregados: [],
  };
}

export function metradosCombinada(d: CombinedDesignResponse): Metrados {
  const filas = (d.comparison ?? []).map((r) => ({
    id: r.id,
    estado: r.status,
    rotulo: (r as typeof r & { status_label?: string }).status_label ?? null,
    valores: {
      ...vacio(),
      concreto_m3: r.concrete_volume_m3,
      ...acero(r.steel_mass_kg, r.top_steel_mass_kg),
      area_huella_m2: r.footing_area_m2,
    },
  }));
  return {
    tipologia: "combinada",
    fuente: "lista comparison (todas las aceptadas)",
    columnas: [
      { campo: "concreto_m3", titulo: "Concreto", unidad: "m³", origen: "concrete_volume_m3" },
      { campo: "acero_kg", titulo: "Acero", unidad: "kg", origen: "steel_mass_kg" },
      ...COLUMNAS_ACERO_SUP,
      { campo: "area_huella_m2", titulo: "Área de huella", unidad: "m²", origen: "footing_area_m2" },
    ],
    filas,
    noEntregados: [{ titulo: "Excavación", motivo: NO_ENTREGA }],
  };
}

export function metradosConectada(d: ConnectedDesignResponse): Metrados {
  const lista = d.comparison ?? d.accepted;
  const filas = lista.map((a) => ({
    id: a.id,
    estado: a.overall_status,
    rotulo: a.status_label ?? null,
    valores: {
      ...vacio(),
      concreto_m3: a.concrete_volume_m3,
      ...acero(a.steel_mass_kg, a.top_steel_mass_kg),
      area_huella_m2: a.footing_area_m2 ?? null,
      longitud_sistema_m: a.system_length_m,
      vano_viga_m: a.beam_span_m,
    },
  }));
  return {
    tipologia: "conectada",
    fuente: d.comparison ? "lista comparison (todas las aceptadas)" : "lista accepted (las mejores)",
    columnas: [
      { campo: "concreto_m3", titulo: "Concreto del sistema", unidad: "m³", origen: "concrete_volume_m3" },
      { campo: "acero_kg", titulo: "Acero del sistema", unidad: "kg", origen: "steel_mass_kg" },
      ...COLUMNAS_ACERO_SUP,
      { campo: "area_huella_m2", titulo: "Área de huella", unidad: "m²", origen: "footing_area_m2" },
      { campo: "longitud_sistema_m", titulo: "Longitud del sistema", unidad: "longitud", origen: "system_length_m" },
      { campo: "vano_viga_m", titulo: "Vano libre de la viga", unidad: "longitud", origen: "beam_span_m" },
    ],
    filas,
    noEntregados: [
      { titulo: "Excavación", motivo: NO_ENTREGA },
      { titulo: "Desglose por zapata y viga", motivo: "el contrato entrega el total del sistema, no sus partes" },
    ],
  };
}

/** La viga verifica UNA sección dada: su contrato no trae metrados. */
export const SIN_METRADOS_VIGA =
  "La viga de conexión verifica una sección con M y V dados: su contrato no entrega metrados.";
