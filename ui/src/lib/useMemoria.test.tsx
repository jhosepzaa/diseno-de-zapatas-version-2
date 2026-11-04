import { describe, expect, it, vi } from "vitest";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import BeamResultsView from "../components/BeamResultsView";
import CombinedResultsView from "../components/CombinedResultsView";
import ConnectedResultsView from "../components/ConnectedResultsView";
import ResultsView from "../components/ResultsView";
import { crearFormateador } from "./units";
import { aislada, combinada, conectada, referencia, viga } from "../test/fixtures";

// El panel de pendientes pide su tabla a la API (`/api/pendientes`): es otra petición, ajena
// al orden «abrir la pestaña, después pedir la memoria» que se prueba aquí.
vi.mock("../components/PendientesNoVerificado", () => ({ default: () => null }));

/**
 * Los botones «Memoria» de las VISTAS de resultados abren la pestaña dentro del clic, antes
 * de esperar al servidor, y piden la alternativa de su tarjeta. Antes llamaban a
 * `open*Report` de `api.ts`, que abría la pestaña después del `fetch`: con el bloqueador de
 * emergentes activo, la combinada, la conectada y la viga no abrían nada y no avisaban.
 * Las respuestas del servidor son de prueba (transporte), no memorias del motor.
 */
function preparar() {
  const orden: string[] = [];
  const win = { closed: false, document: { open: () => {}, write: () => {}, close: () => {} } };
  vi.spyOn(window, "open").mockImplementation(() => { orden.push("open"); return win as unknown as Window; });
  const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation(async () => {
    orden.push("fetch");
    return new Response("<html></html>", { status: 200 });
  });
  const cuerpo = () => JSON.parse(String((fetchMock.mock.calls[0][1] as RequestInit).body));
  return { orden, fetchMock, cuerpo };
}

describe("memoria desde las vistas de resultados", { timeout: 30_000 }, () => {
  it("aislada: abre la pestaña antes del servidor y pide la alternativa mostrada", async () => {
    const { orden, fetchMock, cuerpo } = preparar();
    const fmt = crearFormateador(aislada.peticion.units, referencia.respuesta);
    render(<ResultsView data={aislada.respuesta} request={aislada.peticion} fmt={fmt} />);
    const id = aislada.respuesta.top[0].id;
    await userEvent.click(screen.getByRole("button", { name: `Generar memoria de ${id}` }));
    expect(orden).toEqual(["open", "fetch"]);
    expect(fetchMock.mock.calls[0][0]).toBe("/api/report");
    expect(cuerpo().alternative_id).toBe(id);
  });

  it("combinada: cada tarjeta pide SU alternativa, con la pestaña abierta antes", async () => {
    const { orden, fetchMock, cuerpo } = preparar();
    const fmt = crearFormateador(combinada.peticion.units, referencia.respuesta);
    render(<CombinedResultsView data={combinada.respuesta} request={combinada.peticion} fmt={fmt} />);
    const segunda = combinada.respuesta.top[1].id;
    const tarjeta = [...document.querySelectorAll(".combo-card")].find((c) => c.textContent?.includes(segunda)) as HTMLElement;
    await userEvent.click(within(tarjeta).getByRole("button", { name: "Memoria" }));
    expect(orden).toEqual(["open", "fetch"]);
    expect(fetchMock.mock.calls[0][0]).toBe("/api/report-combined");
    expect(cuerpo().alternative_id).toBe(segunda);
  });

  it("conectada: la memoria completa no envía alternativa; el motor elige y lo dice", async () => {
    const { orden, fetchMock, cuerpo } = preparar();
    const fmt = crearFormateador(conectada.peticion.units, referencia.respuesta);
    render(<ConnectedResultsView data={conectada.respuesta} request={conectada.peticion} fmt={fmt} />);
    await userEvent.click(screen.getByRole("button", { name: "Abrir memoria completa" }));
    expect(orden).toEqual(["open", "fetch"]);
    expect(fetchMock.mock.calls[0][0]).toBe("/api/report-connected");
    expect(cuerpo().alternative_id).toBeNull();
  });

  it("conectada: el botón de una fila pide la alternativa de esa fila", async () => {
    const { orden, cuerpo } = preparar();
    const fmt = crearFormateador(conectada.peticion.units, referencia.respuesta);
    render(<ConnectedResultsView data={conectada.respuesta} request={conectada.peticion} fmt={fmt} />);
    const fila = screen.getAllByRole("button", { name: "Memoria" })[0].closest("tr") as HTMLElement;
    const id = fila.textContent!.match(/CONN-\d{3}/)![0];
    await userEvent.click(within(fila).getByRole("button", { name: "Memoria" }));
    expect(orden).toEqual(["open", "fetch"]);
    expect(cuerpo().alternative_id).toBe(id);
  });

  it("viga: abre la pestaña antes del servidor y no envía alternative_id", async () => {
    const { orden, fetchMock, cuerpo } = preparar();
    const fmt = crearFormateador(viga.peticion.units, referencia.respuesta);
    render(<BeamResultsView data={viga.respuesta} request={viga.peticion} fmt={fmt} />);
    await userEvent.click(screen.getByRole("button", { name: "Abrir memoria de cálculo imprimible" }));
    expect(orden).toEqual(["open", "fetch"]);
    expect(fetchMock.mock.calls[0][0]).toBe("/api/report-beam");
    expect(cuerpo()).not.toHaveProperty("alternative_id");
  });

  it("si el navegador bloquea la pestaña, la vista lo dice y no llama al servidor", async () => {
    vi.spyOn(window, "open").mockReturnValue(null);
    const fetchMock = vi.spyOn(globalThis, "fetch");
    const fmt = crearFormateador(combinada.peticion.units, referencia.respuesta);
    render(<CombinedResultsView data={combinada.respuesta} request={combinada.peticion} fmt={fmt} />);
    await userEvent.click(screen.getAllByRole("button", { name: "Memoria" })[0]);
    expect(await screen.findByRole("alert")).toHaveTextContent(/bloqueó la pestaña/);
    expect(fetchMock).not.toHaveBeenCalled();
  });
});
