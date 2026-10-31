import { afterEach, describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import PanelAgente from "./PanelAgente";

const ESTADO = {
  disponible: true,
  modelo: "claude-opus-5-5",
  esfuerzo: "high",
  respaldo_ante_rechazo: true,
  privacidad: "Al activar el agente, salen de esta máquina hacia la API de Anthropic: la geometría…",
  sin_agente: "Sin clave o sin conexión, el programa sigue completo en modo manual.",
};

const TARJETA = {
  id: "T1",
  estado: "pendiente",
  creada_en: "2026-10-30T12:00:00+00:00",
  respondida_en: null,
  error: null,
  accion: "crear_grupo",
  resumen: "Combinar C2 y C3",
  justificacion: "Sus aisladas se pisan; la combinada sale CONFORME.",
  lectura_etabs: null,
  correspondencia: null,
  elementos: null,
  grupo: null,
  tipologia: "combinada",
  miembros: ["C2", "C3"],
  alternativa: null,
  cambios: null,
};

function servidor(estado = ESTADO) {
  const llamadas: { url: string; body: unknown }[] = [];
  const f = vi.fn(async (url: string, init?: RequestInit) => {
    const body = init?.body ? JSON.parse(String(init.body)) : null;
    llamadas.push({ url, body });
    const r = (x: unknown) => new Response(JSON.stringify(x), { status: 200 });
    if (url.endsWith("/estado")) return r(estado);
    if (url.endsWith("/sesion")) return r({ sesion: "s1" });
    if (url.endsWith("/en-curso")) return r({ herramienta: null });
    if (url.endsWith("/mensaje"))
      return r({
        respuesta: "Probé las dos opciones con el motor.",
        motivo_fin: "end_turn",
        herramientas: [{ herramienta: "comparar_alternativas", entrada: {}, ok: true }],
        tarjetas_nuevas: [TARJETA],
        uso: {},
        proyecto: {},
      });
    if (url.endsWith("/tarjetas/T1"))
      return r({ proyecto: { grupos: [{ id: "G1" }] }, tarjeta: { ...TARJETA, estado: body.aceptar ? "aceptada" : "rechazada", respondida_en: "2026-10-30T12:05:00+00:00" } });
    return new Response("{}", { status: 404 });
  });
  vi.stubGlobal("fetch", f);
  return llamadas;
}

afterEach(() => vi.unstubAllGlobals());

describe("PanelAgente", () => {
  it("dice qué sale de la máquina y no abre sesión hasta que se activa", async () => {
    const llamadas = servidor();
    render(<PanelAgente proyecto={{}} onProyecto={() => undefined} />);
    expect(await screen.findByText(/salen de esta máquina/)).toBeInTheDocument();
    expect(llamadas.some((l) => l.url.endsWith("/sesion"))).toBe(false);
    expect(screen.getByRole("button", { name: "Activar el agente" })).toBeInTheDocument();
  });

  it("sin clave queda en modo manual y no ofrece activarlo", async () => {
    servidor({ ...ESTADO, disponible: false });
    render(<PanelAgente proyecto={{}} onProyecto={() => undefined} />);
    expect(await screen.findByText(/no está disponible/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Activar el agente" })).not.toBeInTheDocument();
  });

  it("conversa, muestra la herramienta usada y la tarjeta; aceptar devuelve el proyecto", async () => {
    const llamadas = servidor();
    const onProyecto = vi.fn();
    const u = userEvent.setup();
    render(<PanelAgente proyecto={{ nombre: "P" }} onProyecto={onProyecto} />);
    await u.click(await screen.findByRole("button", { name: "Activar el agente" }));
    await u.type(await screen.findByLabelText("Mensaje para el agente"), "¿Combino C2 y C3?");
    await u.click(screen.getByRole("button", { name: "Enviar" }));
    expect(await screen.findByText("Probé las dos opciones con el motor.")).toBeInTheDocument();
    expect(screen.getByText("Comparando alternativas con el motor")).toBeInTheDocument();
    expect(screen.getByText("Combinar C2 y C3")).toBeInTheDocument();
    expect(onProyecto).not.toHaveBeenCalled();
    await u.click(screen.getByRole("button", { name: "Aceptar" }));
    await waitFor(() => expect(onProyecto).toHaveBeenCalledWith({ grupos: [{ id: "G1" }] }));
    expect(llamadas.find((l) => l.url.endsWith("/tarjetas/T1"))?.body).toEqual({ aceptar: true });
    expect(await screen.findByText(/Aceptada por el proyectista/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Aceptar" })).not.toBeInTheDocument();
  });

  it("rechazar no cambia nada más que la tarjeta", async () => {
    const llamadas = servidor();
    const u = userEvent.setup();
    render(<PanelAgente proyecto={{}} onProyecto={() => undefined} />);
    await u.click(await screen.findByRole("button", { name: "Activar el agente" }));
    await u.type(await screen.findByLabelText("Mensaje para el agente"), "Hola");
    await u.click(screen.getByRole("button", { name: "Enviar" }));
    await u.click(await screen.findByRole("button", { name: "Rechazar" }));
    expect(await screen.findByText(/Rechazada por el proyectista/)).toBeInTheDocument();
    expect(llamadas.find((l) => l.url.endsWith("/tarjetas/T1"))?.body).toEqual({ aceptar: false });
  });
});
