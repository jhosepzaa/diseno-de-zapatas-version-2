import { useRef } from "react";
import { describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import IndiceSecciones from "./IndiceSecciones";

/**
 * Formulario mínimo con la MISMA estructura que usan los paneles de entrada
 * (`.panel > h2` y avisos `.note.warn` / `.note.fail`). No contiene datos de ingeniería.
 */
function Formulario({ listo, conAviso, onAvisos }: { listo: boolean; conAviso: boolean; onAvisos?: (n: number) => void }) {
  const ref = useRef<HTMLDivElement>(null);
  return (
    <>
      <IndiceSecciones raiz={ref} listo={listo} onAvisos={onAvisos} />
      <div ref={ref}>
        <div className="panel"><h2>Columnas</h2></div>
        <div className="panel">
          <h2>Recubrimiento de la cara superior</h2>
          {conAviso && <div className="note warn">Falta declarar</div>}
        </div>
        <div className="panel"><h2>Búsqueda</h2><div className="note info">informativo</div></div>
      </div>
    </>
  );
}

instalarApisDelNavegador();
function instalarApisDelNavegador() {
  // jsdom no implementa estas APIs del navegador.
  globalThis.IntersectionObserver ??= class {
    observe() {}
    disconnect() {}
    unobserve() {}
    takeRecords() { return []; }
    root = null; rootMargin = ""; thresholds = [];
  } as unknown as typeof IntersectionObserver;
  Element.prototype.scrollIntoView ??= function () {};
}

describe("índice de secciones", () => {
  it("lista las secciones del formulario en su orden", async () => {
    render(<Formulario listo conAviso={false} />);
    await waitFor(() =>
      expect(screen.getAllByRole("button").map((b) => b.textContent)).toEqual([
        "Columnas", "Recubrimiento de la cara superior", "Búsqueda",
      ]));
    expect(screen.getByRole("status")).toHaveTextContent("Datos suficientes para calcular");
  });

  it("marca solo la sección cuyo panel muestra un aviso y lo cuenta", async () => {
    const onAvisos = vi.fn();
    render(<Formulario listo={false} conAviso onAvisos={onAvisos} />);
    const boton = await screen.findByRole("button", { name: "Recubrimiento de la cara superior" });
    expect(boton.className).toContain("warn");
    expect(screen.getByRole("button", { name: "Búsqueda" }).className).not.toContain("warn");
    expect(screen.getByRole("status")).toHaveTextContent("Faltan datos obligatorios");
    expect(screen.getByRole("status")).toHaveTextContent("«Recubrimiento de la cara superior»");
    await waitFor(() => expect(onAvisos).toHaveBeenLastCalledWith(1));
  });

  it("se actualiza cuando el aviso desaparece", async () => {
    const { rerender } = render(<Formulario listo={false} conAviso />);
    await screen.findByRole("button", { name: "Recubrimiento de la cara superior" });
    rerender(<Formulario listo conAviso={false} />);
    await waitFor(() =>
      expect(screen.getByRole("button", { name: "Recubrimiento de la cara superior" }).className).not.toContain("warn"));
  });
});
