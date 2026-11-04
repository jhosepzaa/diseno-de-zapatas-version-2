import { test, expect, type Page } from '@playwright/test';
import { readFileSync } from 'node:fs';
import path from 'node:path';

// Requiere el servidor tests.agente.servidor_integracion: solo la conversación es simulada.
// Sesiones, revisiones, tarjetas, registro y validación pasan por la API real.
// Integrado en main el 2026-11-03 sobre la pestaña 04 «Agente» y la cabecera del proyecto
// en planta (docs/integracion_claude_agente_2026_11_03.md).
test.skip(process.env.E2E_AGENTE_SIMULADO !== '1', 'Servidor de conversación simulada requerido; nunca ejecuta el proveedor real.');
const fixture = path.resolve('e2e/fixtures/planta_manual.zapata.json');

/** Un borrador mínimo para que la cabecera ofrezca «Abrir proyecto»; luego se abre el archivo. */
async function abrirFixture(page: Page) {
  await page.goto('/');
  await page.evaluate(() => {
    localStorage.clear();
    localStorage.setItem('zapata:planta:borrador:v1', JSON.stringify({
      nombre: 'previo', unidades: { force: 'kN', moment: 'kN·m', pressure: 'kPa', strength: 'MPa', length: 'm', unit_weight: 'kN/m³' },
      terreno: { lote: [], perfil_suelo: null, zona_sismica: null, vs30_m_s: null,
        suelo: { qadm_kPa: null, pressure_basis: 'BRUTA', gamma_kNm3: null, Df_m: null, surcharge_kPa: 0 } },
      elementos: [{ id: 'C9', tipo: 'columna', seccion: { forma: 'cuadrada', bx_m: 0.4, by_m: 0.4, alas: null },
        x_m: 1, y_m: 1, theta_deg: 0, cargas: [] }],
      materiales: { fc_MPa: null, fy_MPa: null }, resto: {},
    }));
  });
  await page.reload();
  await page.getByRole('button', { name: 'Empezar' }).first().click();
  page.on('dialog', (d) => d.accept());
  await page.locator('input[aria-label="Abrir un proyecto en planta"]').setInputFiles(fixture);
  await expect(page.locator('.aviso-flotante')).toContainText('abierto');
}

const pestana = (page: Page, nombre: RegExp) =>
  page.getByRole('tablist', { name: 'Pestañas del proyecto' }).getByRole('tab', { name: nombre }).click();

async function nombreDelProyecto(page: Page) {
  await pestana(page, /Terreno/);
  return page.getByLabel('Nombre del proyecto', { exact: true });
}

test('panel integrado: propone, acepta y conserva el registro al guardar, sin cambiar ingeniería', async ({ page, request }) => {
  const apertura = await request.post('/api/planta/proyecto/abrir', { data: JSON.parse(readFileSync(fixture, 'utf-8')) });
  expect(apertura.ok()).toBe(true);
  const inicial = await apertura.json(); // Misma normalización Pydantic antes y después.
  let sesiones = 0;
  page.on('request', r => { if (r.method() === 'POST' && r.url().endsWith('/agente/sesion')) sesiones++; });
  await abrirFixture(page);
  await expect(await nombreDelProyecto(page)).toHaveValue('C2');
  await pestana(page, /Agente/);
  const asistente = page.getByRole('region', { name: 'Agente de proyecto' });
  await expect(asistente.getByText(/salen de esta máquina/)).toBeVisible();
  expect(sesiones).toBe(0);
  await asistente.getByRole('button', { name: 'Activar el agente' }).click();
  await asistente.getByLabel('Mensaje para el agente').fill('Propón un nombre');
  await asistente.getByRole('button', { name: 'Enviar', exact: true }).click();
  await expect(asistente.getByText('Renombrar ejemplo', { exact: true })).toBeVisible();
  await asistente.getByRole('button', { name: 'Aceptar', exact: true }).click();
  await expect(await nombreDelProyecto(page)).toHaveValue('Ejemplo revisado por el proyectista');
  const descargaPrometida = page.waitForEvent('download');
  await page.locator('.cima-header').getByRole('button', { name: /Guardar/ }).click();
  const descarga = await descargaPrometida;
  const salida = path.resolve('e2e/salida/agente_integrado.zapata.json');
  await descarga.saveAs(salida);
  const guardado = JSON.parse(readFileSync(salida, 'utf-8'));
  expect(guardado.registro[0]).toMatchObject({ autor: 'agente', accion: 'cambiar_dato', respuesta: 'aceptada' });
  expect(guardado.terreno.suelo.qadm_kPa).toEqual(inicial.terreno.suelo.qadm_kPa);
  expect(guardado.elementos).toEqual(inicial.elementos);
  await pestana(page, /Agente/);
  await page.screenshot({ path: 'e2e/salida/agente_integrado.png', fullPage: true });
});

test('una edición manual inhabilita la tarjeta anterior y sincroniza antes de una nueva propuesta', async ({ page }) => {
  await abrirFixture(page);
  await pestana(page, /Agente/);
  const asistente = page.getByRole('region', { name: 'Agente de proyecto' });
  await asistente.getByRole('button', { name: 'Activar el agente' }).click();
  await asistente.getByLabel('Mensaje para el agente').fill('Proponer');
  await asistente.getByRole('button', { name: 'Enviar', exact: true }).click();
  const vieja = () => page.getByRole('region', { name: 'Agente de proyecto' }).getByRole('article', { name: 'Propuesta T1' });
  await expect(vieja().getByRole('button', { name: 'Aceptar', exact: true })).toBeEnabled();
  const nombre = await nombreDelProyecto(page);
  await nombre.fill('Edición manual');
  await nombre.blur();
  await pestana(page, /Agente/);
  await expect(vieja().getByRole('button', { name: 'Aceptar', exact: true })).toBeDisabled();
  await asistente.getByLabel('Mensaje para el agente').fill('Proponer con el proyecto actual');
  await asistente.getByRole('button', { name: 'Enviar', exact: true }).click();
  const nueva = asistente.getByRole('article', { name: 'Propuesta T2' });
  await expect(nueva.getByRole('button', { name: 'Aceptar', exact: true })).toBeEnabled();
  await expect(vieja().getByRole('button', { name: 'Aceptar', exact: true })).toBeDisabled();
  await nueva.getByRole('button', { name: 'Rechazar', exact: true }).click();
  await expect(nueva.getByText(/Rechazada por el proyectista/)).toBeVisible();
  await expect(await nombreDelProyecto(page)).toHaveValue('Edición manual');
});
