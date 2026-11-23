import type { ReactNode } from "react";
import { coupleModeCompatible, type UnitsInput } from "../lib/api";
import {
  DECLARACIONES_RIGIDEZ, MODELOS_ANALISIS, MODOS_APOYO_VIGA, MODOS_PAR, MODOS_PESO_VIGA, TOP_COVER_CASES,
} from "../lib/opcionesDeclaraciones";
import { faltantesPlantilla, type Plantillas } from "../lib/gruposPlanta";
import { Num } from "./SharedInputs";

/**
 * Datos de grupo del proyecto en planta (fase 8) y criterios de las herramientas de planta.
 *
 * Una cimentación del proyecto toma de sus elementos la sección, la posición y las cargas, y
 * del proyecto el suelo, los materiales, las unidades y los linderos. Lo que es SOLO del grupo
 * —ganchos, recubrimiento superior, declaraciones de la conectada y su viga— se declara aquí,
 * una vez por tipología (`plantillas` del archivo v2). Nada tiene valor por defecto que decida
 * por el proyectista: lo que falta se dice, y crear un grupo sin ello da el motivo.
 */

type Criterios = { holgura_minima_m?: number | null; distancia_busqueda_vecino_m?: number | null };

const GANCHOS = [
  { value: "ninguno", label: "Barra recta" },
  { value: "90", label: "Gancho 90°" },
  { value: "180", label: "Gancho 180°" },
];

function Seleccion({ etiqueta, valor, opciones, onCambio, deshabilitada }: {
  etiqueta: string; valor: string; opciones: { value: string; label: string }[];
  onCambio: (v: string) => void; deshabilitada?: (v: string) => boolean;
}) {
  return (
    <div className="combo-field">
      <label>{etiqueta}</label>
      <select value={valor} onChange={(e) => onCambio(e.target.value)} aria-label={etiqueta}>
        {opciones.map((o) => (
          <option key={o.value} value={o.value} disabled={deshabilitada?.(o.value)}>{o.label}</option>
        ))}
      </select>
    </div>
  );
}

function Panel({ titulo, faltan, children }: { titulo: string; faltan: string[]; children: ReactNode }) {
  return (
    <div className="panel">
      <h2>{titulo}</h2>
      <div className="panel-body">
        {children}
        {faltan.length > 0
          ? <div className="note warn" role="status">Falta declarar: {faltan.join(", ")}.</div>
          : <div className="note pass">Completo.</div>}
      </div>
    </div>
  );
}

export default function DatosDeGrupo({ plantillas, criterios, unidades, onPlantillas, onCriterios }: {
  plantillas: Plantillas;
  criterios: Criterios;
  unidades: UnitsInput;
  onPlantillas: (p: Plantillas) => void;
  onCriterios: (c: Criterios) => void;
}) {
  const L = unidades.length;
  const faltan = faltantesPlantilla(plantillas);
  const ais = plantillas.aislada ?? {};
  const aisBusqueda = (ais.search ?? {}) as Record<string, unknown>;
  const comb = plantillas.combinada ?? {};
  const con = plantillas.conectada ?? {};
  const viga = (con.beam ?? {}) as Record<string, unknown>;
  const ext = (con.exterior ?? {}) as Record<string, unknown>;
  const int = (con.interior ?? {}) as Record<string, unknown>;
  const conBusqueda = (con.search ?? { auto_ranges: true }) as Record<string, unknown>;

  // La conectada busca siempre en automático: la búsqueda se declara con el primer dato.
  const set = (t: string, patch: Record<string, unknown>) =>
    onPlantillas({ ...plantillas, [t]: {
      ...(t === "conectada" ? { search: conBusqueda } : {}), ...(plantillas[t] ?? {}), ...patch } });
  const setViga = (patch: Record<string, unknown>) => set("conectada", { beam: { ...viga, ...patch } });

  return (
    <div className="datos-grupo">
      <div className="panel">
        <h2>Criterios de la planta</h2>
        <div className="panel-body">
          <Num label={`Holgura mínima entre cimentaciones (${L})`} value={criterios.holgura_minima_m ?? null} step={0.05} min={0}
            hint="DI-11: por debajo, la interferencia es una observación; la superposición se rechaza siempre. Vacía, se usa 0,10 m, criterio del programa (decisión del proyectista, 2026-11-03)."
            onChange={(v) => onCriterios({ ...criterios, holgura_minima_m: v != null && v >= 0 ? v : null })} />
          <Num label={`Distancia de búsqueda del vecino (${L})`} value={criterios.distancia_busqueda_vecino_m ?? null} step={0.5} min={0}
            hint="DI-4, reglas R2 y R3: hasta dónde se busca la columna interior con que conectar o combinar una de lindero."
            onChange={(v) => onCriterios({ ...criterios, distancia_busqueda_vecino_m: v != null && v > 0 ? v : null })} />
        </div>
      </div>

      <Panel titulo="Aislada" faltan={faltan.aislada}>
        <Seleccion etiqueta="Anclaje en X" valor={String(aisBusqueda.hook_type_x ?? "ninguno")} opciones={GANCHOS}
          onCambio={(v) => set("aislada", { search: { ...aisBusqueda, hook_type_x: v } })} />
        <Seleccion etiqueta="Anclaje en Y" valor={String(aisBusqueda.hook_type_y ?? "ninguno")} opciones={GANCHOS}
          onCambio={(v) => set("aislada", { search: { ...aisBusqueda, hook_type_y: v } })} />
        <Seleccion etiqueta="Anclaje de la barra superior en X" valor={String(aisBusqueda.top_hook_type_x ?? "ninguno")} opciones={GANCHOS}
          onCambio={(v) => set("aislada", { search: { ...aisBusqueda, top_hook_type_x: v } })} />
        <Seleccion etiqueta="Anclaje de la barra superior en Y" valor={String(aisBusqueda.top_hook_type_y ?? "ninguno")} opciones={GANCHOS}
          onCambio={(v) => set("aislada", { search: { ...aisBusqueda, top_hook_type_y: v } })} />
        <p className="hint">Búsqueda automática de B, L y h. El gancho nunca se supone (E.060 §15.6.2).</p>
      </Panel>

      <Panel titulo="Combinada" faltan={faltan.combinada}>
        <Seleccion etiqueta="Recubrimiento de la cara superior (E.060 §7.7.1)"
          valor={String(((comb.top_cover ?? {}) as Record<string, unknown>).case ?? "")} opciones={TOP_COVER_CASES}
          onCambio={(v) => set("combinada", { top_cover: { case: v || null, explicit_mm: null } })} />
        <p className="hint">La cara inferior se vacía contra el suelo (75 mm). La superior depende de la exposición: es un dato de proyecto.</p>
        <Seleccion etiqueta="Anclaje longitudinal de la parrilla inferior"
          valor={String(((comb.search ?? {}) as Record<string, unknown>).hook_type_longitudinal ?? "ninguno")} opciones={GANCHOS}
          onCambio={(v) => set("combinada", { search: { ...((comb.search ?? {}) as Record<string, unknown>), hook_type_longitudinal: v } })} />
        <Seleccion etiqueta="Anclaje transversal de la parrilla inferior"
          valor={String(((comb.search ?? {}) as Record<string, unknown>).hook_type_transverse ?? "ninguno")} opciones={GANCHOS}
          onCambio={(v) => set("combinada", { search: { ...((comb.search ?? {}) as Record<string, unknown>), hook_type_transverse: v } })} />
      </Panel>

      <Panel titulo="Conectada" faltan={faltan.conectada}>
        <Seleccion etiqueta="Modelo de análisis" valor={String(con.analysis_model ?? "")} opciones={MODELOS_ANALISIS}
          onCambio={(v) => set("conectada", { analysis_model: v || undefined,
            couple_transfer_mode: con.couple_transfer_mode && v && !coupleModeCompatible(v, String(con.couple_transfer_mode)) ? undefined : con.couple_transfer_mode })} />
        <Seleccion etiqueta="Reparto del par" valor={String(con.couple_transfer_mode ?? "")} opciones={MODOS_PAR}
          deshabilitada={(v) => !!v && !!con.analysis_model && !coupleModeCompatible(String(con.analysis_model), v)}
          onCambio={(v) => set("conectada", { couple_transfer_mode: v || undefined })} />
        <div className="fila-3">
          <Num label={`Viga b (${L})`} value={(viga.b_m as number) ?? null} step={0.05} min={0} onChange={(v) => setViga({ b_m: v })} />
          <Num label={`Viga h (${L})`} value={(viga.h_m as number) ?? null} step={0.05} min={0} onChange={(v) => setViga({ h_m: v })} />
          <Num label={`Viga d (${L})`} value={(viga.d_m as number) ?? null} step={0.05} min={0} onChange={(v) => setViga({ d_m: v })} />
        </div>
        <Seleccion etiqueta="Apoyo de la viga" valor={String(viga.support_mode ?? "")} opciones={MODOS_APOYO_VIGA}
          onCambio={(v) => setViga({ support_mode: v || undefined })} />
        <Seleccion etiqueta="Peso propio de la viga" valor={String(viga.self_weight_mode ?? "")} opciones={MODOS_PESO_VIGA}
          onCambio={(v) => setViga({ self_weight_mode: v || undefined, soffit_above_base_m: v === "EXPLICITO" ? viga.soffit_above_base_m ?? null : undefined })} />
        {viga.self_weight_mode === "EXPLICITO" && (
          <Num label={`z_b: fondo de la viga sobre la base (${L})`} value={(viga.soffit_above_base_m as number) ?? null} step={0.05} min={0}
            onChange={(v) => setViga({ soffit_above_base_m: v })} />
        )}
        <Seleccion etiqueta="Rigidez de la viga (E.060 §15.2.6)" valor={String(viga.stiffness_declaration ?? "")} opciones={DECLARACIONES_RIGIDEZ}
          onCambio={(v) => setViga({ stiffness_declaration: v || null })} />
        <div className="fila-2">
          <Seleccion etiqueta="Zapata de lindero, anclaje en X" valor={String(ext.hook_type_x ?? "ninguno")} opciones={GANCHOS}
            onCambio={(v) => set("conectada", { exterior: { ...ext, hook_type_x: v } })} />
          <Seleccion etiqueta="Zapata de lindero, anclaje en Y" valor={String(ext.hook_type_y ?? "ninguno")} opciones={GANCHOS}
            onCambio={(v) => set("conectada", { exterior: { ...ext, hook_type_y: v } })} />
          <Seleccion etiqueta="Zapata interior, anclaje en X" valor={String(int.hook_type_x ?? "ninguno")} opciones={GANCHOS}
            onCambio={(v) => set("conectada", { interior: { ...int, hook_type_x: v } })} />
          <Seleccion etiqueta="Zapata interior, anclaje en Y" valor={String(int.hook_type_y ?? "ninguno")} opciones={GANCHOS}
            onCambio={(v) => set("conectada", { interior: { ...int, hook_type_y: v } })} />
          <Seleccion etiqueta="Zapata de lindero, barra superior en X" valor={String(ext.top_hook_type_x ?? "ninguno")} opciones={GANCHOS}
            onCambio={(v) => set("conectada", { exterior: { ...ext, top_hook_type_x: v } })} />
          <Seleccion etiqueta="Zapata de lindero, barra superior en Y" valor={String(ext.top_hook_type_y ?? "ninguno")} opciones={GANCHOS}
            onCambio={(v) => set("conectada", { exterior: { ...ext, top_hook_type_y: v } })} />
          <Seleccion etiqueta="Zapata interior, barra superior en X" valor={String(int.top_hook_type_x ?? "ninguno")} opciones={GANCHOS}
            onCambio={(v) => set("conectada", { interior: { ...int, top_hook_type_x: v } })} />
          <Seleccion etiqueta="Zapata interior, barra superior en Y" valor={String(int.top_hook_type_y ?? "ninguno")} opciones={GANCHOS}
            onCambio={(v) => set("conectada", { interior: { ...int, top_hook_type_y: v } })} />
        </div>
        <label className="check">
          <input type="checkbox" checked={!!conBusqueda.same_depth_both_footings}
            onChange={(e) => set("conectada", { search: { ...conBusqueda, auto_ranges: true, same_depth_both_footings: e.target.checked } })} />
          Mismo peralte en las dos zapatas (práctica constructiva: el programa no la impone)
        </label>
        <p className="hint">Búsqueda automática de las dos plantas y los peraltes. Hacia el lindero la barra solo tiene el ancho de la columna: la zapata de lindero suele necesitar gancho.</p>
      </Panel>
    </div>
  );
}
