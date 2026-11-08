import { afterEach, expect, it, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import BarrasVerticales from './BarrasVerticales';

afterEach(() => vi.unstubAllGlobals());
const proyecto = { nombre: 'P', elementos: [{ id: 'C1' }, { id: 'C2' }], registro: [{ id: 'anterior' }] };
const filas = [{ elemento: 'C1', vertical_bar: '1/2"', vertical_bar_hooked: true,
  vertical_bar_origin: 'supuesto_agente', vertical_bar_hooked_origin: 'supuesto_agente' }];

it('muestra el supuesto y solo cambia el proyecto tras aceptar una declaración explícita', async () => {
  const cambiar = vi.fn();
  const fetch = vi.fn(async (url: string, _init?: RequestInit) => new Response(JSON.stringify(url.endsWith('/vista')
    ? { elementos: filas } : { elementos: [{ id: 'C1', vertical_bar: '3/4"', vertical_bar_hooked: false }], entrada_registro: { id: 'nuevo' } })));
  vi.stubGlobal('fetch', fetch);
  render(<BarrasVerticales proyecto={proyecto} onProyecto={cambiar} bloqueado={false} />);
  await screen.findByText('SUPUESTO / SUPUESTO');
  expect(cambiar).not.toHaveBeenCalled();
  fireEvent.click(screen.getByText('Barras verticales: declaraciones y supuestos'));
  fireEvent.change(screen.getByLabelText('Elementos para declarar barras'), { target: { value: 'C1' } });
  fireEvent.change(screen.getByLabelText('Barra vertical declarada'), { target: { value: '3/4"' } });
  fireEvent.change(screen.getByLabelText('Gancho vertical declarado'), { target: { value: 'no' } });
  fireEvent.click(screen.getByRole('button', { name: 'Aceptar declaración de barras' }));
  await waitFor(() => expect(cambiar).toHaveBeenCalledOnce());
  const req = JSON.parse(fetch.mock.calls[1][1]!.body as string);
  expect(req).toMatchObject({ ids: ['C1'], todos: false, barra: '3/4"', gancho: false, aceptar: true });
  expect(cambiar.mock.calls[0][0].registro).toEqual([{ id: 'anterior' }, { id: 'nuevo' }]);
});

it('descarta una declaración tardía tras cambiar el proyecto', async () => {
  let terminar!: (r: Response) => void;
  vi.stubGlobal('fetch', vi.fn((url: string) => url.endsWith('/vista')
    ? Promise.resolve(new Response(JSON.stringify({ elementos: filas }))) : new Promise<Response>(r => { terminar = r; })));
  const cambiar = vi.fn();
  const v = render(<BarrasVerticales proyecto={proyecto} onProyecto={cambiar} bloqueado={false} />);
  await screen.findByText('SUPUESTO / SUPUESTO');
  fireEvent.click(screen.getByText('Barras verticales: declaraciones y supuestos'));
  fireEvent.change(screen.getByLabelText('Barra vertical declarada'), { target: { value: '5/8"' } });
  fireEvent.click(screen.getByRole('button', { name: 'Aceptar declaración de barras' }));
  v.rerender(<BarrasVerticales proyecto={{ ...proyecto, nombre: 'Editado' }} onProyecto={cambiar} bloqueado={false} />);
  terminar(new Response(JSON.stringify({ elementos: [], entrada_registro: {} })));
  await screen.findByText(/El proyecto cambió/);
  expect(cambiar).not.toHaveBeenCalled();
});

it('regenera las peticiones de grupos antes de publicar la declaración y conserva la atomicidad si falla', async () => {
  const cambiar = vi.fn();
  const fetch = vi.fn(async (url: string, _init?: RequestInit) => {
    if (url.endsWith('/vista')) return new Response(JSON.stringify({ elementos: filas }));
    if (url.endsWith('/declarar')) return new Response(JSON.stringify({ elementos: [{ id: 'C1', vertical_bar: '5/8"' }], entrada_registro: { id: 'nuevo' } }));
    return new Response(JSON.stringify({ detail: 'Petición incompatible' }), { status: 422 });
  });
  vi.stubGlobal('fetch', fetch);
  render(<BarrasVerticales proyecto={{ ...proyecto, grupos: [{ id: 'G1' }] }} onProyecto={cambiar} bloqueado={false} />);
  await screen.findByText('SUPUESTO / SUPUESTO');
  fireEvent.click(screen.getByText('Barras verticales: declaraciones y supuestos'));
  fireEvent.change(screen.getByLabelText('Barra vertical declarada'), { target: { value: '5/8"' } });
  fireEvent.click(screen.getByRole('button', { name: 'Aceptar declaración de barras' }));
  await screen.findByText('Petición incompatible');
  expect(fetch.mock.calls[2][0]).toMatch(/proyecto\/regenerar$/);
  expect(cambiar).not.toHaveBeenCalled();
});
