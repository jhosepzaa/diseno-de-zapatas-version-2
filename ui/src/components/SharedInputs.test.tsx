import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { SoilPanel } from "./SharedInputs";
import type { SoilInput, UnitsInput } from "../lib/api";

/** 2026-10-27: textos del panel de suelo pedidos por el proyectista. */
const unidades: UnitsInput = { force: "kN", moment: "kN·m", pressure: "kPa", strength: "MPa", length: "m", unit_weight: "kN/m³" };
const suelo = (cambios: Partial<SoilInput> = {}): SoilInput => ({
  qadm_kPa: 150, pressure_basis: "BRUTA", gamma_kNm3: 18, Df_m: 1.2,
  mu_friction_soil_concrete: null, cohesion_kPa: null, FS_sliding_required: null, FS_overturning_required: null,
  use_effective_area_e050_art28: false, qadm_declared_for_effective_area: false,
  allow_temporary_increase_30pct: false, allow_seismic_reduction_80pct: false, founded_on_rock: false,
  source_notes: "", ...cambios,
});

describe("panel de suelo", () => {
  it("al marcar roca dice que deja de exigirse Df ≥ 0,80 m, y sin marcarla no lo dice", () => {
    const { rerender } = render(<SoilPanel soil={suelo()} units={unidades} onChange={() => {}} />);
    expect(screen.queryByText("Se deja de exigir la profundidad mínima Df ≥ 0,80 m.")).toBeNull();
    rerender(<SoilPanel soil={suelo({ founded_on_rock: true })} units={unidades} onChange={() => {}} />);
    expect(screen.getByText("Se deja de exigir la profundidad mínima Df ≥ 0,80 m.")).toBeTruthy();
  });

  it("describe la presión bruta y la neta según la que está elegida", () => {
    const { rerender } = render(<SoilPanel soil={suelo()} units={unidades} onChange={() => {}} />);
    expect(screen.getByText(/Bruta: presión total que llega al suelo/)).toBeTruthy();
    rerender(<SoilPanel soil={suelo({ pressure_basis: "NETA" })} units={unidades} onChange={() => {}} />);
    expect(screen.getByText(/Neta: presión que se agrega al suelo/)).toBeTruthy();
    expect(screen.getByText(/le resta γ·Df/)).toBeTruthy();
  });
});
