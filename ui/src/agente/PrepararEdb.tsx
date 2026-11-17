import { useState } from 'react';
import { desdeProyectoV2, proyectoV2, type BorradorPlanta } from '../lib/proyectoPlanta';
import { peticionPlanta } from './archivosApi';

type Tipo = 'CM'|'CV'|'SX'|'SY';
const TIPOS:Tipo[]=['CM','CV','SX','SY'];
type Lectura = { lectura:Record<string,unknown>; resumen:{avisos:string[];casos:[string,string][]};
  propuesta:{propuesta:Record<Tipo,string[]>} };
type Vista = { proyecto:Record<string,unknown>; aplicable:boolean;
  pendientes_linea:{elemento:string;lineas:string[];motivo:string}[];
  apoyos_sin_elemento:string[];lineas:Record<string,unknown> };

export default function PrepararEdb({borrador,onCambio,bloqueado}:{
  borrador:BorradorPlanta;onCambio:(p:BorradorPlanta)=>void;bloqueado:boolean;
}) {
  const archivo=borrador.elementos.flatMap(e=>e.cargas.flatMap(c=>c.etabs?.archivo?[c.etabs.archivo]:[]))[0]??'';
  const [ruta,setRuta]=useState(archivo);
  const [lectura,setLectura]=useState<Lectura|null>(null);
  const [casos,setCasos]=useState<Record<Tipo,string>>({CM:'',CV:'',SX:'',SY:''});
  const [muros,setMuros]=useState<string[]>(borrador.elementos.filter(e=>e.tipo==='muro').map(e=>e.id));
  const [confinado,setConfinado]=useState<Record<string,string>>({});
  const [apoyos,setApoyos]=useState<string[]>([]);
  const [libres,setLibres]=useState<string[]>([]);
  const [lineas,setLineas]=useState<Record<string,string>>({});
  const [confirmado,setConfirmado]=useState(false);
  const [vista,setVista]=useState<Vista|null>(null);
  const [firmaVista,setFirmaVista]=useState('');
  const [ocupado,setOcupado]=useState(false);
  const [error,setError]=useState('');
  const p=proyectoV2(borrador);
  async function tarea(f:()=>Promise<void>) {
    setOcupado(true);setError('');
    try {await f();}catch(e){setError(String(e));}finally{setOcupado(false);}
  }
  const corr=()=>Object.fromEntries(TIPOS.map(t=>[t,casos[t].split(',').map(c=>c.trim()).filter(Boolean)]));
  function cambiar(){setVista(null);}
  return <details className="total-preparar"><summary>Preparar muros y apoyos de una importación EDB</summary>
    <p>Conserva los nudos originales para las corridas. Declare qué placas son de albañilería y qué apoyos
      sin sección desea incorporar. La preparación no cambia el proyecto hasta guardar.</p>
    <fieldset disabled={bloqueado||ocupado}>
      <label>Modelo EDB<input aria-label="Modelo EDB para planta completa" value={ruta} onChange={e=>{setRuta(e.target.value);setLectura(null);setConfirmado(false);setLibres([]);setApoyos([]);setLineas({});cambiar();}}/></label>
      <button disabled={!ruta} onClick={()=>void tarea(async()=>{
        const r=await peticionPlanta<Lectura>('etabs/leer',{ruta_edb:ruta});setLectura(r);setConfirmado(false);setLibres([]);setApoyos([]);setLineas({});cambiar();
        // El material del muro en ETABS decide: albañilería → muro (se marca); concreto → placa.
        const bordes=((r.lectura as {geometria?:{bordes?:{pier:string;tipo_material?:string}[]}}).geometria?.bordes)??[];
        const alb=[...new Set(bordes.filter(b=>b.tipo_material==='Masonry').map(b=>b.pier))];
        setMuros(m=>[...new Set([...m,...borrador.elementos.filter(e=>(e.tipo==='placa'||e.tipo==='muro')
          &&alb.some(pier=>e.id===pier||e.id.startsWith(pier+'-'))).map(e=>e.id)])]);
        const anteriores=Object.fromEntries(TIPOS.map(t=>[t,[...new Set(borrador.elementos.flatMap(e=>e.cargas.filter(c=>c.tipo===t).flatMap(c=>c.etabs?.casos??[])))]])) as Record<Tipo,string[]>;
        setCasos(Object.fromEntries(TIPOS.map(t=>[t,(anteriores[t].length?anteriores[t]:r.propuesta.propuesta[t]).join(', ')])) as Record<Tipo,string>);
      })}>Leer modelo y conservar sus nudos</button>
      {ocupado&&<p role="status">Preparando la lectura. Abrir y analizar la copia puede tardar varios minutos.</p>}
      {lectura&&<>
        {lectura.resumen.avisos.map((a,i)=><p key={i} className="hint">{a}</p>)}
        <details><summary>Casos disponibles</summary><p>{lectura.resumen.casos.map(([n,t])=>`${n} (${t})`).join('; ')}</p></details>
        {TIPOS.map(t=><label key={t}>{t} · nombres separados por coma<input aria-label={`Casos ${t} para planta completa`} value={casos[t]}
          onChange={e=>{setCasos({...casos,[t]:e.target.value});setConfirmado(false);cambiar();}}/></label>)}
        <label><input type="checkbox" checked={confirmado} onChange={e=>{setConfirmado(e.target.checked);cambiar();}}/>
          He revisado las fuentes de carga y declaro el sismo final que corresponde a este proyecto.</label>
        <h4>Muros de albañilería por declaración</h4>
        {borrador.elementos.filter(e=>e.tipo==='placa'||e.tipo==='muro').map(e=><div key={e.id}>
          <label><input type="checkbox" checked={muros.includes(e.id)} onChange={v=>{setMuros(v.target.checked?[...muros,e.id]:muros.filter(x=>x!==e.id));cambiar();}}/>
            {e.id} es muro de albañilería</label>
          {muros.includes(e.id)&&<label>Confinamiento de {e.id}<select aria-label={`Confinamiento ${e.id}`} value={confinado[e.id]??''}
            onChange={v=>{setConfinado({...confinado,[e.id]:v.target.value});cambiar();}}>
            <option value="">Conservar declaración actual / pendiente</option><option value="true">Declaro confinado</option><option value="false">Declaro no confinado</option>
          </select></label>}
        </div>)}
        <p className="hint">Se marcan solas las que en ETABS son de albañilería (material de tipo «Masonry»). Las placas no
          marcadas conservan su tipo. Las barras y los ganchos se revisan en la pestaña 02.</p>
        <button disabled={!confirmado||!casos.CM} onClick={()=>void tarea(async()=>{
          const r=await peticionPlanta<{apoyos_sin_elemento:string[]}>('etabs/vista-previa',{
            proyecto:p,lectura:lectura.lectura,correspondencia:corr()});setLibres(r.apoyos_sin_elemento);setApoyos(r.apoyos_sin_elemento);
        })}>Revisar apoyos sin elemento</button>
        {libres.length>0&&<p className="hint">Se marcan todos: un apoyo de ETABS sin columna ni muro (por ejemplo, la escalera)
          lleva carga, y sin él esa carga se pierde. Desmarque el que no corresponda.</p>}
        {libres.map(n=><label key={n}><input type="checkbox" checked={apoyos.includes(n)}
          onChange={e=>{setApoyos(e.target.checked?[...apoyos,n]:apoyos.filter(x=>x!==n));cambiar();}}/>
          Incorporar apoyo {n} sin sección</label>)}
        <button disabled={!confirmado||!casos.CM} onClick={()=>void tarea(async()=>{
          const r=await peticionPlanta<Vista>('etabs/preparar-planta',{proyecto:p,lectura:lectura.lectura,correspondencia:corr(),
            muros:muros.map(id=>({id,confinado:confinado[id]?confinado[id]==='true':null})),
            apoyos_sin_seccion:apoyos,lineas_columnas:lineas});setVista(r);setFirmaVista(JSON.stringify(p));
        })}>Previsualizar declaraciones y nudos</button>
        {vista&&<>
          <p>{Object.keys(vista.lineas).length} líneas · apoyos aún sin elemento: {vista.apoyos_sin_elemento.join(', ')||'ninguno'}.</p>
          {vista.pendientes_linea.map(a=><label key={a.elemento}>Línea de la columna {a.elemento}
            <select value={lineas[a.elemento]??''} onChange={e=>{setLineas({...lineas,[a.elemento]:e.target.value});setFirmaVista('');}}>
              <option value="">Seleccione su pertenencia</option>{a.lineas.map(l=><option key={l} value={l}>{l}</option>)}
            </select><span>{a.motivo} Después actualice la vista previa.</span></label>)}
          <button className="primary" disabled={!vista.aplicable||firmaVista!==JSON.stringify(p)} onClick={()=>{
            onCambio(desdeProyectoV2(borrador,vista.proyecto));setVista(null);setLectura(null);
          }}>Guardar declaraciones y nudos en el proyecto</button>
        </>}
      </>}
    </fieldset>
    {error&&<p role="alert" className="note fail">{error}</p>}
  </details>;
}
