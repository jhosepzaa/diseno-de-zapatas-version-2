import { describe,it,expect,vi } from "vitest";
import { render,screen,fireEvent } from "@testing-library/react";
import SteelDetailView,{modelFromSteel} from "./SteelDetailView";
import type { SteelScene } from "./types";
import fixture from "./fixture.json";
const scene=fixture as SteelScene;
describe("detalle geométrico consumido",()=>{
 it("publica cantidades, espaciamientos diferentes y alcance sin cumplimiento inventado",()=>{
  render(<SteelDetailView scene={scene}/>);
  expect(screen.getByText(/NO ES PLANO DE CONSTRUCCION/)).toBeVisible();
  expect(screen.getByRole("img",{name:"Detalle de barras en XZ"})).toBeVisible();
  expect(document.querySelectorAll("circle").length).toBeGreaterThan(0);
  expect(screen.getAllByText(/separación física difiere/).length).toBeGreaterThan(0);
  expect(screen.getByText("s nominal / física (m)")).toBeVisible();
  fireEvent.click(screen.getByRole("button",{name:"Planta XY"}));
  expect(screen.getByRole("img",{name:"Detalle de barras en XY"})).toBeVisible();
 });
 it("selecciona opciones por clave del motor y respeta capas ocultas",()=>{
  const choose=vi.fn();render(<SteelDetailView scene={scene} onChoice={choose}/>);
  const g=scene.groups.find(g=>g.choices.length>1)!;
  fireEvent.change(screen.getByRole("combobox",{name:`Propuesta ${g.id}`}),{target:{value:g.choices[1].key}});
  expect(choose).toHaveBeenCalledWith(g.id,g.choices[1].key);
  const count=document.querySelectorAll("polyline").length;
  fireEvent.click(screen.getByRole("checkbox",{name:scene.groups[0].label}));
  expect(document.querySelectorAll("polyline").length).toBeLessThan(count);
 });
 it("adapta coordenadas y diámetro sin recalcular distribución física",()=>{
  const group=scene.groups[0];const path=scene.paths.find(p=>p.group===group.id)!;
  const model=modelFromSteel(scene,[group.id]);
  expect(model.barras.length).toBe(scene.paths.filter(p=>p.group===group.id).reduce((n,p)=>n+p.points.length-1,0));
  expect(model.barras[0].a).toEqual([path.points[0][0],path.points[0][2],-path.points[0][1]]);
  expect(model.barras[0].diametro).toBe(path.diameter_m);
  expect(model.estado).toBe(scene.source_status);
 });
});
