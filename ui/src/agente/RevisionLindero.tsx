import { useEffect, useRef, useState } from 'react';
import Plano from '../components/Plano';
import type { ReferenceData } from '../lib/api';
import { contenidoDelBorrador, desdeProyectoV2, type BorradorPlanta } from '../lib/proyectoPlanta';
import type { Vertice } from '../lib/lote';
import { postRevision, type Archivo } from './linderoApi';
import './revisionLindero.css';
import AlineacionLindero from './AlineacionLindero';
import RevisionArchivos from './RevisionArchivos';

interface Fuente { archivo: string; sha256: string }
export interface AlineacionCAD {
  origen_cad: { x: number; y: number }; origen_proyecto_m: Vertice;
  escala_m_por_unidad: number; giro_grados: number; procedencia: 'estimada' | 'corregida';
  referencias: { id: string; fuente: string; cad: { x: number; y: number }; proyecto_m: Vertice }[];
}
export interface DocumentoLindero {
  formato: 'zapata-lindero'; version: 1; unidad: 'm'; preparado_en: string;
  fuente_cad: Fuente; fuente_etabs: Fuente | null;
  vertices_cad: (Vertice & { id: string; handle: string })[];
  traslacion_etabs_a_cad_m: Vertice; confirmaciones: string[]; pendientes: string[];
  referencias_etabs: { id: string; poligonos: { vertices: Vertice[] }[] }[];
  alineacion?: AlineacionCAD | null; frente?: string[];
  apoyos_etabs?: (Vertice & { id: string })[];
}
interface RevisionGuardada {
  documento: DocumentoLindero; aplicado_en: string; aplicado_por: 'proyectista';
  vertices_aplicados: Vertice[]; traza: Archivo[];
}
interface Grafico { id: string; poligonos: Vertice[][]; dentro_del_lote?: boolean }
interface Vista {
  documento: DocumentoLindero; lote: { vertices: Vertice[] }; lote_actual: Vertice[];
  unidad: string; area_m2: number; perimetro_m: number;
  elementos_actuales: Grafico[]; referencias_etabs: Grafico[]; avisos: string[]; traza: Archivo[];
  ajuste?: { rms_m: number | null; error_maximo_m: number | null; residuos: Archivo[] } | null;
  apoyos_etabs?: (Vertice & { id: string })[];
}
interface Aplicacion {
  lote: { vertices: Vertice[] }; revision_lindero: RevisionGuardada; entrada_registro: Archivo;
}

export default function RevisionLindero({ borrador, onCambio, onCerrar, reference, bloqueado = false }: {
  borrador: BorradorPlanta; onCambio: (b: BorradorPlanta) => void; onCerrar: () => void;
  reference: ReferenceData | null;
  bloqueado?: boolean;
}) {
  const [vista, setVista] = useState<{ datos: Vista; firma: string } | null>(null);
  const [error, setError] = useState('');
  const [ocupado, setOcupado] = useState(false);
  const [mostrarReferencias, setMostrarReferencias] = useState(true);
  const [aplicada, setAplicada] = useState(false);
  const [editando, setEditando] = useState(false);
  const [archivos, setArchivos] = useState(false);
  const actual = useRef(borrador); actual.current = borrador;
  const bloqueoActual = useRef(bloqueado); bloqueoActual.current = bloqueado;
  const operando = useRef(false);
  const vivo = useRef(true);
  useEffect(() => { vivo.current = true; return () => { vivo.current = false; }; }, []);
  const firma = JSON.stringify(contenidoDelBorrador(borrador));
  const guardada = borrador.resto.revision_lindero as RevisionGuardada | undefined;
  const vigente = guardada && JSON.stringify(guardada.vertices_aplicados) === JSON.stringify(borrador.terreno.lote);

  function cuerpo(documento: DocumentoLindero) {
    const b = actual.current;
    return { documento, lote_actual: b.terreno.lote, elementos: b.elementos, unidades: b.unidades };
  }
  function comprobar(f: string) {
    if (!vivo.current || bloqueoActual.current || f !== JSON.stringify(contenidoDelBorrador(actual.current))) {
      throw new Error('El proyecto cambió durante la revisión. Actualice la vista previa antes de aplicar.');
    }
  }
  async function previsualizar(documento: DocumentoLindero) {
    const f = JSON.stringify(contenidoDelBorrador(actual.current));
    const datos = await postRevision<Vista>('vista-previa', cuerpo(documento));
    comprobar(f); setVista({ datos, firma: f }); setEditando(false);
  }
  async function tarea(fn: () => Promise<void>) {
    if (operando.current || bloqueoActual.current) return;
    operando.current = true; setOcupado(true); setError(''); setAplicada(false);
    try { await fn(); } catch (e) { if (vivo.current) setError(e instanceof Error ? e.message : String(e)); }
    finally { operando.current = false; if (vivo.current) setOcupado(false); }
  }
  const v = vista?.datos;
  const obsoleta = vista?.firma !== firma;

  if (archivos) return <RevisionArchivos onCerrar={() => setArchivos(false)}
    proyecto={contenidoDelBorrador(borrador)} bloqueado={bloqueado}
    onProyecto={p => onCambio(desdeProyectoV2(actual.current, p as Record<string,unknown>))} />;

  return <section className="terreno revision-lindero" aria-label="Revisión del lindero">
    <aside className="terreno-lateral">
      <h2>Revisión del lindero</h2>
      <button disabled={ocupado || bloqueado} onClick={() => setArchivos(true)}>Revisar F2K y Excel</button>
      <p>Cargue un archivo .lindero.json con el contorno CAD y sus fuentes. Puede estimar o corregir escala, giro y posición antes de aplicarlo.</p>
      <p className="hint">Esta entrega importa revisiones preparadas; la lectura directa de DWG todavía está pendiente.</p>
      <fieldset disabled={ocupado || bloqueado}>
        <label>Abrir revisión
          <input aria-label="Archivo de revisión del lindero" type="file" accept=".json" onChange={e => {
            const f = e.target.files?.[0]; e.target.value = ''; setVista(null);
            if (f) void tarea(async () => {
              if (f.size > 2 * 1024 * 1024) throw new Error('El archivo de revisión supera 2 MB.');
              await previsualizar(JSON.parse(await f.text()) as DocumentoLindero);
            });
          }} />
        </label>
        {guardada && <>
          <p>Revisión guardada: {guardada.documento.fuente_cad.archivo}</p>
          <p role="status">{vigente ? 'El contorno coincide con la revisión aplicada.' : 'El contorno cambió después de la revisión. La aprobación anterior corresponde al contorno archivado.'}</p>
          <button onClick={() => void tarea(() => previsualizar(guardada.documento))}>Revisar documento guardado</button>
        </>}
      </fieldset>
      {error && <p className="note fail" role="alert">{error}</p>}
      {ocupado && <p role="status">Preparando revisión local…</p>}
      {aplicada && <p role="status">Lindero aplicado al dibujo y decisión registrada. Los datos del suelo se completan por separado.</p>}
      {v && <>
        <p><strong>{v.lote.vertices.length} vértices · {v.area_m2.toFixed(3)} m² · {v.perimetro_m.toFixed(3)} m</strong></p>
        <p>Coordenadas del proyecto en {v.unidad}.</p>
        {v.documento.alineacion ? <p>Escala {numero(v.documento.alineacion.escala_m_por_unidad)} m/unidad CAD · giro {numero(v.documento.alineacion.giro_grados)}° · {v.documento.alineacion.procedencia}.</p>
          : <p>Giro 0°, escala 1. Traslación ETABS → CAD: X {v.documento.traslacion_etabs_a_cad_m.x_m} m; Y {v.documento.traslacion_etabs_a_cad_m.y_m} m.</p>}
        {v.ajuste && <p>Error de ajuste RMS: {v.ajuste.rms_m == null ? 'sin referencias' : numero(v.ajuste.rms_m)} m; máximo: {v.ajuste.error_maximo_m == null ? 'sin referencias' : numero(v.ajuste.error_maximo_m)} m. No acredita identidad de apoyos.</p>}
        {!!v.documento.frente?.length && <p>Calle: lado {v.documento.frente.join('–')}.</p>}
        <AlineacionLindero key={JSON.stringify(v.documento)} documento={v.documento} bloqueado={ocupado || bloqueado}
          onEditar={() => setEditando(true)} onProbar={(documento, estimar) => void tarea(async () => {
            const f = JSON.stringify(contenidoDelBorrador(actual.current));
            if (estimar) {
              const r = await postRevision<{ alineacion: AlineacionCAD }>('estimar-alineacion', { referencias: documento.alineacion!.referencias });
              comprobar(f);
              documento = { ...documento, alineacion: r.alineacion };
            }
            await previsualizar(documento);
          })} />
        <details><summary>Fuentes y confirmaciones</summary>
          <p>CAD: {v.documento.fuente_cad.archivo}</p><p className="huella-archivo">SHA-256: {v.documento.fuente_cad.sha256}</p>
          {v.documento.fuente_etabs && <><p>ETABS: {v.documento.fuente_etabs.archivo}</p><p className="huella-archivo">SHA-256: {v.documento.fuente_etabs.sha256}</p></>}
          <p>Preparado: {v.documento.preparado_en}</p>
          <ul>{v.documento.confirmaciones.map((c, i) => <li key={i}>{c}</li>)}</ul>
        </details>
        <ul>{v.documento.pendientes.map((c, i) => <li key={i}>{c}</li>)}</ul>
        {v.avisos.map((a, i) => <p key={i} className="note warn">{a}</p>)}
        <p>Verde: contorno propuesto. Gris discontinuo: contorno actual. Azul: elementos del proyecto. Naranja: referencias del archivo, que no se importan.</p>
        <label><input type="checkbox" checked={mostrarReferencias} onChange={e => setMostrarReferencias(e.target.checked)} /> Mostrar referencias ETABS del archivo</label>
        <p className="hint">Las referencias son una instantánea documental; no comprueban que el modelo ETABS abierto siga siendo el mismo. Se muestran secciones, todavía no cimentaciones.</p>
        {!!v.apoyos_etabs?.length && <p>{v.apoyos_etabs.length} apoyos del modelo mostrados como puntos; no son columnas importadas ni secciones supuestas.</p>}
        {obsoleta && <p className="note warn" role="alert">El proyecto cambió. Actualice la vista previa.</p>}
        {editando && <p className="note warn" role="alert">Hay correcciones sin previsualizar. Estime o previsualice la corrección antes de aceptar.</p>}
        <button disabled={ocupado || bloqueado || editando} onClick={() => void tarea(() => previsualizar(v.documento))}>Actualizar vista previa</button>
        <button className="primary" disabled={ocupado || bloqueado || obsoleta || editando} onClick={() => void tarea(async () => {
          const f = vista!.firma; comprobar(f);
          const r = await postRevision<Aplicacion>('aplicar', { ...cuerpo(v.documento), aceptar: true });
          comprobar(f);
          const b = actual.current;
          const registro = Array.isArray(b.resto.registro) ? b.resto.registro : [];
          onCambio({ ...b, terreno: { ...b.terreno, lote: r.lote.vertices }, resto: {
            ...b.resto, revision_lindero: r.revision_lindero, registro: [...registro, r.entrada_registro],
          } });
          setVista(null); setAplicada(true);
        })}>Aceptar y aplicar lindero</button>
        <details><summary>Coordenadas y traza de la revisión</summary><pre>{JSON.stringify({ lote: v.lote, ajuste: v.ajuste, traza: v.traza }, null, 2)}</pre></details>
      </>}
      <button disabled={ocupado || bloqueado} onClick={() => { vivo.current = false; onCerrar(); }}>Volver a editar terreno</button>
    </aside>
    {v ? <Plano encuadre={[...v.lote.vertices, ...v.lote_actual, ...v.elementos_actuales.flatMap(e => e.poligonos.flat()),
      ...(mostrarReferencias ? [...v.referencias_etabs.flatMap(e => e.poligonos.flat()), ...(v.apoyos_etabs ?? [])] : [])]} aMetro={reference?.units.length?.find(o => o.value === borrador.unidades.length)?.to_si ?? 1}
      unidad={v.unidad} titulo="Superposición del lindero" subtitulo="Vista previa · aplicar requiere aceptación"
      ariaLabel="Superposición del contorno propuesto, el actual y las referencias ETABS">
      {({ fuente }) => <>
        <polygon className="lindero-nuevo" points={puntos(v.lote.vertices)} />
        {v.documento.frente?.length === 2 && <polyline className="lindero-calle" points={puntos(v.documento.frente.map(id => v.lote.vertices[v.documento.vertices_cad.findIndex(p => p.id === id)]))} />}
        {v.lote_actual.length >= 3 && <polygon className="lindero-actual" points={puntos(v.lote_actual)} />}
        {mostrarReferencias && v.referencias_etabs.map(r => <g key={r.id}>{r.poligonos.map((p, i) => <polygon key={i} className="lindero-referencia" points={puntos(p)} />)}</g>)}
        {mostrarReferencias && v.apoyos_etabs?.map(r => <circle key={r.id} className="lindero-apoyo" cx={r.x_m} cy={-r.y_m} r={fuente * .2}><title>Apoyo {r.id}</title></circle>)}
        {v.elementos_actuales.map(e => <g key={e.id}>{e.poligonos.map((p, i) => <polygon key={i} className={e.dentro_del_lote ? 'lindero-elemento' : 'lindero-fuera'} points={puntos(p)} />)}
          <text x={e.poligonos[0][0].x_m} y={-e.poligonos[0][0].y_m} fontSize={fuente * .7}>{e.id}</text></g>)}
        {v.lote.vertices.map((p, i) => <text key={i} x={p.x_m} y={-p.y_m} fontSize={fuente * .7}>{v.documento.vertices_cad[i].id}</text>)}
      </>}
    </Plano> : <div className="revision-vacia">Abra un archivo de revisión para mostrar el contorno antes de aplicarlo.</div>}
  </section>;
}

function puntos(p: Vertice[]) { return p.map(v => `${v.x_m},${-v.y_m}`).join(' '); }
function numero(n: number) { return Number(n.toPrecision(6)).toString(); }
