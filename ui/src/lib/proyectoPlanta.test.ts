import { afterEach, describe, expect, it } from "vitest";
import { CLAVE_PLANTA, borradorVacio, faltantes, olvidarPlanta, recordarPlanta, recuperarPlanta } from "./proyectoPlanta";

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
    expect(faltantes(b)).toEqual(["límite del lote", "tipo de suelo", "zona sísmica", "qa", "γ", "Df"]);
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
  });

  it("un borrador roto no deja la pantalla en un estado imposible", () => {
    localStorage.setItem(CLAVE_PLANTA, "{no es json");
    expect(recuperarPlanta()).toBeNull();
    localStorage.setItem(CLAVE_PLANTA, JSON.stringify({ terreno: { lote: "x" } }));
    expect(recuperarPlanta()).toBeNull();
  });
});
