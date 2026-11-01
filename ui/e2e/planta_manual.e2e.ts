import { test, expect } from '@playwright/test';
import { readFileSync, existsSync } from 'node:fs';
import path from 'node:path';

// La fixture es el ejemplo de Aragón usado en tests/planta/test_c2_motor.py, no el EMS del edificio.
const fixture = path.resolve('e2e/fixtures/planta_manual.zapata.json');

test('grupo manual, aprobación, motor real y archivo de ida y vuelta', async ({ page }) => {
  const datos = JSON.parse(readFileSync(fixture, 'utf-8'));
  await page.goto('/');
  await page.getByRole('button', { name: /Empezar|Continuar/, exact: true }).first().click();
  await page.getByRole('tab', { name: '04 Proyecto completo' }).click();
  const barra = page.getByRole('toolbar', { name: 'Herramientas de la planta completa' });
  await barra.locator('input[type=file]').setInputFiles(fixture);
  await expect(page.getByLabel('Nombre del proyecto', { exact: true })).toHaveValue('C2');
  await page.getByLabel('Identificador del grupo').fill('G23');
  await page.getByRole('main', { name: 'Proyecto completo de cimentaciones' })
    .getByRole('combobox', { name: 'Tipología', exact: true }).selectOption('combinada');
  await page.getByText('C2 · columna', { exact: true }).click();
  await page.getByText('C3 · columna', { exact: true }).click();
  await page.getByText('Datos avanzados del grupo', { exact: true }).click();
  await page.getByLabel('Datos propios del grupo').fill(JSON.stringify(datos.plantillas.combinada));
  await page.getByRole('button', { name: 'Crear grupo pendiente' }).click();
  await expect(page.getByText('Aprobación del proyectista: pendiente.', { exact: false })).toBeVisible();
  await page.getByRole('button', { name: 'Aprobar G23' }).click();
  await expect(page.getByText('Aprobación del proyectista: aprobado.', { exact: false })).toBeVisible();
  await page.getByRole('button', { name: 'Diseñar planta aprobada' }).click();
  const resultados = page.getByRole('region', { name: 'Resultados del motor de planta' });
  await expect(resultados.getByText('NO VERIFICADA', { exact: true })).toBeVisible();
  await expect(resultados.getByRole('cell', { name: 'CONFORME', exact: true })).toBeVisible();
  await resultados.scrollIntoViewIfNeeded();
  await page.screenshot({ path: 'e2e/salida/manual_planta.png', fullPage: true });
  const promesa = page.waitForEvent('download');
  await barra.getByRole('button', { name: 'Guardar proyecto v2' }).click();
  const descarga = await promesa;
  const guardado = path.resolve('e2e/salida/manual_guardado.zapata.json');
  await descarga.saveAs(guardado);
  const json = JSON.parse(readFileSync(guardado, 'utf-8'));
  expect(json.grupos[0].aprobacion.estado).toBe('aprobado');
  expect(json.registro).toHaveLength(2);
  await page.getByRole('button', { name: 'Eliminar grupo', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Aprobar G23' })).toHaveCount(0);
  await barra.locator('input[type=file]').setInputFiles(guardado);
  await expect(page.getByRole('button', { name: 'Aprobar G23' })).toBeVisible();
  // Editar los datos invalida el resultado anterior en vez de presentarlo como vigente.
  await page.getByLabel('Nombre del proyecto', { exact: true }).fill('Proyecto editado');
  await expect(page.getByText(/Los datos cambiaron después del cálculo/)).not.toBeVisible();
  // Abrir un archivo limpia resultados: hay que volver a calcularlos.
  await expect(page.getByRole('region', { name: 'Resultados del motor de planta' })).toHaveCount(0);
});

test('importa elementos y aplica cargas con la lectura real guardada de ETABS', async ({ page }) => {
  const reciente = path.resolve('../.pytest_cache/manual_etabs_20261101.json');
  const lecturaPath = existsSync(reciente) ? reciente : path.resolve('../tests/etabs/datos/placa1a_lectura.json');
  const lectura = JSON.parse(readFileSync(lecturaPath, 'utf-8'));
  // Solo se sustituye la reapertura de ETABS: propuesta, asignación, conversión y aplicación
  // se ejecutan por la API real sobre la lectura obtenida en ETABS, sin analizarlo otra vez.
  await page.route('**/api/planta/etabs/leer', route => route.fulfill({ json: {
    lectura, resumen: { archivo: lectura.archivo, version_etabs: lectura.version_etabs,
      apoyos: lectura.apoyos.length, avisos: lectura.avisos, casos: lectura.casos.map((c: { nombre: string; tipo: string }) => [c.nombre, c.tipo]) },
    propuesta: { propuesta: { CM: ['CM'], CV: ['CV'], SX: ['Sismox'], SY: ['Sismoy'] }, motivos: {} },
  } }));
  const datos = JSON.parse(readFileSync(fixture, 'utf-8'));
  datos.nombre = 'Prueba de importación'; datos.elementos = []; datos.grupos = [];
  datos.terreno.lote = { vertices: [{ x_m: -1, y_m: -1 }, { x_m: 16, y_m: -1 }, { x_m: 16, y_m: 29 }, { x_m: -1, y_m: 29 }] };
  await page.goto('/');
  await page.getByRole('button', { name: /Empezar|Continuar/, exact: true }).first().click();
  await page.getByRole('tab', { name: '04 Proyecto completo' }).click();
  const barra = page.getByRole('toolbar', { name: 'Herramientas de la planta completa' });
  await barra.locator('input[type=file]').setInputFiles({ name: 'ejemplo-importacion.zapata.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(datos)) });
  await expect(page.getByLabel('Nombre del proyecto', { exact: true })).toHaveValue('Prueba de importación');
  await page.getByLabel('Ruta del modelo .EDB').fill(lectura.archivo);
  await page.getByRole('button', { name: 'Leer una copia en ETABS' }).click();
  await expect(page.getByText(/Superposiciones:/)).toBeVisible();
  await page.getByRole('checkbox', { name: /^C10 · columna/ }).check();
  await page.getByRole('checkbox', { name: /^C11 · columna/ }).check();
  await page.getByRole('button', { name: 'Aceptar elementos seleccionados' }).click();
  await page.getByRole('button', { name: 'Confirmar correspondencia de casos' }).click();
  await page.getByRole('button', { name: 'Ver cargas antes de aplicar' }).click();
  await expect(page.getByRole('checkbox', { name: 'Aplicar cargas a C10' })).toBeChecked();
  await page.getByRole('button', { name: 'Aceptar y aplicar cargas seleccionadas' }).click();
  await expect(page.getByRole('button', { name: 'Aceptar y aplicar cargas seleccionadas' })).toHaveCount(0);
  const promesa = page.waitForEvent('download');
  await barra.getByRole('button', { name: 'Guardar proyecto v2' }).click();
  const descarga = await promesa;
  const guardado = path.resolve('e2e/salida/manual_etabs.zapata.json');
  await descarga.saveAs(guardado);
  const json = JSON.parse(readFileSync(guardado, 'utf-8'));
  expect(json.elementos.map((e: { id: string }) => e.id)).toEqual(['C10', 'C11']);
  expect(json.elementos[0].cargas).toHaveLength(4);
  expect(json.elementos[0].cargas.find((c: { tipo: string }) => c.tipo === 'SX').etabs.casos).toEqual(['Sismox']);
  expect(json.registro.map((r: { accion: string }) => r.accion)).toEqual(['importar_elementos_etabs', 'aplicar_cargas_etabs']);
});
