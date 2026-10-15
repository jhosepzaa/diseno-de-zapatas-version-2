import { describe, expect, it, vi } from "vitest";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import ComparadorAlternativas from "./ComparadorAlternativas";
import { crearFormateador } from "../lib/units";
import { aislada, combinada, conectada, referencia } from "../test/fixtures";

const fmt = crearFormateador(aislada.peticion.units, referencia.respuesta);

type Props = Parameters<typeof ComparadorAlternativas>[0];
const base = (p: Partial<Props>): Props => ({
  tipologia: "aislada", aislada: null, combinada: null, conectada: null, fmt, idsConEscena: [], ...p,
});

const casillas = () => within(document.querySelector(".cmp-lista ul") as HTMLElement).getAllByRole("checkbox");

describe("aislada (respuesta real de /api/design)", () => {
  const props = base({ tipologia: "aislada", aislada: { data: aislada.respuesta, req: aislada.peticion } });

  it("consume el rótulo que entrega el motor sin derivar conformidad", () => {
    render(<ComparadorAlternativas {...props} />);
    expect(screen.queryByText(/Hay filas sin `status_label`/)).toBeNull();
    expect(casillas()).toHaveLength(aislada.respuesta.table.length);
    const filas = document.querySelectorAll(".cmp-lista li");
    aislada.respuesta.table.forEach((r, i) => {
      expect(filas[i].querySelector(".est")).toHaveTextContent(r.status_label!);
      expect(filas[i].querySelector(".badge")).toHaveTextContent(r.status);
    });
  });

  it("sin rótulo conserva el CheckStatus crudo y no inventa CONFORME", () => {
    const data = { ...aislada.respuesta, table: aislada.respuesta.table.map((r) => {
      const fila = { ...r };
      delete fila.status_label;
      return fila;
    }) };
    render(<ComparadorAlternativas {...base({ aislada: { data, req: aislada.peticion } })} />);
    expect(screen.getByText(/Hay filas sin `status_label`/)).toBeInTheDocument();
    expect(screen.queryByText("CONFORME")).toBeNull();
    const estados = [...document.querySelectorAll(".cmp-lista .badge")].map((b) => b.textContent);
    expect(new Set(estados)).toEqual(new Set(data.table.map((r) => r.status)));
  });

  it("muestra los recuentos del motor y sus motivos de descarte literales", () => {
    render(<ComparadorAlternativas {...props} />);
    const s = aislada.respuesta.summary;
    const kpi = (t: string) => screen.getByText(t).nextElementSibling?.textContent;
    expect(kpi("Aceptadas")).toBe(String(s.n_valid));
    expect(kpi("Descartadas")).toBe(String(s.n_discarded));
    for (const g of aislada.respuesta.discarded) expect(screen.getByText(g.reason)).toBeInTheDocument();
  });

  it("compara hasta tres; la cuarta sustituye a la más antigua", async () => {
    const u = userEvent.setup();
    render(<ComparadorAlternativas {...props} />);
    const cb = casillas();
    for (const i of [0, 1, 2, 3]) await u.click(cb[i]);
    const ids = [...document.querySelectorAll(".cmp-tabla thead th .mono")].map((e) => e.textContent);
    expect(ids).toEqual([1, 2, 3].map((i) => aislada.respuesta.table[i].id));
  });

  it("pide la memoria de la alternativa elegida y muestra el error si falla", async () => {
    const u = userEvent.setup();
    const onMemoria = vi.fn().mockRejectedValueOnce(new Error("La alternativa X no está entre las válidas."));
    render(<ComparadorAlternativas {...props} onMemoria={onMemoria} />);
    await u.click(casillas()[5]);
    await u.click(screen.getByRole("button", { name: /Memoria/ }));
    expect(onMemoria).toHaveBeenCalledWith(aislada.respuesta.table[5].id);
    expect(await screen.findByRole("alert")).toHaveTextContent("no está entre las válidas");
  });
});

describe("combinada (respuesta real de /api/design-combined)", () => {
  it("usa el status_label que envía el motor, fila a fila", () => {
    render(<ComparadorAlternativas {...base({ tipologia: "combinada", combinada: { data: combinada.respuesta, req: combinada.peticion } })} />);
    const filas = document.querySelectorAll(".cmp-lista li");
    const comparacion = combinada.respuesta.comparison!;
    expect(filas).toHaveLength(comparacion.length);
    comparacion.slice(0, 5).forEach((r, i) => {
      const rotulo = (r as unknown as { status_label: string }).status_label;
      expect(within(filas[i] as HTMLElement).getByText(rotulo)).toBeInTheDocument();
      expect(within(filas[i] as HTMLElement).getByText(r.status)).toBeInTheDocument();
    });
  });
});

describe("conectada (respuesta real de /api/design-connected, Aragón CR2 P2)", () => {
  const props = base({
    tipologia: "conectada",
    conectada: { data: conectada.respuesta, req: conectada.peticion },
    fmt: crearFormateador(conectada.peticion.units, referencia.respuesta),
  });

  it("separa rótulo, estado crudo, pendientes y estado de lo implementado", async () => {
    const u = userEvent.setup();
    render(<ComparadorAlternativas {...props} />);
    await u.click(casillas()[0]);
    const a = conectada.respuesta.comparison![0];
    const cab = document.querySelector(".cmp-tabla thead th:nth-child(2)") as HTMLElement;
    expect(within(cab).getByText(a.status_label)).toBeInTheDocument();
    expect(within(cab).getByText(a.overall_status)).toBeInTheDocument();
    for (const t of a.open_tbds) expect(within(cab).getByText(t)).toBeInTheDocument();
    const fila = screen.getByText("Lo implementado").closest("tr") as HTMLElement;
    expect(within(fila).getByText(a.implemented_checks_status)).toBeInTheDocument();
  });

  it("muestra las declaraciones de modelación tal como se enviaron y los rechazos por motivo", () => {
    render(<ComparadorAlternativas {...props} />);
    expect(screen.getByText(conectada.peticion.analysis_model)).toBeInTheDocument();
    expect(screen.getByText(conectada.peticion.couple_transfer_mode)).toBeInTheDocument();
    // La petición no declara la rigidez: se dice, no se rellena.
    expect(screen.getByText("Rigidez (E.060 §15.2.6)").nextElementSibling).toHaveTextContent("sin declarar");
    for (const [motivo, n] of Object.entries(conectada.respuesta.rejections_by_reason)) {
      const cab = screen.getByText(motivo).closest(".motivo-cab") as HTMLElement;
      expect(cab).toHaveTextContent(String(n));
    }
  });

  it("la sección de la viga es una ENTRADA y se escribe en la unidad de la petición", () => {
    render(<ComparadorAlternativas {...props} />);
    const b = conectada.peticion.beam;
    expect(screen.getByText(`${b.b_m} × ${b.h_m} ${conectada.peticion.units.length} (dato)`)).toBeInTheDocument();
  });
});

describe("cada tipología conserva sus columnas", () => {
  const columnas = () => [...document.querySelectorAll(".cmp-tabla tbody th")].map((t) => t.textContent ?? "");

  it("aislada B/L, combinada largo/ancho, conectada exterior/interior", async () => {
    const u = userEvent.setup();
    const { unmount } = render(<ComparadorAlternativas {...base({ tipologia: "aislada", aislada: { data: aislada.respuesta, req: aislada.peticion } })} />);
    await u.click(casillas()[0]);
    expect(columnas().some((c) => c.startsWith("B ("))).toBe(true);
    expect(columnas().some((c) => c.startsWith("Exterior"))).toBe(false);
    unmount();

    const r2 = render(<ComparadorAlternativas {...base({ tipologia: "combinada", combinada: { data: combinada.respuesta, req: combinada.peticion } })} />);
    await u.click(casillas()[0]);
    expect(columnas().some((c) => c.startsWith("Largo"))).toBe(true);
    expect(columnas().some((c) => c.startsWith("B ("))).toBe(false);
    r2.unmount();

    render(<ComparadorAlternativas {...base({ tipologia: "conectada", conectada: { data: conectada.respuesta, req: conectada.peticion } })} />);
    await u.click(casillas()[0]);
    expect(columnas().some((c) => c.startsWith("Exterior"))).toBe(true);
    expect(columnas().some((c) => c.startsWith("Largo"))).toBe(false);
  });

  it("la viga no tiene alternativas que comparar", () => {
    render(<ComparadorAlternativas {...base({ tipologia: "viga" })} />);
    expect(screen.getByText("La viga de conexión no genera alternativas.")).toBeInTheDocument();
  });

  it("sin resultado no muestra filas", () => {
    render(<ComparadorAlternativas {...base({ tipologia: "combinada" })} />);
    expect(screen.getByText("Aún no hay alternativas.")).toBeInTheDocument();
  });
});
