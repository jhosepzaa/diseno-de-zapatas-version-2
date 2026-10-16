import { describe, expect, it } from "vitest";
import { render, screen, within } from "@testing-library/react";
import MetradosView from "../components/MetradosView";
import { metradosAislada, metradosCombinada, metradosConectada } from "./metrados";
import { crearFormateador } from "./units";
import { aislada, combinada, conectada, referencia } from "../test/fixtures";

/**
 * Los metrados se LEEN del contrato (respuestas reales del motor en las fixtures). Cada valor
 * mostrado tiene que ser el campo del DTO, sin aritmética; lo que el contrato no trae queda
 * vacío y se dice, nunca se rellena con un cálculo de la interfaz.
 */
describe("lib/metrados — lectura del contrato", () => {
  it("aislada: una fila por alternativa aceptada de `table`, con sus valores literales", () => {
    const m = metradosAislada(aislada.respuesta);
    expect(m.filas.map((f) => f.id)).toEqual(aislada.respuesta.table.map((r) => r.id));
    for (const [f, r] of m.filas.map((f, i) => [f, aislada.respuesta.table[i]] as const)) {
      expect(f.valores.concreto_m3).toBe(r.concrete_volume_m3);
      expect(f.valores.acero_kg).toBe(r.steel_mass_kg);
      expect(f.estado).toBe(r.status);
    }
  });

  it("aislada: área y excavación solo donde el motor da el detalle (`top`), cruzadas por id", () => {
    const m = metradosAislada(aislada.respuesta);
    const conDetalle = m.filas.filter((f) => f.valores.excavacion_m3 !== null);
    expect(conDetalle.map((f) => f.id).sort()).toEqual(aislada.respuesta.top.map((a) => a.id).sort());
    for (const a of aislada.respuesta.top) {
      const f = m.filas.find((x) => x.id === a.id)!;
      expect(f.valores.area_huella_m2).toBe(a.footing_area_m2);
      expect(f.valores.excavacion_m3).toBe(a.excavation_volume_m3);
    }
  });

  it("combinada: lee `comparison` y declara que la excavación no la entrega el motor", () => {
    const m = metradosCombinada(combinada.respuesta);
    const comp = combinada.respuesta.comparison!;
    expect(m.filas).toHaveLength(comp.length);
    m.filas.forEach((f, i) => {
      expect(f.valores.concreto_m3).toBe(comp[i].concrete_volume_m3);
      expect(f.valores.acero_kg).toBe(comp[i].steel_mass_kg);
      expect(f.valores.area_huella_m2).toBe(comp[i].footing_area_m2);
      expect(f.valores.excavacion_m3).toBeNull();
    });
    expect(m.noEntregados.map((x) => x.titulo)).toContain("Excavación");
  });

  it("conectada: total del SISTEMA tal como llega; sin desglose inventado", () => {
    const m = metradosConectada(conectada.respuesta);
    const comp = conectada.respuesta.comparison!;
    expect(m.filas).toHaveLength(comp.length);
    m.filas.forEach((f, i) => {
      expect(f.valores.concreto_m3).toBe(comp[i].concrete_volume_m3);
      expect(f.valores.acero_kg).toBe(comp[i].steel_mass_kg);
      expect(f.valores.longitud_sistema_m).toBe(comp[i].system_length_m);
      expect(f.valores.vano_viga_m).toBe(comp[i].beam_span_m);
      expect(f.rotulo).toBe(comp[i].status_label);
    });
    expect(m.noEntregados.map((x) => x.titulo)).toEqual(["Excavación", "Desglose por zapata y viga"]);
  });

  it("conectada: sin `comparison`, usa `accepted` y lo dice en la fuente", () => {
    const m = metradosConectada({ ...conectada.respuesta, comparison: undefined });
    expect(m.filas.map((f) => f.id)).toEqual(conectada.respuesta.accepted.map((a) => a.id));
    expect(m.fuente).toMatch(/accepted/);
  });
});

describe("MetradosView — presentación de solo lectura", () => {
  const fmtC = crearFormateador(combinada.peticion.units, referencia.respuesta);

  it("una fila por alternativa, sin fila de totales ni controles de edición", () => {
    render(<MetradosView tipologia="combinada" aislada={null} combinada={combinada.respuesta} conectada={null} fmt={fmtC} />);
    const tabla = screen.getByRole("table");
    const filas = within(tabla).getAllByRole("row");
    expect(filas).toHaveLength(combinada.respuesta.comparison!.length + 1);
    expect(screen.queryByText(/total/i)).toBeNull();
    expect(screen.queryAllByRole("textbox")).toHaveLength(0);
    expect(screen.queryAllByRole("spinbutton")).toHaveLength(0);
  });

  it("muestra el valor del motor redondeado solo para escribirlo (m³ con 2 decimales, kg sin)", () => {
    render(<MetradosView tipologia="combinada" aislada={null} combinada={combinada.respuesta} conectada={null} fmt={fmtC} />);
    const r = combinada.respuesta.comparison![0];
    const fila = within(screen.getByRole("table")).getAllByRole("row")[1];
    expect(fila).toHaveTextContent(r.id);
    expect(fila).toHaveTextContent(r.concrete_volume_m3.toFixed(2));
    expect(fila).toHaveTextContent(r.steel_mass_kg.toFixed(0));
  });

  it("dice qué no entrega el motor y que no hay despiece", () => {
    render(<MetradosView tipologia="combinada" aislada={null} combinada={combinada.respuesta} conectada={null} fmt={fmtC} />);
    expect(screen.getByText(/Excavación:/)).toBeInTheDocument();
    expect(screen.getByText(/No hay despiece/)).toBeInTheDocument();
  });

  it("la viga no tiene metrados en su contrato y no se inventan", () => {
    render(<MetradosView tipologia="viga" aislada={null} combinada={null} conectada={null} fmt={fmtC} />);
    expect(screen.getByText(/su contrato no entrega metrados/)).toBeInTheDocument();
    expect(screen.queryByRole("table")).toBeNull();
  });

  it("sin cálculo, pide calcular", () => {
    render(<MetradosView tipologia="aislada" aislada={null} combinada={null} conectada={null} fmt={fmtC} />);
    expect(screen.getByText(/Calcule para ver los metrados/)).toBeInTheDocument();
  });
});
