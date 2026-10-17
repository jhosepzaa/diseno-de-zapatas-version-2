import {test,expect} from "@playwright/test";
import fs from "node:fs";
import path from "node:path";
import {calcular,vigilar,type Tipologia} from "./apoyo";
async function verifyPrint(page: import("@playwright/test").Page, name: string) {
 await page.emulateMedia({media:"print"});await page.setViewportSize({width:1032,height:760});
 expect(await page.evaluate(()=>document.documentElement.scrollWidth-document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
 const broken=await page.evaluate(()=>Array.from(document.querySelectorAll("th, tbody td:nth-child(2), tbody td:nth-child(3)")).flatMap(el=>{const text=el.textContent?.trim()??"";if(!text)return[];const range=document.createRange();range.selectNodeContents(el);const rects=Array.from(range.getClientRects()).filter(r=>r.width>0).sort((a,b)=>a.top-b.top);let lines=0,bottom=-Infinity;for(const r of rects){if(r.top>=bottom-1){lines++;bottom=r.bottom;}else bottom=Math.max(bottom,r.bottom);}return lines>text.split(/\s+/).length?[text]:[];}));expect(broken,"cabeceras, estados y cantidades legibles sin partir palabras/cifras").toEqual([]);
 await page.pdf({path:`e2e/salida/acero_${name}.pdf`,format:"A4",landscape:true,preferCSSPageSize:true,printBackground:true});
 fs.writeFileSync(`e2e/salida/acero_${name}.html`,await page.content(),"utf-8");
}
for(const type of ["aislada","combinada","conectada"] as Tipologia[]) test(`acero ${type}: propuesta real, detalle, 3D y memoria`,async({page})=>{
 const errors=vigilar(page);const source=JSON.parse(fs.readFileSync(path.resolve(`../docs/contratos/c3_c4_ciclo2/${type}_contexto_entrada.json`),"utf-8")).design;
 await page.goto("/");await expect(page.getByText("Motor conectado")).toBeVisible();
 await page.locator('input[type="file"]').first().setInputFiles({name:"proyecto.zapata.json",mimeType:"application/json",buffer:Buffer.from(JSON.stringify({formato:"zapata-proyecto",version:1,tipologia:type,peticion:source}))});
 await calcular(page,type);const close=page.getByRole("button",{name:"Cerrar datos"});if(await close.isVisible())await close.click();
 await page.getByRole("button",{name:"Propuestas y detalle de acero",exact:true}).click();
 await expect(page.getByRole("button",{name:"Generar propuesta de acero"})).toBeDisabled();
 const select=page.getByRole("combobox",{name:"Alternativa para acero"});const id=await select.locator("option").nth(1).getAttribute("value");expect(id).toBeTruthy();await select.selectOption(id!);
 if(type==="combinada")await page.getByRole("combobox",{name:"Orden de capas del acero"}).selectOption("LONGITUDINAL_ABAJO");
 const response=page.waitForResponse(r=>r.url().endsWith("/api/reinforcement/proposal"));await page.getByRole("button",{name:"Generar propuesta de acero"}).click();const res=await response;expect(res.status()).toBe(200);const scene=await res.json();expect(scene.paths.length).toBeGreaterThan(0);expect(scene.complete_detail).toBe(false);
 const detail=page.getByRole("region",{name:"Detalle geométrico del acero"});await expect(detail).toContainText(id!);await expect(detail.locator("polyline")).toHaveCount(scene.paths.length);
 if(type==="combinada"){
  const adjust=page.getByRole("button",{name:"Declarar centro propuesto por cabida"});await adjust.first().click();await expect(page.locator(".steel-workspace").getByRole("status")).toContainText("conservan la propuesta calculada anterior");
  const again=page.waitForResponse(r=>r.url().endsWith("/api/reinforcement/proposal"));await page.getByRole("button",{name:"Generar propuesta de acero"}).click();expect((await again).status()).toBe(200);
 }
 await page.getByRole("button",{name:"Acero 3D",exact:true}).click();await expect(detail.locator(".steel-3d canvas").first()).toBeVisible();
 await expect(detail.locator('.steel-3d .cima-view[data-model-ready="true"]')).toBeVisible();await detail.locator(".steel-3d").screenshot({path:`e2e/salida/acero_${type}_3D.png`});
 await page.getByRole("button",{name:"Planta XY",exact:true}).click();await page.setViewportSize({width:390,height:900});
 expect(await page.evaluate(()=>document.documentElement.scrollWidth-document.documentElement.clientWidth)).toBeLessThanOrEqual(0);await page.screenshot({path:`e2e/salida/acero_${type}_movil.png`,fullPage:true});
 const popup=page.waitForEvent("popup");await page.getByRole("button",{name:"Memoria de la propuesta",exact:true}).click();const report=await popup;await expect(report.locator("svg")).toHaveCount(3);await expect(report.locator("body")).toContainText(id!);await verifyPrint(report,type);await report.close();
 await page.getByRole("tab",{name:"Resultados",exact:true}).click();await page.getByRole("tab",{name:"Acero",exact:true}).click();await expect(page.getByRole("region",{name:"Detalle geométrico del acero"})).toContainText(id!);
 expect(errors).toEqual([]);
});

test("C3 ganchos y C4 comercial: geometría calculada, 3D y memoria gráfica",async({page})=>{
 const errors=vigilar(page);await page.goto("/");await expect(page.getByText("Motor conectado")).toBeVisible();await page.getByRole("button",{name:"Empezar",exact:true}).first().click();
 const close=page.getByRole("button",{name:"Cerrar datos"});if(await close.isVisible())await close.click();await page.getByRole("tab",{name:"C3 / C4",exact:true}).click();await page.getByRole("button",{name:"Completo",exact:true}).click();
 await page.getByRole("button",{name:"Ejemplo sintético · gancho 90°",exact:true}).click();await page.getByRole("button",{name:"Verificar detalle",exact:true}).click();await expect(page.getByRole("region",{name:"Resultado del detalle"})).toBeVisible();
 let response=page.waitForResponse(r=>r.url().endsWith("/api/column-transfer/scene"));await page.getByRole("button",{name:"Ver disposición y anclajes",exact:true}).click();let res=await response;expect(res.status()).toBe(200);let scene=await res.json();expect(scene.paths.some((p:{points:unknown[]})=>p.points.length>3)).toBe(true);
 await page.screenshot({path:"e2e/salida/acero_gancho90.png",fullPage:true});
 const small=JSON.parse(fs.readFileSync(path.resolve("src/steel/hook90.json"),"utf-8"));small.bars[0].designation='3/8"';small.bars[0].support_anchor.hook.inside_bend_diameter_mm=57;
 await page.locator('.detalle-import input').setInputFiles({name:"gancho-pequeno.json",mimeType:"application/json",buffer:Buffer.from(JSON.stringify({format:"CIMA-detalle-1",mode:"transfer",input:small}))});
 await page.getByRole("button",{name:"Verificar detalle",exact:true}).click();await expect(page.getByRole("button",{name:"Ver disposición y anclajes",exact:true})).toBeEnabled();
 response=page.waitForResponse(r=>r.url().endsWith("/api/column-transfer/scene"));await page.getByRole("button",{name:"Ver disposición y anclajes",exact:true}).click();scene=await(await response).json();
 await page.getByRole("button",{name:"Acero 3D",exact:true}).click();const ready=page.locator('.steel-3d .cima-view[data-model-ready="true"]');await expect(ready).toBeVisible();
 const segments=scene.paths.reduce((sum:number,p:{points:number[][]})=>sum+p.points.slice(1).filter((q:number[],i:number)=>Math.hypot(...q.map((v:number,j:number)=>v-p.points[i][j]))>1e-9).length,0);
 await expect(ready).toHaveAttribute("data-steel-segments",String(segments));await page.locator(".steel-3d").screenshot({path:"e2e/salida/acero_gancho_pequeno_3D.png"});

 const hookPopup=page.waitForEvent("popup");await page.getByRole("button",{name:"Memoria gráfica del acero",exact:true}).click();const hookReport=await hookPopup;await expect(hookReport.locator("svg")).toHaveCount(3);await verifyPrint(hookReport,"ganchos");await hookReport.close();
 await page.getByRole("button",{name:"C4 · Sección comercial",exact:true}).click();await page.getByRole("button",{name:"Usar ejemplo sintético",exact:true}).click();await page.getByRole("button",{name:"Verificar detalle",exact:true}).click();
 response=page.waitForResponse(r=>r.url().endsWith("/api/beam-layout/scene"));await page.getByRole("button",{name:"Ver disposición y anclajes",exact:true}).click();res=await response;expect(res.status()).toBe(200);scene=await res.json();expect(scene.paths.length).toBeGreaterThan(0);
 await page.getByRole("button",{name:"Acero 3D",exact:true}).click();await expect(page.locator(".steel-3d canvas").first()).toBeVisible();await expect(page.locator('.steel-3d .cima-view[data-model-ready="true"]')).toBeVisible();await page.locator(".steel-3d").screenshot({path:"e2e/salida/acero_C4_3D.png"});
 const popup=page.waitForEvent("popup");await page.getByRole("button",{name:"Memoria gráfica del acero",exact:true}).click();const report=await popup;await expect(report.locator("svg")).toHaveCount(3);await verifyPrint(report,"C4");await report.close();expect(errors).toEqual([]);
});
