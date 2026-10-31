/**
 * Opciones de las declaraciones del proyectista que comparten el diseño individual y los datos
 * de grupo del proyecto en planta (fase 8). Una sola lista de cada una.
 */

export const MODELOS_ANALISIS = [
  { value: "", label: "— Sin declarar —" },
  { value: "ARTICULADO", label: "Articulado (viga biarticulada)" },
  { value: "CUERPO_RIGIDO", label: "Cuerpo rígido (conjunto gira como uno)" },
];

export const MODOS_PAR = [
  { value: "", label: "— Sin declarar —" },
  { value: "EQUILIBRIO_EN_CIMENTACION", label: "El par se cierra en la cimentación" },
  { value: "PAR_PURO_EN_ZAPATA", label: "Par puro en la zapata (lo recoge el pórtico)" },
];

export const MODOS_APOYO_VIGA = [
  { value: "", label: "— Sin declarar —" },
  { value: "SIN_APOYO", label: "Sin apoyo — salva el vano" },
  // APOYA_EN_SUELO se retiró el 2026-09-20 (decisión 5 sobre TBD-C4). El motor lo rechaza:
  // no modela la reacción del terreno bajo la viga, e ignorarla sobrestima ΔP y deja la
  // zapata interior menos cargada de lo que estaría. Ofrecer la opción para que el motor
  // la rechace sería ofrecer un callejón sin salida.
];

export const DECLARACIONES_RIGIDEZ = [
  { value: "", label: "— Sin declarar (queda NO VERIFICADO) —" },
  {
    value: "DECLARADA_POR_PROYECTISTA",
    label: "Declaro que el modelo satisface E.060 §15.2.6",
  },
];

export const MODOS_PESO_VIGA = [
  { value: "", label: "— Sin declarar —" },
  { value: "DESPRECIADO", label: "Despreciado" },
  { value: "EXPLICITO", label: "Explícito — entra en el equilibrio" },
  { value: "EN_CARGAS_DE_COLUMNA", label: "Ya incluido en las cargas de columna" },
];

export const TOP_COVER_CASES: { value: string; label: string }[] = [
  { value: "", label: "— Sin declarar —" },
  { value: "contacto_suelo_barras_pequenas", label: "Enterrada, barras ≤ 5/8\" — 40 mm (§7.7.1 b)" },
  { value: "contacto_suelo_barras_grandes", label: "Enterrada, barras ≥ 3/4\" — 50 mm (§7.7.1 b)" },
  { value: "no_expuesto", label: "Protegida, no expuesta — 20 mm (§7.7.1 c)" },
  { value: "vaciado_contra_suelo", label: "Vaciada contra el suelo — 75 mm (§7.7.1 a)" },
];
