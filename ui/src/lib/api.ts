/**
 * Cliente de la API y tipos del contrato.
 *
 * REGLA ARQUITECTÓNICA: este archivo — y toda la UI — NO contiene ecuaciones de
 * ingeniería. Las fórmulas, sus sustituciones numéricas y sus referencias
 * normativas llegan ya resueltas desde el motor y aquí solo se tipan y muestran.
 */

import { errorDeRespuesta } from "./errores";

export type CheckStatus = "PASS" | "INFO" | "WARNING" | "NO VERIFICADO" | "FAIL";

export interface TraceEntry {
  id: string;
  description: string;
  equation_symbolic: string;
  equation_substituted: string;
  result_value: number | null;
  result_unit: string;
  hypotheses: string[];
  governing_combo: string | null;
  code_name: string;
  code_reference: string;
  status: CheckStatus;
  /**
   * Componente al que pertenece la entrada cuando el resultado tiene varios:
   * "sistema" | "zap_ext" | "zap_int" | "viga". null en la zapata aislada.
   */
  scope?: string | null;
  /**
   * Pendiente abierto que impide verificar esta entrada, p.ej. "TBD-C1".
   *
   * Solo aparece cuando el estado es NO VERIFICADO PORQUE no existe criterio normativo
   * que aplicar. Su AUSENCIA en una entrada NO VERIFICADO significa lo contrario: el
   * criterio existe y falta un dato que el proyectista sí puede declarar. Confundirlas
   * le diría al usuario que no puede hacer nada cuando sí puede.
   */
  open_tbd?: string | null;
}

export interface RebarOption {
  label: string;
  bar_designation: string;
  diameter_mm: number;
  spacing_cm: number;
  n_bars: number;
  As_provided_cm2: number;
  As_required_cm2: number;
  As_min_cm2: number;
  utilization: number;
  governed_by: string;
  ld_required_mm: number | null;
  ld_available_mm: number | null;
  development_ok: boolean | null;
}

export interface Band {
  name: string;
  width_m: number;
  As_required_cm2: number;
  As_min_cm2: number;
  topped_up: boolean;
}

export interface ShortDirection {
  is_square: boolean;
  beta: number;
  gamma_s: number;
  bands: Band[];
  note: string;
  code_reference: string;
}

export interface Stability {
  sliding_status: CheckStatus;
  sliding_FS: number | null;
  sliding_FS_required: number | null;
  sliding_message: string;
  sliding_governing_combo: string | null;
  overturning_x_status: CheckStatus;
  overturning_x_FS: number | null;
  overturning_y_status: CheckStatus;
  overturning_y_FS: number | null;
  overturning_message_x: string;
  overturning_message_y: string;
  pivot_description: string;
  missing_parameters: string[];
  // FORMULACION_VOLTEO: paridad con la combinada. Opcionales porque el contrato es
  // aditivo y una respuesta anterior puede no traerlos.
  overturning_x_FS_required?: number | null;
  overturning_y_FS_required?: number | null;
  overturning_x_governing_combo?: string | null;
  overturning_y_governing_combo?: string | null;
  overturning_x_envelope_reading?: string | null;
  overturning_y_envelope_reading?: string | null;
  criterion_note?: string;
}

export interface Vec3 { x: number; y: number; z: number; }
export interface BoxOut { center: Vec3; size: Vec3; }

export interface BarOut {
  index: number;
  direction: "X" | "Y";
  /** "cara_superior": parrilla de la cara superior (P12-6 A); las otras dos son capas de la inferior. */
  layer: "inferior" | "superior" | "cara_superior";
  diameter_m: number;
  length_m: number;
  start: Vec3;
  end: Vec3;
  has_hook: boolean;
  hook_type: string;
}

export interface DimensionOut {
  id: string;
  label: string;
  start: Vec3;
  end: Vec3;
  plane: "XY" | "XZ" | "YZ";
}

export interface LayerSummaryOut {
  direction: "X" | "Y";
  /** "cara_superior": parrilla de la cara superior (P12-6 A); las otras dos son capas de la inferior. */
  layer: "inferior" | "superior" | "cara_superior";
  bar_designation: string;
  diameter_mm: number;
  spacing_cm: number;
  n_bars: number;
  bar_length_m: number;
  d_m: number;
  label: string;
}

/** Contrato unico con la visualizacion 3D. Todo llega resuelto del motor. */
export interface FootingSceneOut {
  alternative_id: string;
  status: CheckStatus;
  B_m: number;
  L_m: number;
  h_m: number;
  d_m: number;
  cover_m: number;
  footing: BoxOut;
  column: BoxOut;
  column_bx_m: number;
  column_by_m: number;
  cover_box: BoxOut;
  bars: BarOut[];
  layers: LayerSummaryOut[];
  dimensions: DimensionOut[];
  scope_note: string;
}

export interface AlternativeDetail {
  id: string;
  rank: number;
  status: CheckStatus;
  status_label?: string;
  B_m: number;
  L_m: number;
  h_m: number;
  d_m: number;
  cover_mm: number;
  concrete_volume_m3: number;
  steel_mass_kg: number;
  /** MA B: acero de la cara superior no incluido en steel_mass_kg; null = no hay. */
  top_steel_mass_kg?: number | null;
  footing_area_m2: number;
  excavation_volume_m3: number;
  constructive_complexity: number;
  self_weight_kN: number;
  qmax_kPa: number;
  qmin_kPa: number;
  qavg_kPa: number;
  within_kern: boolean;
  ex_m: number;
  ey_m: number;
  Mu_x_kNm: number;
  Mu_y_kNm: number;
  As_req_x_cm2: number;
  As_req_y_cm2: number;
  As_min_x_cm2: number;
  As_min_y_cm2: number;
  /** M8: por metro de ancho (X en el ancho L, Y en el B). */
  flexure_width_x_m?: number | null;
  flexure_width_y_m?: number | null;
  cantilever_x_m?: number | null;
  cantilever_y_m?: number | null;
  Mu_x_kNm_per_m?: number | null;
  Mu_y_kNm_per_m?: number | null;
  As_req_x_cm2_per_m?: number | null;
  As_req_y_cm2_per_m?: number | null;
  As_min_x_cm2_per_m?: number | null;
  As_min_y_cm2_per_m?: number | null;
  shear_x_ratio: number;
  shear_y_ratio: number;
  punching_ratio: number;
  /** Incluye transferencia de momento; punching_ratio conserva el cortante directo. */
  punching_governing_ratio?: number | null;
  punching_governing_equation: string;
  punching_bo_m: number;
  punching_has_moment_transfer: boolean;
  punching_amplification: number | null;
  rebar_x_label: string;
  rebar_y_label: string;
  /** P12-6 A: acero superior; null = no se requiere en esa dirección. */
  top_rebar_x_label?: string | null;
  top_rebar_y_label?: string | null;
  rebar_options_x: RebarOption[];
  rebar_options_y: RebarOption[];
  short_direction: ShortDirection | null;
  stability: Stability | null;
  scene: FootingSceneOut;
  governing_combos: Record<string, string>;
  trace: TraceEntry[];
  discard_reasons: string[];
}

export interface ComparisonRow {
  id: string;
  rank: number | null;
  B_m: number;
  L_m: number;
  h_m: number;
  d_m: number;
  steel_x: string;
  steel_y: string;
  /** Fase 12: acero de la cara superior; null = no se requiere. */
  steel_top?: string | null;
  qmax_kPa: number;
  concrete_volume_m3: number;
  steel_mass_kg: number;
  /** MA B: acero de la cara superior no incluido en steel_mass_kg; null = no hay. */
  top_steel_mass_kg?: number | null;
  max_dimension_m: number;
  complexity: number;
  status: CheckStatus;
  status_label?: string;
  in_pareto: boolean;
}

export interface DiscardGroup {
  reason: string;
  count: number;
  example_id: string;
  example_B_m: number;
  example_L_m: number;
  example_explanation: string;
}

export interface Limitation {
  id: string;
  title: string;
  kind: string;
  code_reference: string;
  description: string;
  impact: string;
  can_cause_false_pass: boolean;
  enforced_by: string | null;
}

export interface InputWarning {
  field: string;
  value: number;
  message: string;
}

export interface DesignSummary {
  project_name: string;
  n_evaluated: number;
  n_valid: number;
  n_discarded: number;
  pareto_size: number;
  elapsed_seconds: number;
  code_name: string;
  min_depth_interpretation: string;
  status_histogram: Record<string, number>;
  search_range_note: string;
  /** Geometrías que la relación L/B dejó fuera de la malla, y su explicación. */
  pruned_by_LB_ratio?: number;
  pruned_note?: string;
  /** Aviso cuando la recomendada queda pegada al límite del rango explorado. */
  search_boundary_note?: string;
  effective_search_range: Record<string, number>;
}

export interface DesignResponse {
  summary: DesignSummary;
  top: AlternativeDetail[];
  table: ComparisonRow[];
  discarded: DiscardGroup[];
  limitations: Limitation[];
  input_warnings: InputWarning[];
  pass_conditions: string[];
}

/** Fase 10B — caso de carga sin factorizar (modo por casos). */
export interface LoadCaseInput {
  name: string;
  /** CM | CV | CVi | CS | CE | CL | CT (E.060 §9.2) */
  kind: string;
  /** SERVICIO | RESISTENCIA, solo para CVi y CS */
  level: string | null;
  P_kN: number;
  Mx_kNm: number;
  My_kNm: number;
  Hx_kN: number;
  Hy_kN: number;
  description?: string;
}

/** Fase 10B — combinación como factores declarados sobre casos, por nombre. */
export interface CombinationDefinitionInput {
  name: string;
  type: "SERVICIO" | "FACTORIZADA";
  factors: Record<string, number>;
  description?: string;
}

export interface LoadCombinationInput {
  name: string;
  type: "SERVICIO" | "FACTORIZADA";
  P_kN: number;
  Mx_kNm: number;
  My_kNm: number;
  Hx_kN: number;
  Hy_kN: number;
  includes_seismic_loads: boolean;
  includes_wind_loads: boolean;
}

/**
 * Bloques de entrada compartidos por las tres tipologias. Se extraen aqui porque
 * zapata aislada, combinada y viga de conexion declaran EXACTAMENTE los mismos
 * materiales, suelo y unidades: duplicar la forma abriria la puerta a que una
 * tipologia acepte un campo que otra ignora en silencio.
 */
export interface MaterialsInput {
  fc_MPa: number;
  fy_MPa: number;
  bar_type: string;
  concrete_unit_weight_kNm3: number;
  /** M1: grado del acero declarado; solo decide el lado del umbral de E.060 §9.7.2. */
  steel_grade?: "GRADO_60" | null;
}

export interface SoilInput {
  qadm_kPa: number;
  pressure_basis: "BRUTA" | "NETA";
  gamma_kNm3: number;
  Df_m: number;
  mu_friction_soil_concrete: number | null;
  cohesion_kPa: number | null;
  FS_sliding_required: number | null;
  FS_overturning_required: number | null;
  /** P12-4 B: FS al volteo exigido solo con sismo; null = rige el de arriba. */
  FS_overturning_seismic_required?: number | null;
  /** E.050 art. 21 — por defecto APAGADO, debe declararlo el usuario. */
  allow_temporary_increase_30pct: boolean;
  /** E.030 art. 29 — por defecto APAGADO, debe declararlo el usuario. */
  allow_seismic_reduction_80pct: boolean;
  /** E.050 art. 26.2 — única excepción al mínimo de Df = 0,80 m. */
  founded_on_rock: boolean;
  /** OV-2: sobrecarga sobre el terreno (s/c), en la unidad de presión. Opcional; 0 = ninguna. */
  surcharge_kPa?: number;
  /** E.050 art. 28 — método del área efectiva. Por defecto APAGADO. */
  use_effective_area_e050_art28: boolean;
  /** Declara que el qadm vale para las dimensiones efectivas B'×L'. */
  qadm_declared_for_effective_area: boolean;
  source_notes: string;
}

/** Unidades en que vienen los datos. La conversion la hace el motor. */
export interface UnitsInput {
  force: string;
  moment: string;
  pressure: string;
  strength: string;
  length: string;
  unit_weight: string;
}

/** Fase 12: qué es el elemento soportado y con qué barra ancla en la zapata (E.060 §15.7). */
export interface ElementoSoportadoInput {
  /** Fase 13 (D13-2 A): MURO_ALBANILERIA cambia la sección crítica (E.060 §15.4.2). */
  element_type?: "COLUMNA" | "PLACA" | "MURO_ALBANILERIA" | "APOYO_SIN_SECCION";
  vertical_bar?: string | null;
  vertical_bar_hooked?: boolean | null;
}

export interface DesignRequest {
  project_name: string;
  column: { shape: string; bx_m: number; by_m: number; offset_x_m?: number; offset_y_m?: number } & ElementoSoportadoInput;
  materials: MaterialsInput;
  soil: SoilInput;
  search: {
    /** null = el motor estima el limite automaticamente */
    B_min_m: number | null; B_max_m: number | null; B_step_m: number;
    L_min_m: number | null; L_max_m: number | null; L_step_m: number;
    max_LB_ratio: number;
    h_min_m: number | null; h_max_m: number | null; h_step_m: number;
    cover_override_mm: number | null;
    hook_type_x: string; hook_type_y: string;
    /** P12-21 B: gancho de la barra SUPERIOR, aparte del inferior. Nunca se supone. */
    top_hook_type_x?: "ninguno" | "90" | "180";
    top_hook_type_y?: "ninguno" | "90" | "180";
    /** P12-15: factor de CM del peso propio, solo en modo directo; null = sin declarar. */
    self_weight_dead_load_factor?: number | null;
    /** P12-18: recubrimiento superior; null = E.060 §7.7.1 b) según la barra. */
    top_cover?: TopCoverInput | null;
    /** M7: parrilla inferior declarada (las dos direcciones o ninguna); se verifica, no se elige otra. */
    declared_rebar_x?: DeclaredBarInput | null;
    declared_rebar_y?: DeclaredBarInput | null;
  };
  units: UnitsInput;
  combinations: LoadCombinationInput[];
  load_cases?: LoadCaseInput[] | null;
  combination_definitions?: CombinationDefinitionInput[] | null;
  /** 2026-10-23: «E060_E030» = el programa forma las combinaciones desde CM, CV y sismo. */
  combination_set?: "E060_E030" | null;
  top_n: number;
  /** E.060 §15.7: siempre el peralte efectivo (2026-10-27). */
  min_depth_interpretation: "EFFECTIVE_DEPTH";
}

export interface UnitOption {
  value: string;
  label: string;
  /**
   * Factor hacia la unidad SI del motor, tal como lo declara
   * `engine/units/unit_registry.py`. La interfaz lo usa para PRESENTAR resultados;
   * no declara ninguna equivalencia propia.
   */
  to_si: number;
}

export interface ReferenceData {
  rebar_catalog: { designation: string; diameter_mm: number; area_mm2: number }[];
  units: Record<string, UnitOption[]>;
  limitations: Limitation[];
  pass_conditions: string[];
  fs_reference: { static: number; pseudostatic: number; note: string };
  code_notes: Record<string, string>;
  /** Regla de redondeo declarada al convertir de unidad. */
  rounding_note?: string;
}

/** Tipologías que aceptan un bloque de unidades. */
export type Tipologia = "aislada" | "combinada" | "conectada" | "viga";

const BASE = "/api";

/** Combinaciones que formará el programa con estos casos (`/api/load-combinations/standard`). */
export async function fetchStandardCombinations(
  cases: { name: string; kind: string; level: string | null }[],
): Promise<{ combination_set: string; definitions: CombinationDefinitionInput[]; note: string }> {
  const res = await fetch(`${BASE}/load-combinations/standard`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ cases }),
  });
  if (!res.ok) throw await errorDeRespuesta(res);
  return res.json();
}

export async function fetchReference(): Promise<ReferenceData> {
  const res = await fetch(`${BASE}/reference`);
  if (!res.ok) throw await errorDeRespuesta(res);
  return res.json();
}

/**
 * Cambia las unidades de una peticion SIN cambiar el valor fisico de sus datos.
 *
 * La conversion la hace el motor: la interfaz manda la peticion tal como la tiene y
 * recibe los mismos datos expresados en otras unidades (21 MPa -> 214.14 kgf/cm2).
 * Si el servidor no responde, se devuelve la peticion intacta y el llamador avisa:
 * cambiar el rotulo sin convertir el numero cambiaria el dato en silencio.
 */
export async function rewriteUnits<T extends { units: UnitsInput }>(
  typology: Tipologia,
  request: T,
  units: UnitsInput,
): Promise<T> {
  // Fase 13: la corrida tiene su propio contrato (el muro); con «combinada» se perdería al abrirla.
  const conMuro = typology === "combinada" && !!(request as { strip?: unknown }).strip;
  const res = await fetch(`${BASE}/units/rewrite`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ typology: conMuro ? "corrida" : typology, units, request }),
  });
  if (!res.ok) {
    throw await errorDeRespuesta(res);
  }
  const data = await res.json();
  return data.request as T;
}

export async function runDesign(request: DesignRequest): Promise<DesignResponse> {
  const res = await fetch(`${BASE}/design`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });
  if (!res.ok) {
    throw await errorDeRespuesta(res);
  }
  return res.json();
}

/**
 * Abre la memoria de cálculo en una pestaña nueva. El HTML llega renderizado
 * desde el motor; la UI no compone ninguna parte del documento.
 */
export async function openReport(request: DesignRequest, alternativeId?: string): Promise<void> {
  const res = await fetch(`${BASE}/report`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ...request, alternative_id: alternativeId ?? null }),
  });
  if (!res.ok) {
    throw await errorDeRespuesta(res);
  }
  const html = await res.text();
  const blob = new Blob([html], { type: "text/html;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const win = window.open(url, "_blank");
  if (!win) {
    throw new Error(
      "El navegador bloqueó la ventana emergente. Permita las ventanas emergentes para ver la memoria."
    );
  }
  setTimeout(() => URL.revokeObjectURL(url), 60_000);
}

export const STATUS_ORDER: CheckStatus[] = ["PASS", "INFO", "WARNING", "NO VERIFICADO", "FAIL"];

// =========================================================================
// Zapata combinada — Fase 2
// =========================================================================

export interface CombinedColumnInput extends ElementoSoportadoInput {
  label: string;
  shape: string;
  bx_m: number;
  by_m: number;
  distance_from_first_m: number;
  transverse_offset_m: number;
  combinations: LoadCombinationInput[];
  load_cases?: LoadCaseInput[] | null;
}

/** Linderos del terreno: distancia libre de la CARA de la columna al lindero. null = libre. */
export interface SiteLimitsInput {
  start_clearance_m?: number | null;
  end_clearance_m?: number | null;
  side_neg_clearance_m?: number | null;
  side_pos_clearance_m?: number | null;
}

export interface CombinedSearchInput {
  length_min_m: number | null;
  length_max_m: number | null;
  length_step_m: number;
  width_min_m: number | null;
  width_max_m: number | null;
  width_step_m: number;
  h_min_m: number;
  h_max_m: number;
  h_step_m: number;
  /** null = la posición la decide el programa (centra la resultante y respeta linderos). */
  first_column_edge_distance_m: number | null;
  longitudinal_direction: string;
  /** true = el programa estima los rangos; los de arriba se ignoran. */
  auto_ranges?: boolean;
  /** P12-15: factor de CM del peso propio, solo en modo directo; null = sin declarar. */
  self_weight_dead_load_factor?: number | null;
  /** M5: ganchos declarados de la parrilla inferior; sin declarar, barra recta. */
  hook_type_longitudinal?: "ninguno" | "90" | "180";
  hook_type_transverse?: "ninguno" | "90" | "180";
  /** M7: armado declarado, cada uno por separado; lo no declarado lo elige el programa. */
  declared_bottom_longitudinal?: DeclaredBarInput | null;
  declared_top_longitudinal?: DeclaredBarInput | null;
  declared_transverse?: DeclaredBarInput | null;
  /** M3: sección T invertida; null = rectangular. */
  tee?: TeeSearchInput | null;
  /** M4: análisis de Winkler con el coeficiente de balasto del EMS (unidades de peso unitario); null = rígido. */
  winkler?: { k_s_kNm3: number } | null;
}

/** M3: rangos del alma y del ala, en las unidades de longitud de la petición. */
export interface TeeSearchInput {
  web_width_min_m: number; web_width_max_m: number; web_width_step_m: number;
  flange_min_m: number; flange_max_m: number; flange_step_m: number;
  stirrup_designation?: string; stirrup_legs?: number;
}

/** M7: barra del catálogo y separación entre ejes, en las unidades de longitud de la petición. */
export interface DeclaredBarInput { designation: string; spacing_m: number }

export interface TopCoverInput {
  case: string | null;
  explicit_mm: number | null;
}

/** Fase 13: la zapata corrida usa la pantalla de la combinada, con otra ruta y otras reglas. */
export interface StripInput {
  wall_label: string;
  wall_thickness_m: number;
  /** E.060 §15.2.6: sin declarar, la corrida queda NO VERIFICADA. */
  rigid_body_declaration: "NO_EVALUADA" | "CUERPO_RIGIDO";
  /** «SIN_REFUERZO» en albañilería confinada (M2 A); una designación si es armada. */
  wall_vertical_bar?: string | null;
  wall_vertical_bar_hooked?: boolean | null;
}

export interface CombinedDesignRequest {
  project_name: string;
  /** Presente: se diseña como zapata corrida (`/design-strip`). */
  strip?: StripInput | null;
  columns: CombinedColumnInput[];
  combination_definitions?: CombinationDefinitionInput[] | null;
  /** 2026-10-23: «E060_E030» = el programa forma las combinaciones desde CM, CV y sismo. */
  combination_set?: "E060_E030" | null;
  materials: MaterialsInput;
  soil: SoilInput;
  search: CombinedSearchInput;
  top_cover: TopCoverInput;
  units: UnitsInput;
  top_n: number;
  site_limits?: SiteLimitsInput | null;
}

export interface CombinedFaceOut {
  face: string;
  Mu_kNm: number;
  x_m: number;
  d_m: number;
  cover_m: number;
  As_design_cm2: number;
  min_governed_by: string;
  bar_designation: string | null;
  spacing_m: number | null;
  ld_required_m: number | null;
  ld_available_m: number | null;
  development_ok: boolean | null;
  status: string;
}

/** D-1c (2026-10-22): acero transversal mínimo fuera de las franjas, E.060 §15.10.4. */
export interface CombinedOutsideStripsOut {
  length_m: number;
  rho_min: number;
  As_min_cm2: number;
  As_provided_cm2: number | null;
  bar_designation: string | null;
  spacing_m: number | null;
  n_bars: number | null;
  ld_required_m: number | null;
  ld_available_m: number | null;
  development_ok: boolean | null;
  status: string;
}

export interface CombinedPunchingOut {
  column_label: string;
  column_position: string;
  critical_section_sides: number;
  alpha_s: number;
  ratio: number;
  governing_ratio?: number | null;
  status: string;
}

export interface CombinedAlternativeOut {
  id: string;
  length_m: number;
  width_m: number;
  h_m: number;
  /** M3: sección T invertida (alma y ala); ausentes si es rectangular. */
  web_width_m?: number | null;
  flange_thickness_m?: number | null;
  first_column_edge_distance_m?: number | null;
  transverse_shift_m?: number;
  concrete_volume_m3: number;
  longitudinal_direction: string;
  M_positive_kNm: number;
  M_negative_kNm: number;
  has_top_steel: boolean;
  /** Fase 12: acero superior transversal; null = no se requiere. */
  top_transverse_rebar_label?: string | null;
  bottom_face: CombinedFaceOut;
  top_face: CombinedFaceOut | null;
  /** D-1c: null si las franjas cubren toda la longitud. */
  transverse_outside_strips?: CombinedOutsideStripsOut | null;
  punching: CombinedPunchingOut[];
  /** Traza SI de esta alternativa del Top-N, con claves (scope, id). */
  trace?: TraceEntry[];
  stability?: CombinedStabilityOut | null;
  status: string;
  status_label?: string;
  /** 2026-10-22: escena 3D de ESTA alternativa del Top-N (la de top[0] es `scene`). */
  scene?: CombinedSceneOut | null;
}

export interface CombinedStabilityCheckOut {
  check: string;
  status: string;
  FS_obtained: number | null;
  FS_required: number | null;
  governing_combo: string | null;
  message: string;
  code_reference: string;
  missing_parameters: string[];
  envelope_reading: string | null;
}

export interface CombinedStabilityOut {
  applicable: boolean;
  status: string;
  checks: CombinedStabilityCheckOut[];
  criterion_note: string;
}

export interface CombinedComparisonRowOut {
  id: string;
  length_m: number;
  width_m: number;
  h_m: number;
  first_column_edge_distance_m?: number | null;
  transverse_shift_m?: number;
  concrete_volume_m3: number;
  steel_mass_kg: number;
  /** MA B: acero de la cara superior no incluido en steel_mass_kg; null = no hay. */
  top_steel_mass_kg?: number | null;
  footing_area_m2: number;
  max_plan_dimension_m: number;
  status: CheckStatus;
  status_label?: string;
  /** Frente no dominado por costo; no cambia el estado. */
  in_pareto: boolean;
}

/** Fase 2 — motivo de descarte normalizado de la combinada. */
export interface CombinedDiscardExampleOut {
  length_m: number;
  width_m: number;
  h_m: number;
  texts: string[];
}

export interface CombinedDiscardGroupOut {
  category: string;
  label: string;
  aspect: string;
  status: CheckStatus;
  /** Geometrías descartadas con esta causa (una geometría puede tener varias). */
  count: number;
  /** Geometrías cuya causa principal es esta. */
  primary_count: number;
  check_ids: string[];
  elements: string[];
  code_references: string[];
  /** false: la traza degradó el estado sin que el solver escribiera un motivo. */
  has_written_reason: boolean;
  example: CombinedDiscardExampleOut | null;
}

export interface CombinedUnresolvedGroupOut {
  reason: string;
  count: number;
  example: CombinedDiscardExampleOut | null;
}

export interface CombinedDesignResponse {
  top: CombinedAlternativeOut[];
  /** M2: solo la corrida. "combinada" si ninguna corrida sobrevivió por L ≤ 10B y se verificó bajo muro. */
  designed_as?: "corrida" | "combinada" | null;
  strip_fallback_note?: string;
  evaluated_count: number;
  discarded_count: number;
  truncated: boolean;
  search_note: string;
  /** Aviso cuando la recomendada queda pegada al límite del rango explorado. */
  search_boundary_note?: string;
  centering_length_m: number | null;
  centering_note: string;
  axis_convention_note: string;
  // --- Integración global ---
  comparison?: CombinedComparisonRowOut[];
  pareto_objectives?: string[];
  pareto_size?: number;
  // --- Fase 2: motivos de descarte agrupados ---
  discard_groups?: CombinedDiscardGroupOut[];
  discarded_by_status?: Record<string, number>;
  unresolved_count?: number;
  unresolved_groups?: CombinedUnresolvedGroupOut[];
  // --- Decisión 6: la combinada acepta NO_FAIL; aceptada NO es conforme ---
  accepted_count?: number;
  status_summary?: Record<string, number>;
  not_verified?: string[];
  accepted_with_findings?: string[];
  accepted_and_compliant?: string[];
  not_verified_count?: number;
  accepted_with_findings_count?: number;
  accepted_and_compliant_count?: number;
  can_claim_compliance?: boolean;
  // --- Pendiente 1: esquema 2D ---
  scene?: CombinedSceneOut | null;
}

export interface CombinedColumnMarkOut {
  label: string;
  x_m: number;
  y_m: number;
  box: BoxOut;
}

export interface CombinedSceneOut {
  alternative_id: string;
  status: string;
  /** Rótulo del vocabulario único (pendiente 8). */
  status_label: string;
  status_note: string;
  longitudinal_direction: string;
  B_m: number;
  L_m: number;
  h_m: number;
  footing: BoxOut;
  /** M3: alma de la sección T; `footing` es entonces el ala. */
  web?: BoxOut | null;
  columns: CombinedColumnMarkOut[];
  dimensions: DimensionOut[];
  scope_note: string;
  /** Armado ORIENTATIVO (2026-10-22): cantidad y diámetro del cálculo, posición por convención de dibujo. */
  bars?: CombinedVisualBarOut[];
  bars_note?: string;
}

/** Barra del armado orientativo de la combinada, en el sistema de la escena (SI). */
export interface CombinedVisualBarOut {
  /** "long_inf", "long_sup" o "franja:<columna>". */
  group: string;
  index: number;
  direction: string;
  layer: string;
  designation: string;
  diameter_m: number;
  length_m: number;
  start: Vec3;
  end: Vec3;
}

export async function runCombinedDesign(
  request: CombinedDesignRequest
): Promise<CombinedDesignResponse> {
  const res = await fetch(`${BASE}/${request.strip ? "design-strip" : "design-combined"}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });
  if (!res.ok) {
    throw await errorDeRespuesta(res);
  }
  return res.json();
}

export async function openCombinedReport(
  request: CombinedDesignRequest,
  alternativeId?: string
): Promise<void> {
  const res = await fetch(`${BASE}/${request.strip ? "report-strip" : "report-combined"}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ...request, alternative_id: alternativeId ?? null }),
  });
  if (!res.ok) {
    throw await errorDeRespuesta(res);
  }
  const html = await res.text();
  const win = window.open("", "_blank");
  if (win) {
    win.document.write(html);
    win.document.close();
  }
}

// =========================================================================
// Viga de conexión — Fase 3
// =========================================================================

export type LateralSystem =
  | "muros_estructurales"
  | "dual_tipo_I"
  | "porticos"
  | "dual_tipo_II";

export interface BeamSeismicInput {
  soil_profile: string | null;
  seismic_zone: number | null;
  part_of_lateral_force_system: boolean;
  lateral_system: LateralSystem | null;
}

export interface BeamDesignRequest {
  project_name: string;
  b_m: number;
  h_m: number;
  d_m: number;
  clear_span_m: number;
  Mu_negative_kNm: number;
  Mu_positive_kNm: number;
  Vu_kN: number;
  sum_Pu_kN: number;
  longitudinal_db_mm: number;
  stirrup_diameter_mm: number;
  n_legs: number;
  fyt_MPa: number | null;
  materials: MaterialsInput;
  soil: SoilInput;
  seismic: BeamSeismicInput;
  units: UnitsInput;
}

export interface BeamMinSteelOut {
  As_min_10_5_1_cm2: number;
  As_min_10_5_2_cm2: number;
  As_min_governing_cm2: number;
  governed_by: string;
  Mcr_kNm: number;
  fr_MPa: number;
  exempt_by_10_5_3: boolean;
  equation_substituted: string;
}

export interface BeamShearOut {
  Vu_kN: number;
  phi: number;
  Vc_kN: number;
  phi_Vc_kN: number;
  Vs_required_kN: number;
  Vs_max_kN: number;
  Vs_exceeds_limit: boolean;
  stirrups_required: boolean;
  av_min_required: boolean;
  av_min_exemption: string;
  Av_over_s_governing_cm2_m: number;
  stirrup_label: string | null;
  spacing_cm: number | null;
  spacing_limit_cm: number | null;
  spacing_limit_reference: string | null;
  status_ok: boolean;
  message: string;
  code_reference: string;
}

export interface BeamInteractionPoint {
  Pn_kN: number;
  Mn_kNm: number;
  phi: number;
  phi_Pn_kN: number;
  phi_Mn_kNm: number;
}

export interface BeamAxialFlexureOut {
  Pu_kN: number;
  Mu_kNm: number;
  Pn_max_kN: number;
  phi_Pn_max_kN: number;
  P0_tension_kN: number;
  phi_Mn_at_Pu_kNm: number | null;
  phi_at_Pu: number | null;
  /** −1 cuando el motor devolvió infinito: el punto cae fuera del diagrama. */
  demand_ratio: number;
  inside_diagram: boolean;
  axial_cap_ok: boolean;
  status_ok: boolean;
  message: string;
  equation_substituted: string;
  code_reference: string;
  diagram: BeamInteractionPoint[];
}

export interface BeamLateralRequirementsOut {
  applies: boolean;
  section: string;
  system_label: string;
  reason: string;
  disallows_10_5_3: boolean;
  positive_moment_ratio_at_joint: number | null;
  max_tension_ratio: number | null;
  min_clear_span_over_depth: number | null;
  min_width_over_depth: number | null;
  not_implemented: string[];
}

export interface BeamDesignResponse {
  project_name: string;
  b_m: number;
  h_m: number;
  d_m: number;
  clear_span_m: number;
  status: CheckStatus;
  messages: string[];
  dimension_required_mm: number;
  dimension_provided_mm: number;
  dimension_ok: boolean;
  dimension_equation: string;
  Mu_negative_kNm: number;
  Mu_positive_kNm: number;
  As_negative_cm2: number;
  As_positive_cm2: number;
  min_steel_negative: BeamMinSteelOut;
  min_steel_positive: BeamMinSteelOut;
  shear: BeamShearOut;
  confinement_limit_cm: number;
  confinement_provided_cm: number | null;
  confinement_governed_by: string;
  confinement_ok: boolean | null;
  axial_required: boolean;
  axial_N_kN: number;
  axial_trigger_note: string;
  axial_flexure_negative: BeamAxialFlexureOut | null;
  axial_flexure_positive: BeamAxialFlexureOut | null;
  lateral_requirements: BeamLateralRequirementsOut | null;
  trace: TraceEntry[];
}

export async function runBeamDesign(
  request: BeamDesignRequest
): Promise<BeamDesignResponse> {
  const res = await fetch(`${BASE}/design-beam`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });
  if (!res.ok) {
    throw await errorDeRespuesta(res);
  }
  return res.json();
}

export async function openBeamReport(request: BeamDesignRequest): Promise<void> {
  const res = await fetch(`${BASE}/report-beam`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });
  if (!res.ok) {
    throw await errorDeRespuesta(res);
  }
  const html = await res.text();
  const win = window.open("", "_blank");
  if (win) {
    win.document.write(html);
    win.document.close();
  }
}

// =========================================================================
// Cimentación conectada — Fase 4E
// =========================================================================
//
// VOCABULARIO ÚNICO de las tres tipologías (pendiente 8). Cuatro rótulos con cuatro
// significados que no se solapan:
//
//   RECHAZADA                   una verificación resultó FAIL, o el sistema no se pudo
//                               plantear. No es candidata.
//   NO VERIFICADA               sobrevive al barrido, pero hay un pendiente abierto o una
//                               verificación que el motor no puede demostrar
//   ACEPTADA CON OBSERVACIONES  el motor sí se pronuncia, y con reservas (WARNING)
//   CONFORME                    sin pendientes abiertos y sin observaciones
//
// «ACEPTADA» a secas ya NO se usa: significaba PASS en la aislada y WARNING en la
// conectada, y una vista común las habría confundido.
//
// La palabra «válida» NO se usa para `accepted`, ni aquí ni en los componentes: se lee
// como «correcta», y ninguna alternativa de esta tipología puede declararse correcta
// mientras TBD-C1 siga abierto.
//
// Todos los rótulos y estados llegan del servidor como CAMPOS. La UI no los deriva: si
// cada cliente calculara el suyo, acabarían divergiendo y alguno diría «cumple».

export type StatusLabel =
  | "CONFORME"
  | "ACEPTADA CON OBSERVACIONES"
  | "NO VERIFICADA"
  | "RECHAZADA";

/** @deprecated Alias del vocabulario único; se conserva por los importadores. */
export type ConnectedStatusLabel = StatusLabel;

export interface ConnectedColumnInput extends ElementoSoportadoInput {
  label: string;
  shape?: "cuadrada" | "rectangular" | "circular";
  bx_m: number;
  by_m: number;
  /** Gancho del acero de ESTA zapata (2026-09-28). Nunca se asume: por defecto, barra recta. */
  hook_type_x?: "ninguno" | "90" | "180";
  hook_type_y?: "ninguno" | "90" | "180";
  /** P12-21 B: gancho de la barra SUPERIOR de esta zapata. Nunca se supone. */
  top_hook_type_x?: "ninguno" | "90" | "180";
  top_hook_type_y?: "ninguno" | "90" | "180";
  combinations: LoadCombinationInput[];
  load_cases?: LoadCaseInput[] | null;
}

export interface EdgeAnchorInput {
  edge: string;
  face_clearance_m: number;
}

export interface ConnectingBeamInput {
  b_m: number;
  h_m: number;
  d_m: number;
  /**
   * TBD-C4, obligatorio. Desde 2026-09-20 el único valor admitido es SIN_APOYO:
   * APOYA_EN_SUELO se rechaza en el motor (decisión 5), porque ignorar la reacción del
   * terreno bajo la viga deja la zapata interior del lado inseguro.
   */
  support_mode: string;
  /**
   * TBD-C1 (decisión 4). Declaración del proyectista sobre E.060 §15.2.6:
   * NO_EVALUADA | DECLARADA_POR_PROYECTISTA. Sin declarar equivale a NO_EVALUADA y la
   * premisa queda NO VERIFICADA. Declararla levanta ESE bloqueo y ningún otro.
   */
  stiffness_declaration?: string | null;
  /** TBD-C5, obligatorio: EXPLICITO | EN_CARGAS_DE_COLUMNA | DESPRECIADO */
  self_weight_mode: string;
  concrete_unit_weight_kNm3?: number;
  /** Fase 9a — z_b: fondo de la viga sobre la base. Obligatoria SOLO con EXPLICITO. */
  soffit_above_base_m?: number | null;
  /**
   * TBD-C13. Factor de carga muerta del peso propio de la viga en las combinaciones
   * FACTORIZADAS del modo directo. Dato del proyectista, sin valor por defecto: sin él la
   * verificacion `beam_self_weight_mode` queda NO VERIFICADA.
   */
  self_weight_dead_load_factor?: number | null;
}

export interface ConnectedSearchInput {
  ext_long_min_m: number;
  ext_long_max_m: number;
  ext_long_step_m: number;
  ext_transv_min_m: number;
  ext_transv_max_m: number;
  ext_transv_step_m: number;
  int_long_min_m: number;
  int_long_max_m: number;
  int_long_step_m: number;
  int_transv_min_m: number;
  int_transv_max_m: number;
  int_transv_step_m: number;
  h_min_m: number;
  h_max_m: number;
  h_step_m: number;
  /** Editable. El valor por defecto es un punto de partida, no un límite del producto. */
  max_systems: number;
  /** Restricción del usuario; por defecto false — el programa no la impone. */
  same_depth_both_footings: boolean;
  /** true = el programa estima los rangos (y comparte el peralte); los manuales se ignoran. */
  auto_ranges?: boolean;
}

export interface ConnectedDesignRequest {
  project_name: string;
  combination_definitions?: CombinationDefinitionInput[] | null;
  /** 2026-10-23: «E060_E030» = el programa forma las combinaciones desde CM, CV y sismo. */
  combination_set?: "E060_E030" | null;
  /** Obligatorio, sin valor por defecto: ARTICULADO | CUERPO_RIGIDO */
  analysis_model: string;
  /** TBD-C11, obligatorio: EQUILIBRIO_EN_CIMENTACION | PAR_PURO_EN_ZAPATA */
  couple_transfer_mode: string;
  exterior: ConnectedColumnInput;
  interior: ConnectedColumnInput;
  anchor: EdgeAnchorInput;
  /** Fase 13: la segunda zapata también junto a un lindero, en el borde opuesto. */
  interior_anchor?: EdgeAnchorInput | null;
  beam: ConnectingBeamInput;
  axis_distance_m: number;
  longitudinal_axis: string;
  materials: MaterialsInput;
  soil: SoilInput;
  search: ConnectedSearchInput;
  units: UnitsInput;
  top_n: number;
  /** Linderos del fondo y laterales; el del inicio es `anchor`. */
  site_limits?: SiteLimitsInput | null;
}

export interface OpenTbd {
  id: string;
  description: string;
  affected_alternatives: number;
}

export interface ConnectedAlternativeOut {
  id: string;
  exterior_B_m: number;
  exterior_L_m: number;
  exterior_h_m: number;
  interior_B_m: number;
  interior_L_m: number;
  interior_h_m: number;
  concrete_volume_m3: number;
  steel_mass_kg: number;
  /** MA B: acero de la cara superior no incluido en steel_mass_kg; null = no hay. */
  top_steel_mass_kg?: number | null;
  system_length_m: number;
  beam_span_m: number;
  delta_P_kN: number;
  /** Estado real que llega al informe, incluidos los pendientes de la alternativa. */
  overall_status: CheckStatus;
  /** De lo IMPLEMENTADO, el peor resultado. NO significa «cumple». */
  implemented_checks_status: CheckStatus;
  open_tbds: string[];
  status_label: ConnectedStatusLabel;
  // --- Fase 4G ---
  footing_area_m2?: number;
  max_plan_dimension_m?: number;
  /** Frente no dominado por costo; no determina la conformidad de la alternativa. */
  in_pareto?: boolean;
  /** 2026-10-23: escena 3D de ESTA terna del Top-N (null en la tabla comparativa). */
  scene?: ConnectedSceneOut | null;
}

/** Barra del sistema conectado: de una zapata (del cálculo) o de la viga (orientativa). */
export interface ConnectedBarOut extends BarOut {
  element: "exterior" | "interior" | "viga";
  orientative: boolean;
}

/** Esquema del sistema conectado. Posiciones resueltas por el motor (Fase 4G). */
export interface ConnectedSceneOut {
  alternative_id: string;
  status: CheckStatus;
  status_label: ConnectedStatusLabel;
  open_tbds: string[];
  longitudinal_axis: string;
  exterior_footing: BoxOut;
  interior_footing: BoxOut;
  beam: BoxOut;
  exterior_column: BoxOut;
  interior_column: BoxOut;
  property_line_x_m: number;
  exterior_column_axis_x_m: number;
  interior_column_axis_x_m: number;
  free_span_start_x_m: number;
  free_span_end_x_m: number;
  system_length_m: number;
  dimensions: DimensionOut[];
  scope_note: string;
  /** 2026-10-23: parrillas de las zapatas y armado orientativo de la viga. */
  bars?: ConnectedBarOut[];
  bars_note?: string;
}

export interface ConnectedRejectionOut {
  exterior_B_m: number;
  exterior_L_m: number;
  exterior_h_m: number;
  interior_B_m: number;
  interior_L_m: number;
  interior_h_m: number;
  reason: string;
  detail: string;
}

export interface ConnectedDesignResponse {
  overall_status: CheckStatus;
  headline: string;
  /** False mientras quede un pendiente abierto. La UI no puede presentar nada como conforme. */
  can_claim_compliance: boolean;
  open_tbds: OpenTbd[];
  accepted: ConnectedAlternativeOut[];
  not_verified: string[];
  accepted_and_compliant: string[];
  rejected: ConnectedRejectionOut[];
  evaluated_count: number;
  accepted_count: number;
  not_verified_count: number;
  accepted_and_compliant_count: number;
  accepted_with_findings_count: number;
  rejected_count: number;
  rejections_by_reason: Record<string, number>;
  truncated: boolean;
  search_note: string;
  /** Aviso cuando la recomendada queda pegada al límite del rango explorado. */
  search_boundary_note?: string;
  trace: TraceEntry[];
  // --- Fase 4G ---
  /** Todas las aceptadas, en orden de costo. `accepted` sigue siendo el top_n. */
  comparison?: ConnectedAlternativeOut[];
  pareto_objectives?: string[];
  pareto_size?: number;
  scene?: ConnectedSceneOut | null;
}

/**
 * Compatibilidad modelo × reparto del par (Fase 5A, D1). Es la MISMA regla que aplica
 * el motor; aquí solo sirve para no dejar enviar una combinación que el servidor va a
 * rechazar. El servidor sigue siendo la autoridad: si esta copia divergiera, la
 * respuesta 422 lo mostraría.
 */
export function coupleModeCompatible(analysisModel: string, coupleMode: string): boolean {
  return !(analysisModel === "CUERPO_RIGIDO" && coupleMode === "PAR_PURO_EN_ZAPATA");
}

export async function runConnectedDesign(
  request: ConnectedDesignRequest
): Promise<ConnectedDesignResponse> {
  const res = await fetch(`${BASE}/design-connected`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });
  if (!res.ok) {
    throw await errorDeRespuesta(res);
  }
  return res.json();
}

export async function openConnectedReport(
  request: ConnectedDesignRequest,
  alternativeId?: string
): Promise<void> {
  const res = await fetch(`${BASE}/report-connected`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ...request, alternative_id: alternativeId ?? null }),
  });
  if (!res.ok) {
    throw await errorDeRespuesta(res);
  }
  const html = await res.text();
  const win = window.open("", "_blank");
  if (win) {
    win.document.write(html);
    win.document.close();
  }
}

// --- E.030 (2026): parámetros de sitio para la pestaña Terreno (fase 4) --------------------
// Solo informan (DI-6). Los calcula el motor: `engine/codes/peru/e030_site.py`.

export type CeldaE030 = number | [number, number] | null;

export interface TablasE030 {
  fuente: string;
  nombre_perfil: Record<string, string>;
  texto_S5: string;
  factor_Z: Record<string, number>;
  vs30_m_s: Record<string, [number | null, number | null]>;
  factor_S: Record<string, Record<string, CeldaE030>>;
  TP_s: Record<string, CeldaE030>;
  TL_s: Record<string, CeldaE030>;
  texto_S_sin_valor: string;
  convencion_intervalos: string;
}

export interface SitioE030 {
  zona: number;
  perfil: string;
  Z: number;
  S: number | null;
  TP_s: number;
  TL_s: number;
  vs30_m_s: number | null;
  origen: "tabla" | "interpolado" | "sin_vs";
  nota: string;
  referencias: string[];
  art_65_1: { aplica: boolean; motivo: string; referencia: string; efecto: string };
}

export async function fetchTablasE030(): Promise<TablasE030> {
  const res = await fetch(`${BASE}/e030/tablas`);
  if (!res.ok) throw await errorDeRespuesta(res);
  return res.json();
}

export async function fetchSitioE030(datos: {
  zona: number; perfil: string; vs30_m_s: number | null; qadm: number | null; unidad_presion: string;
}): Promise<SitioE030> {
  const res = await fetch(`${BASE}/e030/sitio`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(datos),
  });
  if (!res.ok) throw await errorDeRespuesta(res);
  return res.json();
}

// --- Proyecto en planta: verificación de los elementos (fase 5) ----------------------------
// La hace la planta (`planta/geometria.py`, contención exacta y superposición), no la interfaz.
// Ruta pedida a la sesión de planta (`docs/coordinacion_claude_codex_agente.md`). Mientras no
// exista, se devuelve null y la pestaña lo dice, en vez de verificarlo por su cuenta.

export interface VerificacionElemento {
  id: string;
  /** null cuando todavía no hay lote. */
  dentro_del_lote: boolean | null;
  superpuesto_con: string[];
}

export async function verificarElementos(datos: {
  lote: { x_m: number; y_m: number }[] | null; elementos: unknown[]; unidades: UnitsInput;
}): Promise<VerificacionElemento[] | null> {
  const res = await fetch(`${BASE}/planta/elementos/verificar`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(datos),
  });
  if (res.status === 404 || res.status === 405) return null;
  if (!res.ok) throw await errorDeRespuesta(res);
  return (await res.json()).elementos as VerificacionElemento[];
}

// --- Pendientes NO VERIFICADO (2026-10-31) --------------------------------------------------
// La tabla «qué dato resuelve cada NO VERIFICADO» vive en la API (`api/pendientes.py`), una sola
// para la pantalla y el agente. La interfaz solo la presenta.

export type TipoPendiente = "dato" | "limitacion";

export interface Pendiente {
  clave: string;
  ambito: string | null;
  que: string;
  porque: string;
  comoResolver: string;
  tipo: TipoPendiente;
}

/** Lo que la vista sabe de la petición; ninguna otra cosa entra en la decisión. */
export interface ContextoPendientes {
  /** Modo de cargas «directo»: combinaciones ya formadas, sin composición CM/CV/CS. */
  modoDirecto: boolean;
  muDeclarado: boolean;
  /** Conectada: factor de CM del peso propio de la viga declarado (TBD-C13). */
  factorPesoVigaDeclarado?: boolean;
  /** Viga: sistema resistente a fuerzas laterales declarado (§21.2). */
  sistemaLateralDeclarado?: boolean;
}

export async function fetchPendientes(traza: TraceEntry[], contexto: ContextoPendientes): Promise<Pendiente[]> {
  const res = await fetch(`${BASE}/pendientes`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ traza, contexto }),
  });
  if (!res.ok) throw await errorDeRespuesta(res);
  return (await res.json()).pendientes as Pendiente[];
}

// --- ETABS 22 (fase 6) ----------------------------------------------------------------------
// Lector, correspondencia, asignación y conversión de signos son de la planta (`etabs/`,
// `api/planta_etabs.py`). La pantalla solo presenta y manda lo que el proyectista elige.

export type LecturaEtabs = Record<string, unknown>;
export type Correspondencia = { CM: string[]; CV: string[]; SX: string[]; SY: string[] };

export interface ResumenEtabs {
  version_etabs: string;
  archivo: string;
  apoyos: number;
  empotrados: number;
  casos: [string, string][];
  avisos: string[];
}

export interface PropuestaCorrespondencia {
  propuesta: Correspondencia;
  motivos: Partial<Record<keyof Correspondencia, string>>;
  alternativas: Partial<Record<keyof Correspondencia, string[]>>;
  nota: string;
}

/** De dónde sale un elemento propuesto desde ETABS. Una placa llevada a las caras (2026-11-12) dice de
 * qué pieza arranca y en cuál termina, y si es un tramo de un muro partido por una columna. */
export interface OrigenElementoEtabs {
  pier?: string;
  largo_entre_nodos_m?: number;
  caras?: { inicio: string | null; fin: string | null };
  tramo?: string;
  /** Llevado al ras del lindero (2026-11-13): cuánto entró, en m, respecto de su posición en ETABS. */
  al_ras?: { dx_m: number; dy_m: number };
  [clave: string]: unknown;
}

export interface PropuestaElementos {
  elementos: { elemento: Record<string, unknown> & { id: string; tipo: string }; origen: OrigenElementoEtabs }[];
  superposiciones: [string, string][];
  no_importados: { etabs: string; apoyo: string; motivo: string }[];
  orientacion: string;
  hipotesis: string[];
}

export interface FilaVistaEtabs {
  elemento: string;
  tipo: string;
  apoyos: string[];
  estado: "nuevo" | "actualiza" | "sin apoyo" | string;
  cargas_actuales: Record<string, unknown>[];
  cargas_nuevas: Record<string, unknown>[];
  motivo?: string;
}

async function postPlanta<T>(ruta: string, cuerpo: unknown): Promise<T> {
  const res = await fetch(`${BASE}/planta/etabs/${ruta}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(cuerpo),
  });
  if (!res.ok) throw await errorDeRespuesta(res);
  return res.json();
}

export function etabsLeer(ruta_edb: string) {
  return postPlanta<{ lectura: LecturaEtabs; resumen: ResumenEtabs; propuesta: PropuestaCorrespondencia }>(
    "leer", { ruta_edb });
}

/** Con el lote (en la unidad de longitud del proyecto), lo que ETABS modela sobre el eje del lindero
 * llega ya al ras. La regla y las medidas son de la planta (`etabs/elementos.py`). */
export function etabsPropuestaElementos(lectura: LecturaEtabs, lote?: { x_m: number; y_m: number }[], unidadLongitud = "m") {
  return postPlanta<PropuestaElementos>("elementos/propuesta",
    lote && lote.length >= 3 ? { lectura, lote, unidad_longitud: unidadLongitud } : { lectura });
}

export interface PropuestaLote {
  lote: { x_m: number; y_m: number }[];
  forma: "rectangular" | "escalonada";
  area_m2: number;
  hipotesis: string[];
}

/** El lindero que sugiere el modelo: el contorno de los ejes de sus columnas y muros exteriores
 * (`etabs/elementos.py::proponer_lote`), en la unidad de longitud del proyecto. */
export function etabsPropuestaLote(lectura: LecturaEtabs, unidadLongitud = "m") {
  return postPlanta<PropuestaLote>("lote/propuesta", { lectura, unidad_longitud: unidadLongitud });
}

export function etabsAplicarElementos(proyecto: unknown, lectura: LecturaEtabs, elementos: string[]) {
  return postPlanta<Record<string, unknown>>("elementos/aplicar", { proyecto, lectura, elementos });
}

export function etabsVistaPrevia(proyecto: unknown, lectura: LecturaEtabs, correspondencia: Correspondencia) {
  return postPlanta<{ elementos: FilaVistaEtabs[] } & Record<string, unknown>>(
    "vista-previa", { proyecto, lectura, correspondencia });
}

export function etabsAplicar(proyecto: unknown, lectura: LecturaEtabs, correspondencia: Correspondencia, elementos: string[]) {
  return postPlanta<Record<string, unknown>>("aplicar", { proyecto, lectura, correspondencia, elementos });
}

// --- Proyecto en planta: grupos y diseño de la planta (fase 8) ----------------------------
// Las herramientas son de la planta (`planta/`); `api/proyecto_planta.py` las envuelve para
// esta pantalla. La interfaz solo presenta y manda lo que el proyectista decide.

export type TipologiaPlanta = "aislada" | "combinada" | "conectada" | "corrida" | "doble_lindero" | "grupo_zapatas";

export interface GrupoPlanta {
  id: string;
  tipologia: TipologiaPlanta;
  miembros: string[];
  propuesta: { origen: string; regla?: string | null; justificacion?: string; propuesto_en?: string | null };
  aprobacion: { estado: "pendiente" | "aprobado" | "rechazado"; decidido_en?: string | null; nota?: string };
  peticion: Record<string, unknown>;
  alternativa_elegida?: string | null;
}

export interface FilaGrupoPlanta {
  tipologia: TipologiaPlanta;
  miembros: string[];
  alternativa: string | null;
  estado_motor: { status: string; status_label: string } | null;
  estado: string | null;
  status_label: string | null;
  open_tbds: string[];
  volumen_concreto_m3: number | null;
  masa_acero_kg: number | null;
  posicion_en_orden_del_motor: number | null;
  aceptadas_por_el_motor: number;
  descartadas_por_planta: number;
  motivos: string[];
  datos_faltantes: string[];
  fuera_de_alcance: string | null;
  error_motor: string | null;
  truncado: boolean;
  nota_busqueda: string;
  huellas: { pieza: string; vertices_m: [number, number][] }[];
  traza: TraceEntry[];
  /** F11-4: por qué el motor no aceptó ninguna geometría. Solo cuando no aceptó nada. */
  rechazos?: RechazosDelMotor | null;
}

export interface RechazosDelMotor {
  evaluadas: number;
  /** Titular del motor (conectada): incluye su diagnóstico cuando lo hay. */
  titular: string;
  motivos: { motivo: string; cuenta: number; causa_principal: number | null; ejemplo: string; referencias: string[] }[];
  /** En la combinada una geometría puede tener varias causas: los recuentos no se suman. */
  varias_causas_por_geometria: boolean;
  busqueda_automatica: boolean;
  nota_busqueda: string;
}

export interface Pieza3D {
  pieza: "zapata" | "zapata_exterior" | "zapata_interior" | "viga" | "columna";
  elemento?: string;
  vertices_m: [number, number][];
  z_inf_m: number;
  z_sup_m: number;
}

/** Trayectoria de una barra del sistema de zapatas y vigas (Fase 15): x, y de planta y z desde el terreno, en m.
 * Propuesta geométrica del motor (distribución A del 17-10-2026), no plano de construcción. */
export interface TrayectoriaAcero {
  id: string;
  group: string;
  designation: string;
  diameter_m: number;
  points: [number, number, number][];
}

export interface DisenoPlanta {
  grupos: Record<string, FilaGrupoPlanta>;
  no_disenados: Record<string, string>;
  interferencias: TraceEntry[];
  estado_proyecto: string | null;
  status_label: string | null;
  pendientes: string[];
  aviso_e030_65_1: { aplica: boolean; motivo: string; referencia: string; efecto: string };
  piezas: Record<string, Pieza3D[]>;
  /** Fase 15: trayectorias del acero de cada sistema de zapatas y vigas (vacío en las demás tipologías). */
  acero?: Record<string, TrayectoriaAcero[]>;
  proyecto: Record<string, unknown>;
}

export interface CandidataPlanta {
  id: string;
  regla: "R1" | "R2" | "R3";
  tipologia: TipologiaPlanta;
  miembros: string[];
  motivo: string;
  fuera_de_alcance: string | null;
}

export interface CandidatasPlanta {
  candidatas: CandidataPlanta[];
  umbrales_faltantes: string[];
  notas: string[];
}

export interface OpcionComparada {
  opcion: number;
  grupos: FilaGrupoPlanta[];
  interferencias: TraceEntry[];
  estado: string | null;
  status_label: string | null;
  volumen_concreto_m3: number | null;
  masa_acero_kg: number | null;
}

export interface ComparacionPlanta {
  opciones: OpcionComparada[];
  orden_del_motor: number[];
  criterio_de_orden: string;
  sin_orden: number[];
}

async function postProyectoPlanta<T>(ruta: string, cuerpo: unknown): Promise<T> {
  const res = await fetch(`${BASE}/proyecto-planta/${ruta}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(cuerpo),
  });
  if (!res.ok) throw await errorDeRespuesta(res);
  return res.json();
}

export function crearGrupoPlanta(proyecto: unknown, tipologia: TipologiaPlanta, miembros: string[],
  propuesta: { origen: "proyectista" | "regla"; regla?: string | null; justificacion?: string } = { origen: "proyectista" }) {
  if (tipologia === "grupo_zapatas") {
    throw new Error("El sistema de zapatas y vigas lo arma el botón «Proponer toda la cimentación».");
  }
  if (tipologia === "corrida" || tipologia === "doble_lindero") {
    throw new Error("Cree este grupo desde su panel de conexiones y declaraciones del proyecto.");
  }
  return postProyectoPlanta<{ proyecto: Record<string, unknown>; grupo: string }>(
    "grupos/crear", { proyecto, tipologia, miembros, origen: propuesta.origen, regla: propuesta.regla ?? null,
      justificacion: propuesta.justificacion ?? "" });
}

export function disenarPlanta(proyecto: unknown) {
  if ((proyecto as { grupos?: GrupoPlanta[] })?.grupos?.some(g => g.tipologia === "corrida" || g.tipologia === "doble_lindero" || g.tipologia === "grupo_zapatas")) {
    return postCorridas<DisenoPlanta>("disenar", { proyecto });
  }
  return postProyectoPlanta<DisenoPlanta>("disenar", { proyecto });
}

export function candidatasPlanta(proyecto: unknown) {
  return postProyectoPlanta<CandidatasPlanta>("candidatas", { proyecto });
}

export function compararPlanta(proyecto: unknown, opciones: { tipologia: TipologiaPlanta; miembros: string[] }[][]) {
  if (opciones.some(o => o.some(g => g.tipologia === "corrida" || g.tipologia === "doble_lindero" || g.tipologia === "grupo_zapatas"))) return postCorridas<ComparacionPlanta>("comparar", { proyecto, opciones });
  return postProyectoPlanta<ComparacionPlanta>("comparar", { proyecto, opciones });
}

async function postCorridas<T>(ruta: string, cuerpo: unknown): Promise<T> {
  const res = await fetch(`${BASE}/planta/corridas/${ruta}`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(cuerpo),
  });
  if (!res.ok) throw await errorDeRespuesta(res);
  return res.json();
}

/** El proyecto con la petición de cada grupo reescrita desde sus elementos y el lote. */
export async function regenerarProyectoPlanta(proyecto: unknown): Promise<Record<string, unknown>> {
  const res = await fetch(`${BASE}/planta/proyecto/regenerar`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(proyecto),
  });
  if (!res.ok) throw await errorDeRespuesta(res);
  return res.json();
}

// --- Archivo del proyecto en planta (2026-11-02) ------------------------------------------

export interface ArchivoPreparado {
  archivo: Record<string, unknown>;
  completo: boolean;
  faltantes: string[];
  problemas: string[];
}

export interface ArchivoAbierto {
  proyecto: Record<string, unknown>;
  borrador: boolean;
  faltantes: string[];
  problemas: string[];
  convertido_de_v1: boolean;
}

export function prepararArchivoPlanta(proyecto: unknown) {
  return postProyectoPlanta<ArchivoPreparado>("archivo/preparar", { proyecto });
}

export function abrirArchivoPlanta(archivo: unknown) {
  return postProyectoPlanta<ArchivoAbierto>("archivo/abrir", archivo);
}

export function unidadesProyectoPlanta(proyecto: unknown, unidades: UnitsInput) {
  return postProyectoPlanta<{ proyecto: Record<string, unknown> }>("archivo/unidades", { proyecto, unidades });
}

// --- M9 (2026-11-23): tabla de cargas por columna al proyecto ---------------------------------
// La lee y la valida la planta (`planta/tabla_cargas.py`); la pantalla muestra la vista previa y
// reemplaza las cargas solo con el clic del proyectista.
export interface TablaCargasRespuesta {
  elementos: { id: string; cargas: import("./elementos").CargaElemento[] }[];
  casos: string[];
  columnas_ausentes: string[];
  ids_desconocidos: string[];
  sin_fila: string[];
  avisos: string[];
}

export async function leerTablaCargas(datos: {
  texto: string; elementos: unknown[]; sismo_resistencia_confirmado: boolean;
}): Promise<TablaCargasRespuesta> {
  const res = await fetch(`${BASE}/planta/tabla-cargas`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(datos),
  });
  if (!res.ok) throw await errorDeRespuesta(res);
  return (await res.json()) as TablaCargasRespuesta;
}
