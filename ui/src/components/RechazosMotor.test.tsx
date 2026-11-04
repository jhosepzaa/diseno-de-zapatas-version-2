import { describe, expect, it } from "vitest";
import { render, screen, within } from "@testing-library/react";
import { RechazosMotor } from "./ProyectoCimentaciones";
import type { RechazosDelMotor } from "../lib/api";

/** F11-4: la pantalla presenta los rechazos del motor tal cual llegan; no recuenta ni reordena. */
const base: RechazosDelMotor = {
  evaluadas: 3240,
  titular: "Ninguna terna aceptada. Diagnóstico: C1 no declara gancho en dirección Y.",
  motivos: [
    { motivo: "NO_CUMPLE", cuenta: 2160, causa_principal: null, ejemplo: "qmax > qadm en «S2 +SY»", referencias: [] },
    { motivo: "GEOMETRIA_IMPOSIBLE", cuenta: 1080, causa_principal: null, ejemplo: "", referencias: [] },
  ],
  varias_causas_por_geometria: false,
  busqueda_automatica: true,
  nota_busqueda: "Rangos estimados por el programa.",
};

describe("RechazosMotor", () => {
  it("muestra el titular, cada motivo con su recuento y su ejemplo, en el orden recibido", () => {
    render(<RechazosMotor r={base} />);
    const caja = screen.getByLabelText("Rechazos del motor");
    expect(within(caja).getByRole("heading").textContent).toBe("Por qué el motor no aceptó ninguna de las 3240 geometrías");
    expect(caja.textContent).toContain(base.titular);
    const items = within(caja).getAllByRole("listitem").map((li) => li.textContent);
    expect(items[0]).toContain("NO_CUMPLE");
    expect(items[0]).toContain("2160");
    // El ejemplo del motor puede ser largo (la aislada trae su traza entera): va plegado.
    const ejemplo = within(caja).getAllByRole("listitem")[0].querySelector("details");
    expect(ejemplo?.open).toBe(false);
    expect(ejemplo?.textContent).toBe("Ejemploqmax > qadm en «S2 +SY»");
    expect(items[1]).toContain("GEOMETRIA_IMPOSIBLE");
    expect(items[1]).not.toContain("Ejemplo");
    expect(caja.textContent).toContain("Los rangos de la búsqueda los estimó el programa");
    expect(caja.textContent).not.toContain("los recuentos no se suman");
  });

  it("en la combinada avisa que los recuentos no se suman y da la causa principal", () => {
    render(<RechazosMotor r={{
      ...base, titular: "", busqueda_automatica: false, varias_causas_por_geometria: true,
      motivos: [{ motivo: "Presión — qmax > qadm", cuenta: 4, causa_principal: 2, ejemplo: "", referencias: ["E.060 §15.2.3"] }],
    }} />);
    const caja = screen.getByLabelText("Rechazos del motor");
    expect(caja.textContent).toContain("causa principal en 2");
    expect(caja.textContent).toContain("E.060 §15.2.3");
    expect(caja.textContent).toContain("los recuentos no se suman");
    expect(caja.textContent).not.toContain("estimó el programa");
  });

  it("con más de cinco motivos, los cinco primeros a la vista y el resto plegado, sin perder ninguno", () => {
    const motivos = Array.from({ length: 7 }, (_, i) => (
      { motivo: `M${i + 1}`, cuenta: 10 - i, causa_principal: null, ejemplo: "", referencias: [] }));
    render(<RechazosMotor r={{ ...base, motivos }} />);
    const caja = screen.getByLabelText("Rechazos del motor");
    const otros = caja.querySelector("details.otros-motivos") as HTMLDetailsElement;
    expect(otros.open).toBe(false);
    expect(otros.querySelector("summary")?.textContent).toBe("Otros 2 motivos, menos frecuentes");
    expect([...otros.querySelectorAll("li b")].map((b) => b.textContent)).toEqual(["M6", "M7"]);
    expect(within(caja).getAllByRole("listitem")).toHaveLength(7);
  });
});
