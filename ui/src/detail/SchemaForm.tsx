import { useId } from "react";
import type { Value, RecordValue } from "./client";
export interface Schema { $ref?: string; $defs?: Record<string, Schema>; type?: string; title?: string; description?: string; properties?: Record<string, Schema>; items?: Schema; enum?: (string | number)[]; const?: Value; anyOf?: Schema[]; default?: Value }
function resolve(schema: Schema, root: Schema): Schema {
  const s = schema.$ref ? root.$defs?.[schema.$ref.split("/").pop()!] ?? schema : schema;
  return s.anyOf ? resolve(s.anyOf.find(x => x.type !== "null") ?? s, root) : s;
}
export function blank(schema: Schema, root: Schema): Value {
  const s = resolve(schema, root);
  if (s.const !== undefined) return s.const;
  if (schema.anyOf?.some(x => x.type === "null")) return null;
  if (s.type === "object") return Object.fromEntries(Object.entries(s.properties ?? {}).map(([key, value]) => [key, blank(value, root)]));
  if (s.type === "array") return [];
  return null;
}
const names: Record<string, string> = {
  transfer: "Interfaz columna–cimentación", beam: "Sección comercial de viga", b_m: "Ancho b (m)", h_m: "Peralte h (m)", clear_span_m: "Luz libre (m)", fc_MPa: "f’c (MPa)", fy_MPa: "fy longitudinal (MPa)", fyt_MPa: "fy transversal (MPa)", side_cover_m: "Recubrimiento lateral (m)", top_cover_m: "Recubrimiento superior (m)", bottom_cover_m: "Recubrimiento inferior (m)", aggregate_max_mm: "Tamaño máximo del agregado (mm)", stirrup_designation: "Designación del estribo", stirrup_spacing_m: "Separación de estribos (m)", column_x_m: "Dimensión de columna en X (m)", column_y_m: "Dimensión de columna en Y (m)", support_x_m: "Dimensión del apoyo en X (m)", support_y_m: "Dimensión del apoyo en Y (m)", support_depth_m: "Espesor del apoyo (m)", offset_x_m: "Excentricidad geométrica X (m)", offset_y_m: "Excentricidad geométrica Y (m)", x_m: "Coordenada de barra X (m)", y_m: "Coordenada de barra Y (m)", exposure: "Exposición", concrete_type: "Tipo de concreto", bend_axis: "Plano del gancho", bend_sign: "Sentido del doblado", inside_bend_diameter_mm: "Diámetro interior del doblado (mm)", straight_before_bend_m: "Recta antes del doblez (m)", tail_length_m: "Longitud de cola (m)", clear_cover_m: "Recubrimiento del detalle (m)", includes_seismic_loads: "Incluye sismo", clean_and_laitance_free: "Limpia y libre de lechada", roughness_mm: "Rugosidad (mm)", specified_in_construction_documents: "Especificada en planos constructivos",
  interface_id: "Nombre de la interfaz", foundation_type: "Tipología", element_type: "Elemento soportado", construction: "Construcción", fixed_base: "Base fija", geometry: "Geometría", materials: "Materiales", bars: "Barras de interfaz", surface: "Superficie", actions: "Combinaciones factorizadas", supported_anchor: "Anclaje en columna / elemento", support_anchor: "Anclaje en cimentación", hook: "Geometría del gancho", termination: "Terminación", available_m: "Longitud disponible (m)", supported_height_m: "Altura disponible en elemento (m)", fc_supported_MPa: "f’c del elemento (MPa)", fc_support_MPa: "f’c del apoyo (MPa)", bottom_clear_cover_m: "Recubrimiento inferior (m)", transverse_extension_into_support_m: "Extensión transversal dentro del apoyo (m)", section_id: "Nombre de la sección", top: "Acero superior", bottom: "Acero inferior", count: "Cantidad de barras", designation: "Designación de catálogo", role: "Función de la barra", name: "Combinación", type: "Tipo", schema_version: "Versión", units: "Unidades", coating: "Tratamiento superficial", deep_beam_effects: "Regiones de gran peralte", part_of_lateral_force_system: "Parte del sistema lateral", closed_stirrups: "Estribos cerrados",
};
export function label(key: string) { return names[key] ?? key.replace(/_/g, " "); }
export function SchemaField({ schema, root, value, onChange, name, path = name }: { schema: Schema; root: Schema; value: Value; onChange: (value: Value) => void; name: string; path?: string }) {
  const id = useId();
  const s = resolve(schema, root);
  const nullable = schema.anyOf?.some(x => x.type === "null");
  const complex = s.type === "object" || s.type === "array";
  const title = label(name);
  if (nullable && value === null && complex) return <div className="detalle-field"><span>{title}: <b>Sin declarar</b></span><button type="button" onClick={() => onChange(blank(s, root))}>Declarar {title}</button></div>;
  const field = s.type === "object" ? <div className="detalle-grid">{Object.entries(s.properties ?? {}).map(([key, sub]) => <SchemaField key={key} schema={sub} root={root} name={key} path={path + "." + key} value={(value as RecordValue | null)?.[key] ?? null} onChange={next => onChange({ ...(value as RecordValue), [key]: next })} />)}</div>
    : s.type === "array" ? <div>{(Array.isArray(value) ? value : []).map((item, i) => <div className="detalle-item" key={i}><SchemaField schema={s.items!} root={root} name={`${name} ${i + 1}`} path={`${path}.${i}`} value={item} onChange={next => onChange((value as Value[]).map((v, j) => i === j ? next : v))} /><button type="button" onClick={() => onChange((value as Value[]).filter((_, j) => j !== i))}>Quitar {title} {i + 1}</button></div>)}<button type="button" onClick={() => onChange([...(Array.isArray(value) ? value : []), blank(s.items!, root)])}>Añadir {title}</button>{Array.isArray(value) && value.length === 0 && <p className="hint">Lista vacía declarada.</p>}</div>
    : s.const !== undefined ? <output>{String(s.const)}</output>
    : s.enum ? <select id={id} aria-label={path} value={value === null ? "" : String(value)} onChange={e => onChange(e.target.value || null)}><option value="">Seleccione…</option>{s.enum.map(x => <option key={String(x)} value={String(x)}>{String(x)}</option>)}</select>
    : s.type === "boolean" ? <select id={id} aria-label={path} value={value === null ? "" : String(value)} onChange={e => onChange(e.target.value === "" ? null : e.target.value === "true")}><option value="">Sin declarar</option><option value="true">Sí</option><option value="false">No</option></select>
    : <input id={id} aria-label={path} type={s.type === "number" || s.type === "integer" ? "number" : "text"} step="any" value={value === null ? "" : String(value)} onChange={e => onChange(e.target.value === "" ? null : s.type === "number" || s.type === "integer" ? Number(e.target.value) : e.target.value)} />;
  if (complex) return <details className="detalle-group" open={name === "transfer" || name === "beam"}><summary>{title}</summary>{s.description && <p className="hint">{s.description}</p>}{nullable && <button type="button" onClick={() => onChange(null)}>Marcar {title} sin declarar</button>}{field}</details>;
  return <div className="detalle-field"><label htmlFor={id}>{title}</label>{field}{s.description && <small>{s.description}</small>}{nullable && <button type="button" onClick={() => onChange(null)}>Sin declarar</button>}</div>;
}
