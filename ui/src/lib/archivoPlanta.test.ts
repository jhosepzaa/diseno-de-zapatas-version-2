import { afterEach, describe, expect, it } from "vitest";
import {
  anotarRecientePlanta, borradorDesdeArchivo, contenidoDelBorrador, leerRecientesPlanta, marcarGuardado,
  nombreDeArchivoPlanta, quitarRecientePlanta, sinGuardar, tieneDatos,
} from "./archivoPlanta";
import { nuevoElemento } from "./elementos";
import { borradorVacio } from "./proyectoPlanta";

afterEach(() => localStorage.clear());

function lleno() {
  const b = borradorVacio();
  b.nombre = "Edificio A";
  b.terreno.lote = [{ x_m: 0, y_m: 0 }, { x_m: 10, y_m: 0 }, { x_m: 10, y_m: 8 }];
  b.terreno.zona_sismica = 4;
  b.terreno.suelo = { ...b.terreno.suelo, qadm_kPa: 2, gamma_kNm3: 1.8, Df_m: 1.5 };
  b.materiales = { fc_MPa: 210, fy_MPa: null, bar_type: 'corrugada', concrete_unit_weight_kNm3: 2.4 };
  b.elementos = [nuevoElemento("columna", 5, 4, { col_b: 0.4, col_h: 0.4, placa_L: 1.5, placa_t: 0.25 }, [])];
  b.resto = { grupos: [{ id: "G1" }], criterios: { holgura_minima_m: 0.1 } };
  return b;
}

describe("archivo del proyecto en planta", () => {
  it("el contenido del borrador vuelve al borrador sin perder nada", () => {
    const b = lleno();
    const vuelta = borradorDesdeArchivo(contenidoDelBorrador(b));
    expect(vuelta).toEqual(b);
  });

  it("abrir reemplaza: lo que el archivo no trae vuelve a su valor vacío", () => {
    const b = borradorDesdeArchivo({ formato: "zapata-proyecto", version: 2, nombre: "B", terreno: { lote: null } });
    expect(b.terreno.lote).toEqual([]);
    expect(b.terreno.suelo.qadm_kPa).toBeNull();
    expect(b.materiales).toEqual({ fc_MPa: null, fy_MPa: null });
    expect(b.resto).toEqual({});
  });

  it("los cambios sin guardar se avisan, y un borrador vacío no avisa", () => {
    expect(tieneDatos(borradorVacio())).toBe(false);
    expect(sinGuardar(borradorVacio())).toBe(false);
    const b = lleno();
    expect(sinGuardar(b)).toBe(true);
    marcarGuardado(b);
    expect(sinGuardar(b)).toBe(false);
    expect(sinGuardar({ ...b, nombre: "Otro" })).toBe(true);
  });

  it("el nombre del archivo dice si es un borrador", () => {
    expect(nombreDeArchivoPlanta("Edificio Ñuñoa 2", false)).toBe("Edificio-Nunoa-2-planta.zapata.json");
    expect(nombreDeArchivoPlanta("", true)).toBe("proyecto-planta-borrador.zapata.json");
  });

  it("los recientes se reemplazan por nombre y se pueden quitar", () => {
    const a = contenidoDelBorrador(lleno());
    anotarRecientePlanta(a, true);
    anotarRecientePlanta({ ...a, nombre: "Edificio B" }, false);
    anotarRecientePlanta(a, false);
    expect(leerRecientesPlanta().map((r) => [r.nombre, r.borrador, r.elementos, r.grupos]))
      .toEqual([["Edificio A", false, 1, 1], ["Edificio B", false, 1, 1]]);
    expect(quitarRecientePlanta("Edificio A").map((r) => r.nombre)).toEqual(["Edificio B"]);
  });
});
