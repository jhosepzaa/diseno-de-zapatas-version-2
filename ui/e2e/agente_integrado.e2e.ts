import { test, expect } from '@playwright/test';
import { readFileSync } from 'node:fs';
import path from 'node:path';

// Requiere el servidor tests.agente.servidor_integracion: solo la conversación es simulada.
// Sesiones, revisiones, tarjetas, registro y validación pasan por la API real.
test.skip(process.env.E2E_AGENTE_SIMULADO !== '1', 'Servidor de conversación simulada requerido; nunca ejecuta el proveedor real.');
const fixture = path.resolve('e2e/fixtures/planta_manual.zapata.json');

test('panel integrado: propone, acepta y conserva el registro al guardar, sin cambiar ingeniería', async ({ page, request }) => {
  const apertura = await request.post('/api/planta/proyecto/abrir', { data: JSON.parse(readFileSync(fixture, 'utf-8')) });
  expect(apertura.ok()).toBe(true);
  const inicial = await apertura.json(); // Misma normalización Pydantic antes y después.
  let sesiones = 0;
  page.on('request', r => { if (r.method() === 'POST' && r.url().endsWith('/agente/sesion')) sesiones++; });
  await page.goto('/');
  await page.getByRole('button', { name: /Empezar|Continuar/, exact: true }).first().click();
  await page.getByRole('tab', { name: '04 Proyecto completo' }).click();
  const barra = page.getByRole('toolbar', { name: 'Herramientas de la planta completa' });
  await barra.locator('input[type=file]').setInputFiles(fixture);
  await expect(page.getByLabel('Nombre del proyecto', { exact: true })).toHaveValue('C2');
  const asistente = page.getByRole('region', { name: 'Asistente del proyecto completo' });
  await expect(asistente.getByText(/salen de esta máquina/)).toBeVisible();
  expect(sesiones).toBe(0);
  await asistente.getByRole('button', { name: 'Activar el agente' }).click();
  await asistente.getByLabel('Mensaje para el agente').fill('Propón un nombre');
  await asistente.getByRole('button', { name: 'Enviar', exact: true }).click();
  await expect(asistente.getByText('Renombrar ejemplo', { exact: true })).toBeVisible();
  await expect(page.getByLabel('Nombre del proyecto', { exact: true })).toHaveValue('C2');
  await asistente.getByRole('button', { name: 'Aceptar', exact: true }).click();
  await expect(page.getByLabel('Nombre del proyecto', { exact: true })).toHaveValue('Ejemplo revisado por el proyectista');
  const descargaPrometida = page.waitForEvent('download');
  await barra.getByRole('button', { name: 'Guardar proyecto v2' }).click();
  const descarga = await descargaPrometida;
  const salida = path.resolve('e2e/salida/agente_integrado.zapata.json');
  await descarga.saveAs(salida);
  const guardado = JSON.parse(readFileSync(salida, 'utf-8'));
  expect(guardado.registro[0]).toMatchObject({ autor: 'agente', accion: 'cambiar_dato', respuesta: 'aceptada' });
  expect(guardado.terreno.suelo.qadm_kPa).toEqual(inicial.terreno.suelo.qadm_kPa);
  expect(guardado.materiales).toEqual(inicial.materiales);
  expect(guardado.elementos).toEqual(inicial.elementos);
  await asistente.scrollIntoViewIfNeeded();
  await page.screenshot({ path: 'e2e/salida/agente_integrado.png', fullPage: true });
});

test('una edición manual inhabilita la tarjeta anterior y sincroniza antes de una nueva propuesta', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: /Empezar|Continuar/, exact: true }).first().click();
  await page.getByRole('tab', { name: '04 Proyecto completo' }).click();
  await page.getByRole('toolbar', { name: 'Herramientas de la planta completa' }).locator('input[type=file]').setInputFiles(fixture);
  await expect(page.getByLabel('Nombre del proyecto', { exact: true })).toHaveValue('C2');
  const asistente = page.getByRole('region', { name: 'Asistente del proyecto completo' });
  await asistente.getByRole('button', { name: 'Activar el agente' }).click();
  await asistente.getByLabel('Mensaje para el agente').fill('Proponer');
  await asistente.getByRole('button', { name: 'Enviar', exact: true }).click();
  const vieja = asistente.getByRole('article', { name: 'Propuesta T1' });
  await expect(vieja.getByRole('button', { name: 'Aceptar', exact: true })).toBeEnabled();
  await page.getByLabel('Nombre del proyecto', { exact: true }).fill('Edición manual');
  await expect(vieja.getByRole('button', { name: 'Aceptar', exact: true })).toBeDisabled();
  await asistente.getByLabel('Mensaje para el agente').fill('Proponer con el proyecto actual');
  await asistente.getByRole('button', { name: 'Enviar', exact: true }).click();
  const nueva = asistente.getByRole('article', { name: 'Propuesta T2' });
  await expect(nueva.getByRole('button', { name: 'Aceptar', exact: true })).toBeEnabled();
  await expect(vieja.getByRole('button', { name: 'Aceptar', exact: true })).toBeDisabled();
  await nueva.getByRole('button', { name: 'Rechazar', exact: true }).click();
  await expect(nueva.getByText(/Rechazada por el proyectista/)).toBeVisible();
  await expect(page.getByLabel('Nombre del proyecto', { exact: true })).toHaveValue('Edición manual');
});
