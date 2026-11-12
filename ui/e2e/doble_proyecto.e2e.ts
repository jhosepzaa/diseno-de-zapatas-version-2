import path from 'node:path';
import { readFileSync } from 'node:fs';
import { test, expect } from '@playwright/test';
import { vigilar } from './apoyo';

test('doble importado: cuatro columnas, dos vanos por eje, aprobación, memoria y reapertura', async ({ page }) => {
  page.on('dialog', dialog => dialog.accept());
  const errores = vigilar(page);
  const llamadasAgente: string[] = [];
  page.on('request', r => {
    if (r.method() === 'POST' && r.url().includes('/agente/')) llamadasAgente.push(r.url());
  });
  await page.goto('/');
  await expect(page.locator('.cima-header .salud.ok')).toBeVisible();
  const apertura=page.waitForResponse(r=>r.url().endsWith('/api/proyecto-planta/archivo/abrir')&&r.request().method()==='POST');
  await page.getByLabel('Abrir un proyecto en planta').setInputFiles(path.resolve('../proyectos/Edificio-4-niveles/proyecto-importado.zapata.json'));
  const respuestaApertura=await apertura;
  expect(respuestaApertura.status()).toBe(200);
  const contenido=await respuestaApertura.json();
  expect(contenido.proyecto.elementos.length).toBeGreaterThan(0);
  await expect(page.getByRole('status').filter({hasText:'abierto'})).toBeVisible();
  const cimentaciones=page.getByRole('tab',{name:/03.*Cimentaciones/});
  if(await cimentaciones.getAttribute('aria-selected')!=='true')await cimentaciones.click();
  const proyecto = page.getByRole('button',{name:'Proyecto en planta'});
  if (await proyecto.count()) await proyecto.click();
  await page.getByRole('button',{name:'Doble lindero',exact:true}).click();
  const revisar = page.getByRole('button',{name:'Revisar conexiones del proyecto'});
  await revisar.click();
  const tabla = page.getByRole('table',{name:'Vigas propuestas del doble lindero'});
  await expect(tabla.locator('tbody tr')).toHaveCount(6);
  await expect(tabla).toContainText('56 → 79 → 84 → 61');
  await expect(tabla).toContainText('46 → 89 → 94 → 51');
  const crear = page.getByRole('button',{name:'Crear grupo doble pendiente'});
  await expect(crear).toBeDisabled();
  // Declaraciones para esta copia efímera. No se escriben en el edificio importado.
  const central = page.getByRole('group',{name:/Combinada C4/});
  await central.getByLabel('Gancho longitudinal').selectOption('90');
  await central.getByLabel('Gancho transversal').selectOption('90');
  for (const [campo,valor] of [['Ancho mínimo','1.80'],['Ancho máximo','1.80'],['Paso de ancho','0.1'],
      ['Peralte mínimo','0.60'],['Peralte máximo','0.60'],['Paso de peralte','0.1']]) {
    await central.getByLabel(campo).fill(valor);
  }
  for (let i=1;i<=6;i++) {
    const eje='Eje'+i;
    await page.getByLabel('Peralte efectivo d de '+eje,{exact:true}).fill(i<3?'0.30':'0.85');
    await page.getByText('Declaraciones de '+eje,{exact:true}).click();
    const peso=page.getByRole('combobox',{name:'Peso propio de '+eje,exact:true});
    if(i<=2) await expect(peso.locator('option[value="EXPLICITO"]')).toHaveCount(0);
    await peso.selectOption('DESPRECIADO');
  }
  await page.getByLabel('Apoyo de las vigas').selectOption('SIN_APOYO');
  await page.getByLabel('Recubrimiento superior del doble lindero').selectOption('contacto_suelo_barras_pequenas');
  await page.getByText('Declaraciones del proyectista (no se responden automáticamente)',{exact:true}).click();
  await page.getByLabel('Máximo de sistemas a evaluar').fill('1');
  await page.getByRole('button',{name:'Guardar declaraciones en el proyecto'}).click();
  await expect(page.getByRole('status').filter({hasText:'Declaraciones guardadas'})).toBeVisible();
  await revisar.click();
  await expect(crear).toBeEnabled();
  await central.scrollIntoViewIfNeeded();
  await page.screenshot({path:'e2e/salida/doble-cuatro-revision.png',fullPage:true});
  await page.getByRole('button',{name:'Verificar geometría y probar'}).click();
  const resultado=page.getByRole('region',{name:'Resultado del enlace doble'});
  await expect(resultado).toContainText('Geometrías aceptadas por el motor');
  await resultado.getByText('Trazas del motor y de planta').click();
  await crear.click();
  await expect(page.getByRole('status').filter({hasText:'G1 creado PENDIENTE'})).toBeVisible();
  await page.getByRole('button',{name:'Volver al proyecto'}).click();
  await page.getByRole('button',{name:'Grupo G1',exact:true}).click();
  await page.getByLabel('Detalle del grupo G1').getByRole('button',{name:'Aprobar',exact:true}).click();
  const memorias=page.waitForEvent('popup');
  await page.getByRole('button',{name:'Memoria del proyecto',exact:true}).click();
  const memoria=await memorias;
  await expect(memoria.locator('body')).toContainText('G1');
  await memoria.close();
  const descarga=page.waitForEvent('download');
  await page.locator('.cima-header').getByRole('button',{name:'Guardar proyecto',exact:true}).click();
  const archivo=(await (await descarga).path())!;
  const guardado=JSON.parse(readFileSync(archivo,'utf8'));
  const g=guardado.grupos[0];
  expect(g.aprobacion.estado).toBe('aprobado');
  expect(g.peticion.beams[0].via_columns).toEqual(['79','84']);
  expect(g.peticion.far_lines[0].columns).toHaveLength(4);
  expect(guardado.plantillas.doble_lindero.beams[0].via_distance_m).toBeUndefined();
  await page.getByLabel('Abrir un proyecto en planta').setInputFiles(archivo);
  await expect(page.getByRole('status').filter({hasText:'abierto'})).toBeVisible();
  await page.getByRole('button',{name:'Doble lindero',exact:true}).click();
  await revisar.click();
  await expect(page.getByLabel('Peralte efectivo d de Eje1',{exact:true})).toHaveValue('0.3');
  await expect(tabla).toContainText('56 → 79 → 84 → 61');
  expect(llamadasAgente).toEqual([]);
  expect(errores).toEqual([]);
});
