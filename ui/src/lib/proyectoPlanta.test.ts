import { afterEach, describe, expect, it } from "vitest";
import { conCarga, nuevoElemento, type ElementoPlanta } from "./elementos";
import {
  CLAVE_PLANTA, borradorVacio, desdeProyectoV2, faltantes, faltantesProyecto, olvidarPlanta, proyectoV2,
  recordarPlanta,
  recuperarPlanta,
} from "./proyectoPlanta";

afterEach(() => olvidarPlanta());

describe("borrador del proyecto en planta", () => {
  it("empieza sin datos que parezcan del suelo (plan §2, P1)", () => {
    const b = borradorVacio();
    expect(b.terreno.suelo.qadm_kPa).toBeNull();
    expect(b.terreno.suelo.gamma_kNm3).toBeNull();
    expect(b.terreno.suelo.Df_m).toBeNull();
    expect(b.terreno.perfil_suelo).toBeNull();
    expect(b.terreno.zona_sismica).toBeNull();
    expect(b.terreno.lote).toEqual([]);
    // Tipo de suelo y zona sísmica son opcionales: solo alimentan el aviso de E.030 art. 65.1.
    expect(faltantes(b)).toEqual(["límite del lote", "qa", "γ", "Df"]);
  });

  it("elegir el tipo de suelo no fija qa", () => {
    const b = borradorVacio();
    b.terreno.perfil_suelo = "S1";
    expect(b.terreno.suelo.qadm_kPa).toBeNull();
    expect(faltantes(b)).toContain("qa");
  });

  it("se recuerda y se recupera del navegador", () => {
    const b = borradorVacio();
    b.terreno.zona_sismica = 4;
    b.terreno.lote = [{ x_m: 0, y_m: 0 }, { x_m: 5, y_m: 0 }, { x_m: 5, y_m: 5 }];
    recordarPlanta(b);
    expect(recuperarPlanta()).toEqual(b);
    // La grilla de dibujo viaja con el borrador; una grilla rota se descarta sin perder lo demás.
    const g = { x0_m: 0, y0_m: 0, tramosX_m: [5], tramosY_m: [5], visible: true, iman: true, arrastra: true };
    recordarPlanta({ ...b, grilla: g });
    expect(recuperarPlanta()?.grilla).toEqual(g);
    recordarPlanta({ ...b, grilla: { ...g, tramosX_m: [-1] } });
    expect(recuperarPlanta()?.grilla).toBeUndefined();
    expect(recuperarPlanta()?.terreno.lote).toEqual(b.terreno.lote);
  });

  it("un borrador roto no deja la pantalla en un estado imposible", () => {
    localStorage.setItem(CLAVE_PLANTA, "{no es json");
    expect(recuperarPlanta()).toBeNull();
    localStorage.setItem(CLAVE_PLANTA, JSON.stringify({ terreno: { lote: "x" } }));
    expect(recuperarPlanta()).toBeNull();
  });
});

describe("archivo v2 del borrador en planta", () => {
  it("sin lote, suelo ni materiales no se arma: la pantalla no completa datos", () => {
    const b = borradorVacio();
    expect(proyectoV2(b)).toBeNull();
    expect(faltantesProyecto(b)).toEqual(["límite del lote", "qa", "γ", "Df", "f'c", "fy"]);
  });

  it("con los datos del proyectista se arma tal cual, sin pedir perfil ni zona", () => {
    const b = borradorVacio();
    b.terreno.lote = [{ x_m: 0, y_m: 0 }, { x_m: 10, y_m: 0 }, { x_m: 10, y_m: 8 }];
    b.terreno.suelo = { ...b.terreno.suelo, qadm_kPa: 2, gamma_kNm3: 1.8, Df_m: 1.5 };
    b.materiales = { fc_MPa: 210, fy_MPa: 4200 };
    b.elementos = [nuevoElemento("columna", 5, 4, { col_b: 0.4, col_h: 0.4, placa_L: 1.5, placa_t: 0.25 }, [])];
    expect(faltantesProyecto(b)).toEqual([]);
    const p = proyectoV2(b)!;
    expect(p.formato).toBe("zapata-proyecto");
    expect(p.version).toBe(2);
    expect(p.materiales).toEqual({ fc_MPa: 210, fy_MPa: 4200 });
    expect((p.terreno as { lote: { vertices: unknown[] } }).lote.vertices).toHaveLength(3);
    expect(p.elementos).toBe(b.elementos);
  });

  it("una carga de ETABS editada a mano pasa a ser manual", () => {
    const e: ElementoPlanta = {
      ...nuevoElemento("columna", 0, 0, { col_b: 0.4, col_h: 0.4, placa_L: 1.5, placa_t: 0.25 }, []),
      cargas: [{ tipo: "CM", P_kN: 300, Mx_kNm: 2, My_kNm: 0, Hx_kN: 0, Hy_kN: 0, origen: "etabs",
        etabs: { version: "22", archivo: "m.EDB", casos: ["CM"], apoyos: ["279"] } }],
    };
    const c = conCarga(e, "CM", { P_kN: 310 }).cargas[0];
    expect(c.origen).toBe("manual");
    expect(c.etabs).toBeNull();
    expect(c.Mx_kNm).toBe(2);
  });
});


describe("tarjeta del agente aceptada: el v2 vuelve al borrador", () => {
  it("guarda grupos y registro aparte y los devuelve tal cual en el siguiente v2", () => {
    const b = borradorVacio();
    b.terreno.lote = [{ x_m: 0, y_m: 0 }, { x_m: 10, y_m: 0 }, { x_m: 10, y_m: 8 }];
    b.terreno.suelo = { ...b.terreno.suelo, qadm_kPa: 2, gamma_kNm3: 1.8, Df_m: 1.5 };
    b.materiales = { fc_MPa: 210, fy_MPa: 4200, bar_type: 'corrugada', concrete_unit_weight_kNm3: 2.4 };
    const v2 = proyectoV2(b)!;
    const grupos = [{ id: "G1", tipologia: "aislada", miembros: ["C1"] }];
    const registro = [{ accion: "crear_grupo", tarjeta: "T1" }];
    const nuevo = desdeProyectoV2(b, { ...v2, grupos, registro, elementos: [{ id: "C1" }] });
    expect(nuevo.resto).toEqual({ grupos, registro });
    expect(nuevo.elementos).toEqual([{ id: "C1" }]);
    expect(nuevo.terreno.lote).toEqual(b.terreno.lote);
    expect(nuevo.materiales).toEqual(b.materiales);
    const otra = proyectoV2(nuevo)!;
    expect(otra.grupos).toEqual(grupos);
    expect(otra.registro).toEqual(registro);
    expect(otra.formato).toBe("zapata-proyecto");
    expect(otra.materiales).toEqual(b.materiales);
  });
});
