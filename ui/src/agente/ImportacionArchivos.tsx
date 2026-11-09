import { useEffect, useRef, useState } from 'react';
import { peticionPlanta } from './archivosApi';

interface Fila {
  accion: 'nuevo' | 'actualiza' | 'conflicto';
  elemento: { id: string; tipo: string; x_m: number; y_m: number;
    seccion: { bx_m: number; by_m: number }; linea_fuente?: string | null;
    cargas: { archivo: { apoyos: string[] } }[] };
}
interface Vista { filas: Fila[]; resumen: { apoyos_fuente: number; columnas: number; paños: number; apoyos_sin_seccion: number };
  errores: string[]; avisos: string[]; puede_aplicar: boolean; revision_proyecto: string; revision_entrada: string; traza: unknown[] }
const NOMBRE: Record<string,string> = { columna: 'Columna', muro: 'Muro de albañilería', apoyo_sin_seccion: 'Apoyo sin sección' };

export default function ImportacionArchivos({ proyecto, archivos, onProyecto, bloqueado = false }: {
  proyecto: unknown; archivos: unknown; onProyecto?: (p: unknown) => void; bloqueado?: boolean;
}) {
  const [configuracion, setConfiguracion] = useState('');
  const [vista, setVista] = useState<{ datos: Vista; firma: string } | null>(null);
  const [error, setError] = useState(''); const [ocupado, setOcupado] = useState(false);
  const [aplicada, setAplicada] = useState(false);
  const vivo = useRef(true); const operando = useRef(false);
  const firma = JSON.stringify({ proyecto, archivos, configuracion });
  const actual = useRef({ firma, bloqueado }); actual.current = { firma, bloqueado };
  useEffect(() => { vivo.current = true; return () => { vivo.current = false; }; }, []);
  function comprobar(f: string) {
    if (!vivo.current) throw new Error('La revisión se cerró.');
    if (actual.current.firma !== f || actual.current.bloqueado) throw new Error('Los datos cambiaron; actualice la vista previa antes de aplicar.');
  }
  async function tarea(fn: () => Promise<void>) {
    if (operando.current || actual.current.bloqueado) return;
    operando.current = true; setOcupado(true); setError(''); setAplicada(false);
    try { await fn(); } catch (e) { if (vivo.current) setError(e instanceof Error ? e.message : String(e)); }
    finally { operando.current = false; if (vivo.current) setOcupado(false); }
  }
  function cuerpo() {
    return { ...(archivos as Record<string,unknown>), proyecto, configuracion: JSON.parse(configuracion) };
  }
  return <section aria-label="Importación al proyecto">
    <h3>Importar al proyecto</h3>
    <p>La vista previa distingue nuevos elementos y actualizaciones. Cada reacción se asigna una vez.
      Los paños van entre caras de columnas; las acciones se trasladan conservando su resultante.
      Se conservan los originales y las trazas. Importar no aprueba cimentaciones.</p>
    <fieldset disabled={ocupado || bloqueado}>
      <button onClick={() => void tarea(async () => {
        const c = await peticionPlanta<unknown>('etabs/archivos/geometria-caso');
        if (vivo.current) { setConfiguracion(JSON.stringify(c, null, 2)); setVista(null); }
      })}>Cargar geometría revisada del edificio</button>
      <details><summary>Geometría, correspondencias y declaraciones de importación (SI)</summary>
        <p>Coordenadas y dimensiones en metros, independientemente de las unidades de presentación.
          Revise los centros CAD, las caras de cada paño y sus fuentes antes de aceptar.</p>
        <textarea aria-label="Configuración de importación en SI" rows={16} value={configuracion}
          onChange={e => { setConfiguracion(e.target.value); setVista(null); }} />
      </details>
      <button disabled={!configuracion || !proyecto} onClick={() => void tarea(async () => {
        const f = actual.current.firma;
        const v = await peticionPlanta<Vista>('etabs/archivos/vista-previa', cuerpo());
        comprobar(f); setVista({ datos: v, firma: f });
      })}>Previsualizar importación</button>
    </fieldset>
    {ocupado && <p role="status">Preparando importación local…</p>}
    {error && <p role="alert" className="note fail">{error}</p>}
    {aplicada && <p role="status">Importación aplicada al proyecto. Revise los elementos en la pestaña 02.</p>}
    {vista && <>
      <p>{vista.datos.resumen.columnas} columnas · {vista.datos.resumen.paños} paños · {vista.datos.resumen.apoyos_sin_seccion} apoyo sin sección · {vista.datos.resumen.apoyos_fuente} reacciones nodales asignadas una vez por caso.</p>
      {vista.datos.avisos.map(a => <p className="hint" key={a}>{a}</p>)}
      {vista.datos.errores.map((e,i) => <p role="alert" className="note fail" key={i}>{e}</p>)}
      <table aria-label="Elementos a importar"><thead><tr><th>Acción</th><th>Elemento</th><th>Tipo</th><th>X</th><th>Y</th><th>Sección</th><th>Línea original</th><th>Apoyos fuente</th></tr></thead>
        <tbody>{vista.datos.filas.map(({ elemento: e, accion }) => <tr key={e.id}>
          <td>{accion}</td><td>{e.id}</td><td>{NOMBRE[e.tipo] ?? e.tipo}</td><td>{e.x_m}</td><td>{e.y_m}</td>
          <td>{e.tipo === 'apoyo_sin_seccion' ? 'Sin sección' : `${e.seccion.bx_m} × ${e.seccion.by_m}`}</td>
          <td>{e.linea_fuente ?? '—'}</td><td>{e.cargas[0].archivo.apoyos.join(', ')}</td>
        </tr>)}</tbody></table>
      <details><summary>Traza de traslado y asignación</summary><pre>{JSON.stringify(vista.datos.traza, null, 2)}</pre></details>
      <button className="primary" disabled={ocupado || bloqueado || !onProyecto || !vista.datos.puede_aplicar || vista.firma !== firma}
        onClick={() => void tarea(async () => {
          const f = actual.current.firma;
          const r = await peticionPlanta<{ proyecto: unknown }>('etabs/archivos/aplicar', {
            ...cuerpo(), aceptar: true, revision_proyecto: vista.datos.revision_proyecto, revision_entrada: vista.datos.revision_entrada,
          });
          comprobar(f); onProyecto?.(r.proyecto); setVista(null); setAplicada(true);
        })}>Aceptar importación al proyecto</button>
    </>}
  </section>;
}
