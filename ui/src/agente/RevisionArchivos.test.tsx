import { afterEach, expect, it, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import RevisionArchivos from './RevisionArchivos';

afterEach(() => vi.unstubAllGlobals());
const config = { ruta_f2k: 'modelo.f2k', ruta_excel: 'signos.xlsx', correspondencia: { CM: 'CM', CV: 'CV', SX: 'SX', SY: 'SY',
  hoja_SX: 'X', hoja_SY: 'Y', hoja_servicio: 'SERVICIO', caso_servicio: 'CM+CV', sismo_final_confirmado: true } };
const lectura = { apoyos: { '125': { x_m: 3.45, y_m: 5.65 } }, columnas: {},
  reacciones_por_apoyo_y_caso: [{ apoyo: '125', tipo: 'SX', carga_motor_SI: { P_kN: 203.787, Mx_kNm: -17.949, My_kNm: -2.655, Hx_kN: -72, Hy_kN: -173 } }],
  fuentes: [], avisos: ['No se infiere una sección.'], traza: [],
  agrupacion_geometrica: { lineas: [], columnas_sueltas: [], apoyos_sin_seccion_ni_linea: ['125'], apoyos_compartidos: {} } };

it('lee por petición explícita, muestra apoyos sin sección y no crea una cimentación', async () => {
  const fetch = vi.fn(async (url: string) => new Response(JSON.stringify(url.endsWith('/caso') ? config : lectura)));
  vi.stubGlobal('fetch', fetch);
  render(<RevisionArchivos onCerrar={vi.fn()} />);
  expect(fetch).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole('button', { name: 'Cargar rutas y casos del edificio de cuatro niveles' }));
  await screen.findByDisplayValue('modelo.f2k');
  fireEvent.click(screen.getByRole('button', { name: 'Leer y revisar archivos' }));
  await screen.findByText(/1 apoyos · 1 vectores/);
  expect(screen.getByText('Apoyos sin sección ni línea: 125.')).toBeInTheDocument();
  expect(screen.getByText('No se infiere una sección.')).toBeInTheDocument();
  expect(fetch.mock.calls.every(([url]) => !String(url).includes('aplicar'))).toBe(true);
  fireEvent.change(screen.getByLabelText('Ruta F2K'), { target: { value: 'otro.f2k' } });
  expect(screen.queryByText(/1 apoyos · 1 vectores/)).not.toBeInTheDocument();
});

it('un error de fuentes deja visible el error y no ofrece una lectura anterior', async () => {
  vi.stubGlobal('fetch', vi.fn(async (url: string) => url.endsWith('/caso') ? new Response(JSON.stringify(config))
    : new Response(JSON.stringify({ detail: 'SERVICIO no corresponde al F2K' }), { status: 422 })));
  render(<RevisionArchivos onCerrar={vi.fn()} />);
  fireEvent.click(screen.getByRole('button', { name: 'Cargar rutas y casos del edificio de cuatro niveles' }));
  await screen.findByDisplayValue('modelo.f2k');
  fireEvent.click(screen.getByRole('button', { name: 'Leer y revisar archivos' }));
  expect(await screen.findByRole('alert')).toHaveTextContent('SERVICIO');
  expect(screen.queryByRole('button', { name: 'Descargar lectura completa' })).not.toBeInTheDocument();
});
