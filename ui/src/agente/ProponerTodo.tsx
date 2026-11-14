import { useEffect, useRef, useState } from 'react';
import Plano from '../components/Plano';
import { desdeProyectoV2, proyectoV2, type BorradorPlanta } from '../lib/proyectoPlanta';
import { peticionPlanta } from './archivosApi';
import PrepararEdb from './PrepararEdb';
import './proponerTodo.css';

type Punto = [number, number];
type Grupo = { id: string; tipologia: string; miembros: string[]; regla: string; motivo: string;
  estado: string; status_label: string; estado_motor: { status_label: string } | null;
  alternativa: string | null; pendientes: string[]; supuestos:string[]; huellas: { pieza: string; vertices_m: Punto[] }[] };
type Propuesta = { id: string; grupos: Grupo[]; status_label: string; estado: string;
  sin_propuesta: { elemento: string; motivo: string }[]; avisos: string[];
  cobertura: { apoyos_sin_elemento: string[] };
  resumen: { completo: boolean; volumen_concreto_m3: number | null; masa_acero_kg: number | null;
    volumen_parcial_m3: number; acero_parcial_kg: number; numero_grupos: number;
    piezas_por_tipologia: Record<string,number>; numero_vigas:number };
  geometria: { lote_m: Punto[] | null; elementos: { id: string; poligonos_m: Punto[][] }[] } };
type Tarea = { tarea: string; estado: string; etapa: string; error?: string; resultado?: Propuesta;
  elementos_cubiertos?: number; elementos_total?: number };
const color = (s: string) => s === 'FAIL' ? 'var(--total-fail,#bc3345)' : s === 'WARNING' ? 'var(--total-warning,#ad700b)' : s === 'NO VERIFICADO' ? 'var(--total-pendiente,#6d5cc7)' : 'var(--total-pass,#087e8b)';
const puntos = (ps: Punto[]) => ps.map(([x,y]) => `${x},${-y}`).join(' ');

export default function ProponerTodo({ borrador, onCambio, bloqueado = false }: {
  borrador: BorradorPlanta; onCambio: (b: BorradorPlanta) => void; bloqueado?: boolean;
}) {
  const [abierto,setAbierto] = useState(false);
  const [tarea,setTarea] = useState<Tarea | null>(null);
  const [propuesta,setPropuesta] = useState<Propuesta | null>(null);
  const [firma,setFirma] = useState('');
  const [error,setError] = useState('');
  const [ocupado,setOcupado] = useState(false);
  const actual = useRef(borrador); actual.current = borrador;
  const vivo = useRef(true);
  const dialogo = useRef<HTMLElement>(null);
  useEffect(()=>{vivo.current=true;return()=>{vivo.current=false;};},[]);
  useEffect(()=>{if(abierto) dialogo.current?.focus();},[abierto]);
  const proyecto = proyectoV2(borrador);
  const vigente = !!firma && firma === JSON.stringify(proyecto);
  const tareaId = tarea?.tarea;
  const calculando = tarea?.estado === 'en_cola' || tarea?.estado === 'calculando';
  useEffect(() => {
    if (!tareaId || !calculando) return;
    let vivo=true;
    let enConsulta=false;
    const consultar=async () => {
      if(enConsulta) return;
      enConsulta=true;
      try {
        const r=await peticionPlanta<Tarea>(`proponer-todo/tareas/${tareaId}`);
        if(!vivo) return;
        setTarea(r);
        if(r.resultado && r.estado==='completa') setPropuesta(r.resultado);
        if(r.error && r.estado==='error') setError(r.error);
      } catch(e) { if(vivo) {setError(String(e));setTarea(t=>t?{...t,estado:'error'}:null);} }
      finally {enConsulta=false;}
    };
    const timer=window.setInterval(()=>void consultar(),1000);
    void consultar();
    return ()=>{vivo=false;window.clearInterval(timer);};
  },[tareaId,calculando]);
  async function iniciar() {
    if(!proyecto || ocupado || calculando) return;
    const f=JSON.stringify(proyecto);
    setFirma(f);setError('');setPropuesta(null);setOcupado(true);
    try {
      const r=await peticionPlanta<{tarea:string}>('proponer-todo/tareas',{proyecto});
      setTarea({tarea:r.tarea,estado:'en_cola',etapa:'Preparando el cálculo secuencial del motor.'});
    } catch(e) {setError(String(e));} finally {setOcupado(false);}
  }
  async function descartar() {
    if(tareaId && calculando) await fetch(`/api/planta/proponer-todo/tareas/${tareaId}`,{method:'DELETE'}).catch(()=>{});
    setTarea(null);setPropuesta(null);setAbierto(false);setError('');
  }
  async function aplicar() {
    if(!propuesta || !vigente || ocupado) return;
    const f=JSON.stringify(proyecto);setOcupado(true);setError('');
    try {
      const r=await peticionPlanta<{proyecto:Record<string,unknown>}>('proponer-todo/aplicar',{
        proyecto,propuesta_id:propuesta.id,aceptar:true});
      if(!vivo.current || JSON.stringify(proyectoV2(actual.current))!==f) throw new Error('El proyecto cambió; no se aplicó la respuesta.');
      onCambio(desdeProyectoV2(actual.current,r.proyecto));
      setAbierto(false);setPropuesta(null);setTarea(null);
    } catch(e) {setError(String(e));} finally {setOcupado(false);}
  }
  const r=propuesta;
  const encuadre=r ? [...(r.geometria.lote_m??[]),...r.grupos.flatMap(g=>g.huellas.flatMap(h=>h.vertices_m))]
    .map(([x_m,y_m])=>({x_m,y_m})) : [];
  return <>
    <button className="cima-btn acento" disabled={!proyecto || bloqueado}
      onClick={()=>{setAbierto(true);void iniciar();}}>Proponer toda la cimentación</button>
    {abierto && <div className="total-fondo"><section role="dialog" aria-modal="true" ref={dialogo} tabIndex={-1}
      onKeyDown={e=>{if(e.key==='Escape'&&!ocupado){e.stopPropagation();void descartar();}}}
      aria-labelledby="total-titulo" className="total-dialogo">
      <header><div><h2 id="total-titulo">Proponer toda la cimentación</h2>
        <p>Reglas del programa · sin API de Anthropic · aprobación del proyectista</p></div>
        <button onClick={()=>void descartar()} disabled={ocupado}>Descartar</button></header>
      <div className="total-contenido"><aside>
        <p>El motor estudia las tipologías disponibles. El eje de zapatas conectadas y la corrida ciclópea esperan su entrega.
          Por ahora, el lindero usa la alternativa de corridas armadas cuando puede representarse.</p>
        <PrepararEdb borrador={borrador} onCambio={onCambio} bloqueado={!!calculando || ocupado} />
        <button className="primary" onClick={()=>void iniciar()} disabled={!proyecto || ocupado || !!calculando}>
          {calculando?'Calculando…':'Calcular propuesta completa'}</button>
        {(calculando || ocupado) && <p role="status" className="total-avance">{tarea?.etapa??'Preparando…'}
          {tarea?.elementos_total!=null && <span> {tarea.elementos_cubiertos??0} / {tarea.elementos_total} elementos cubiertos.</span>}
          El barrido del doble lindero puede tardar varios minutos.</p>}
        {error && <p role="alert" className="note fail">{error}</p>}
        {r && <>
          {!vigente && <p role="alert" className="note warn">El proyecto cambió. Calcule una propuesta nueva antes de aplicar.</p>}
          <h3>{r.status_label}</h3>
          {r.avisos.map((a,i)=><p className="hint" key={i}>{a}</p>)}
          <p>{r.resumen.numero_grupos} grupos · {r.resumen.completo?'Totales calculados':'Cantidades parciales de los grupos calculados'}<br/>
            Concreto: {(r.resumen.volumen_concreto_m3??r.resumen.volumen_parcial_m3).toFixed(3)} m³<br/>
            Acero: {(r.resumen.masa_acero_kg??r.resumen.acero_parcial_kg).toFixed(1)} kg<br/>
            Huellas: {Object.entries(r.resumen.piezas_por_tipologia).map(([t,n])=>`${n} ${t}`).join(' · ')||'sin geometría calculada'} · {r.resumen.numero_vigas} vigas</p>
          <button className="primary" onClick={()=>void aplicar()} disabled={!vigente || ocupado || !r.grupos.length}>
            Aplicar como grupos pendientes</button>
          <h3>Grupos propuestos</h3>
          {r.grupos.map(g=><details key={g.id} className="total-grupo"><summary>
            <b>{g.id} · {g.tipologia}</b> · {g.status_label}</summary>
            <p>{g.miembros.join(', ')}</p><p><b>{g.regla}</b> · {g.motivo}</p>
            <p>Alternativa: {g.alternativa??'sin alternativa calculada'}<br/>
              Motor: {g.estado_motor?.status_label??'sin resultado'}</p>
            {g.supuestos.map((p,i)=><p key={`s-${i}`} className="note warn">{p}</p>)}
            {g.pendientes.map((p,i)=><p key={i} className="hint">{p}</p>)}</details>)}
          <h3>Sin propuesta ({r.sin_propuesta.length})</h3>
          <ul>{r.sin_propuesta.map(e=><li key={e.elemento}><b>{e.elemento}</b>: {e.motivo}</li>)}</ul>
          {!!r.cobertura.apoyos_sin_elemento.length && <p className="note warn">Apoyos sin elemento: {r.cobertura.apoyos_sin_elemento.join(', ')}.</p>}
        </>}
      </aside><main>
        {r ? <Plano encuadre={encuadre} aMetro={1} unidad="m" titulo="Propuesta completa en planta"
          subtitulo={r.status_label} ariaLabel="Huellas y vigas propuestas por las reglas del programa">
          {({fuente})=><>
            {!!r.geometria.lote_m && <polygon points={puntos(r.geometria.lote_m)} fill="none" stroke="#31566e" strokeWidth={fuente*.08}/>}
            {r.geometria.elementos.flatMap(e=>e.poligonos_m.map((ps,i)=><polygon key={`${e.id}-${i}`} points={puntos(ps)} fill="#526577" fillOpacity={.6}/>))}
            {r.grupos.flatMap(g=>g.huellas.map((h,i)=><g key={`${g.id}-${i}`}>
              <polygon data-grupo={g.id} points={puntos(h.vertices_m)} fill={color(g.estado)} fillOpacity={.22}
                stroke={color(g.estado)} strokeWidth={fuente*.08}><title>{g.id} · {h.pieza} · {g.status_label}</title></polygon>
              <text x={h.vertices_m[0][0]} y={-h.vertices_m[0][1]} fontSize={fuente*.65} fill={color(g.estado)}>{g.id}</text>
            </g>))}
          </>}</Plano> : <div className="total-vacio">La propuesta mostrará las huellas de zapatas, corridas y vigas calculadas por el motor.</div>}
      </main></div>
    </section></div>}
  </>;
}
