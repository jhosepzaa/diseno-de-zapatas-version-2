import { afterEach, describe, expect, it, vi } from "vitest";
import { render, screen, waitFor, within } from "@testing-library/react";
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
  revision_proyecto: 'r1',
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
  let revision = 'r1'; let numero = 0;
  const f = vi.fn(async (url: string, init?: RequestInit) => {
    const body = init?.body ? JSON.parse(String(init.body)) : null;
    llamadas.push({ url, body });
    const r = (x: unknown) => new Response(JSON.stringify(x), { status: 200 });
    if (url.endsWith("/estado")) return r(estado);
    if (url.endsWith("/sesion")) return r({ sesion: "s1", revision: 'r1' });
    if (url.endsWith('/proyecto')) { revision = 'r2'; return r({ proyecto: body.proyecto, revision }); }
    if (url.endsWith("/en-curso")) return r({ herramienta: null });
    if (url.endsWith("/mensaje"))
      return r({
        respuesta: "Probé las dos opciones con el motor.",
        motivo_fin: "end_turn",
        herramientas: [{ herramienta: "comparar_alternativas", entrada: {}, ok: true }],
        tarjetas_nuevas: [{ ...TARJETA, id: `T${++numero}`, revision_proyecto: revision }],
        uso: {},
        proyecto: {},
        revision,
      });
    if (/\/tarjetas\/T\d+$/.test(url)) {
      revision = 'r3';
      return r({ revision, proyecto: { grupos: [{ id: "G1" }] }, tarjeta: { ...TARJETA, id: url.split('/').slice(-1)[0], estado: body.aceptar ? "aceptada" : "rechazada", respondida_en: "2026-10-30T12:05:00+00:00" } });
    }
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
    expect(screen.getByText(/Editar las variables de entorno de esta cuenta/)).toBeInTheDocument();
    expect(screen.getByText('Abrir programa.bat')).toBeInTheDocument();
    expect(screen.queryByLabelText(/clave/i)).not.toBeInTheDocument();
  });

  it('muestra el fallo de API como alerta y permite continuar sin aplicar datos', async () => {
    servidor(); const anterior = globalThis.fetch; let numero = 0;
    vi.stubGlobal('fetch', vi.fn((url: string, init?: RequestInit) => url.endsWith('/mensaje')
      ? Promise.resolve(new Response(JSON.stringify({
        respuesta: ++numero === 1 ? 'Se alcanzó el límite de uso. Espere y reintente.' : 'Consulta recuperada.',
        motivo_fin: numero === 1 ? 'limite_de_uso' : 'end_turn', error_api: numero === 1,
        herramientas: [], tarjetas_nuevas: [], uso: {}, revision: 'r1', proyecto: {},
      }), { status: 200 })) : anterior(url, init)));
    const cambio = vi.fn(); const u = userEvent.setup();
    render(<PanelAgente proyecto={{}} onProyecto={cambio}/>);
    await u.click(await screen.findByRole('button', { name:'Activar el agente' }));
    await u.type(screen.getByLabelText('Mensaje para el agente'), 'Revisar');
    await u.click(screen.getByRole('button', {name:'Enviar'}));
    expect(await screen.findByRole('alert')).toHaveTextContent('límite de uso');
    expect(screen.getByLabelText('Mensaje para el agente')).toBeEnabled();
    await u.type(screen.getByLabelText('Mensaje para el agente'), 'Continuar');
    await u.click(screen.getByRole('button', {name:'Enviar'}));
    expect(await screen.findByText('Consulta recuperada.')).toBeInTheDocument();
    expect(cambio).not.toHaveBeenCalled();
  });

  it('reconsulta la disponibilidad sin abrir sesión ni enviar mensajes', async()=>{
    const llamadas=servidor({...ESTADO,disponible:false});
    render(<PanelAgente proyecto={{}} onProyecto={()=>undefined}/>);
    await userEvent.click(await screen.findByRole('button',{name:'Comprobar disponibilidad'}));
    await waitFor(()=>expect(llamadas.filter(l=>l.url.endsWith('/estado'))).toHaveLength(2));
    expect(llamadas.some(l=>l.url.endsWith('/sesion')||l.url.endsWith('/mensaje'))).toBe(false);
  });

  it('las ideas preparan el texto y no lo envían sin la acción del usuario',async()=>{
    const llamadas=servidor();render(<PanelAgente proyecto={{}} onProyecto={()=>undefined}/>);
    await userEvent.click(await screen.findByRole('button',{name:'Activar el agente'}));
    await userEvent.click(screen.getByRole('button',{name:'Resume mi proyecto y los datos pendientes.'}));
    expect(screen.getByLabelText('Mensaje para el agente')).toHaveValue('Resume mi proyecto y los datos pendientes.');
    expect(llamadas.some(l=>l.url.endsWith('/mensaje'))).toBe(false);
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
    expect(llamadas.find((l) => l.url.endsWith("/tarjetas/T1"))?.body).toEqual({ aceptar: true, revision: 'r1' });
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
    expect(llamadas.find((l) => l.url.endsWith("/tarjetas/T1"))?.body).toEqual({ aceptar: false, revision: 'r1' });
  });

  it('valida el proyecto antes de abrir una sesión y conserva el modo manual si faltan datos', async () => {
    const llamadas = servidor();
    const u = userEvent.setup();
    render(<PanelAgente proyecto={{}} onProyecto={vi.fn()} prepararProyecto={async () => { throw new Error('Declare el suelo'); }} />);
    await u.click(await screen.findByRole('button', { name: 'Activar el agente' }));
    expect(await screen.findByText('Declare el suelo')).toBeInTheDocument();
    expect(llamadas.some(l => l.url.endsWith('/sesion'))).toBe(false);
  });

  it('deshabilita propuestas antiguas y sincroniza una edición antes del siguiente mensaje', async () => {
    const llamadas = servidor(); const u = userEvent.setup(); const cambio = vi.fn();
    const vista = render(<PanelAgente proyecto={{ nombre: 'P' }} onProyecto={cambio} />);
    await u.click(await screen.findByRole('button', { name: 'Activar el agente' }));
    await u.type(screen.getByLabelText('Mensaje para el agente'), 'Comparar');
    await u.click(screen.getByRole('button', { name: 'Enviar' }));
    await screen.findByRole('article', { name: 'Propuesta T1' });
    vista.rerender(<PanelAgente proyecto={{ nombre: 'P editado' }} onProyecto={cambio} />);
    expect(screen.getByRole('button', { name: 'Aceptar' })).toBeDisabled();
    await u.type(screen.getByLabelText('Mensaje para el agente'), 'Comparar de nuevo');
    await u.click(screen.getByRole('button', { name: 'Enviar' }));
    const nueva = await screen.findByRole('article', { name: 'Propuesta T2' });
    expect(within(nueva).getByRole('button', { name: 'Aceptar' })).toBeEnabled();
    expect(within(screen.getByRole('article', { name: 'Propuesta T1' })).getByRole('button', { name: 'Aceptar' })).toBeDisabled();
    const i = llamadas.findIndex(l => l.url.endsWith('/proyecto'));
    expect(llamadas[i].body).toEqual({ proyecto: { nombre: 'P editado' }, revision: 'r1' });
    expect(llamadas[i + 1]).toMatchObject({ url: expect.stringContaining('/mensaje'), body: { texto: 'Comparar de nuevo', revision: 'r2' } });
    expect(cambio).not.toHaveBeenCalled();
  });

  it('una aceptación tardía no sustituye una edición manual posterior', async () => {
    servidor(); const anterior = globalThis.fetch;
    let terminar!: (r: Response) => void;
    vi.stubGlobal('fetch', vi.fn((url: string, init?: RequestInit) => url.endsWith('/tarjetas/T1')
      ? new Promise<Response>(r => { terminar = r; }) : anterior(url, init)));
    const u = userEvent.setup(); const cambio = vi.fn();
    const vista = render(<PanelAgente proyecto={{ nombre: 'P' }} onProyecto={cambio} />);
    await u.click(await screen.findByRole('button', { name: 'Activar el agente' }));
    await u.type(screen.getByLabelText('Mensaje para el agente'), 'Comparar');
    await u.click(screen.getByRole('button', { name: 'Enviar' }));
    await u.click(await screen.findByRole('button', { name: 'Aceptar' }));
    vista.rerender(<PanelAgente proyecto={{ nombre: 'Edición nueva' }} onProyecto={cambio} />);
    terminar(new Response(JSON.stringify({ revision: 'r3', proyecto: { nombre: 'Respuesta antigua' }, tarjeta: { ...TARJETA, estado: 'aceptada' } })));
    expect(await screen.findByText(/No se aplicó la respuesta/)).toBeInTheDocument();
    expect(cambio).not.toHaveBeenCalled();
  });

  it('no presenta una respuesta ni tarjetas calculadas para un proyecto que cambió durante el mensaje', async () => {
    servidor(); const anterior = globalThis.fetch;
    let terminar!: (r: Response) => void;
    vi.stubGlobal('fetch', vi.fn((url: string, init?: RequestInit) => url.endsWith('/mensaje')
      ? new Promise<Response>(r => { terminar = r; }) : anterior(url, init)));
    const u = userEvent.setup(); const vista = render(<PanelAgente proyecto={{ nombre: 'P' }} onProyecto={vi.fn()} />);
    await u.click(await screen.findByRole('button', { name: 'Activar el agente' }));
    await u.type(screen.getByLabelText('Mensaje para el agente'), 'Comparar');
    await u.click(screen.getByRole('button', { name: 'Enviar' }));
    vista.rerender(<PanelAgente proyecto={{ nombre: 'P nuevo' }} onProyecto={vi.fn()} />);
    terminar(new Response(JSON.stringify({ revision: 'r1', respuesta: 'Respuesta antigua', herramientas: [], tarjetas_nuevas: [TARJETA] })));
    expect(await screen.findByText(/No se aplicó la respuesta/)).toBeInTheDocument();
    expect(screen.queryByText('Respuesta antigua')).not.toBeInTheDocument();
    expect(screen.queryByRole('article', { name: 'Propuesta T1' })).not.toBeInTheDocument();
  });
});
