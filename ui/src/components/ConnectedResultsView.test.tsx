import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import ConnectedResultsView from "./ConnectedResultsView";
import { conectada, referencia } from "../test/fixtures";
import { crearFormateador } from "../lib/units";

vi.mock("./ConnectedScene3D", () => ({ default: () => null }));
vi.mock("./ConnectedSystemDiagram", () => ({ default: () => null }));

describe("pendientes de la conectada con respuesta real del motor", () => {
  it("conserva TBD-C1 y su norma sin afirmar que carece de criterio normativo", () => {
    render(<ConnectedResultsView data={conectada.respuesta} request={conectada.peticion}
      fmt={crearFormateador(conectada.peticion.units, referencia.respuesta)} />);
    const rigidez = conectada.respuesta.open_tbds.find((t) => t.id === "TBD-C1")!;
    expect(rigidez).toBeDefined();
    expect(screen.getByText(rigidez.description)).toBeInTheDocument();
    expect(screen.getByText(/puede requerir una declaración del proyectista/)).toBeInTheDocument();
    expect(screen.queryByText(/No existe criterio normativo que aplicar/)).toBeNull();
    expect(screen.queryByText(/No se cierran aportando más/)).toBeNull();
    expect(screen.getByText("Este resultado no se puede presentar como conforme")).toBeInTheDocument();
  });
});
