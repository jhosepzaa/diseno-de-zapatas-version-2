import { useEffect, useRef, useState } from 'react';
import Plano from '../components/Plano';
import type { ReferenceData } from '../lib/api';
import { contenidoDelBorrador, type BorradorPlanta } from '../lib/proyectoPlanta';
import type { Vertice } from '../lib/lote';
import { postRevision, type Archivo } from './linderoApi';
import './revisionLindero.css';

interface Fuente { archivo: string; sha256: string }
export interface DocumentoLindero {
  formato: 'zapata-lindero'; version: 1; unidad: 'm'; preparado_en: string;
  fuente_cad: Fuente; fuente_etabs: Fuente | null;
  vertices_cad: (Vertice & { id: string; handle: string })[];
  traslacion_etabs_a_cad_m: Vertice; confirmaciones: string[]; pendientes: string[];
  referencias_etabs: { id: string; poligonos: { vertices: Vertice[] }[] }[];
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
    comprobar(f); setVista({ datos, firma: f });
  }
  async function tarea(fn: () => Promise<void>) {
    if (operando.current || bloqueoActual.current) return;
    operando.current = true; setOcupado(true); setError(''); setAplicada(false);
    try { await fn(); } catch (e) { if (vivo.current) setError(e instanceof Error ? e.message : String(e)); }
    finally { operando.current = false; if (vivo.current) setOcupado(false); }
  }
  const v = vista?.datos;
  const obsoleta = vista?.firma !== firma;

  return <section className="terreno revision-lindero" aria-label="Revisión del lindero">
    <aside className="terreno-lateral">
      <h2>Revisión del lindero</h2>
      <p>Cargue un archivo de revisión .lindero.json. Contiene el contorno extraído del CAD, sus fuentes y la traslación declarada a ejes ETABS.</p>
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
        <p>Coordenadas en ejes ETABS, en {v.unidad}. Giro 0°, escala 1.</p>
        <p>Traslación ETABS → CAD: X {v.documento.traslacion_etabs_a_cad_m.x_m} m; Y {v.documento.traslacion_etabs_a_cad_m.y_m} m.</p>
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
        {obsoleta && <p className="note warn" role="alert">El proyecto cambió. Actualice la vista previa.</p>}
        <button disabled={ocupado || bloqueado} onClick={() => void tarea(() => previsualizar(v.documento))}>Actualizar vista previa</button>
        <button className="primary" disabled={ocupado || bloqueado || obsoleta} onClick={() => void tarea(async () => {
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
        <details><summary>Coordenadas y traza de la revisión</summary><pre>{JSON.stringify({ lote: v.lote, traza: v.traza }, null, 2)}</pre></details>
      </>}
      <button disabled={ocupado || bloqueado} onClick={() => { vivo.current = false; onCerrar(); }}>Volver a editar terreno</button>
    </aside>
    {v ? <Plano encuadre={[...v.lote.vertices, ...v.lote_actual, ...v.elementos_actuales.flatMap(e => e.poligonos.flat()),
      ...(mostrarReferencias ? v.referencias_etabs.flatMap(e => e.poligonos.flat()) : [])]} aMetro={reference?.units.length?.find(o => o.value === borrador.unidades.length)?.to_si ?? 1}
      unidad={v.unidad} titulo="Superposición del lindero" subtitulo="Vista previa · aplicar requiere aceptación"
      ariaLabel="Superposición del contorno propuesto, el actual y las referencias ETABS">
      {({ fuente }) => <>
        <polygon className="lindero-nuevo" points={puntos(v.lote.vertices)} />
        {v.lote_actual.length >= 3 && <polygon className="lindero-actual" points={puntos(v.lote_actual)} />}
        {mostrarReferencias && v.referencias_etabs.map(r => <g key={r.id}>{r.poligonos.map((p, i) => <polygon key={i} className="lindero-referencia" points={puntos(p)} />)}</g>)}
        {v.elementos_actuales.map(e => <g key={e.id}>{e.poligonos.map((p, i) => <polygon key={i} className={e.dentro_del_lote ? 'lindero-elemento' : 'lindero-fuera'} points={puntos(p)} />)}
          <text x={e.poligonos[0][0].x_m} y={-e.poligonos[0][0].y_m} fontSize={fuente * .7}>{e.id}</text></g>)}
        {v.lote.vertices.map((p, i) => <text key={i} x={p.x_m} y={-p.y_m} fontSize={fuente * .7}>{v.documento.vertices_cad[i].id}</text>)}
      </>}
    </Plano> : <div className="revision-vacia">Abra un archivo de revisión para mostrar el contorno antes de aplicarlo.</div>}
  </section>;
}

function puntos(p: Vertice[]) { return p.map(v => `${v.x_m},${-v.y_m}`).join(' '); }
