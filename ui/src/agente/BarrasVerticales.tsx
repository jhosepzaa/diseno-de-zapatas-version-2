import { useEffect, useRef, useState } from 'react';
import { peticionPlanta } from './archivosApi';

interface Barra { elemento: string; vertical_bar: string | null; vertical_bar_hooked: boolean | null;
  vertical_bar_origin: string; vertical_bar_hooked_origin: string }

export default function BarrasVerticales({ proyecto, onProyecto, bloqueado }: {
  proyecto: unknown; onProyecto: (p: unknown) => void; bloqueado: boolean;
}) {
  const p = (proyecto ?? {}) as Record<string, unknown>;
  const elementos = Array.isArray(p.elementos) ? p.elementos : [];
  const firma = JSON.stringify(proyecto); const actual = useRef({ firma, proyecto: p });
  actual.current = { firma, proyecto: p };
  const [filas, setFilas] = useState<Barra[]>([]); const [error, setError] = useState('');
  const [ocupado, setOcupado] = useState(false); const [barra, setBarra] = useState('');
  const [gancho, setGancho] = useState('conservar'); const [seleccion, setSeleccion] = useState('todos');
  const operando = useRef(false);
  const vivo = useRef(true);
  useEffect(() => { vivo.current = true; return () => { vivo.current = false; }; }, []);
  const elementosJson = JSON.stringify(elementos);
  useEffect(() => {
    let vivo = true;
    if (!JSON.parse(elementosJson).length) { setFilas([]); return; }
    void peticionPlanta<{ elementos: Barra[] }>('barras/vista', { elementos: JSON.parse(elementosJson) })
      .then(r => { if (vivo) setFilas(r.elementos); }).catch(e => { if (vivo) setError(String(e)); });
    return () => { vivo = false; };
  }, [elementosJson]);
  if (!elementos.length) return null;
  return <details>
    <summary>Barras verticales: declaraciones y supuestos</summary>
    <p>Cuando falta un dato en una columna, la planta usa 1/2&quot; con gancho como SUPUESTO aprobado.
      El motor verifica si ancla; puede requerir más peralte. Un dato declarado prevalece.</p>
    <p>En un muro confirmado como confinado se usa SIN_REFUERZO como supuesto; sin esa declaración se pide el dato.
      El apoyo sin sección es una carga y no tiene barra ni gancho.</p>
    <table><thead><tr><th>Elemento</th><th>Barra</th><th>Gancho</th><th>Procedencia barra / gancho</th></tr></thead>
      <tbody>{filas.map(r => <tr key={r.elemento}><td>{r.elemento}</td><td>{r.vertical_bar ?? '—'}</td>
        <td>{r.vertical_bar_hooked == null ? '—' : r.vertical_bar_hooked ? 'Con gancho' : 'Sin gancho'}</td><td>{nombreOrigen(r.vertical_bar_origin)} / {nombreOrigen(r.vertical_bar_hooked_origin)}</td></tr>)}</tbody></table>
    <fieldset disabled={ocupado || bloqueado}>
      <label>Aplicar a<select aria-label="Elementos para declarar barras" value={seleccion} onChange={e => setSeleccion(e.target.value)}>
        <option value="todos">Todos los elementos con sección</option>{filas.filter(r => r.vertical_bar_origin !== 'no_aplica').map(r => <option key={r.elemento} value={r.elemento}>{r.elemento}</option>)}</select></label>
      <label>Barra declarada<input aria-label="Barra vertical declarada" placeholder="Vacío: conservar" value={barra} onChange={e => setBarra(e.target.value)} /></label>
      <label>Gancho declarado<select aria-label="Gancho vertical declarado" value={gancho} onChange={e => setGancho(e.target.value)}>
        <option value="conservar">Conservar</option><option value="si">Con gancho</option><option value="no">Sin gancho</option></select></label>
      <button disabled={!barra.trim() && gancho === 'conservar'} onClick={() => {
        if (operando.current) return;
        operando.current = true; setOcupado(true); setError(''); const f = actual.current.firma;
        void peticionPlanta<{ elementos: unknown[]; entrada_registro: unknown }>('barras/declarar', {
          elementos, ids: seleccion === 'todos' ? null : [seleccion], todos: seleccion === 'todos',
          barra: barra.trim() || null, gancho: gancho === 'conservar' ? null : gancho === 'si', aceptar: true,
        }).then(async r => {
          if (!vivo.current) return;
          if (actual.current.firma !== f) throw new Error('El proyecto cambió; revise de nuevo la declaración de barras.');
          const b = actual.current.proyecto;
          let nuevo = { ...b, elementos: r.elementos, registro: [...(Array.isArray(b.registro) ? b.registro : []), r.entrada_registro] };
          if (Array.isArray(b.grupos) && b.grupos.length) nuevo = await peticionPlanta<typeof nuevo>('proyecto/regenerar', nuevo);
          if (!vivo.current) return;
          if (actual.current.firma !== f) throw new Error('El proyecto cambió; revise de nuevo la declaración de barras.');
          onProyecto(nuevo);
        }).catch(e => { if (vivo.current) setError(e instanceof Error ? e.message : String(e)); })
          .finally(() => { operando.current = false; if (vivo.current) setOcupado(false); });
      }}>Aceptar declaración de barras</button>
    </fieldset>
    {error && <p className="note fail" role="alert">{error}</p>}
  </details>;
}

function nombreOrigen(v: string) {
  return v === 'supuesto_agente' ? 'SUPUESTO' : v === 'pendiente' ? 'Pendiente' : v === 'no_aplica' ? 'No aplica' : 'Declarado';
}
