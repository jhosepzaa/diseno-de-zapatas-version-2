import { describe, expect, it } from "vitest";
import type { TraceEntry } from "./api";
import { pendientesNoVerificado, type ContextoPendientes } from "./pendientes";

/** Grupo A (2026-10-24): la interfaz dice qué falta y dónde, y nunca cambia un estado. */
const entrada = (id: string, status: TraceEntry["status"] = "NO VERIFICADO", scope: string | null = null): TraceEntry => ({
  id, scope, description: `desc ${id}`, equation_symbolic: "", equation_substituted: "",
  result_value: 0, result_unit: "", hypotheses: [`hipótesis del motor para ${id}`],
  governing_combo: null, code_name: "", code_reference: "", status, open_tbd: null,
});
const base: ContextoPendientes = { modoDirecto: false, muDeclarado: true };

describe("pendientes NO VERIFICADO de la traza", () => {
  it("solo toma las NO VERIFICADO, una por (ámbito, id), con la explicación del motor", () => {
    const p = pendientesNoVerificado(
      [entrada("flexure_x", "PASS"), entrada("sliding", "NO VERIFICADO", "zap_ext"),
        entrada("sliding", "NO VERIFICADO", "zap_ext"), entrada("sliding", "NO VERIFICADO", "zap_int")],
      { ...base, muDeclarado: false },
    );
    expect(p.map((x) => x.clave)).toEqual(["zap_ext:sliding", "zap_int:sliding"]);
    expect(p[0].porque).toBe("hipótesis del motor para sliding");
  });

  it("deslizamiento: sin μ pide μ; con μ en modo directo pide el modo por tipos", () => {
    const sinMu = pendientesNoVerificado([entrada("sliding")], { ...base, muDeclarado: false })[0];
    expect(sinMu.tipo).toBe("dato");
    expect(sinMu.comoResolver).toContain("μ");
    const directo = pendientesNoVerificado([entrada("sliding")], { ...base, modoDirecto: true })[0];
    expect(directo.comoResolver).toContain("CM, CV y sismo");
    const volteo = pendientesNoVerificado([entrada("overturning_x")], { ...base, modoDirecto: true })[0];
    expect(volteo.tipo).toBe("dato");
  });

  it("conectada: rigidez §15.2.6, par puro y peso propio de la viga", () => {
    const [rigidez, par, factor] = pendientesNoVerificado(
      [entrada("uniform_pressure_premise", "NO VERIFICADO", "sistema"),
        entrada("couple_transfer_mode", "NO VERIFICADO", "sistema"),
        entrada("beam_self_weight_mode", "NO VERIFICADO", "sistema")],
      { ...base, modoDirecto: true, factorPesoVigaDeclarado: false },
    );
    expect(rigidez.comoResolver).toContain("§15.2.6");
    expect(par.comoResolver).toContain("Equilibrio en la cimentación");
    expect(factor.comoResolver).toContain("factor de carga muerta");
    const zb = pendientesNoVerificado([entrada("beam_self_weight_mode")], { ...base, factorPesoVigaDeclarado: true })[0];
    expect(zb.comoResolver).toContain("z_b");
  });

  it("lo que no depende de un dato se dice como limitación, no como dato", () => {
    for (const id of ["punching", "transverse_strip_C1", "beam_confinement"]) {
      const p = pendientesNoVerificado([entrada(id)], base)[0];
      expect(p.tipo, id).toBe("limitacion");
      expect(p.comoResolver).toContain("no tiene implementada");
    }
    const sistema = pendientesNoVerificado([entrada("beam_lateral_system")], { ...base, sistemaLateralDeclarado: false })[0];
    expect(sistema.tipo).toBe("dato");
    const declarado = pendientesNoVerificado([entrada("beam_lateral_system")], { ...base, sistemaLateralDeclarado: true })[0];
    expect(declarado.tipo).toBe("limitacion");
  });

  it("sin entradas NO VERIFICADO no hay nada que mostrar", () => {
    expect(pendientesNoVerificado([entrada("flexure_x", "PASS"), entrada("x", "WARNING")], base)).toEqual([]);
    expect(pendientesNoVerificado(undefined, base)).toEqual([]);
  });
});
