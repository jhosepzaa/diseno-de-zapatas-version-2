import { useRef, useState } from "react";
import DobleLindero from "../components/DobleLindero";
import { TOP_COVER_CASES } from "../lib/opcionesDeclaraciones";
import { desdeProyectoV2, proyectoV2, type BorradorPlanta } from "../lib/proyectoPlanta";
import type { FilaGrupoPlanta, GrupoPlanta, TraceEntry } from "../lib/api";
import './DobleProyecto.css';

type Viga = { label: string; column_a?: string; column_b?: string; far_footing?: { label: string }; axis_distance_m?: number; beam: Record<string, unknown> };
type Peticion = { beams: Viga[]; line_a: { strip: Record<string, unknown> }; line_b: { strip: Record<string, unknown> }; top_cover?: Record<string, unknown> } & Record<string, unknown>;
type Vista = { peticion: Peticion; datos_faltantes: string[]; puede_crear: boolean; revision_proyecto: string; revision_peticion: string; contencion_previa: TraceEntry[] };
const CAMPOS:Record<string,string>={d_m:'peralte efectivo d',support_mode:'apoyo de viga',self_weight_mode:'peso propio'};
async function post<T>(ruta: string, datos: unknown): Promise<T> {
  const r=await fetch(`/api/planta/doble-lindero/${ruta}`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(datos)});
  const d=await r.json(); if(!r.ok)throw new Error(typeof d.detail==="string" ? d.detail : JSON.stringify(d.detail)); return d as T;
}

export default function DobleProyecto({ borrador, onCambio, onVolver, peticionInicial }: {
  borrador:BorradorPlanta; onCambio:(b:BorradorPlanta)=>void; onVolver:()=>void; peticionInicial?:Record<string,unknown>|null;
}) {
  const [independiente,setIndependiente]=useState(false);
  const [peticion,setPeticion]=useState<Peticion|null>((peticionInicial as Peticion|null)??null);
  const [vista,setVista]=useState<Vista|null>(null);
  const [resultado,setResultado]=useState<{evaluacion:FilaGrupoPlanta;traza_rechazadas:Record<string,TraceEntry[]>}|null>(null);
  const [error,setError]=useState<string|null>(null); const [ocupado,setOcupado]=useState(false);
  const proyecto=proyectoV2(borrador); const firma=JSON.stringify(proyecto); const actual=useRef(firma); actual.current=firma;
  const [firmaVista,setFirmaVista]=useState("");
  const vigente=firmaVista===firma && vista?.peticion===peticion;
  async function revisar() {
    setOcupado(true);setError(null);setResultado(null);
    try { const v=await post<Vista>("vista-previa",{proyecto,peticion}); if(actual.current!==firma)throw new Error("El proyecto cambió; repita la revisión."); setVista(v);setPeticion(v.peticion);setFirmaVista(firma); }
    catch(e){setError(String(e));}finally{setOcupado(false);}
  }
  async function crear() {
    if(!vista)return;setOcupado(true);setError(null);
    try { const r=await post<{proyecto:Record<string,unknown>;grupo:string}>("crear",{proyecto,peticion,revision_proyecto:vista.revision_proyecto,revision_peticion:vista.revision_peticion});
      if(actual.current!==firma)throw new Error("El proyecto cambió; no se aplica una creación obsoleta.");
      onCambio(desdeProyectoV2(borrador,r.proyecto));setVista(null);setError(`${r.grupo} creado PENDIENTE de aprobación. Crear no verifica la cimentación.`);
    }catch(e){setError(String(e));}finally{setOcupado(false);}
  }
  async function probar() {
    setOcupado(true);setError(null);
    try {const r=await post<{evaluacion:FilaGrupoPlanta;traza_rechazadas:Record<string,TraceEntry[]>}>("probar",{proyecto,peticion});
      if(actual.current!==firma)throw new Error("El resultado corresponde a datos anteriores.");setResultado(r);
    }catch(e){setError(String(e));}finally{setOcupado(false);}
  }
  async function guardar() {
    setOcupado(true);setError(null);
    try {const r=await post<{proyecto:Record<string,unknown>}>("guardar-plantilla",{proyecto,peticion});
      if(actual.current!==firma)throw new Error("El proyecto cambió; no se reemplazan sus datos.");
      onCambio(desdeProyectoV2(borrador,r.proyecto));setVista(null);setError("Declaraciones guardadas en el proyecto. Los pendientes siguen abiertos; revise de nuevo antes de crear.");
    }catch(e){setError(String(e));}finally{setOcupado(false);}
  }
  function vigas(campo:string,valor:unknown) {if(!peticion)return;setPeticion({...peticion,beams:peticion.beams.map(v=>({...v,beam:{...v.beam,[campo]:valor,...(campo==='self_weight_mode'&&valor!=='EXPLICITO'?{soffit_above_base_m:undefined}:{})}}))});setResultado(null);}
  function declarar(id:string,valor:boolean) {
    const fecha=new Date().toISOString();const grupos=(borrador.resto.grupos??[]) as GrupoPlanta[];
    onCambio({...borrador,elementos:borrador.elementos.map(e=>e.id===id?{...e,tension_punching_declared:valor}:e),resto:{...borrador.resto,
      grupos:grupos.map(g=>g.miembros.includes(id)?{...g,aprobacion:{estado:"pendiente"},alternativa_elegida:null}:g),
      registro:[...((borrador.resto.registro??[]) as unknown[]),{id:`L9-${id}-${fecha}`,fecha,autor:"proyectista",accion:"declarar_punzonamiento_traccion",resumen:`${id}: L9 ${valor?"declarado":"retirado"}`,justificacion:"Declaración manual del proyectista; INFO no es una verificación calculada ni levanta un FAIL.",respuesta:"aceptada",respondida_en:fecha}]}});
    setResultado(null);
  }
  if(independiente)return <DobleLindero onVolver={()=>setIndependiente(false)}/>;
  return <><div className="cima-cinta" role="toolbar" aria-label="Herramientas de enlace doble"><div className="fila-botones"><button onClick={onVolver}>Volver al proyecto</button><button title="Ensayo del motor con un archivo independiente; no verifica el lindero del proyecto" onClick={()=>setIndependiente(true)}>Ensayo independiente con JSON (sin revisar el lote)</button></div></div>
    <section className="doble-lindero doble-proyecto" aria-label="Doble lindero desde el proyecto" aria-busy={ocupado}>
    <h2>Conectar doble lindero con el proyecto importado</h2>
    <p>Las líneas, reacciones originales y cruces salen del proyecto. La plantilla propone las conexiones; revisarlas no crea ni aprueba grupos.</p>
    <button disabled={!proyecto||ocupado} onClick={()=>void revisar()}>Revisar conexiones del proyecto</button>
    {error&&<p role="status">{error}</p>}
    {peticion&&<fieldset disabled={ocupado} style={{border:0,padding:0,minWidth:0}}>
      <p>{((borrador.resto.registro??[]) as {accion?:string;respuesta?:string}[]).some(r=>r.accion==='declarar_predimensionamiento_vigas'&&r.respuesta==='aceptada')
        ? 'Plantilla guardada con h inicial = distancia entre ejes / 7 y el ancho anterior de columna. La decisión posterior V1 modificó ese límite: esta plantilla necesita actualizarse con la entrega del motor.'
        : 'Las secciones proceden de la plantilla declarada; no se adopta automáticamente la regla L/7 de otro proyecto.'} El motor dispone de búsqueda de peralte cuando se declara depth_search. Este panel conserva la sección fija hasta adaptar su contrato; no completa d ni adopta los datos del ensayo.</p>
      <div className="doble-tabla"><table aria-label="Vigas propuestas del doble lindero"><thead><tr><th>Viga</th><th>Extremos</th><th>Entre ejes ({borrador.unidades.length})</th><th>b</th><th>h preliminar</th><th>d declarado</th></tr></thead><tbody>
        {peticion.beams.map((v,i)=><tr key={v.label}><td>{v.label}</td><td>{v.column_a??v.column_b} → {v.far_footing?.label??v.column_b}</td><td>{v.axis_distance_m?.toFixed(3)}</td><td>{Number(v.beam.b_m).toFixed(3)}</td><td>{Number(v.beam.h_m).toFixed(3)}</td><td>
          <input type="number" min="0" step="any" aria-label={`Peralte efectivo d de ${v.label}`} value={v.beam.d_m==null?"":String(v.beam.d_m)} onChange={e=>{const n=e.target.value?Number(e.target.value):undefined;setPeticion({...peticion,beams:peticion.beams.map((a,j)=>j===i?{...a,beam:{...a.beam,d_m:n}}:a)});setResultado(null);}}/></td></tr>)}
      </tbody></table></div>
      <label>Peso propio de las vigas<select aria-label="Peso propio de las vigas" value={String(peticion.beams[0]?.beam.self_weight_mode??"")} onChange={e=>vigas("self_weight_mode",e.target.value||undefined)}>
        <option value="">Sin declarar</option><option value="EXPLICITO">Explícito</option><option value="EN_CARGAS_DE_COLUMNA">Incluido en las cargas</option><option value="DESPRECIADO">Despreciado por declaración</option></select></label>
      <label>Apoyo de las vigas<select aria-label="Apoyo de las vigas" value={String(peticion.beams[0]?.beam.support_mode??"")} onChange={e=>vigas("support_mode",e.target.value||undefined)}><option value="">Sin declarar</option><option value="SIN_APOYO">Sin apoyo en el terreno</option></select></label>
      {peticion.beams[0]?.beam.self_weight_mode==="EXPLICITO"&&<label>Cota del fondo sobre la base ({borrador.unidades.length})<input type="number" step="any" aria-label="Cota del fondo de las vigas" value={peticion.beams[0].beam.soffit_above_base_m==null?"":String(peticion.beams[0].beam.soffit_above_base_m)} onChange={e=>vigas("soffit_above_base_m",e.target.value?Number(e.target.value):undefined)}/></label>}
      <label>Recubrimiento superior<select aria-label="Recubrimiento superior del doble lindero" value={String(peticion.top_cover?.case??"")} onChange={e=>setPeticion({...peticion,top_cover:{case:e.target.value||null}})}>{TOP_COVER_CASES.map(o=><option key={o.value} value={o.value}>{o.label}</option>)}</select></label>
      <details><summary>Declaraciones del proyectista (no se responden automáticamente)</summary>
        <label>Rigidez de las vigas<select aria-label="Rigidez de las vigas" value={String(peticion.beams[0]?.beam.stiffness_declaration??"")} onChange={e=>vigas("stiffness_declaration",e.target.value||undefined)}><option value="">Sin evaluar</option><option value="DECLARADA_POR_PROYECTISTA">Declaro evaluación de rigidez</option></select></label>
        <label>Rigidez longitudinal de las corridas<select aria-label="Rigidez de las corridas dobles" value={String(peticion.line_a.strip.rigid_body_declaration??"NO_EVALUADA")} onChange={e=>setPeticion({...peticion,line_a:{...peticion.line_a,strip:{...peticion.line_a.strip,rigid_body_declaration:e.target.value}},line_b:{...peticion.line_b,strip:{...peticion.line_b.strip,rigid_body_declaration:e.target.value}}})}><option value="NO_EVALUADA">Sin evaluar · NO VERIFICADA</option><option value="CUERPO_RIGIDO">Declaro cuerpo rígido</option></select></label>
        <p>L9: declaración de punzonamiento con columna en tracción. No es cálculo ni levanta un FAIL. Cambiarla devuelve sus grupos a pendiente.</p>
        {borrador.elementos.filter(e=>e.tipo==="columna"||e.tipo==="placa").map(e=><label key={e.id}><input type="checkbox" checked={e.tension_punching_declared??false} onChange={a=>declarar(e.id,a.target.checked)}/>Declaro revisión de punzonamiento en tracción para {e.id}</label>)}
      </details>
      <button disabled={ocupado} onClick={()=>void guardar()}>Guardar declaraciones en el proyecto</button>
    </fieldset>}
    {vista&&<>
      <h3>Revisión de datos y lindero</h3>
      {!vigente&&<p role="status">Los datos cambiaron: revise de nuevo antes de crear.</p>}
      {vista.datos_faltantes.length>0&&<details><summary>Datos por declarar ({vista.datos_faltantes.length})</summary><ul>{vista.datos_faltantes.map((f,i)=><li key={i}>{f.replace(/^beams\.(\d+)\.beam\.([^:]+):\s*(.*)$/,(_m,n,c,m)=>`${peticion?.beams[Number(n)]?.label??n}: ${CAMPOS[c]??c}${m==='Field required'?' sin declarar':`: ${m}`}`)}</li>)}</ul></details>}
      {vista.contencion_previa.filter(t=>t.status==="FAIL").map(t=><p className="note fail" key={`${t.scope}/${t.id}`}>RECHAZADA por contención. {t.equation_substituted}</p>)}
      <button disabled={ocupado||!vigente||!vista.puede_crear} onClick={()=>void crear()}>Crear grupo doble pendiente</button>
      <button disabled={ocupado||!vigente} onClick={()=>void probar()}>Verificar geometría y probar</button>
    </>}
    {resultado&&<div role="region" aria-label="Resultado del enlace doble"><h3>{resultado.evaluacion.status_label??"Sin diseño"}</h3>
      {resultado.evaluacion.motivos.map(m=><p key={m}>{m}</p>)}{resultado.evaluacion.datos_faltantes.map(m=><p key={m}>{m}</p>)}
      <p>Geometrías aceptadas por el motor: {resultado.evaluacion.aceptadas_por_el_motor}. Una aceptación resistente no aprueba la contención.</p>
    </div>}
  </section></>;
}
