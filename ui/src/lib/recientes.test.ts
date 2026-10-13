import { describe, expect, it } from "vitest";
import { aislada, combinada, conectada, viga } from "../test/fixtures";
import {
  anotarCalculo,
  anotarPeticion,
  leerRecientes,
  quitarReciente,
  resumenAislada,
  resumenCombinada,
  resumenConectada,
  resumenViga,
  resumenVigente,
} from "./recientes";

describe("resúmenes del último cálculo: copian campos del motor, no derivan nada", () => {
  it("aislada: recuentos y estado crudo; sin rótulo ni estado global inventados", () => {
    const r = resumenAislada(aislada.respuesta);
    const s = aislada.respuesta.summary;
    expect(r.rotulo).toBeNull();
    expect(r.estado).toBeNull();
    expect(r.puede_afirmar_conformidad).toBeNull();
    expect(r.cifras).toContainEqual({ etiqueta: "Alternativas aceptadas", valor: String(s.n_valid) });
    expect(r.cifras).toContainEqual({ etiqueta: `Mejor (${aislada.respuesta.top[0].id})`, valor: aislada.respuesta.top[0].status });
  });

  it("combinada: conformes y can_claim_compliance del motor", () => {
    const d = combinada.respuesta;
    const r = resumenCombinada(d);
    expect(r.cifras).toContainEqual({ etiqueta: "Conformes", valor: String(d.accepted_and_compliant_count) });
    expect(r.puede_afirmar_conformidad).toBe(d.can_claim_compliance);
  });

  it("conectada: estado global, rótulo de la primera aceptada y headline literales", () => {
    const d = conectada.respuesta;
    const r = resumenConectada(d);
    expect(r.estado).toBe(d.overall_status);
    expect(r.rotulo).toBe(d.accepted[0].status_label);
    expect(r.avisos[0]).toBe(d.headline);
    expect(r.puede_afirmar_conformidad).toBe(false);
  });

  it("viga: estado del motor", () => {
    expect(resumenViga(viga.respuesta).estado).toBe(viga.respuesta.status);
  });
});

describe("registro de recientes", () => {
  it("un resumen deja de ser vigente si la petición cambia después del cálculo", () => {
    anotarCalculo("viga", viga.peticion, resumenViga(viga.respuesta));
    expect(resumenVigente(leerRecientes()[0])).toBe(true);
    const modificada = { ...viga.peticion, Vu_kN: viga.peticion.Vu_kN + 1 };
    anotarPeticion("viga", modificada);
    const [p] = leerRecientes();
    expect(p.ultimo_calculo).not.toBeNull();
    expect(resumenVigente(p)).toBe(false);
  });

  it("anotar la misma petición no reordena; quitar la elimina", () => {
    anotarPeticion("aislada", aislada.peticion);
    anotarPeticion("viga", viga.peticion);
    anotarPeticion("aislada", aislada.peticion);
    expect(leerRecientes().map((p) => p.tipologia)).toEqual(["viga", "aislada"]);
    const lista = quitarReciente(leerRecientes()[0].id);
    expect(lista.map((p) => p.tipologia)).toEqual(["aislada"]);
  });

  it("con el almacenamiento corrupto arranca vacío en vez de fallar", () => {
    localStorage.setItem("zapata:recientes:v1", "{no es json");
    expect(leerRecientes()).toEqual([]);
  });
});
