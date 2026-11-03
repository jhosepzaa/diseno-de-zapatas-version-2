import { afterEach, expect, it, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import PlantaManual from './PlantaManual';
import { archivoDesdeBorrador, borradorDesdeArchivo, borradorVacio } from '../lib/proyectoPlanta';
import { conCarga } from '../lib/elementos';

afterEach(() => vi.unstubAllGlobals());

it('conserva grupos, cargas ETABS y campos v2 al convertir y recordar un borrador', () => {
  const archivo = { ...archivoDesdeBorrador(borradorVacio()), materiales: { fc_MPa: 210, fy_MPa: 4200 },
    grupos: [{ id: 'G', peticion: { search: { B_min_m: 2.3 } } }], registro: [{ id: 'r' }],
    origen_v1: { notas: ['migrado'] }, plantillas: { aislada: { search: {} } },
    elementos: [{ id: 'C1', tipo: 'columna', seccion: {}, cargas: [{ tipo: 'CM', origen: 'etabs', etabs: { apoyos: ['278'] } }] }],
  };
  expect(archivoDesdeBorrador(borradorDesdeArchivo(archivo))).toEqual(archivo);
});

it('al editar una carga importada conserva el valor y declara su nuevo origen manual', () => {
  const b = borradorDesdeArchivo({ ...archivoDesdeBorrador(borradorVacio()), elementos: [{ id: 'C', tipo: 'columna',
    seccion: {}, cargas: [{ tipo: 'CM', P_kN: 100, Mx_kNm: 4, My_kNm: 0, Hx_kN: 0, Hy_kN: 0, origen: 'etabs', etabs: { apoyos: ['1'] } }] }] });
  const e = conCarga(b.elementos[0], 'CM', { P_kN: 120 });
  expect(e.cargas[0]).toMatchObject({ P_kN: 120, Mx_kNm: 4, origen: 'manual', etabs: null });
});

it('no inventa materiales ni criterios y pide los datos que faltan', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify({ detail: 'Declare f c y el suelo' }), { status: 422 })));
  render(<PlantaManual borrador={borradorVacio()} onCambio={vi.fn()} reference={null} />);
  expect(screen.getByLabelText("f'c (kgf/cm²)")).toHaveValue(null);
  fireEvent.click(screen.getByText('Criterios de agrupación del proyectista'));
  expect(screen.getByLabelText('Holgura mínima (m)')).toHaveValue(null);
  fireEvent.click(screen.getByText('Validar datos'));
  expect(await screen.findByRole('alert')).toHaveTextContent("Declare f'c, fy");
});

it('presenta el motivo del servidor y conserva el borrador cuando falla la validación', async () => {
  const cambio = vi.fn();
  vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify({ detail: 'El polígono se autointersecta' }), { status: 422 })));
  const b = borradorVacio(); b.contenido = { materiales: { fc_MPa: 210, fy_MPa: 4200, concrete_unit_weight_kNm3: 2.4 } };
  render(<PlantaManual borrador={b} onCambio={cambio} reference={null} />);
  fireEvent.click(screen.getByText('Validar datos'));
  expect(await screen.findByRole('alert')).toHaveTextContent('El polígono se autointersecta');
  expect(cambio).not.toHaveBeenCalled();
});

it('los datos avanzados inválidos no provocan una escritura ni un error sin capturar', async () => {
  const fetch = vi.fn(async () => new Response(JSON.stringify({ disponible: false, privacidad: 'Datos del proyecto', sin_agente: 'Modo manual' })));
  vi.stubGlobal('fetch', fetch);
  const b = borradorVacio();
  b.elementos = [{ id: 'C1', tipo: 'columna', x_m: 2, y_m: 2, theta_deg: 0,
    seccion: { forma: 'cuadrada', bx_m: 0.4, by_m: 0.4, alas: null }, cargas: [] }];
  render(<PlantaManual borrador={b} onCambio={vi.fn()} reference={null} />);
  fireEvent.change(screen.getByLabelText('Identificador del grupo'), { target: { value: 'G1' } });
  fireEvent.click(screen.getByText('C1 · columna'));
  fireEvent.change(screen.getByLabelText('Datos propios del grupo'), { target: { value: '{' } });
  expect(screen.getByRole('alert')).toHaveTextContent('JSON válido');
  // Se valida antes de escribir, nunca se envía JSON arbitrario como una nueva regla.
  await waitFor(() => expect(fetch).toHaveBeenCalledTimes(1));
  expect(fetch).toHaveBeenCalledWith('/api/planta/agente/estado');
});
