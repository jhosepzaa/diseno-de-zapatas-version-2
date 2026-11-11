import { useEffect, useRef, useState } from 'react';
import { peticionPlanta } from './archivosApi';
import ImportacionArchivos from './ImportacionArchivos';

interface Configuracion { ruta_f2k: string; ruta_excel: string; correspondencia: Record<string, string | boolean> }
interface Lectura {
  apoyos: Record<string, { x_m: number; y_m: number }>;
  columnas: Record<string, number[]>;
  reacciones_por_apoyo_y_caso: { apoyo: string; tipo: string; carga_motor_SI: Record<string, number | null> }[];
  avisos: string[]; traza: unknown[];
  fuentes: { archivo: string; sha256: string }[];
  agrupacion_geometrica: { lineas: { id: string; propiedad: string; regular_recta: boolean; apoyos: string[]; columnas: string[] }[];
    columnas_sueltas: string[]; apoyos_sin_seccion_ni_linea: string[]; apoyos_compartidos: Record<string, string[]> };
}
const VACIA: Configuracion = { ruta_f2k: '', ruta_excel: '', correspondencia: {
  CM: '', CV: '', SX: '', SY: '', hoja_SX: '', hoja_SY: '', hoja_servicio: '', caso_servicio: '', sismo_final_confirmado: false,
} };

export default function RevisionArchivos({ onCerrar, proyecto, onProyecto, bloqueado = false }: {
  onCerrar: () => void; proyecto?: unknown; onProyecto?: (p: unknown) => void; bloqueado?: boolean;
}) {
  const [config, setConfig] = useState<Configuracion>(VACIA);
  const [lectura, setLectura] = useState<Lectura | null>(null);
  const [error, setError] = useState(''); const [ocupado, setOcupado] = useState(false);
  const [apoyo, setApoyo] = useState('');
  const vivo = useRef(true); const operando = useRef(false);
  useEffect(() => { vivo.current = true; return () => { vivo.current = false; }; }, []);
  async function tarea(fn: () => Promise<void>) {
    if (operando.current) return;
    operando.current = true; setOcupado(true); setError('');
    try { await fn(); } catch (e) { if (vivo.current) setError(e instanceof Error ? e.message : String(e)); }
    finally { operando.current = false; if (vivo.current) setOcupado(false); }
  }
  function cambiar(nueva: Configuracion) { setConfig(nueva); setLectura(null); }
  function descargar() {
    const url = URL.createObjectURL(new Blob([JSON.stringify(lectura, null, 2)], { type: 'application/json' }));
    const a = document.createElement('a'); a.href = url; a.download = 'lectura-f2k-excel.json'; a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  return <section className="agente revision-archivos" aria-label="Revisión de F2K y Excel">
    <h2>Revisar F2K y Excel</h2>
    <p>Lee geometría y cargas sin abrir ETABS. Conserva los sismos de la tabla final, ya corregidos y escalados.
      Revise los datos y la geometría antes de aceptar su importación al proyecto.</p>
    <fieldset disabled={ocupado || bloqueado}>
      <button onClick={() => void tarea(async () => {
        const r = await peticionPlanta<Configuracion>('etabs/archivos/caso');
        if (vivo.current) cambiar(r);
      })}>Cargar rutas y casos del edificio de cuatro niveles</button>
      <label>Archivo F2K<input aria-label="Ruta F2K" value={config.ruta_f2k} onChange={e => cambiar({ ...config, ruta_f2k: e.target.value })} /></label>
      <label>Excel de signos y servicio<input aria-label="Ruta Excel de signos" value={config.ruta_excel} onChange={e => cambiar({ ...config, ruta_excel: e.target.value })} /></label>
      <details><summary>Correspondencia de casos y hojas</summary>
        <div className="revision-correspondencias">{Object.entries(config.correspondencia).filter(([k]) => k !== 'sismo_final_confirmado').map(([k,v]) => <label key={k}>
          {k}<input aria-label={`Correspondencia ${k}`} value={String(v)} onChange={e => cambiar({ ...config,
            correspondencia: { ...config.correspondencia, [k]: e.target.value } })} />
        </label>)}</div>
      </details>
      <label className="revision-confirmacion"><input type="checkbox" checked={config.correspondencia.sismo_final_confirmado === true}
        onChange={e => cambiar({ ...config, correspondencia: { ...config.correspondencia, sismo_final_confirmado: e.target.checked } })} />
        La tabla final es el sismo de diseño con signos y escalamiento declarados</label>
      <button className="primary" disabled={!config.ruta_f2k || !config.ruta_excel || config.correspondencia.sismo_final_confirmado !== true}
        onClick={() => void tarea(async () => {
          setLectura(null);
          const r = await peticionPlanta<Lectura>('etabs/archivos/leer', config);
          if (vivo.current) { setLectura(r); setApoyo(Object.keys(r.apoyos)[0] ?? ''); }
        })}>Leer y revisar archivos</button>
      <button onClick={onCerrar}>Volver al lindero</button>
    </fieldset>
    {ocupado && <p role="status">Leyendo archivos locales…</p>}
    {error && <p className="note fail" role="alert">{error}</p>}
    {lectura && <>
      <p role="status"><strong>{Object.keys(lectura.apoyos).length} apoyos · {lectura.reacciones_por_apoyo_y_caso.length} vectores · {lectura.agrupacion_geometrica.lineas.length} líneas de muro</strong></p>
      <p>Resultados de revisión en SI: m, kN y kN·m. SERVICIO contrasta CM+CV; no se agrega otra vez.</p>
      {lectura.avisos.map((a,i) => <p className="hint" key={i}>{a}</p>)}
      <table><thead><tr><th>Línea</th><th>Propiedad original</th><th>Nudos únicos</th><th>Columnas incluidas</th><th>Geometría</th></tr></thead>
        <tbody>{lectura.agrupacion_geometrica.lineas.map(g => <tr key={g.id}>
          <td>{g.id}</td><td>{g.propiedad}</td><td>{g.apoyos.length}</td><td>{g.columnas.join(', ')}</td><td>{g.regular_recta ? 'Recta' : 'Fuera de alcance: no recta'}</td>
        </tr>)}</tbody></table>
      <p>Columnas sueltas: {lectura.agrupacion_geometrica.columnas_sueltas.join(', ') || 'ninguna'}.</p>
      <p>Apoyos sin sección ni línea: {lectura.agrupacion_geometrica.apoyos_sin_seccion_ni_linea.join(', ') || 'ninguno'}.</p>
      {!!Object.keys(lectura.agrupacion_geometrica.apoyos_compartidos).length && <p className="note warn">Hay nudos compartidos: requieren asignación explícita antes de sumar cimentaciones.</p>}
      <label>Apoyo a revisar<select aria-label="Apoyo a revisar" value={apoyo} onChange={e => setApoyo(e.target.value)}>
        {Object.keys(lectura.apoyos).map(id => <option key={id}>{id}</option>)}</select></label>
      {lectura.apoyos[apoyo] && <p>X={lectura.apoyos[apoyo].x_m} m; Y={lectura.apoyos[apoyo].y_m} m.
        Sección original: {lectura.columnas[apoyo]?.join(' × ') ?? 'no exportada'}.</p>}
      <table><thead><tr><th>Tipo</th><th>P (kN)</th><th>Mx (kN·m)</th><th>My (kN·m)</th><th>Hx (kN)</th><th>Hy (kN)</th></tr></thead>
        <tbody>{lectura.reacciones_por_apoyo_y_caso.filter(r => r.apoyo === apoyo).map(r => <tr key={r.tipo}>
          <td>{r.tipo}</td>{['P_kN','Mx_kNm','My_kNm','Hx_kN','Hy_kN'].map(k => <td key={k}>{Number(r.carga_motor_SI[k]).toPrecision(6)}</td>)}
        </tr>)}</tbody></table>
      <details><summary>Fuentes y trazas</summary><pre>{JSON.stringify({ fuentes: lectura.fuentes, traza: lectura.traza }, null, 2)}</pre></details>
      <button onClick={descargar}>Descargar lectura completa</button>
      {proyecto && <ImportacionArchivos proyecto={proyecto} archivos={config} onProyecto={onProyecto} bloqueado={bloqueado || ocupado} />}
    </>}
  </section>;
}
