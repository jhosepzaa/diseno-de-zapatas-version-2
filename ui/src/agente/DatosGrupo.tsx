import type { Archivo, TipologiaPlanta } from "./plantaManualApi";

/** Recoge declaraciones y rangos; no deriva ni calcula datos. Conserva el resto de la petición. */
export default function DatosGrupo({ tipo, texto, unidad, onCambio }: {
  tipo: TipologiaPlanta; texto: string; unidad: string; onCambio: (s: string) => void;
}) {
  let datos: Archivo;
  try { datos = JSON.parse(texto); if (!datos || Array.isArray(datos) || typeof datos !== 'object') throw Error(); }
  catch { return <p role="alert">Los datos avanzados no son un objeto JSON válido. Corríjalos para usar el formulario.</p>; }
  const leer = (ruta: string) => ruta.split('.').reduce<unknown>((v, k) => v && typeof v === 'object' ? (v as Archivo)[k] : undefined, datos);
  const poner = (ruta: string, valor: unknown) => {
    const copia = structuredClone(datos); const claves = ruta.split('.'); let destino = copia;
    claves.slice(0, -1).forEach(k => { destino[k] = destino[k] ?? {}; destino = destino[k] as Archivo; });
    const ultima = claves[claves.length - 1];
    if (valor === undefined) delete destino[ultima]; else destino[ultima] = valor;
    onCambio(JSON.stringify(copia, null, 2));
  };
  const numero = (ruta: string, etiqueta: string, u = unidad) => <label key={ruta}>{etiqueta} ({u})
    <input type="number" step="any" value={(leer(ruta) as number | undefined) ?? ''} onChange={e => poner(ruta, e.target.value === '' ? undefined : Number(e.target.value))} /></label>;
  const selector = (ruta: string, etiqueta: string, opciones: [string, string][]) => <label key={ruta}>{etiqueta}
    <select value={(leer(ruta) as string | undefined) ?? ''} onChange={e => poner(ruta, e.target.value || undefined)}>
      <option value="">— Sin declarar —</option>{opciones.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
    </select></label>;
  const dimensiones = tipo === 'aislada' ? [['B', 'B en X'], ['L', 'L en Y']] : tipo === 'combinada' ? [['length', 'Longitud'], ['width', 'Ancho']] : [
    ['ext_long', 'Exterior longitudinal'], ['ext_transv', 'Exterior transversal'], ['int_long', 'Interior longitudinal'], ['int_transv', 'Interior transversal']];
  return <>
    <details open><summary>Rangos de búsqueda</summary><p className="hint">Sin dimensiones en planta, el motor estima rangos automáticos. Los rangos manuales pequeños permiten pruebas más rápidas.</p>
      <div className="manual-grid">{[...dimensiones, ['h', 'Peralte']].flatMap(([k, l]) => [
        numero(`search.${k}_min_m`, `${l} mínimo`), numero(`search.${k}_max_m`, `${l} máximo`), numero(`search.${k}_step_m`, `${l} paso`),
      ])}</div>
    </details>
    {tipo === 'combinada' && <div className="manual-grid">{numero('top_cover.explicit_mm', 'Recubrimiento superior declarado', 'mm')}</div>}
    {tipo === 'conectada' && <>
      <div className="manual-grid">
        {selector('analysis_model', 'Modelo de análisis', [['ARTICULADO', 'Articulado'], ['CUERPO_RIGIDO', 'Cuerpo rígido']])}
        {selector('couple_transfer_mode', 'Destino del par', [['EQUILIBRIO_EN_CIMENTACION', 'Equilibrio en la cimentación'], ['PAR_PURO_EN_ZAPATA', 'Par puro en zapata']])}
        {selector('beam.support_mode', 'Apoyo de la viga', [['SIN_APOYO', 'Sin apoyo en el suelo']])}
        {selector('beam.self_weight_mode', 'Peso propio de la viga', [['DESPRECIADO', 'Despreciado por declaración'], ['EXPLICITO', 'Explícito'], ['EN_CARGAS_DE_COLUMNA', 'Incluido en cargas de columna']])}
        {selector('beam.stiffness_declaration', 'Rigidez de la viga (§15.2.6)', [['NO_EVALUADA', 'No evaluada'], ['DECLARADA_POR_PROYECTISTA', 'Declarada por el proyectista']])}
        {numero('beam.b_m', 'Ancho de viga')}{numero('beam.h_m', 'Peralte de viga')}{numero('beam.d_m', 'Peralte efectivo de viga')}
        {numero('beam.concrete_unit_weight_kNm3', 'Peso unitario del concreto de la viga', 'unidad de peso del proyecto')}
        {numero('beam.soffit_above_base_m', 'Sofito sobre la base')}
      </div>
      <p className="hint">La declaración de rigidez es responsabilidad del proyectista. Solo resuelve ese pendiente; no convierte el diseño en CONFORME.</p>
    </>}
    <div className="manual-grid">{(tipo === 'aislada' ? ['search'] : tipo === 'conectada' ? ['exterior', 'interior'] : []).flatMap(p => [
      selector(`${p}.hook_type_x`, `Gancho X · ${p}`, [['ninguno', 'Sin gancho'], ['90', '90°'], ['180', '180°']]),
      selector(`${p}.hook_type_y`, `Gancho Y · ${p}`, [['ninguno', 'Sin gancho'], ['90', '90°'], ['180', '180°']]),
    ])}</div>
  </>;
}
