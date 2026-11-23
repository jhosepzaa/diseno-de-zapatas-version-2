import { useState } from "react";
import { leerTablaCargas, type TablaCargasRespuesta } from "../lib/api";
import type { BorradorPlanta } from "../lib/proyectoPlanta";

/**
 * M9 (2026-11-23): pegar una tabla de cargas por columna (copiada de Excel o en CSV) y aplicarla a
 * los elementos del proyecto. La lee la planta (`planta/tabla_cargas.py`): momentos en la convención
 * del programa y sismo por dirección a nivel de resistencia. Nada cambia sin el clic en Aplicar, y
 * Deshacer lo revierte.
 */
const EJEMPLO = "id\tPD\tPL\tMDx\tMDy\tMLx\tMLy\tPSx\tMSx\tPSy\tMSy";

export default function TablaCargasPanel({ borrador, onCambio, onCerrar }: {
  borrador: BorradorPlanta;
  onCambio: (b: BorradorPlanta) => void;
  onCerrar: () => void;
}) {
  const u = borrador.unidades;
  const [texto, setTexto] = useState("");
  const [sismo, setSismo] = useState(false);
  const [vista, setVista] = useState<TablaCargasRespuesta | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [ocupado, setOcupado] = useState(false);

  const previsualizar = async () => {
    setOcupado(true); setError(null); setVista(null);
    try {
      setVista(await leerTablaCargas({ texto, elementos: borrador.elementos, sismo_resistencia_confirmado: sismo }));
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setOcupado(false);
    }
  };
  const aplicar = () => {
    if (!vista) return;
    const nuevas = new Map(vista.elementos.map((e) => [e.id, e.cargas]));
    onCambio({ ...borrador, elementos: borrador.elementos.map((e) => (nuevas.has(e.id) ? { ...e, cargas: nuevas.get(e.id)! } : e)) });
    onCerrar();
  };

  return (
    <div className="panel">
      <h2>Tabla de cargas por columna</h2>
      <div className="panel-body">
        <p className="hint">
          Pegue la tabla con una fila de nombres. Columnas: id, PD, PL (obligatorias) y, si la tabla las trae, MDx, MDy,
          MLx, MLy, PSx, MSx, PSy, MSy (y los cruzados MSXy, MSYx, o H para cortantes). Fuerzas en {u.force} y momentos
          en {u.moment}. El componente x es el momento que desplaza la carga a lo largo de X (ex = Mx/P), no el momento
          alrededor del eje X.
        </p>
        <textarea aria-label="Tabla de cargas" rows={8} value={texto} placeholder={EJEMPLO}
          onChange={(e) => { setTexto(e.target.value); setVista(null); }} style={{ width: "100%", fontFamily: "monospace" }} />
        <label className="check">
          <input type="checkbox" checked={sismo} onChange={(e) => { setSismo(e.target.checked); setVista(null); }} />
          El sismo de la tabla está a nivel de resistencia (como SX y SY del proyecto)
        </label>
        <div className="cinta-fila">
          <button className="cima-btn" disabled={!texto.trim() || ocupado} onClick={previsualizar}>Vista previa</button>
          <button className="cima-btn datos" disabled={!vista} onClick={aplicar}>Aplicar a {vista?.elementos.length ?? 0} elementos</button>
          <button className="cima-btn ghost" onClick={onCerrar}>Cerrar</button>
        </div>
        {error && <div className="note fail" role="alert">{error}</div>}
        {vista && (
          <>
            <ul className="hint">{vista.avisos.map((a, i) => <li key={i}>{a}</li>)}</ul>
            <div className="tabla-cargas-scroll">
              <table className="tabla-vertices tabla-cargas" aria-label="Vista previa de la tabla de cargas">
                <thead><tr><th>Elemento</th><th>Caso</th><th>P</th><th>Mx</th><th>My</th><th>Hx</th><th>Hy</th></tr></thead>
                <tbody>
                  {vista.elementos.flatMap((e) => e.cargas.map((c) => (
                    <tr key={`${e.id}-${c.tipo}`}>
                      <td>{e.id}</td><td>{c.tipo}</td>
                      <td className="num">{c.P_kN}</td><td className="num">{c.Mx_kNm}</td><td className="num">{c.My_kNm}</td>
                      <td className="num">{c.Hx_kN}</td><td className="num">{c.Hy_kN}</td>
                    </tr>
                  )))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
