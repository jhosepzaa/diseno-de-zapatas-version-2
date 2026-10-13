/**
 * Endpoints de CONSULTA que ya existían en el servidor y la interfaz no usaba:
 *
 *   GET /api/health      → {status, version}
 *   GET /api/typologies  → catálogo de `engine/integration/typology_catalog.py`
 *
 * Se tipan aquí, y no en `api.ts`, para no tocar el cliente de cálculo. Los tipos
 * reproducen solo los campos que la pantalla lee; el catálogo trae más.
 *
 * Como en el resto de la UI: nada se deriva. El selector de tipología muestra la base
 * normativa, la regla de aceptación y los pendientes tal como los declara el motor.
 */

export interface SaludMotor {
  status: string;
  version: string;
}

export interface TipologiaCatalogo {
  id: string;
  name: string;
  design_endpoint: string;
  report_endpoint: string;
  normative_basis: string[];
  acceptance_rule: string;
  acceptance_note: string;
  status_vocabulary: string[];
  vocabulary_note: string;
  capabilities: Record<string, boolean>;
  /** Identificadores, p. ej. "TBD-C11". Tal como los declara el catálogo. */
  open_tbds: string[];
}

export interface DiferenciaConocida {
  id: string;
  typologies: string[];
  description: string;
  consequence: string;
  decision_needed: string;
  resolution?: string | null;
}

export interface CatalogoTipologias {
  typologies: TipologiaCatalogo[];
  known_differences: DiferenciaConocida[];
}

async function getJson<T>(url: string, ms = 6000): Promise<T> {
  const ctl = new AbortController();
  const t = setTimeout(() => ctl.abort(), ms);
  try {
    const r = await fetch(url, { signal: ctl.signal });
    if (!r.ok) throw new Error(`${url} respondió ${r.status}`);
    return (await r.json()) as T;
  } finally {
    clearTimeout(t);
  }
}

export const fetchSalud = () => getJson<SaludMotor>("/api/health");
export const fetchCatalogo = () => getJson<CatalogoTipologias>("/api/typologies");

/** Rótulos de las capacidades del catálogo. Solo nombres: el valor lo da el motor. */
export const NOMBRE_CAPACIDAD: Record<string, string> = {
  tabla_comparativa: "Tabla comparativa",
  frente_pareto: "Frente de Pareto",
  vista_3d: "Vista 3D",
  esquema_2d: "Esquema 2D",
  memoria_html: "Memoria de cálculo",
  explicacion_descartes: "Motivos de descarte",
};
