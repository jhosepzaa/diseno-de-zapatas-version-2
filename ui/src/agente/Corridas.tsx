import { useRef, useState } from "react";
import { TOP_COVER_CASES } from "../lib/opcionesDeclaraciones";
import type { BorradorPlanta } from "../lib/proyectoPlanta";
import { desdeProyectoV2, proyectoV2 } from "../lib/proyectoPlanta";

type Linea = { linea: string; miembros: string[]; nudos: number | null; eje: string | null; error: string | null };

async function post<T>(ruta: string, cuerpo: unknown): Promise<T> {
  const r = await fetch(`/api/planta/corridas/${ruta}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(cuerpo) });
  const d = await r.json();
  if (!r.ok) throw new Error(typeof d.detail === "string" ? d.detail : JSON.stringify(d.detail));
  return d as T;
}

/** Edición manual del contrato recibido: no activa al agente ni declara ingeniería por él. */
export default function Corridas({ borrador, onCambio }: { borrador: BorradorPlanta; onCambio: (b: BorradorPlanta) => void }) {
  const [lineas, setLineas] = useState<{ firma: string; filas: Linea[] } | null>(null);
  const [exposicion, setExposicion] = useState("");
  const [rigidez, setRigidez] = useState("NO_EVALUADA");
  const [ocupado, setOcupado] = useState(false);
  const [mensaje, setMensaje] = useState<string | null>(null);
  const proyecto = proyectoV2(borrador);
  const firma = JSON.stringify(proyecto);
  const vigente = useRef(firma);
  vigente.current = firma;
  async function revisar() {
    setOcupado(true); setMensaje(null);
    try {
      const r = await post<{ lineas: Linea[] }>("lineas", { proyecto });
      setLineas({ firma, filas: r.lineas });
    } catch (e) { setMensaje(String(e)); } finally { setOcupado(false); }
  }
  async function crear(linea: string) {
    setOcupado(true); setMensaje(null);
    try {
      const r = await post<{ proyecto: Record<string, unknown>; grupo: string }>("crear", {
        proyecto, linea, peticion: { search: { auto_ranges: true }, top_cover: { case: exposicion }, strip: { rigid_body_declaration: rigidez } },
      });
      if (vigente.current !== firma) throw new Error("El proyecto cambió durante la creación; revise de nuevo la línea antes de aplicar.");
      onCambio(desdeProyectoV2(borrador, r.proyecto));
      setMensaje(`${r.grupo}: corrida creada pendiente de aprobación. Aún no se ha diseñado.`);
      setLineas(null);
    } catch (e) { setMensaje(String(e)); } finally { setOcupado(false); }
  }
  if (!borrador.elementos.some(e => e.tipo === "muro" && e.linea_fuente)) return null;
  return <details className="panel">
    <summary>Corrida armada · líneas importadas</summary>
    <div className="panel-body">
      <p>Recupera los nudos originales del muro y conserva sus columnas. No suma otra vez las cargas de los paños. La clasificación y las verificaciones las realiza el motor.</p>
      <label>Recubrimiento superior de la corrida
        <select aria-label="Recubrimiento superior de la corrida" value={exposicion} onChange={e => setExposicion(e.target.value)}>
          {TOP_COVER_CASES.map(o => <option value={o.value} key={o.value}>{o.label}</option>)}
        </select>
      </label>
      <label>Rigidez longitudinal de la corrida
        <select aria-label="Rigidez longitudinal de la corrida" value={rigidez} onChange={e => setRigidez(e.target.value)}>
          <option value="NO_EVALUADA">Sin evaluar · NO VERIFICADA</option>
          <option value="CUERPO_RIGIDO">Declaro cuerpo rígido</option>
        </select>
      </label>
      <p>La barra y el confinamiento del muro se declaran en la pestaña 02. Sin datos de anclaje, el motor mantiene la verificación pendiente.</p>
      <button disabled={!proyecto || ocupado} onClick={() => void revisar()}>Revisar líneas para corrida</button>
      {lineas?.firma === firma && lineas.filas.map(l => <div key={l.linea}>
        <p>{l.linea} · {l.nudos ?? "?"} nudos · eje {l.eje ?? "?"}{l.error && ` · ${l.error}`}</p>
        <button disabled={ocupado || !!l.error || !exposicion} onClick={() => void crear(l.linea)}>Crear corrida {l.linea}</button>
      </div>)}
      {mensaje && <p role="status">{mensaje}</p>}
    </div>
  </details>;
}
