import {test,expect} from '@playwright/test';
import path from 'node:path';
import {vigilar} from './apoyo';

// «Nuevo proyecto» (2026-11-14): vacía el proyecto en planta, con confirmación si hay cambios sin guardar.
test('nuevo proyecto: pide confirmación con cambios sin guardar y vuelve al terreno vacío',async({page})=>{
  const errores=vigilar(page);
  await page.goto('/',{waitUntil:'domcontentloaded'});
  await expect(page.locator('.cima-header .salud')).toHaveAttribute('aria-label','Motor conectado');
  await page.getByLabel('Abrir un proyecto en planta').setInputFiles(path.resolve('../proyectos/Edificio-4-niveles/proyecto-importado.zapata.json'));
  await expect(page.locator('.aviso-flotante')).toContainText('abierto');
  const nombre=await page.locator('.brand-proyecto .sub').textContent();
  expect(nombre).not.toBe('Proyecto en planta sin nombre');
  const nuevo=page.locator('.cima-header').getByRole('button',{name:'Nuevo proyecto',exact:true});

  // Recién abierto no hay cambios: no pregunta y vacía el proyecto.
  let preguntas=0;
  page.on('dialog',d=>{preguntas++;d.dismiss();});
  await nuevo.click();
  await expect(page.locator('.brand-proyecto .sub')).toHaveText('Proyecto en planta sin nombre');
  await expect(page.getByRole('tab',{name:'01 Terreno'})).toHaveAttribute('aria-selected','true');
  await expect(page.locator('.aviso-flotante')).toContainText('Proyecto nuevo');
  expect(preguntas).toBe(0);

  // Con un lote dibujado hay cambios sin guardar: cancelar los conserva.
  await page.getByTitle(/^Empezar el lote como rect./).click();
  await expect(page.locator('.sin-guardar')).toBeVisible();
  await nuevo.click();
  expect(preguntas).toBe(1);
  await expect(page.locator('.sin-guardar')).toBeVisible();

  // Aceptar lo vacía.
  page.removeAllListeners('dialog');
  page.once('dialog',d=>d.accept());
  await nuevo.click();
  await expect(page.locator('.sin-guardar')).toHaveCount(0);

  // En pantalla estrecha el botón sigue dentro de la cabecera.
  await page.setViewportSize({width:390,height:844});
  const b=await nuevo.boundingBox();
  expect(b&&b.x>=0&&b.x+b.width<=390).toBeTruthy();
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
  expect(errores).toEqual([]);
});
