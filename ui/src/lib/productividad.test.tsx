import { describe, expect, it, vi } from "vitest";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import DocumentacionEnlaces from "../components/DocumentacionEnlaces";
import LoadCasesEditor from "../components/LoadCasesEditor";
import type { CombinationDefinitionInput, LoadCaseInput } from "./api";
import {
  colisiones, identidadesDe, incorporar, obtenerDocumentacion, obtenerPlantillas, previsualizarPropuesta, urlDocumento,
} from "./productividad";
import catalogoPlantillas from "../test/fixtures/ciclo1/catalogo_plantillas.json";
import catalogoDocs from "../test/fixtures/ciclo1/catalogo_documentacion.json";
import sismoResistencia from "../test/fixtures/ciclo1/sismo_resistencia.json";
import errorNivel from "../test/fixtures/ciclo1/error_nivel.json";

/**
 * Cliente y pantallas del contrato de productividad v1. Las respuestas son las CAPTURAS de
 * Codex contra Uvicorn real (`src/test/fixtures/ciclo1/`), no inventadas: la interfaz no
 * calcula factores y aquí se comprueba que los copia tal cual.
 */
const json = (cuerpo: unknown, status = 200) =>
  new Response(JSON.stringify(cuerpo), { status, headers: { "Content-Type": "application/json" } });

function caso(name: string, kind: string, level: string | null = null): LoadCaseInput {
  return { name, kind, level, P_kN: 1, Mx_kNm: 0, My_kNm: 0, Hx_kN: 0, Hy_kN: 0 };
}
// Las identidades de la captura de Codex: D (CM), L (CV), EX (CS a nivel de resistencia).
const CASOS = [[caso("D", "CM"), caso("L", "CV"), caso("EX", "CS", "RESISTENCIA")]];
const PREVIAS: CombinationDefinitionInput[] = [{ name: "S1", type: "SERVICIO", factors: { D: 1, L: 1 }, description: "Servicio" }];

describe("lib/productividad", () => {
  it("un servidor sin la ruta (404) da «no disponible», no un error", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response("Not Found", { status: 404 }));
    expect(await obtenerPlantillas()).toBeNull();
    expect(await obtenerDocumentacion()).toBeNull();
  });

  it("la vista previa envía la petición tal cual y devuelve la respuesta del servidor", async () => {
    const f = vi.spyOn(globalThis, "fetch").mockResolvedValue(json(sismoResistencia.response));
    const r = await previsualizarPropuesta(sismoResistencia.request as never);
    expect(f.mock.calls[0][0]).toBe("/api/load-templates/preview");
    expect(JSON.parse(String((f.mock.calls[0][1] as RequestInit).body))).toEqual(sismoResistencia.request);
    expect(r.definitions).toEqual(sismoResistencia.response.definitions);
  });

  it("un 422 de vinculación conserva el mensaje y el campo del servidor", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(json(errorNivel.response, 422));
    await expect(previsualizarPropuesta(errorNivel.request as never)).rejects.toMatchObject({
      message: expect.stringContaining("EX requiere nivel RESISTENCIA"),
      info: { estado: 422, campos: [{ ruta: "bindings.CS", mensaje: expect.any(String) }] },
    });
  });

  it("las identidades exigen la misma estructura en todas las columnas", () => {
    expect(identidadesDe(CASOS)).toEqual({
      identidades: [{ name: "D", kind: "CM" }, { name: "L", kind: "CV" }, { name: "EX", kind: "CS", level: "RESISTENCIA" }],
      problema: null,
    });
    const distintas = [CASOS[0], [caso("D", "CM"), caso("L", "CV")]];
    expect(identidadesDe(distintas).problema).toMatch(/columna 2/);
  });

  it("colisiones e incorporación: se conservan las previas y no se pisa ningún nombre", () => {
    const nuevas = sismoResistencia.response.definitions as CombinationDefinitionInput[];
    expect(colisiones(nuevas, PREVIAS)).toEqual([]);
    expect(colisiones(nuevas, [...PREVIAS, { ...nuevas[0] }])).toEqual([nuevas[0].name]);
    expect(incorporar(PREVIAS, nuevas)).toEqual([...PREVIAS, ...nuevas]);
  });

  it("solo se abren URL de la propia API de documentación", () => {
    for (const d of catalogoDocs.documents) expect(urlDocumento(d)).toBe(d.url);
    expect(urlDocumento({ ...catalogoDocs.documents[0], url: "https://otro.sitio/x" })).toBeNull();
    expect(urlDocumento({ ...catalogoDocs.documents[0], url: "/api/documentation/../../secreto" })).toBeNull();
  });
});

describe("propuesta de combinaciones en el editor de casos", () => {
  function servidor(preview: Response | (() => Response)) {
    return vi.spyOn(globalThis, "fetch").mockImplementation(async (url) => {
      if (String(url).endsWith("/load-templates")) return json(catalogoPlantillas);
      return typeof preview === "function" ? preview() : preview.clone();
    });
  }
  async function hastaLaVistaPrevia(onChange = vi.fn(), previas = PREVIAS) {
    render(<LoadCasesEditor etiquetas={["C1"]} casos={CASOS} definiciones={previas} onChange={onChange} unidadFuerza="kN" unidadMomento="kN·m" />);
    await userEvent.click(screen.getByRole("button", { name: /Proponer combinaciones/ }));
    const panel = await screen.findByRole("region", { name: "Propuesta de combinaciones" });
    await userEvent.selectOptions(within(panel).getByLabelText("Ecuación"), "e060-9-4");
    // Nada preseleccionado: el usuario vincula.
    for (const c of within(panel).queryAllByRole("radio")) expect(c).not.toBeChecked();
    for (const c of within(panel).queryAllByRole("checkbox", { name: /^(D|L)$/ })) expect(c).not.toBeChecked();
    await userEvent.click(within(panel).getByRole("checkbox", { name: "D" }));
    await userEvent.click(within(panel).getByRole("checkbox", { name: "L" }));
    await userEvent.click(within(panel).getByRole("radio", { name: /EX/ }));
    await userEvent.type(within(panel).getByLabelText("Prefijo de los nombres"), "U-X");
    await userEvent.click(within(panel).getByRole("button", { name: "Ver propuesta del motor" }));
    await within(panel).findByLabelText("Definiciones propuestas");
    return { panel, onChange };
  }

  it("muestra los dos signos con los factores del servidor y cancelar no cambia el proyecto", async () => {
    const f = servidor(json(sismoResistencia.response));
    const { panel, onChange } = await hastaLaVistaPrevia();
    const cuerpo = JSON.parse(String((f.mock.calls[1][1] as RequestInit).body));
    expect(cuerpo).toEqual(sismoResistencia.request);
    expect(within(panel).getByLabelText("Nombre de la propuesta 1")).toHaveValue("U-X / 9-4 +");
    expect(within(panel).getByLabelText("Nombre de la propuesta 2")).toHaveValue("U-X / 9-4 −");
    expect(within(panel).getByLabelText("Factor de EX en U-X / 9-4 −")).toHaveValue(-1);
    const cancelar = within(panel).getAllByRole("button", { name: "Cancelar" });
    await userEvent.click(cancelar[cancelar.length - 1]);
    expect(onChange).not.toHaveBeenCalled();
    expect(screen.queryByRole("region", { name: "Propuesta de combinaciones" })).toBeNull();
  });

  it("se presenta como propuesta revisable, nunca como validación normativa ni conjunto completo", async () => {
    servidor(json(sismoResistencia.response));
    const { panel, onChange } = await hastaLaVistaPrevia();
    expect(within(panel).getByText("Propuesta editable, no conjunto de diseño")).toBeInTheDocument();
    // La advertencia del servidor (complete_design_set = false) llega literal al usuario.
    expect(within(panel).getAllByText(/No es un conjunto completo de diseño/).length).toBeGreaterThan(0);
    expect(within(panel).queryByText(/conforme|cumple la norma|verificad/i)).toBeNull();
    // Ver la propuesta no la incorpora: el proyecto no cambia hasta confirmar y añadir.
    expect(onChange).not.toHaveBeenCalled();
  });

  it("solo añade tras confirmar, en UNA actualización y conservando las previas", async () => {
    servidor(json(sismoResistencia.response));
    const { panel, onChange } = await hastaLaVistaPrevia();
    const anadir = within(panel).getByRole("button", { name: "Añadir 2 definiciones" });
    expect(anadir).toBeDisabled();
    await userEvent.click(within(panel).getByRole("checkbox", { name: /He revisado/ }));
    await userEvent.click(anadir);
    expect(onChange).toHaveBeenCalledTimes(1);
    const [casos, defs] = onChange.mock.calls[0];
    expect(casos).toBe(CASOS);
    expect(defs).toEqual([...PREVIAS, ...sismoResistencia.response.definitions]);
  });

  it("una colisión de nombre impide añadir hasta corregirla", async () => {
    servidor(json(sismoResistencia.response));
    const previas = [...PREVIAS, { name: "U-X / 9-4 +", type: "FACTORIZADA" as const, factors: { D: 1 } }];
    const { panel } = await hastaLaVistaPrevia(vi.fn(), previas);
    await userEvent.click(within(panel).getByRole("checkbox", { name: /He revisado/ }));
    expect(within(panel).getByText("Ya existe una combinación con este nombre.")).toBeInTheDocument();
    expect(within(panel).getByRole("button", { name: /Añadir/ })).toBeDisabled();
    const nombre = within(panel).getByLabelText("Nombre de la propuesta 1");
    await userEvent.clear(nombre);
    await userEvent.type(nombre, "U-X2 / 9-4 +");
    // Editar retira la confirmación: hay que volver a revisarla.
    expect(within(panel).getByRole("checkbox", { name: /He revisado/ })).not.toBeChecked();
    await userEvent.click(within(panel).getByRole("checkbox", { name: /He revisado/ }));
    expect(within(panel).getByRole("button", { name: /Añadir/ })).toBeEnabled();
  });

  it("un 422 del servidor se muestra con su campo y no añade nada", async () => {
    servidor(json(errorNivel.response, 422));
    const onChange = vi.fn();
    render(<LoadCasesEditor etiquetas={["C1"]} casos={CASOS} definiciones={PREVIAS} onChange={onChange} unidadFuerza="kN" unidadMomento="kN·m" />);
    await userEvent.click(screen.getByRole("button", { name: /Proponer combinaciones/ }));
    const panel = await screen.findByRole("region", { name: "Propuesta de combinaciones" });
    await userEvent.selectOptions(within(panel).getByLabelText("Ecuación"), "e060-9-4");
    await userEvent.click(within(panel).getByRole("radio", { name: /EX/ }));
    await userEvent.type(within(panel).getByLabelText("Prefijo de los nombres"), "U-X");
    await userEvent.click(within(panel).getByRole("button", { name: "Ver propuesta del motor" }));
    const alerta = await within(panel).findByRole("alert");
    expect(alerta).toHaveTextContent("EX requiere nivel RESISTENCIA");
    expect(alerta).toHaveTextContent("bindings.CS");
    expect(onChange).not.toHaveBeenCalled();
  });

  it("contra un servidor sin la ruta lo dice y deja declarar a mano", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response("Not Found", { status: 404 }));
    render(<LoadCasesEditor etiquetas={["C1"]} casos={CASOS} definiciones={PREVIAS} onChange={vi.fn()} unidadFuerza="kN" unidadMomento="kN·m" />);
    await userEvent.click(screen.getByRole("button", { name: /Proponer combinaciones/ }));
    expect(await screen.findByText(/no ofrece la ruta \/api\/load-templates/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "+ combinación factorizada" })).toBeEnabled();
  });
});

describe("enlaces a la documentación en Inicio", () => {
  it("cuatro enlaces del catálogo, en pestaña nueva, y la nota de registros históricos", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(json(catalogoDocs));
    render(<DocumentacionEnlaces />);
    const enlaces = await screen.findAllByRole("link");
    expect(enlaces.map((a) => a.getAttribute("href"))).toEqual(catalogoDocs.documents.map((d) => d.url));
    for (const a of enlaces) {
      expect(a).toHaveAttribute("target", "_blank");
      expect(a.getAttribute("rel")).toMatch(/noopener/);
    }
    expect(screen.getByText(/registros históricos/)).toBeInTheDocument();
  });

  it("un documento no disponible queda inactivo y se explica", async () => {
    const cat = { ...catalogoDocs, documents: catalogoDocs.documents.map((d, i) => (i === 1 ? { ...d, available: false } : d)) };
    vi.spyOn(globalThis, "fetch").mockResolvedValue(json(cat));
    render(<DocumentacionEnlaces />);
    expect(await screen.findAllByRole("link")).toHaveLength(3);
    expect(screen.getByText(/No disponible: el archivo no está en el servidor \(PDF\)/)).toBeInTheDocument();
  });

  it("sin la ruta en el servidor conserva las rutas locales y el aviso anterior", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response("Not Found", { status: 404 }));
    render(<DocumentacionEnlaces />);
    expect(await screen.findByText(/no publica la carpeta/)).toBeInTheDocument();
    expect(screen.queryAllByRole("link")).toHaveLength(0);
    expect(screen.getByText(/docs\/manual_usuario.html/)).toBeInTheDocument();
  });

  it("un error HTTP distinto de 404 se dice, con el mensaje del servidor", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(json({ detail: "fallo interno" }, 500));
    render(<DocumentacionEnlaces />);
    expect(await screen.findByText(/No se pudo consultar el catálogo de documentación: .*fallo interno/)).toBeInTheDocument();
  });
});
