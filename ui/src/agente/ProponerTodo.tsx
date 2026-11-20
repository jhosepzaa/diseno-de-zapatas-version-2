import { useEffect, useRef, useState } from 'react';
import Plano from '../components/Plano';
import { desdeProyectoV2, proyectoV2, type BorradorPlanta } from '../lib/proyectoPlanta';
import { peticionPlanta } from './archivosApi';
import PrepararEdb from './PrepararEdb';
import './proponerTodo.css';

type Punto = [number, number];
type ZapataDet = { label: string; B_m: number; L_m: number; h_m: number; rebar_x_label: string | null;
  rebar_y_label: string | null; top_rebar_x_label?: string | null; top_rebar_y_label?: string | null; status_label: string };
type VigaDet = { label: string; axis: string; b_m: number; h_m: number; rigid: boolean; free_span_m: number;
  Mu_negative_kNm: number; Mu_positive_kNm: number; Vu_kN: number; As_negative_m2: number; As_positive_m2: number;
  top_bars_label?: string | null; bottom_bars_label?: string | null; stirrups_label?: string | null;
  Vu_design_kN?: number | null; anchorage?: Record<string, string>; status_label: string };
/** Una fila de la planilla de acero del motor (Fase 15): la masa la calcula el motor; aquí solo se muestra. */
type FilaPlanilla = { element: string; piece: string; designation: string; count: number; length_m: number;
  mass_kg: number; note: string };
type Grupo = { id: string; tipologia: string; miembros: string[]; regla: string; motivo: string;
  estado: string; status_label: string; estado_motor: { status_label: string } | null;
  alternativa: string | null; pendientes: string[]; supuestos:string[]; huellas: { pieza: string; vertices_m: Punto[] }[];
  detalle?: { zapatas: ZapataDet[]; vigas: VigaDet[]; despegue_en_resistencia: boolean;
    planilla?: FilaPlanilla[]; planilla_total_kg?: number | null; planilla_notas?: string[] } };
/** Declaraciones del proyectista para el sistema de zapatas y vigas (plantilla `grupo_zapatas` del proyecto). Ninguna
 * se supone: sin marcar, la verificación correspondiente queda NO VERIFICADA. */
const DECLARACIONES: { clave: string; titulo: string; detalle: string }[] = [
  { clave: 'stiffness_declared', titulo: 'Rigidez de las vigas evaluada (E.060 §15.2.6)',
    detalle: 'Declaro que las vigas de cimentación tienen rigidez suficiente para repartir las cargas como cuerpo rígido.' },
  { clave: 'tension_punching_declared', titulo: 'Punzonamiento con columna en tracción (L9)',
    detalle: 'Declaro revisado el punzonamiento de las columnas que el sismo pone en tracción; el programa no lo calcula.' },
  { clave: 'factored_uplift_declared', titulo: 'Despegue parcial en combinaciones de resistencia',
    detalle: 'Admito que el contacto total se exija en servicio y que en resistencia (0,9·CM ± sismo) una zapata pueda despegar en parte, resuelta con su acero superior, como en la zapata aislada.' },
  { clave: 'supuestos_confirmados', titulo: 'Supuestos constructivos de la propuesta',
    detalle: 'Confirmo vigas sin apoyo en el suelo, ganchos de 90° en las parrillas y recubrimiento superior de 50 mm.' },
];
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
  const plantillas = (borrador.resto.plantillas ?? {}) as Record<string, Record<string, unknown>>;
  const declaradas = (plantillas.grupo_zapatas ?? {}) as Record<string, unknown>;
  const declarar = (clave: string, valor: boolean) => {
    const nueva = { ...declaradas };
    if (valor) nueva[clave] = true; else delete nueva[clave];
    const siguiente = { ...borrador, resto: { ...borrador.resto, plantillas: { ...plantillas, grupo_zapatas: nueva } } };
    onCambio(siguiente);
    // Una declaración cambia el resultado: si ya se estaba calculando, se descarta y se calcula otra vez con ella.
    if (calculando || propuesta) void reiniciar(proyectoV2(siguiente));
  };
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
  async function iniciar(p = proyecto) {
    if(!p || ocupado || calculando) return;
    await lanzar(p);
  }
  async function reiniciar(p: ReturnType<typeof proyectoV2>) {
    if(!p) return;
    if(tareaId && calculando) await fetch(`/api/planta/proponer-todo/tareas/${tareaId}`,{method:'DELETE'}).catch(()=>{});
    setTarea(null);
    await lanzar(p);
  }
  async function lanzar(p: NonNullable<ReturnType<typeof proyectoV2>>) {
    const proyecto=p;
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
        <p>El programa arma la cimentación con reglas fijas: cada columna con su zapata, vigas de cimentación en los
          linderos y entre columnas en tracción, y los muros descansando en vigas o en una zapata bajo muro. El motor busca
          las dimensiones y las verifica; usted revisa, declara y aprueba.</p>
        <fieldset className="total-declaraciones" disabled={ocupado}>
          <legend>Declaraciones del proyectista</legend>
          {DECLARACIONES.map(d => <label key={d.clave} title={d.detalle}>
            <input type="checkbox" checked={declaradas[d.clave] === true} onChange={e => declarar(d.clave, e.target.checked)} />
            <span><b>{d.titulo}</b><small>{d.detalle}</small></span></label>)}
          <p className="hint">Sin marcar, la propuesta se calcula igual y esas verificaciones quedan NO VERIFICADAS. Al cambiar una
            declaración, la propuesta se calcula de nuevo con ella.</p>
        </fieldset>
        <PrepararEdb borrador={borrador} onCambio={onCambio} bloqueado={!!calculando || ocupado} />
        <button className="primary" onClick={()=>void iniciar()} disabled={!proyecto || ocupado || !!calculando}>
          {calculando?'Calculando…':'Calcular propuesta completa'}</button>
        {(calculando || ocupado) && <p role="status" className="total-avance">{tarea?.etapa??'Preparando…'}
          {tarea?.elementos_total!=null && <span> {tarea.elementos_cubiertos??0} / {tarea.elementos_total} elementos cubiertos.</span>}
          La búsqueda del sistema de zapatas y vigas puede tardar varios minutos.</p>}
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
            {g.detalle && <>
              <table className="total-tabla"><caption>Zapatas</caption><thead><tr><th>Elemento</th><th>B × L × h (m)</th><th>Inferior X</th><th>Inferior Y</th><th>Superior X / Y</th><th>Estado</th></tr></thead>
                <tbody>{g.detalle.zapatas.map(z=><tr key={z.label}><td>{z.label}</td>
                  <td>{z.B_m.toFixed(2)} × {z.L_m.toFixed(2)} × {z.h_m.toFixed(2)}</td><td>{z.rebar_x_label??'—'}</td>
                  <td>{z.rebar_y_label??'—'}</td><td>{z.top_rebar_x_label??'—'} / {z.top_rebar_y_label??'—'}</td>
                  <td>{z.status_label}</td></tr>)}</tbody></table>
              <table className="total-tabla"><caption>Vigas de cimentación</caption><thead><tr><th>Viga</th><th>b × h (m)</th><th>Vano (m)</th><th>Superior</th><th>Inferior</th><th>Estribos</th><th>Anclaje</th><th>Estado</th></tr></thead>
                <tbody>{g.detalle.vigas.map(v=><tr key={v.label}><td>{v.label}{v.rigid?'':' (solo carga)'}</td>
                  <td>{v.b_m.toFixed(2)} × {v.h_m.toFixed(2)}</td><td>{v.free_span_m.toFixed(2)}</td>
                  <td>{v.top_bars_label??`As− ${(v.As_negative_m2*1e4).toFixed(1)} cm²`}</td>
                  <td>{v.bottom_bars_label??`As+ ${(v.As_positive_m2*1e4).toFixed(1)} cm²`}</td>
                  <td>{v.stirrups_label??'—'}</td>
                  <td>{v.anchorage ? Object.entries(v.anchorage).map(([k,a])=>`${k}: ${a}`).join(' · ') : '—'}</td>
                  <td>{v.status_label}</td></tr>)}</tbody></table>
              {!!g.detalle.planilla?.length && <details className="total-planilla"><summary>
                Planilla de acero · {g.detalle.planilla_total_kg?.toFixed(1)} kg en {g.detalle.planilla.length} filas</summary>
                <table className="total-tabla"><thead><tr><th>Elemento</th><th>Pieza</th><th>∅</th><th>N.º</th><th>Largo (m)</th><th>kg</th><th>Nota</th></tr></thead>
                  <tbody>{g.detalle.planilla.map((f,i)=><tr key={i}><td>{f.element}</td><td>{f.piece}</td><td>{f.designation}</td>
                    <td>{f.count}</td><td>{f.length_m.toFixed(2)}</td><td>{f.mass_kg.toFixed(1)}</td><td>{f.note}</td></tr>)}</tbody></table>
                {g.detalle.planilla_notas?.map((n,i)=><p key={i} className="hint">{n}</p>)}</details>}
            </>}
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
              {!(g.tipologia==='grupo_zapatas' && h.pieza.startsWith('viga_')) &&
                <text x={h.vertices_m[0][0]} y={-h.vertices_m[0][1]} fontSize={fuente*.65} fill={color(g.estado)}>
                  {g.tipologia==='grupo_zapatas' ? h.pieza.replace(/^zapata_/,'').replace(/^linea_/,'M') : g.id}</text>}
            </g>))}
          </>}</Plano> : <div className="total-vacio">La propuesta mostrará las huellas de zapatas, corridas y vigas calculadas por el motor.</div>}
      </main></div>
    </section></div>}
  </>;
}
