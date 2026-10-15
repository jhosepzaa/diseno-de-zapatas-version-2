import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import ExploradorTraza from "./ExploradorTraza";
import { aislada, conectada, viga } from "../test/fixtures";

const bloques = () => document.querySelectorAll(".explorador .eq");

describe("explorador de traza con trazas reales del motor", () => {
  const traza = aislada.respuesta.top[0].trace;

  it("los recuentos por estado son los de la traza", () => {
    render(<ExploradorTraza fuente={{ titulo: "t", entradas: traza }} sinTraza="" />);
    const cuenta: Record<string, number> = {};
    for (const e of traza) cuenta[e.status] = (cuenta[e.status] ?? 0) + 1;
    for (const [estado, n] of Object.entries(cuenta)) {
      expect(screen.getByRole("button", { name: `${estado} ${n}` })).toBeInTheDocument();
    }
    expect(bloques()).toHaveLength(traza.length);
  });

  it("filtrar por estado deja solo esas entradas", async () => {
    const u = userEvent.setup();
    render(<ExploradorTraza fuente={{ titulo: "t", entradas: traza }} sinTraza="" />);
    const nv = traza.filter((e) => e.status === "NO VERIFICADO");
    await u.click(screen.getByRole("button", { name: `NO VERIFICADO ${nv.length}` }));
    expect(bloques()).toHaveLength(nv.length);
    bloques().forEach((b) => expect(b.className).toContain("VERIFICADO"));
  });

  it("la búsqueda encuentra por artículo citado", async () => {
    const u = userEvent.setup();
    render(<ExploradorTraza fuente={{ titulo: "t", entradas: traza }} sinTraza="" />);
    const ref = traza.find((e) => e.code_reference)!.code_reference;
    await u.type(screen.getByRole("searchbox"), ref);
    const esperadas = traza.filter((e) =>
      [e.id, e.description, e.code_name, e.code_reference, e.equation_symbolic, e.governing_combo ?? "", e.open_tbd ?? ""]
        .join(" ").toLowerCase().includes(ref.toLowerCase()));
    expect(bloques()).toHaveLength(esperadas.length);
  });

  it("conectada: «solo con pendiente» deja las entradas con open_tbd y las muestra", async () => {
    const u = userEvent.setup();
    const t = conectada.respuesta.trace;
    const conTbd = t.filter((e) => e.open_tbd);
    expect(conTbd.length).toBeGreaterThan(0);
    render(<ExploradorTraza fuente={{ titulo: "t", entradas: t }} sinTraza="" />);
    expect(screen.getByText(/identifica un pendiente documentado/)).toBeInTheDocument();
    expect(screen.queryByText(/es un hueco del motor o de la norma/)).toBeNull();
    await u.click(screen.getByLabelText(/Solo con pendiente abierto/));
    expect(bloques()).toHaveLength(conTbd.length);
    for (const e of conTbd) expect(screen.getAllByText(e.open_tbd!).length).toBeGreaterThan(0);
  });

  it("sin traza explica por qué, con el texto que le pasan", () => {
    render(<ExploradorTraza fuente={null} sinTraza="El contrato de /api/design-combined no entrega la traza." />);
    expect(screen.getByText("El contrato de /api/design-combined no entrega la traza.")).toBeInTheDocument();
  });

  it("cambiar de conectada a viga reinicia un filtro de pendiente que ya no se ofrece", async () => {
    const u = userEvent.setup();
    const vista = render(<ExploradorTraza fuente={{ titulo: "conectada", entradas: conectada.respuesta.trace }} sinTraza="" />);
    await u.click(screen.getByLabelText(/Solo con pendiente abierto/));
    expect(bloques()).toHaveLength(conectada.respuesta.trace.filter((e) => e.open_tbd).length);
    vista.rerender(<ExploradorTraza fuente={{ titulo: "viga", entradas: viga.respuesta.trace }} sinTraza="" />);
    expect(bloques()).toHaveLength(viga.respuesta.trace.length);
    expect(screen.queryByText("Ninguna entrada coincide con los filtros.")).toBeNull();
  });
});
