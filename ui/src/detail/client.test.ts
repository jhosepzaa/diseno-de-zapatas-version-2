import { describe, expect, it } from "vitest";
import { associatedBody, copySupport, type Context, type Source } from "./client";
import { blank, type Schema } from "./SchemaForm";
import fixture from "../../../docs/contratos/c3_c4_ciclo2/aislada_contexto_salida.json";
import example from "./transfer.json";
const ctx = fixture as Context;
const a = ctx.alternatives[0], e = ctx.elements[0], s = a.supports[0];
const source: Source = { foundation_type: "aislada", design: { original: "calculated" } };
describe("contrato de detalle C3/C4", () => {
  it("conserva cuatro claves del motor, sin usar el id visible ni el índice", () => {
    const body = associatedBody(source, ctx, a, e, s, { interface_id: "local" });
    expect(body.selection).toEqual({ calculation_key: ctx.calculation_key, alternative_key: a.key, element_key: e.key, support_key: s.key });
    expect(body.source).toEqual(source);
  });
  it("rechaza apoyo ajeno a elemento o alternativa", () => {
    expect(() => associatedBody(source, ctx, a, e, { ...s, element_key: "otro" }, {})).toThrow();
    expect(() => associatedBody(source, ctx, a, e, { ...s, key: "no existe" }, {})).toThrow();
  });
  it("copia solo geometría, resistencia del apoyo y acciones recibidas; conserva detalles", () => {
    const local = { geometry: { supported_height_m: 1.2, bottom_clear_cover_m: 0.08 }, materials: { fc_supported_MPa: null, fy_MPa: 420 }, bars: null };
    const next = copySupport(local, ctx, a, e, s);
    expect(next.geometry).toMatchObject({ support_x_m: s.support_x_m, supported_height_m: 1.2, bottom_clear_cover_m: 0.08 });
    expect(next.materials).toEqual({ fc_supported_MPa: null, fy_MPa: 420, fc_support_MPa: s.fc_support_MPa });
    expect(next.alternative_id).toBe(a.key);
    expect(next.alternative_id).not.toBe(a.display_id);
    expect(next.actions).toEqual(e.actions);
    expect(next.actions).not.toBe(e.actions);
    expect(next.bars).toBeNull();
    expect(local.materials.fc_supported_MPa).toBeNull();
  });
  it("formulario vacío mantiene desconocidos los datos físicos y las declaraciones", () => {
    const schema = example.schema as Schema;
    const value = blank(schema, schema);
    expect(value).toMatchObject({ units: "SI", schema_version: "1", fixed_base: null, bars: null, materials: { fc_supported_MPa: null } });
  });
});
