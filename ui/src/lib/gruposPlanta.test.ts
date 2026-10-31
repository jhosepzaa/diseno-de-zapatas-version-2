import { describe, expect, it } from "vitest";
import type { GrupoPlanta } from "./api";
import { nuevoElemento } from "./elementos";
import {
  aUnidadProyecto, claseEstado, conGrupos, decidir, gruposDe, gruposHuerfanos, opcionesParaComparar, sinGrupo,
  tipologiasPosibles,
} from "./gruposPlanta";
import { borradorVacio } from "./proyectoPlanta";

const DEF = { col_b: 0.4, col_h: 0.4, placa_L: 1.5, placa_t: 0.25 };

function grupo(id: string, miembros: string[], estado: GrupoPlanta["aprobacion"]["estado"] = "pendiente"): GrupoPlanta {
  return { id, tipologia: miembros.length > 1 ? "combinada" : "aislada", miembros,
    propuesta: { origen: "proyectista" }, aprobacion: { estado }, peticion: {} };
}

function borrador() {
  const b = borradorVacio();
  const c1 = nuevoElemento("columna", 0, 0, DEF, []);
  const c2 = nuevoElemento("columna", 5, 0, DEF, [c1]);
  const c3 = nuevoElemento("columna", 10, 0, DEF, [c1, c2]);
  const p1 = nuevoElemento("placa", 5, 5, DEF, [c1, c2, c3]);
  b.elementos = [c1, c2, c3, p1];
  return b;
}

describe("grupos del proyecto en planta", () => {
  it("se guardan en el resto del borrador y vuelven tal cual", () => {
    const b = conGrupos(borrador(), [grupo("G1", ["C1"])]);
    expect(gruposDe(b).map((g) => g.id)).toEqual(["G1"]);
    expect(gruposDe(borradorVacio())).toEqual([]);
  });

  it("sin grupo quedan las columnas sin grupo vivo; las placas nunca entran", () => {
    const b = conGrupos(borrador(), [grupo("G1", ["C1"]), grupo("G2", ["C2", "C3"], "rechazado")]);
    expect(sinGrupo(b)).toEqual(["C2", "C3"]);
  });

  it("aprobar y rechazar llevan su fecha; volver a pendiente la quita", () => {
    const g = decidir(grupo("G1", ["C1"]), "aprobado", "2026-10-31T10:00:00Z");
    expect(g.aprobacion).toEqual({ estado: "aprobado", decidido_en: "2026-10-31T10:00:00Z", nota: "" });
    expect(decidir(g, "pendiente", "x").aprobacion).toEqual({ estado: "pendiente" });
  });

  it("un grupo que nombra un elemento borrado se señala", () => {
    const b = conGrupos(borrador(), [grupo("G1", ["C1"]), grupo("G2", ["C9"])]);
    expect(gruposHuerfanos(b)).toEqual(["G2"]);
  });

  it("las opciones a comparar son las tipologías del motor para esa selección", () => {
    expect(opcionesParaComparar(["C1", "C2"]).map((o) => o.map((g) => `${g.tipologia}:${g.miembros.join("+")}`)))
      .toEqual([["aislada:C1", "aislada:C2"], ["combinada:C1+C2"], ["conectada:C1+C2"]]);
    expect(opcionesParaComparar(["C1", "C2", "C3"])).toHaveLength(2);
    expect(opcionesParaComparar([])).toEqual([]);
    expect(tipologiasPosibles(1)).toEqual(["aislada"]);
    expect(tipologiasPosibles(2)).toEqual(["combinada", "conectada"]);
    expect(tipologiasPosibles(3)).toEqual(["combinada"]);
  });

  it("la huella en SI se dibuja en la unidad del proyecto con el factor del motor", () => {
    expect(aUnidadProyecto([[1.5, 2]], 0.01)).toEqual([{ x_m: 150, y_m: 200 }]);
    expect(claseEstado("PASS")).toBe("ok");
    expect(claseEstado("NO VERIFICADO")).toBe("nv");
    expect(claseEstado(null)).toBe("sin");
  });
});
