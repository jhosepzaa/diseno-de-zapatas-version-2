import { test, expect, type Page } from '@playwright/test';
import { readFileSync } from 'node:fs';
import path from 'node:path';

const paquete = path.resolve('../proyectos/Juliaca-lindero-revisado.lindero.json');
const fixture = path.resolve('e2e/fixtures/planta_manual.zapata.json');

async function abrirFixture(page: Page) {
  await page.goto('/');
  const p = JSON.parse(readFileSync(fixture, 'utf-8'));
  await page.evaluate(p => {
    localStorage.clear();
    const { terreno, nombre, unidades, materiales, elementos, grupos, criterios, plantillas, registro } = p;
    localStorage.setItem('zapata:planta:borrador:v1', JSON.stringify({
      nombre, unidades, materiales, elementos, terreno: { ...terreno, lote: terreno.lote.vertices },
      resto: { grupos, criterios, plantillas, registro: registro ?? [] },
    }));
  }, p);
  await page.reload();
  await page.getByRole('button', { name: 'Empezar', exact: true }).first().click();
  page.on('dialog', d => d.accept());
  await page.locator('input[aria-label="Abrir un proyecto en planta"]').setInputFiles(fixture);
  await expect(page.locator('.aviso-flotante')).toContainText('abierto');
}

test('lindero de Juliaca: vista previa, aplicación, archivo v2 y edición posterior', async ({ page, request }) => {
  const r = await request.post('/api/planta/proyecto/abrir', { data: JSON.parse(readFileSync(fixture, 'utf-8')) });
  expect(r.ok()).toBe(true); const inicial = await r.json();
  let llamadasIA = 0;
  page.on('request', req => { if (req.url().includes('/agente/') && req.method() === 'POST') llamadasIA++; });
  await abrirFixture(page);
  await page.getByRole('tab', { name: '01 Terreno' }).click();
  await page.getByRole('button', { name: 'Revisar lindero', exact: true }).click();
  const revision = page.getByRole('region', { name: 'Revisión del lindero', exact: true });
  await revision.getByLabel('Archivo de revisión del lindero').setInputFiles(paquete);
  await expect(revision.getByText(/11 vértices/)).toBeVisible();
  await expect(revision.locator('.lindero-referencia')).toHaveCount(30); // P8 tiene dos alas.
  await revision.getByText('Fuentes y confirmaciones', { exact: true }).click();
  await expect(revision.getByText(/Tramo recto I2–P3 confirmado/)).toBeVisible();
  await page.screenshot({ path: 'e2e/salida/lindero_revision.png', fullPage: true });
  await revision.getByRole('button', { name: 'Volver a editar terreno' }).click();
  await expect(page.getByRole('img', { name: `Límite del terreno de ${inicial.terreno.lote.vertices.length} vértices` })).toBeVisible();
  await page.getByRole('button', { name: 'Revisar lindero', exact: true }).click();
  await revision.getByLabel('Archivo de revisión del lindero').setInputFiles(paquete);
  await revision.getByRole('button', { name: 'Aceptar y aplicar lindero', exact: true }).click();
  await expect(revision.getByText(/Lindero aplicado al dibujo/)).toBeVisible();
  await revision.getByRole('button', { name: 'Volver a editar terreno' }).click();
  await expect(page.getByRole('img', { name: 'Límite del terreno de 11 vértices' })).toBeVisible();
  const promesa = page.waitForEvent('download');
  await page.locator('.cima-header').getByRole('button', { name: /Guardar/ }).click();
  const descarga = await promesa;
  const salida = path.resolve('e2e/salida/lindero_guardado.zapata.json'); await descarga.saveAs(salida);
  const guardado = JSON.parse(readFileSync(salida, 'utf-8'));
  expect(guardado.terreno.lote.vertices).toHaveLength(11);
  expect(guardado.revision_lindero.documento).toEqual({ ...JSON.parse(readFileSync(paquete, 'utf-8')), alineacion: null, frente: [], apoyos_etabs: [] });
  expect(guardado.revision_lindero.traza).toHaveLength(1 + inicial.elementos.length);
  expect(guardado.registro.at(-1)).toMatchObject({ autor: 'proyectista', accion: 'aplicar_lindero', respuesta: 'aceptada' });
  expect(guardado.elementos).toEqual(inicial.elementos);
  expect(guardado.materiales).toEqual(inicial.materiales);
  expect(guardado.terreno.suelo).toEqual(inicial.terreno.suelo);
  await page.locator('input[aria-label="Abrir un proyecto en planta"]').setInputFiles(salida);
  await expect(page.locator('.aviso-flotante')).toContainText('abierto');
  await page.getByRole('tab', { name: '01 Terreno' }).click();
  await page.getByRole('tab', { name: 'Lote', exact: true }).click();
  await page.getByLabel('X de V1', { exact: true }).fill('-12.5');
  await page.getByRole('button', { name: 'Revisar lindero', exact: true }).click();
  await expect(revision.getByText(/El contorno cambió después de la revisión/)).toBeVisible();
  await page.getByRole('button', { name: 'Deshacer', exact: true }).click();
  await expect(revision.getByText('El contorno coincide con la revisión aplicada.', { exact: true })).toBeVisible();
  expect(llamadasIA).toBe(0);
});

test('puede preparar el lindero sin suelo y sin importar referencias como elementos', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: /Empezar|Continuar/, exact: true }).first().click();
  await page.getByRole('tab', { name: '01 Terreno' }).click();
  await page.getByRole('button', { name: 'Revisar lindero', exact: true }).click();
  const revision = page.getByRole('region', { name: 'Revisión del lindero', exact: true });
  await revision.getByLabel('Archivo de revisión del lindero').setInputFiles(paquete);
  await revision.getByRole('button', { name: 'Aceptar y aplicar lindero', exact: true }).click();
  await expect(revision.getByText(/Lindero aplicado al dibujo/)).toBeVisible();
  await expect.poll(() => page.evaluate(() => JSON.parse(localStorage.getItem('zapata:planta:borrador:v1')!).terreno.lote.length)).toBe(11);
  const b = await page.evaluate(() => JSON.parse(localStorage.getItem('zapata:planta:borrador:v1')!));
  expect(b.terreno.suelo.qadm_kPa).toBeNull(); expect(b.terreno.suelo.Df_m).toBeNull();
  expect(b.elementos).toEqual([]);
  expect(b.resto.revision_lindero.documento.referencias_etabs).toHaveLength(29);
  const promesa = page.waitForEvent('download');
  await page.locator('.cima-header').getByRole('button', { name: /Guardar/ }).click();
  const descarga = await promesa;
  const salida = path.resolve('e2e/salida/lindero_borrador_guardado.zapata.json'); await descarga.saveAs(salida);
  const guardado = JSON.parse(readFileSync(salida, 'utf-8'));
  expect(guardado.borrador).toBe(true);
  expect(guardado.revision_lindero.documento.referencias_etabs).toHaveLength(29);
  expect(guardado.terreno.suelo.qadm_kPa).toBeNull();
});
