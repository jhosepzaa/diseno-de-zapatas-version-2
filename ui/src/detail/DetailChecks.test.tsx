import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import DetailChecks from "./DetailChecks";
import contextFixture from "../../../docs/contratos/c3_c4_ciclo2/aislada_contexto_salida.json";
import beamResult from "../../../docs/contratos/c3_c4_ciclo2/viga_compresion_salida.json";
afterEach(() => vi.unstubAllGlobals());
describe("detalle integrado", () => {
  it("presenta el resultado parcial del motor y conserva su petición al editar y pedir memoria", async () => {
    const win = { document: { title: "", body: { textContent: "" }, open: vi.fn(), write: vi.fn(), close: vi.fn() }, closed: false };
    vi.spyOn(window, "open").mockReturnValue(win as unknown as Window);
    const fetcher = vi.fn().mockResolvedValueOnce(new Response(JSON.stringify(beamResult), { status: 200 })).mockResolvedValueOnce(new Response("<h1>Memoria de la petición original</h1>", { status: 200 }));
    vi.stubGlobal("fetch", fetcher);
    render(<DetailChecks onClose={() => {}} />);
    fireEvent.click(screen.getByRole("button", { name: "C4 · Sección comercial" }));
    fireEvent.click(screen.getByRole("button", { name: "Usar ejemplo sintético" }));
    fireEvent.click(screen.getByRole("button", { name: "Verificar detalle" }));
    await screen.findByRole("region", { name: "Resultado del detalle" });
    expect(screen.getByText(/diseño completo de la viga sigue pendiente/)).toBeVisible();
    const original = fetcher.mock.calls[0][1].body;
    fireEvent.change(screen.getByRole("textbox", { name: "beam.section_id" }), { target: { value: "otra sección" } });
    expect(screen.getByText(/Los datos cambiaron después de esta verificación/)).toBeVisible();
    fireEvent.click(screen.getByRole("button", { name: "Memoria del detalle calculado" }));
    await waitFor(() => expect(fetcher).toHaveBeenCalledTimes(2));
    expect(fetcher.mock.calls[1][1].body).toEqual(original);
    await waitFor(() => expect(win.document.write).toHaveBeenCalledWith("<h1>Memoria de la petición original</h1>"));
  });
  it("propaga errores 422 de datos incompletos sin fabricar resultado", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify({ detail: [{ loc: ["body", "geometry", "support_depth_m"], msg: "Input should be a valid number" }] }), { status: 422 })));
    render(<DetailChecks onClose={() => {}} />);
    fireEvent.click(screen.getByRole("button", { name: "Verificar detalle" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("support_depth_m");
    expect(screen.queryByRole("region", { name: "Resultado del detalle" })).not.toBeInTheDocument();
  });
  it("no selecciona por posición y bloquea contexto de un cálculo anterior", async () => {
    const fetcher = vi.fn().mockResolvedValue(new Response(JSON.stringify(contextFixture), { status: 200 }));
    vi.stubGlobal("fetch", fetcher);
    const { rerender } = render(<DetailChecks source={{ foundation_type: "aislada", design: { id: "anterior" } }} onClose={() => {}} />);
    fireEvent.click(screen.getByRole("button", { name: "C3 · Asociación al diseño" }));
    fireEvent.click(screen.getByRole("button", { name: "Obtener contexto del motor" }));
    const select = await screen.findByRole("combobox", { name: "Alternativa del detalle" });
    expect(select).toHaveValue("");
    expect(screen.getByRole("button", { name: "Copiar geometría y acciones del apoyo" })).toBeDisabled();
    rerender(<DetailChecks source={{ foundation_type: "aislada", design: { id: "nuevo" } }} onClose={() => {}} />);
    expect(screen.getByText(/El proyecto calculado cambió. Obtenga de nuevo el contexto antes/)).toBeVisible();
    fireEvent.click(screen.getByRole("button", { name: "Verificar detalle" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Obtenga de nuevo el contexto");
    expect(fetcher).toHaveBeenCalledTimes(1);
  });
});
