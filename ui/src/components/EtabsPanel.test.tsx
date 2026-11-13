import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, within } from "@testing-library/react";
import EtabsPanel from "./EtabsPanel";
import { borradorVacio } from "../lib/proyectoPlanta";
import type { PropuestaElementos } from "../lib/api";

/** Muros entre caras (2026-11-12): la lista dice de qué pieza arranca cada placa y qué tramos salen de un
 * muro partido. Las medidas las decide la planta (`etabs/elementos.py`); aquí solo se presentan. */
const propuesta: PropuestaElementos = {
  elementos: [
    { elemento: { id: "C3", tipo: "columna" }, origen: { barra: "1", seccion: "C25X40", apoyo: "279", al_ras: { dx_m: 0.2, dy_m: 0 } } },
    { elemento: { id: "P1C", tipo: "placa" }, origen: { pier: "P1C", largo_entre_nodos_m: 2.75, caras: { inicio: "P1A", fin: "C3" } } },
    { elemento: { id: "P6A-1", tipo: "placa" }, origen: { pier: "P6A", tramo: "1 de 2", caras: { inicio: null, fin: "C19" } } },
    { elemento: { id: "C18", tipo: "columna" }, origen: {} },
    { elemento: { id: "P8", tipo: "placa_L" }, origen: { pier: "P8" } },
  ],
  superposiciones: [["C18", "P8"]],
  no_importados: [],
  orientacion: "Confirmada.",
  hipotesis: ["Placas entre caras."],
} as PropuestaElementos;

vi.mock("../lib/api", async (original) => ({
  ...(await original<typeof import("../lib/api")>()),
  etabsLeer: vi.fn(async () => ({
    lectura: {}, resumen: { apoyos: 92, empotrados: 92, casos: [], version_etabs: "22.0.0", avisos: [] },
    propuesta: { propuesta: { CM: [], CV: [], SX: [], SY: [] }, motivos: {}, nota: "" },
  })),
  etabsPropuestaElementos: vi.fn(async () => propuesta),
}));

describe("EtabsPanel · placas entre caras", () => {
  it("rotula las caras y los tramos, y solo deja sin marcar lo que aún se superpone", async () => {
    render(<EtabsPanel borrador={borradorVacio()} onCambio={() => undefined} onCerrar={() => undefined} />);
    fireEvent.change(screen.getByLabelText("Ruta del modelo de ETABS"), { target: { value: "D:\\m.EDB" } });
    fireEvent.click(screen.getByRole("button", { name: "Leer modelo" }));
    const lista = await screen.findByLabelText("Elementos propuestos desde ETABS");
    const fila = (id: string) => within(lista).getAllByRole("listitem").find((li) => li.querySelector("b")?.textContent === id)!;
    expect(fila("P1C").textContent).toContain("entre caras: P1A y C3");
    expect(fila("P6A-1").textContent).toContain("tramo 1 de 2 de P6A");
    expect(fila("P6A-1").textContent).toContain("entre caras: C19");
    expect(fila("C3").textContent).not.toContain("entre caras");
    expect(fila("C3").textContent).toContain("al ras del lindero (0.200 m hacia adentro)");
    expect(fila("P1C").textContent).not.toContain("al ras");
    const marcado = (id: string) => (within(fila(id)).getByRole("checkbox") as HTMLInputElement).checked;
    expect([marcado("C3"), marcado("P1C"), marcado("P6A-1")]).toEqual([true, true, true]);
    expect([marcado("C18"), marcado("P8")]).toEqual([false, false]);
    expect(fila("P8").textContent).toContain("se superpone con C18");
  });
});
