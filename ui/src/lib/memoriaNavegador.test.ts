import { beforeEach, describe, expect, it } from "vitest";
import { CLAVE, CLAVE_ANTERIOR, olvidar, recordar, recuperar } from "./project";

/**
 * Memoria del navegador (2026-10-24). Defecto real: el ejemplo intacto se guardaba, y un
 * navegador que había abierto el programa una vez seguía mostrando el ejemplo de entonces
 * —cargas de servicio y últimas— aunque el programa ya trajera el modo por tipos.
 */
const peticion = { project_name: "Mi zapata", soil: { qadm_kPa: 200 } };

describe("memoria del navegador de cada tipología", () => {
  beforeEach(() => localStorage.clear());

  it("lo que el usuario modificó se guarda y se recupera", () => {
    recordar("aislada", peticion, false);
    expect(localStorage.getItem(CLAVE("aislada"))).not.toBeNull();
    expect(recuperar("aislada")).toEqual(peticion);
  });

  it("el ejemplo intacto NO se guarda, y además borra lo que hubiera", () => {
    recordar("conectada", peticion, false);
    recordar("conectada", { project_name: "ejemplo" }, true);
    expect(localStorage.getItem(CLAVE("conectada"))).toBeNull();
    expect(recuperar("conectada")).toBeNull();
  });

  it("lo guardado con la clave anterior ya no se lee, pero tampoco se borra", () => {
    localStorage.setItem(CLAVE_ANTERIOR("combinada"), JSON.stringify({ project_name: "ejemplo viejo" }));
    expect(recuperar("combinada")).toBeNull();
    olvidar("combinada");
    expect(localStorage.getItem(CLAVE_ANTERIOR("combinada"))).not.toBeNull();
    expect(CLAVE("combinada")).not.toBe(CLAVE_ANTERIOR("combinada"));
  });
});
