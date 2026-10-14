import { describe, expect, it, vi } from "vitest";
import { render, screen, within } from "@testing-library/react";
import Inicio from "./Inicio";
import { catalogo, viga } from "../test/fixtures";
import { anotarCalculo, anotarPeticion, leerRecientes, resumenViga } from "../lib/recientes";

type Props = Parameters<typeof Inicio>[0];
const estado = { nombre: "x", ejemplo: true, conResultado: false };
const props = (p: Partial<Props> = {}): Props => ({
  salud: { estado: "ok", version: "0.5.0" },
  catalogo: catalogo.respuesta,
  errorCatalogo: null,
  recientes: [],
  actual: { aislada: estado, combinada: estado, conectada: estado, viga: estado },
  onDisenar: vi.fn(),
  onCargarEjemplo: vi.fn(),
  onAbrirReciente: vi.fn(),
  onQuitarReciente: vi.fn(),
  onAbrirArchivo: vi.fn(),
  aviso: null,
  abriendo: null,
  esEjemplo: () => false,
  ...p,
});

describe("inicio con el catálogo real de /api/typologies", () => {
  it("una tarjeta por tipología del catálogo, con su base normativa y sus pendientes tal cual", () => {
    render(<Inicio {...props()} />);
    for (const t of catalogo.respuesta.typologies) {
      const tarjeta = document.querySelector(`.tt-${t.id}`) as HTMLElement;
      expect(tarjeta).not.toBeNull();
      for (const n of t.normative_basis) expect(within(tarjeta).getByText(n)).toBeInTheDocument();
      for (const tbd of t.open_tbds) expect(within(tarjeta).getByText(tbd)).toBeInTheDocument();
      expect(within(tarjeta).getByText(t.acceptance_rule)).toBeInTheDocument();
    }
  });

  it("la viga no se presenta como tipología del catálogo", () => {
    render(<Inicio {...props()} />);
    // Las tarjetas de tipología son `article.tt`; la viga va aparte, como módulo auxiliar.
    expect([...document.querySelectorAll("article.tt")].map((a) => a.className)).toEqual(
      catalogo.respuesta.typologies.map((t) => `tt tt-${t.id}`));
    expect(document.querySelector("article.tt-viga")).toBeNull();
    expect(screen.getByText(/Verificación de la sección de una viga de conexión/)).toBeInTheDocument();
  });

  it("sin motor lo dice y no inventa el catálogo", () => {
    render(<Inicio {...props({ salud: { estado: "error", detalle: "Failed to fetch" }, catalogo: null, errorCatalogo: "Failed to fetch" })} />);
    expect(screen.getByText("No hay conexión con el motor de cálculo")).toBeInTheDocument();
    expect(screen.queryByText("Según el motor")).toBeNull();
  });
});

describe("recientes", () => {
  it("marca «desactualizado» cuando la petición cambió tras el cálculo, y «datos de ejemplo»", () => {
    anotarCalculo("viga", viga.peticion, resumenViga(viga.respuesta));
    const modificada = { ...viga.peticion, Vu_kN: 1 };
    anotarPeticion("viga", modificada);
    render(<Inicio {...props({ recientes: leerRecientes(), esEjemplo: () => true })} />);
    const fila = document.querySelector(".rec") as HTMLElement;
    expect(within(fila).getByText("desactualizado")).toBeInTheDocument();
    expect(within(fila).getByText("Datos de ejemplo")).toBeInTheDocument();
    expect(within(fila).getByText(viga.respuesta.status)).toBeInTheDocument();
  });
});
