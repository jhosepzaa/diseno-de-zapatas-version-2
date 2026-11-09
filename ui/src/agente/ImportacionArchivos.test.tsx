import { afterEach, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import ImportacionArchivos from './ImportacionArchivos';

afterEach(() => vi.unstubAllGlobals());
const vista = { resumen: { columnas: 24, paños: 13, apoyos_sin_seccion: 1, apoyos_fuente: 71 },
  filas: [], errores: [], avisos: [], puede_aplicar: true, revision_proyecto: 'p', revision_entrada: 'e', traza: [] };

it('previsualizar no aplica; aceptar envía las revisiones y descarta la respuesta tras editar el proyecto', async () => {
  let terminar!: (r: Response) => void;
  const fetch = vi.fn((url: string, _init?: RequestInit) => url.endsWith('/aplicar')
    ? new Promise<Response>(r => { terminar = r; })
    : Promise.resolve(new Response(JSON.stringify(url.endsWith('/geometria-caso') ? { declaracion: 'Revisada' } : vista))));
  vi.stubGlobal('fetch', fetch);
  const cambiar = vi.fn(); const p = { nombre: 'Proyecto' };
  const v = render(<ImportacionArchivos proyecto={p} archivos={{ ruta_f2k: 'modelo.f2k' }} onProyecto={cambiar} />);
  fireEvent.click(screen.getByRole('button', { name: 'Cargar geometría revisada del edificio' }));
  await waitFor(() => expect(screen.getByRole('button', { name: 'Previsualizar importación' })).toBeEnabled());
  fireEvent.click(screen.getByRole('button', { name: 'Previsualizar importación' }));
  await screen.findByText(/24 columnas · 13 paños/);
  expect(cambiar).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole('button', { name: 'Aceptar importación al proyecto' }));
  const req = JSON.parse(fetch.mock.calls[2][1]!.body as string);
  expect(req).toMatchObject({ aceptar: true, revision_proyecto: 'p', revision_entrada: 'e' });
  v.rerender(<ImportacionArchivos proyecto={{ nombre: 'Editado' }} archivos={{ ruta_f2k: 'modelo.f2k' }} onProyecto={cambiar} />);
  terminar(new Response(JSON.stringify({ proyecto: { nombre: 'Viejo' } })));
  await screen.findByText(/Los datos cambiaron/);
  expect(cambiar).not.toHaveBeenCalled();
});

it('impide aceptar una vista con errores geométricos', async () => {
  vi.stubGlobal('fetch', vi.fn(async (url: string) => new Response(JSON.stringify(url.endsWith('/geometria-caso')
    ? {} : { ...vista, puede_aplicar: false, errores: ['Un elemento queda fuera del lote.'] }))));
  render(<ImportacionArchivos proyecto={{}} archivos={{}} onProyecto={vi.fn()} />);
  fireEvent.click(screen.getByRole('button', { name: 'Cargar geometría revisada del edificio' }));
  await waitFor(() => expect(screen.getByRole('button', { name: 'Previsualizar importación' })).toBeEnabled());
  fireEvent.click(screen.getByRole('button', { name: 'Previsualizar importación' }));
  await screen.findByRole('alert');
  expect(screen.getByRole('button', { name: 'Aceptar importación al proyecto' })).toBeDisabled();
});
