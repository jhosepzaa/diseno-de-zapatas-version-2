import { useState } from 'react';
import type { AlineacionCAD, DocumentoLindero } from './RevisionLindero';

// Solo entrada/presentación. El servidor estima y transforma las coordenadas.
export default function AlineacionLindero({ documento, bloqueado, onEditar, onProbar }: {
  documento: DocumentoLindero; bloqueado: boolean; onEditar: () => void;
  onProbar: (documento: DocumentoLindero, estimar: boolean) => void;
}) {
  const a = documento.alineacion;
  const [parametros, setParametros] = useState({
    escala: String(a?.escala_m_por_unidad ?? 1), giro: String(a?.giro_grados ?? 0),
    cx: String(a?.origen_cad.x ?? documento.traslacion_etabs_a_cad_m.x_m),
    cy: String(a?.origen_cad.y ?? documento.traslacion_etabs_a_cad_m.y_m),
    px: String(a?.origen_proyecto_m.x_m ?? 0), py: String(a?.origen_proyecto_m.y_m ?? 0),
  });
  const [referencias, setReferencias] = useState((a?.referencias ?? []).map(r => ({
    id: r.id, fuente: r.fuente, cx: String(r.cad.x), cy: String(r.cad.y),
    px: String(r.proyecto_m.x_m), py: String(r.proyecto_m.y_m),
  })));
  const [error, setError] = useState('');
  function numero(v: string) {
    if (!v.trim() || !Number.isFinite(Number(v))) throw new Error('Complete las coordenadas y parámetros con números finitos.');
    return Number(v);
  }
  function probar(estimar: boolean) {
    setError('');
    try {
      const alineacion: AlineacionCAD = {
        origen_cad: { x: numero(parametros.cx), y: numero(parametros.cy) },
        origen_proyecto_m: { x_m: numero(parametros.px), y_m: numero(parametros.py) },
        escala_m_por_unidad: numero(parametros.escala), giro_grados: numero(parametros.giro),
        procedencia: 'corregida', referencias: referencias.map(r => ({
          id: r.id, fuente: r.fuente, cad: { x: numero(r.cx), y: numero(r.cy) },
          proyecto_m: { x_m: numero(r.px), y_m: numero(r.py) },
        })),
      };
      onProbar({ ...documento, alineacion }, estimar);
    } catch (e) { setError(e instanceof Error ? e.message : String(e)); }
  }
  const campos = { escala: 'Escala m por unidad CAD', giro: 'Giro CAD a proyecto en grados',
    cx: 'Origen CAD X', cy: 'Origen CAD Y', px: 'Origen proyecto X en m', py: 'Origen proyecto Y en m' };
  return <details>
    <summary>Escala, alineación y correcciones</summary>
    <p>Relacione puntos identificables en ambos archivos. Destino en metros; CAD en sus unidades originales.
      Las fuerzas del Excel no definen distancias.</p>
    <fieldset disabled={bloqueado}>
      <div className="alineacion-parametros">{(Object.keys(campos) as (keyof typeof campos)[]).map(k => <label key={k}>
        {campos[k]}<input type="number" step="any" aria-label={campos[k]} value={parametros[k]} onChange={e => {
          setParametros({ ...parametros, [k]: e.target.value }); onEditar();
        }} />
      </label>)}</div>
      <div className="alineacion-referencias">{referencias.map((r, i) => <fieldset key={i}>
        <legend>Referencia {i + 1}</legend>
        {(['id', 'fuente', 'cx', 'cy', 'px', 'py'] as const).map(k => <label key={k}>
          {{ id: 'Identificador', fuente: 'Fuente CAD / modelo', cx: 'CAD X', cy: 'CAD Y', px: 'Modelo X (m)', py: 'Modelo Y (m)' }[k]}
          <input aria-label={`${k} de referencia ${i + 1}`} type={k === 'id' || k === 'fuente' ? 'text' : 'number'} step="any"
            value={r[k]} onChange={e => { setReferencias(referencias.map((v, j) => j === i ? { ...v, [k]: e.target.value } : v)); onEditar(); }} />
        </label>)}
        <button onClick={() => { setReferencias(referencias.filter((_, j) => j !== i)); onEditar(); }}>Quitar referencia {i + 1}</button>
      </fieldset>)}</div>
      <button onClick={() => { setReferencias([...referencias, { id: '', fuente: '', cx: '', cy: '', px: '', py: '' }]); onEditar(); }}>Añadir referencia</button>
      <button onClick={() => probar(true)}>Estimar desde referencias</button>
      <button onClick={() => probar(false)}>Previsualizar corrección manual</button>
    </fieldset>
    {error && <p role="alert">{error}</p>}
  </details>;
}
