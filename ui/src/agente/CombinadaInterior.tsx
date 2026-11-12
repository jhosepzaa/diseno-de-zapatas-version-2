import { TOP_COVER_CASES } from "../lib/opcionesDeclaraciones";

type Campos = Record<string, unknown>;
export type Eje = {
  label: string; column_a?: string; column_b?: string; far_footing?: { label: string };
  via_line?: string; via_columns?: string[]; via_distance_m?: number; axis_distance_m?: number;
  beam: Campos; depth_search?: { cover?: {case?: string; explicit_mm?: number}; stirrup_designation?: string; step_m?: number; max_factor?: number };
};
export type Interior = Campos & {label: string; columns: {label: string}[]};

const rangos = [
  ['width_min_m','Ancho mínimo'], ['width_max_m','Ancho máximo'], ['width_step_m','Paso de ancho'],
  ['h_min_m','Peralte mínimo'], ['h_max_m','Peralte máximo'], ['h_step_m','Paso de peralte'],
];
const pesos = [
  ['EN_CARGAS_DE_COLUMNA','Incluido en las cargas'], ['DESPRECIADO','Despreciado por declaración'],
  ['EXPLICITO','Explícito'],
];

export function DatosInterior({linea,unidad,cambiar}: {linea:Interior;unidad:string;cambiar:(l:Interior)=>void}) {
  return <fieldset><legend>Combinada {linea.label} · {linea.columns.map(c=>c.label).join(' + ')}</legend>
    {['longitudinal','transverse'].map((dir,i)=>{
      const campo='hook_type_'+dir;
      return <label key={campo}>Gancho {i===0?'longitudinal':'transversal'}
        <select value={String(linea[campo]??'')} onChange={e=>cambiar({...linea,[campo]:e.target.value||undefined})}>
          <option value="">Sin declarar</option><option value="ninguno">Recto</option><option value="90">90°</option><option value="180">180°</option>
        </select></label>;
    })}
    <p>Rangos de búsqueda en {unidad}. Los campos vacíos usan los límites del motor.</p>
    {rangos.map(([campo,nombre])=><label key={campo}>{nombre} ({unidad})
      <input type="number" step="any" min="0" value={String(linea[campo]??'')} onChange={e=>cambiar({...linea,[campo]:e.target.value?Number(e.target.value):undefined})}/>
    </label>)}
  </fieldset>;
}

export function DatosEje({eje,unidad,cambiar}:{eje:Eje;unidad:string;cambiar:(v:Eje)=>void}) {
  const peso=String(eje.beam.self_weight_mode??'');
  const busca=eje.depth_search;
  return <details><summary>Declaraciones de {eje.label}</summary>
    <label>Peso propio de {eje.label}<select value={peso} onChange={e=>cambiar({...eje,beam:{...eje.beam,self_weight_mode:e.target.value||undefined,
      soffit_above_base_m:e.target.value==='EXPLICITO'?eje.beam.soffit_above_base_m:undefined}})}>
      <option value="">Sin declarar</option>{pesos.filter(([k])=>!eje.via_line||k!=='EXPLICITO').map(([k,n])=><option key={k} value={k}>{n}</option>)}
    </select></label>
    {peso==='EXPLICITO'&&<label>Cota del fondo de {eje.label} ({unidad})<input type="number" step="any" value={String(eje.beam.soffit_above_base_m??'')}
      onChange={e=>cambiar({...eje,beam:{...eje.beam,soffit_above_base_m:e.target.value?Number(e.target.value):undefined}})}/></label>}
    {eje.via_line?<p>Dos vanos de sección fija. El motor admite peso incluido en las cargas o despreciado por declaración.</p>:
      <label><input type="checkbox" checked={busca!=null} onChange={e=>cambiar({...eje,depth_search:e.target.checked?{}:undefined})}/>Buscar peralte en {eje.label}</label>}
    {busca&&<>
      <label>Recubrimiento al estribo de {eje.label}<select value={busca.cover?.case??''} onChange={e=>cambiar({...eje,depth_search:{...busca,cover:{case:e.target.value||undefined}}})}>
        {TOP_COVER_CASES.map(o=><option key={o.value} value={o.value}>{o.label}</option>)}</select></label>
      <label>Recubrimiento explícito al estribo (mm)<input type="number" step="any" min="0" value={busca.cover?.explicit_mm??''}
        onChange={e=>cambiar({...eje,depth_search:{...busca,cover:{explicit_mm:e.target.value?Number(e.target.value):undefined}}})}/></label>
      <label>Designación del estribo de {eje.label}<input value={busca.stirrup_designation??''} onChange={e=>cambiar({...eje,depth_search:{...busca,stirrup_designation:e.target.value||undefined}})}/></label>
      <label>Paso de búsqueda ({unidad})<input type="number" step="any" min="0" value={busca.step_m??''} onChange={e=>cambiar({...eje,depth_search:{...busca,step_m:e.target.value?Number(e.target.value):undefined}})}/></label>
      <label>Factor máximo de h inicial<input type="number" step="any" min="1" value={busca.max_factor??''} onChange={e=>cambiar({...eje,depth_search:{...busca,max_factor:e.target.value?Number(e.target.value):undefined}})}/></label>
    </>}
  </details>;
}
