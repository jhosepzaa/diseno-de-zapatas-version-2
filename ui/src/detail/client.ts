import { errorDeRespuesta } from "../lib/errores";

export type Value = null | string | number | boolean | Value[] | { [key: string]: Value };
export type RecordValue = { [key: string]: Value };
export interface Source { foundation_type: "aislada" | "combinada" | "conectada"; design: object }
export interface Element { key: string; label: string; element_type: string; actions: RecordValue[] }
export interface Support { key: string; element_key: string; role: string; column_x_m: number; column_y_m: number; support_x_m: number; support_y_m: number; support_depth_m: number; offset_x_m: number; offset_y_m: number; fc_support_MPa: number }
export interface Alternative { key: string; display_id: string; status: string; supports: Support[] }
export interface Context { calculation_key: string; foundation_type: Source["foundation_type"]; elements: Element[]; alternatives: Alternative[]; limitations: string[] }
export interface Check { id: string; scope: string; mechanism: string; combination: string | null; status: string; demand: number | null; capacity: number | null; unit: string; ratio: number | null; equation_symbolic: string; equation_substituted: string; hypotheses: string[]; message: string; missing_data: string[]; open_tbd: string | null; code_reference: string }
export interface Result { overall_status: string; status_label: string; compliant?: boolean; complete_beam_design?: false; foundation_compliance_assessed?: false; checks?: Check[]; association_checks?: Check[]; verification?: Result | null; limitations: string[]; missing_data?: string[]; trace: unknown; provenance?: unknown }
export type Mode = "transfer" | "associated" | "beam";
const route: Record<Mode, string> = { transfer: "/api/column-transfer", associated: "/api/column-transfer/associated", beam: "/api/beam-layout" };
export async function post<T>(url: string, body: object): Promise<T> {
  const res = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  if (!res.ok) throw await errorDeRespuesta(res);
  return await res.json() as T;
}
export const check = (mode: Mode, body: object) => post<Result>(route[mode] + "/check", body);
export const context = (source: Source) => post<Context>("/api/column-transfer/association-context", source);
export function associatedBody(source: Source, ctx: Context, alternative: Alternative, element: Element, support: Support, transfer: RecordValue) {
  if (support.element_key !== element.key || !alternative.supports.some(s => s.key === support.key)) throw new Error("El apoyo no pertenece a la selección.");
  return { source, selection: { calculation_key: ctx.calculation_key, alternative_key: alternative.key, element_key: element.key, support_key: support.key }, transfer };
}
export function copySupport(transfer: RecordValue, ctx: Context, alternative: Alternative, element: Element, support: Support): RecordValue {
  const { column_x_m, column_y_m, support_x_m, support_y_m, support_depth_m, offset_x_m, offset_y_m } = support;
  return { ...transfer, foundation_type: ctx.foundation_type, element_type: element.element_type, alternative_id: alternative.key,
    geometry: { ...(transfer.geometry as RecordValue), column_x_m, column_y_m, support_x_m, support_y_m, support_depth_m, offset_x_m, offset_y_m },
    materials: { ...(transfer.materials as RecordValue), fc_support_MPa: support.fc_support_MPa }, actions: structuredClone(element.actions) };
}
export async function report(mode: Mode, body: object, graphical = false): Promise<void> {
  const win = window.open("", "_blank");
  if (!win) throw new Error("Permita ventanas emergentes para abrir la memoria.");
  win.document.title = "Generando memoria…";
  win.document.body.textContent = "El motor está generando la memoria del detalle calculado…";
  try {
    const res = await fetch(route[mode] + (graphical ? "/detail-report" : "/report"), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    if (!res.ok) throw await errorDeRespuesta(res);
    const html = await res.text();
    if (!win.closed) { win.document.open(); win.document.write(html); win.document.close(); }
  } catch (error) {
    if (!win.closed) { win.document.title = "Memoria no generada"; win.document.body.textContent = error instanceof Error ? error.message : String(error); }
    throw error;
  }
}
export function download(name: string, data: unknown) {
  const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
  const link = document.createElement("a"); link.href = url; link.download = name; link.click(); URL.revokeObjectURL(url);
}
