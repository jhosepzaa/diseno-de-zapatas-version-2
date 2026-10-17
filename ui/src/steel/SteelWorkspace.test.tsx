import {describe,it,expect,vi} from "vitest";
import {render,screen,fireEvent,waitFor} from "@testing-library/react";
import {useState} from "react";
import SteelWorkspace,{emptySteel} from "./SteelWorkspace";
import fixture from "./fixture.json";
function Host({source={foundation_type:"aislada" as const,design:{name:"original"}}}){const [session,update]=useState(emptySteel);return <SteelWorkspace source={source} alternatives={[{id:"ALT-001",status:"NO VERIFICADO"}]} session={session} update={update}/>;}
describe("propuesta calculada",()=>{
 it("exige selección explícita y conserva el cuerpo calculado para memoria tras editar",async()=>{
  const fetcher=vi.fn().mockResolvedValueOnce(new Response(JSON.stringify(fixture),{status:200})).mockResolvedValueOnce(new Response("<h1>Propuesta original</h1>",{status:200}));vi.stubGlobal("fetch",fetcher);
  const popup={document:{body:{textContent:""},open:vi.fn(),write:vi.fn(),close:vi.fn()}};vi.spyOn(window,"open").mockReturnValue(popup as unknown as Window);
  const {rerender}=render(<Host/>);expect(screen.getByRole("button",{name:"Generar propuesta de acero"})).toBeDisabled();
  fireEvent.change(screen.getByRole("combobox",{name:"Alternativa para acero"}),{target:{value:"ALT-001"}});fireEvent.click(screen.getByRole("button",{name:"Generar propuesta de acero"}));
  await screen.findByRole("region",{name:"Detalle geométrico del acero"});const original=fetcher.mock.calls[0][1].body;
  rerender(<Host source={{foundation_type:"aislada",design:{name:"editada"}}}/>);expect(screen.getByRole("status")).toHaveTextContent("datos cambiaron");
  fireEvent.click(screen.getByRole("button",{name:"Memoria de la propuesta"}));await waitFor(()=>expect(fetcher).toHaveBeenCalledTimes(2));expect(fetcher.mock.calls[1][1].body).toBe(original);
 });
 it("presenta 422 sin fabricar una propuesta",async()=>{
  vi.stubGlobal("fetch",vi.fn().mockResolvedValue(new Response(JSON.stringify({detail:"Alternativa inexistente"}),{status:422})));
  render(<Host/>);fireEvent.change(screen.getByRole("combobox",{name:"Alternativa para acero"}),{target:{value:"ALT-001"}});fireEvent.click(screen.getByRole("button",{name:"Generar propuesta de acero"}));
  expect(await screen.findByRole("alert")).toHaveTextContent("Alternativa inexistente");expect(screen.queryByRole("region",{name:"Detalle geométrico del acero"})).toBeNull();
 });
});
