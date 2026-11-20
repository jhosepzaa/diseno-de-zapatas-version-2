import {test,expect,type Page} from '@playwright/test';
import path from 'node:path';
import {vigilar} from './apoyo';

async function abrir(page:Page){
  await test.step('Abrir el documento',()=>page.goto('/',{waitUntil:'domcontentloaded'}));
  await test.step('Comprobar conexión real del motor',()=>expect(page.locator('.cima-header .salud')).toHaveAttribute('aria-label','Motor conectado'));
}
async function importar(page:Page){await page.getByLabel('Abrir un proyecto en planta').setInputFiles(path.resolve('../proyectos/Edificio-4-niveles/proyecto-importado.zapata.json'));await expect(page.locator('.aviso-flotante')).toContainText('abierto');}

test('Foundix: logo y favicon cargan y la marca vuelve a Terreno con el teclado', async ({ page }) => {
  await abrir(page);
  const marca = page.getByRole('button', { name: 'Foundix, ir a Terreno' });
  const logo = marca.locator('img');
  await expect(page).toHaveTitle('Foundix · Proyecto en planta');
  await expect(logo).toHaveAttribute('alt', 'Foundix');
  await expect.poll(() => logo.evaluate((img: HTMLImageElement) => img.naturalWidth)).toBeGreaterThan(0);

  const favicon = await page.locator('head link[rel="icon"]').evaluate(async (link: HTMLLinkElement) => {
    const img = new Image();
    img.src = link.href;
    await img.decode();
    return [img.naturalWidth, img.naturalHeight];
  });
  expect(favicon).toEqual([64, 64]);

  await page.getByRole('tab', { name: '02 Columnas y Placas' }).click();
  await marca.focus();
  await page.keyboard.press('Enter');
  await expect(page.getByRole('tab', { name: '01 Terreno' })).toHaveAttribute('aria-selected', 'true');

  for (const tema of ['claro', 'oscuro']) {
    if (tema === 'oscuro') await page.getByRole('button', { name: 'Cambiar a tema oscuro' }).click();
    for (const width of [1440, 320]) {
      await page.setViewportSize({ width, height: 844 });
      const caja = await logo.boundingBox();
      expect(caja && caja.x >= 0 && caja.x + caja.width <= width).toBeTruthy();
      await expect(logo).toBeVisible();
      await page.locator('.cima-header').screenshot({ path: `e2e/salida/foundix-${tema}-${width}.png` });
    }
  }
});

test('guía y teclado: orientan sin crear datos, grupos ni solicitudes al agente',async({page})=>{
  const errores=vigilar(page);let ia=0;const recursos:string[]=[];
  page.on('request',r=>{recursos.push(r.url());if(r.url().includes('/agente/')&&r.method()==='POST')ia++;});
  await abrir(page);
  expect(recursos.some(r=>r.includes('/assets/FoundationViewer-'))).toBe(false);
  await expect(page.getByRole('tab',{name:'01 Terreno'})).toHaveAttribute('aria-selected','true');
  await test.step('Abrir la guía',()=>page.locator('.guia-proyecto > summary').click());
  const guia=page.getByRole('region',{name:'Guía del proyecto'});
  await expect(guia).toContainText('Por completar:');
  if(process.env.E2E_MUTAR_GUIA==='1')await page.addStyleTag({content:'.guia-contenido li button {height:30px!important;min-height:0!important;}'});
  expect(await guia.locator('li button').evaluateAll(botones=>botones.every(b=>{
    const r=b.getBoundingClientRect();return Array.from(b.querySelectorAll('strong,small')).every(t=>{const s=t.getBoundingClientRect();return s.top>=r.top&&s.bottom<=r.bottom&&s.left>=r.left&&s.right<=r.right;});
  }))).toBe(true);
  const continuar=guia.getByRole('button',{name:/Continuar en Terreno/});
  expect(await continuar.evaluate(el=>{const r=el.getBoundingClientRect();const encima=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return encima===el||el.contains(encima);})).toBe(true);
  await test.step('Continuar sin escribir datos',()=>guia.getByRole('button',{name:/Continuar en Terreno/}).click());
  await expect(guia).not.toBeVisible();
  const terreno=page.getByRole('tab',{name:'01 Terreno'});
  await terreno.focus();await page.keyboard.press('ArrowRight');
  await expect(page.getByRole('tab',{name:'02 Columnas y Placas'})).toBeFocused();
  await expect(page.getByRole('tab',{name:'02 Columnas y Placas'})).toHaveAttribute('aria-selected','true');
  await page.keyboard.press('End');await expect(page.getByRole('tab',{name:'04 Agente'})).toBeFocused();
  await expect(page.getByRole('heading',{name:'Primero, prepara los datos del proyecto'})).toBeVisible();
  await page.keyboard.press('Home');await expect(terreno).toBeFocused();
  await page.locator('.guia-proyecto > summary').click();await page.keyboard.press('Escape');
  await expect(page.locator('.guia-proyecto > summary')).toBeFocused();
  await expect(guia).not.toBeVisible();
  expect(ia).toBe(0);expect(errores).toEqual([]);
});

test('proyecto importado: guía, privacidad, tema y pantalla estrecha sin ocultar acciones',async({page})=>{
  const errores=vigilar(page);let ia=0;
  page.on('request',r=>{if(r.url().includes('/agente/')&&r.method()==='POST')ia++;});
  await abrir(page);await importar(page);
  await page.locator('.guia-proyecto > summary').click();
  const guia=page.getByRole('region',{name:'Guía del proyecto'});
  await expect(guia).toContainText('38 elementos');await expect(guia).toContainText('0 grupos · 0 aprobados');
  await guia.getByRole('button',{name:/Consulta al agente/}).click();
  await expect(page.getByRole('heading',{name:'Entiende cada alternativa antes de decidir'})).toBeVisible();
  const estado=await (await page.request.get('/api/planta/agente/estado')).json();
  if(!estado.disponible){
    await expect(page.getByRole('button',{name:'Comprobar disponibilidad'})).toBeVisible();
    await page.getByRole('button',{name:'Comprobar disponibilidad'}).click();
    await expect(page.getByRole('button',{name:'Comprobar disponibilidad'})).toBeEnabled();
    await expect(page.getByText('La clave no se pega aquí.',{exact:false})).toBeVisible();
  }
  await expect(page.getByRole('note')).toContainText('Anthropic');
  await page.screenshot({path:'e2e/salida/experiencia-agente-claro.png',fullPage:true});
  await page.getByRole('button',{name:'Cambiar a tema oscuro'}).click();
  await expect(page.locator('html')).toHaveAttribute('data-theme','dark');
  await page.screenshot({path:'e2e/salida/experiencia-agente-oscuro.png',fullPage:true});
  await page.setViewportSize({width:390,height:844});
  for(const nombre of ['Guardar proyecto','Cambiar a tema claro']){
    const b=await page.locator('.cima-header').getByRole('button',{name:nombre,exact:true}).boundingBox();
    expect(b&&b.x>=0&&b.x+b.width<=390).toBeTruthy();
  }
  await page.locator('.guia-proyecto > summary').click();
  const caja=await guia.boundingBox();expect(caja&&caja.x>=0&&caja.x+caja.width<=390).toBeTruthy();
  await page.screenshot({path:'e2e/salida/experiencia-guia-movil.png',fullPage:true});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
  expect(ia).toBe(0);expect(errores).toEqual([]);
});

test('visor individual: se carga al solicitarlo y las acciones conservan contraste en ambos temas',async({page})=>{
  const recursos:string[]=[];page.on('request',r=>recursos.push(r.url()));
  await abrir(page);
  for(const tema of ['claro','oscuro']){
    if(tema==='oscuro')await page.getByRole('button',{name:'Cambiar a tema oscuro'}).click();
    const razones=await page.evaluate(()=>{
      const s=getComputedStyle(document.documentElement);
      const rgb=(nombre:string)=>{const x=document.createElement('span');x.style.color=s.getPropertyValue(nombre);document.body.append(x);const c=getComputedStyle(x).color.match(/[\d.]+/g)!.map(Number);x.remove();return c;};
      const luminancia=(c:number[])=>c.slice(0,3).map(v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4;}).reduce((a,v,i)=>a+v*[.2126,.7152,.0722][i],0);
      const ratio=(a:string,b:string)=>{const x=luminancia(rgb(a)),y=luminancia(rgb(b));return (Math.max(x,y)+.05)/(Math.min(x,y)+.05);};
      return [ratio('--ink','--panel'),ratio('--mute','--panel'),ratio('--on-acc','--acc')];
    });
    expect(Math.min(...razones)).toBeGreaterThanOrEqual(4.5);
  }
  await page.getByRole('tab',{name:/03.*Cimentaciones/}).click();
  await expect(page).toHaveTitle('Foundix · Zapata aislada');
  await expect(page.getByRole('toolbar',{name:'Herramientas de Cimentaciones'}).getByRole('button',{name:'Generar alternativas',exact:true})).toBeVisible();
  await expect(page.locator('.cima-centro canvas').first()).toBeVisible();
  expect(recursos.some(r=>r.includes('/assets/FoundationViewer-'))).toBe(true);
});
