import { describe, expect, it, vi, afterEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import CargasPorTipo, { CASOS_POR_TIPO, casosPorTipo } from "./CargasPorTipo";
import { modoDeCargas } from "./LoadCasesEditor";
import type { LoadCaseInput } from "../lib/api";

/**
 * Cargas por tipo (2026-10-23): la interfaz recoge CM, CV, SX y SY y muestra las
 * combinaciones que devuelve el MOTOR. No forma ninguna: lo comprueba que la lista venga
 * del servidor, tal cual.
 */

const respuestaMotor = {
  combination_set: "E060_E030",
  definitions: [
    { name: "S1", type: "SERVICIO", factors: { CM: 1, CV: 1 }, description: "Servicio: CM + CV (E.060 §15.2.2)." },
    { name: "U1", type: "FACTORIZADA", factors: { CM: 1.4, CV: 1.7 }, description: "E.060 §9.2.1, ec. 9-1: 1,4 CM + 1,7 CV." },
  ],
  note: "Nota del motor.",
};

afterEach(() => vi.unstubAllGlobals());

function Envoltorio({ inicial, alCambiar }: { inicial: LoadCaseInput[][]; alCambiar: (c: LoadCaseInput[][]) => void }) {
  const [casos, setCasos] = useState(inicial);
  return (
    <CargasPorTipo etiquetas={["C1", "C2"]} casos={casos}
      onChange={(c) => { setCasos(c); alCambiar(c); }} unidadFuerza="kN" unidadMomento="kN·m" />
  );
}

describe("CargasPorTipo", () => {
  it("los cuatro casos tienen tipo y nivel fijos: el sismo, a nivel de resistencia", () => {
    expect(casosPorTipo().map((c) => [c.name, c.kind, c.level])).toEqual([
      ["CM", "CM", null], ["CV", "CV", null], ["SX", "CS", "RESISTENCIA"], ["SY", "CS", "RESISTENCIA"],
    ]);
    expect(CASOS_POR_TIPO).toHaveLength(4);
  });

  it("la lista de combinaciones es la que devuelve el motor", async () => {
    const f = vi.fn(async (_url: string, _init?: RequestInit) => new Response(JSON.stringify(respuestaMotor), { status: 200 }));
    vi.stubGlobal("fetch", f);
    render(<Envoltorio inicial={[casosPorTipo(), casosPorTipo()]} alCambiar={() => {}} />);
    await waitFor(() => expect(screen.getByText(/Combinaciones que formará el programa \(2\)/)).toBeTruthy());
    expect(f.mock.calls[0][0]).toBe("/api/load-combinations/standard");
    expect(JSON.parse(String(f.mock.calls[0][1]?.body)).cases.map((c: { name: string }) => c.name))
      .toEqual(["CM", "CV", "SX", "SY"]);
    expect(screen.getByText("E.060 §9.2.1, ec. 9-1: 1,4 CM + 1,7 CV.", { exact: false })).toBeTruthy();
  });

  it("escribe el valor en el caso y la columna correctos", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => new Response(JSON.stringify(respuestaMotor), { status: 200 })));
    const alCambiar = vi.fn();
    render(<Envoltorio inicial={[casosPorTipo(), casosPorTipo()]} alCambiar={alCambiar} />);
    const campo = screen.getByLabelText("C2 SX Mx");
    await userEvent.clear(campo);
    await userEvent.type(campo, "150");
    const ultimo = alCambiar.mock.calls[alCambiar.mock.calls.length - 1][0] as LoadCaseInput[][];
    expect(ultimo[1].find((c) => c.name === "SX")!.Mx_kNm).toBe(150);
    expect(ultimo[0].find((c) => c.name === "SX")!.Mx_kNm).toBe(0);
  });

  it("la cortante del sismo solo se pide al activar la estabilidad, y al desactivarla vuelve a cero", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => new Response(JSON.stringify(respuestaMotor), { status: 200 })));
    const alCambiar = vi.fn();
    render(<Envoltorio inicial={[casosPorTipo(), casosPorTipo()]} alCambiar={alCambiar} />);
    expect(screen.queryByLabelText("C1 SX Hx")).toBeNull();
    await userEvent.click(screen.getByLabelText(/Verificar deslizamiento y volteo/));
    expect(screen.getByLabelText("C1 SX Hx")).toBeTruthy();
    expect(screen.queryByLabelText("C1 CM Hx")).toBeNull();
    await userEvent.type(screen.getByLabelText("C1 SX Hx"), "25");
    await userEvent.click(screen.getByLabelText(/Verificar deslizamiento y volteo/));
    const ultimo = alCambiar.mock.calls[alCambiar.mock.calls.length - 1][0] as LoadCaseInput[][];
    expect(ultimo.flat().every((c) => c.Hx_kN === 0 && c.Hy_kN === 0)).toBe(true);
    expect(screen.queryByLabelText("C1 SX Hx")).toBeNull();
  });
});

describe("modoDeCargas: el modo se lee de la petición", () => {
  it("combination_set → tipos; definiciones o casos → casos; nada → directo", () => {
    expect(modoDeCargas({ combination_set: "E060_E030", load_cases: [] })).toBe("tipos");
    expect(modoDeCargas({ combination_definitions: [], load_cases: [] })).toBe("casos");
    expect(modoDeCargas({ load_cases: [] })).toBe("casos");
    expect(modoDeCargas({})).toBe("directo");
  });

  it("con la estabilidad activa pide μ y cohesión ahí mismo, sobre el mismo campo del suelo", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => new Response(JSON.stringify(respuestaMotor), { status: 200 })));
    const onSuelo = vi.fn();
    render(
      <CargasPorTipo etiquetas={["C1"]} casos={[casosPorTipo()]} onChange={() => {}}
        unidadFuerza="kN" unidadMomento="kN·m"
        suelo={{ mu_friction_soil_concrete: null, cohesion_kPa: null }} onSuelo={onSuelo} unidadPresion="kPa" />,
    );
    expect(screen.queryByLabelText("μ suelo-concreto (estudio de suelos)")).toBeNull();
    await userEvent.click(screen.getByLabelText(/Verificar deslizamiento y volteo/));
    const mu = screen.getByLabelText("μ suelo-concreto (estudio de suelos)");
    expect(mu.getAttribute("aria-invalid")).toBe("true");
    await userEvent.type(mu, "5");
    expect(onSuelo).toHaveBeenLastCalledWith({ mu_friction_soil_concrete: 5 });
    await userEvent.type(screen.getByLabelText("Cohesión, si la hay (kPa)"), "8");
    expect(onSuelo).toHaveBeenLastCalledWith({ cohesion_kPa: 8 });
  });
});
