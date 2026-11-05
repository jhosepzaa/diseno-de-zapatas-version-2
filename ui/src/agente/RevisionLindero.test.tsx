import { afterEach, expect, it, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import RevisionLindero, { type DocumentoLindero } from './RevisionLindero';
import { borradorVacio } from '../lib/proyectoPlanta';

const DOC: DocumentoLindero = {
  formato: 'zapata-lindero', version: 1, unidad: 'm', preparado_en: '2026-11-03T18:00:00Z',
  fuente_cad: { archivo: 'fuente.dwg', sha256: 'a'.repeat(64) }, fuente_etabs: null,
  vertices_cad: [{ id: 'A', handle: '1', x_m: 10, y_m: 20 }, { id: 'B', handle: '2', x_m: 30, y_m: 20 },
    { id: 'C', handle: '3', x_m: 30, y_m: 35 }, { id: 'D', handle: '4', x_m: 10, y_m: 35 }],
  traslacion_etabs_a_cad_m: { x_m: 10, y_m: 20 }, confirmaciones: ['Metros confirmados'],
  pendientes: ['Discrepancia pendiente'], referencias_etabs: [],
};
const LOTE = [{ x_m: 0, y_m: 0 }, { x_m: 20, y_m: 0 }, { x_m: 20, y_m: 15 }, { x_m: 0, y_m: 15 }];
const VISTA = { documento: DOC, lote: { vertices: LOTE }, lote_actual: [], unidad: 'm', area_m2: 300, perimetro_m: 70,
  elementos_actuales: [], referencias_etabs: [], avisos: [], traza: [] };
const PARCHE = { lote: { vertices: LOTE }, revision_lindero: { documento: DOC, vertices_aplicados: LOTE,
  aplicado_en: '2026-11-03T18:01:00Z', aplicado_por: 'proyectista', traza: [] },
  entrada_registro: { id: 'L1', autor: 'proyectista', accion: 'aplicar_lindero', respuesta: 'aceptada' } };

afterEach(() => vi.unstubAllGlobals());

function servidor() {
  const fetch = vi.fn(async (url: string) => new Response(JSON.stringify(url.endsWith('/aplicar') ? PARCHE : VISTA)));
  vi.stubGlobal('fetch', fetch); return fetch;
}
async function cargar() {
  await userEvent.upload(screen.getByLabelText('Archivo de revisión del lindero'),
    archivo());
  await screen.findByRole('button', { name: 'Aceptar y aplicar lindero' });
}
function archivo(doc = DOC) {
  const texto = JSON.stringify(doc);
  // jsdom no implementa File.text; el navegador sí (se comprueba también con Playwright).
  return Object.assign(new File([texto], 'lote.lindero.json', { type: 'application/json' }), { text: async () => texto });
}

it('abrir y cancelar solo muestran la revisión, sin aplicar ni pedir suelo', async () => {
  const fetch = servidor(), cambio = vi.fn(), cerrar = vi.fn();
  render(<RevisionLindero borrador={borradorVacio()} onCambio={cambio} onCerrar={cerrar} reference={null} />);
  expect(fetch).not.toHaveBeenCalled();
  await cargar();
  expect(screen.getByText(/300.000 m²/)).toBeInTheDocument();
  expect(screen.getByText('Discrepancia pendiente')).toBeInTheDocument();
  expect(cambio).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole('button', { name: 'Volver a editar terreno' }));
  expect(cerrar).toHaveBeenCalledOnce();
  expect(fetch).toHaveBeenCalledTimes(1);
});

it('aplica únicamente por aceptación, conserva los demás datos y registra la fuente', async () => {
  const fetch = servidor(), cambio = vi.fn();
  const b = borradorVacio(); b.resto = { registro: [{ id: 'anterior' }] };
  render(<RevisionLindero borrador={b} onCambio={cambio} onCerrar={vi.fn()} reference={null} />);
  await cargar();
  fireEvent.click(screen.getByRole('button', { name: 'Aceptar y aplicar lindero' }));
  await waitFor(() => expect(cambio).toHaveBeenCalledOnce());
  const nuevo = cambio.mock.calls[0][0];
  expect(nuevo.terreno.lote).toEqual(LOTE);
  expect(nuevo.terreno.suelo).toEqual(b.terreno.suelo);
  expect(nuevo.elementos).toEqual(b.elementos);
  expect(nuevo.materiales).toEqual(b.materiales);
  expect(nuevo.resto.registro).toEqual([{ id: 'anterior' }, PARCHE.entrada_registro]);
  expect(nuevo.resto.revision_lindero.documento).toEqual(DOC);
  expect(JSON.parse((fetch.mock.calls[1] as unknown as [string, RequestInit])[1].body as string).aceptar).toBe(true);
});

it('un error del archivo o de validación conserva el dibujo actual', async () => {
  const cambio = vi.fn();
  vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify({ detail: 'El contorno se autointersecta' }), { status: 422 })));
  render(<RevisionLindero borrador={borradorVacio()} onCambio={cambio} onCerrar={vi.fn()} reference={null} />);
  await userEvent.upload(screen.getByLabelText('Archivo de revisión del lindero'), archivo());
  expect(await screen.findByRole('alert')).toHaveTextContent('autointersecta');
  expect(screen.queryByRole('button', { name: 'Aceptar y aplicar lindero' })).not.toBeInTheDocument();
  expect(cambio).not.toHaveBeenCalled();
});

it('inhabilita una vista anterior al editar el proyecto y descarta una aceptación tardía', async () => {
  servidor(); const anterior = globalThis.fetch;
  let terminar!: (r: Response) => void;
  vi.stubGlobal('fetch', vi.fn((url: string, init?: RequestInit) => url.endsWith('/aplicar')
    ? new Promise<Response>(r => { terminar = r; }) : anterior(url, init)));
  const cambio = vi.fn(), b = borradorVacio();
  const v = render(<RevisionLindero borrador={b} onCambio={cambio} onCerrar={vi.fn()} reference={null} />);
  await cargar();
  v.rerender(<RevisionLindero borrador={{ ...b, nombre: 'Otra edición' }} onCambio={cambio} onCerrar={vi.fn()} reference={null} />);
  expect(screen.getByRole('button', { name: 'Aceptar y aplicar lindero' })).toBeDisabled();
  fireEvent.click(screen.getByRole('button', { name: 'Actualizar vista previa' }));
  await waitFor(() => expect(screen.getByRole('button', { name: 'Aceptar y aplicar lindero' })).toBeEnabled());
  fireEvent.click(screen.getByRole('button', { name: 'Aceptar y aplicar lindero' }));
  v.rerender(<RevisionLindero borrador={{ ...b, nombre: 'Edición durante la espera' }} onCambio={cambio} onCerrar={vi.fn()} reference={null} />);
  terminar(new Response(JSON.stringify(PARCHE)));
  expect(await screen.findByText(/El proyecto cambió durante la revisión/)).toBeInTheDocument();
  expect(cambio).not.toHaveBeenCalled();
});

it('una edición del contorno conserva la fuente e informa que la revisión anterior cambió', () => {
  const b = borradorVacio(); b.resto = { revision_lindero: PARCHE.revision_lindero };
  b.terreno.lote = [{ x_m: 1, y_m: 0 }, ...LOTE.slice(1)];
  render(<RevisionLindero borrador={b} onCambio={vi.fn()} onCerrar={vi.fn()} reference={null} />);
  expect(screen.getByRole('status')).toHaveTextContent('El contorno cambió después de la revisión');
  expect(screen.getByText(/Revisión guardada: fuente.dwg/)).toBeInTheDocument();
});

it('corrige escala con vista previa del servidor y bloquea aceptar parámetros sin revisar', async () => {
  const cambio = vi.fn();
  const fetch = vi.fn(async (_url: string, init?: RequestInit) => {
    const d = JSON.parse(String(init?.body)).documento;
    return new Response(JSON.stringify({ ...VISTA, documento: d, area_m2: d.alineacion ? 1200 : 300 }));
  });
  vi.stubGlobal('fetch', fetch);
  render(<RevisionLindero borrador={borradorVacio()} onCambio={cambio} onCerrar={vi.fn()} reference={null} />);
  await cargar();
  fireEvent.click(screen.getByText('Escala, alineación y correcciones'));
  fireEvent.change(screen.getByLabelText('Escala m por unidad CAD'), { target: { value: '2' } });
  expect(screen.getByRole('button', { name: 'Aceptar y aplicar lindero' })).toBeDisabled();
  fireEvent.click(screen.getByRole('button', { name: 'Previsualizar corrección manual' }));
  await screen.findByText(/1200.000 m²/);
  expect(screen.getByRole('button', { name: 'Aceptar y aplicar lindero' })).toBeEnabled();
  const cuerpo = JSON.parse((fetch.mock.calls[fetch.mock.calls.length - 1] as [string, RequestInit])[1].body as string);
  expect(cuerpo.documento.alineacion).toMatchObject({ escala_m_por_unidad: 2, giro_grados: 0, procedencia: 'corregida' });
  expect(cuerpo.documento.vertices_cad).toEqual(DOC.vertices_cad);
  expect(cambio).not.toHaveBeenCalled();
});

it('estima desde correspondencias en el servidor, muestra residuos y mantiene la aceptación separada', async () => {
  const a = { origen_cad: { x: 10, y: 20 }, origen_proyecto_m: { x_m: 0, y_m: 0 },
    escala_m_por_unidad: 1, giro_grados: 0, procedencia: 'estimada' as const,
    referencias: [{ id: 'P1', fuente: 'CAD 1 / F2K 1', cad: { x: 10, y: 20 }, proyecto_m: { x_m: 0, y_m: 0 } },
      { id: 'P2', fuente: 'CAD 2 / F2K 2', cad: { x: 30, y: 20 }, proyecto_m: { x_m: 20, y_m: 0 } }] };
  const fetch = vi.fn(async (url: string, init?: RequestInit) => new Response(JSON.stringify(url.endsWith('estimar-alineacion')
    ? { alineacion: a } : { ...VISTA, documento: JSON.parse(String(init?.body)).documento,
      ajuste: { rms_m: .01, error_maximo_m: .02, residuos: [] } })));
  vi.stubGlobal('fetch', fetch); const cambio = vi.fn();
  render(<RevisionLindero borrador={borradorVacio()} onCambio={cambio} onCerrar={vi.fn()} reference={null} />);
  await userEvent.upload(screen.getByLabelText('Archivo de revisión del lindero'), archivo({ ...DOC, alineacion: a, frente: ['A', 'B'] }));
  await screen.findByText('Calle: lado A–B.');
  fireEvent.click(screen.getByText('Escala, alineación y correcciones'));
  fireEvent.click(screen.getByRole('button', { name: 'Estimar desde referencias' }));
  await waitFor(() => expect(fetch).toHaveBeenCalledTimes(3));
  expect(fetch.mock.calls[1][0]).toContain('/estimar-alineacion');
  expect(JSON.parse(fetch.mock.calls[1][1]!.body as string).referencias).toEqual(a.referencias);
  expect(screen.getByText(/Error de ajuste RMS: 0.01 m/)).toBeInTheDocument();
  expect(cambio).not.toHaveBeenCalled();
});
