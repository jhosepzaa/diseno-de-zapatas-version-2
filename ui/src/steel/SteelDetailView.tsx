import { lazy, Suspense, useMemo, useRef, useState } from "react";
import type { SteelScene } from "./types";
import { caja, type Caja, type ModeloVisor } from "../viewer3d/model";
import "./steel.css";
const Viewer = lazy(() => import("../components/FoundationViewer"));
const number = (x: number | null) => x === null ? "—" : x.toLocaleString("es-PE", { maximumFractionDigits: 5 });
const colors = ["#b54827", "#167a68", "#2a5f9c", "#865799", "#866227", "#8d3c63"];
export function modelFromSteel(scene: SteelScene, visible: string[]): ModeloVisor {
  const hidden = caja(0, 0, 0, 0, 0, 0, 0);
  const toBox = (s: SteelScene["solids"][number]): Caja => caja(s.box.center.x, s.box.center.z, -s.box.center.y, s.box.size.x, s.box.size.z, s.box.size.y);
  const feet = scene.solids.filter(s => /footing|support/.test(s.id));
  const cols = scene.solids.filter(s => /column/.test(s.id));
  const beam = scene.solids.find(s => s.id === "beam");
  const point = ([x, y, z]: [number, number, number]): [number, number, number] => [x, z, -y];
  const bars = scene.paths.filter(p => visible.includes(p.group)).flatMap(p => p.points.slice(1).map((b, i) => ({ a: point(p.points[i]), b: point(b), diametro: p.diameter_m, nombre: p.id + ":" + i, retardo: 0, estribo: false })));
  return { tipo: feet.length > 1 ? "conn" : beam && !feet.length ? "viga" : "iso", esquema: false, id: scene.alternative_id, estado: scene.source_status,
    foot1: feet[0] ? toBox(feet[0]) : hidden, foot2: feet[1] ? toBox(feet[1]) : hidden,
    col1: cols[0] ? toBox(cols[0]) : hidden, col2: cols[1] ? toBox(cols[1]) : hidden, beam: beam ? toBox(beam) : hidden,
    Df: 0, recubrimiento: null, barras: bars, cotas: [], cargas: [], etiquetas: [],
    notaArmado: bars.length ? null : "No hay trayectorias dibujables para esta selección; consulte los grupos y sus datos faltantes.", notaAlcance: scene.scope };
}
export default function SteelDetailView({ scene, onChoice }: { scene: SteelScene; onChoice?: (id: string, key: string) => void }) {
  const [view, setView] = useState<"XY" | "XZ" | "YZ" | "3D">("XZ");
  const [hidden, setHidden] = useState<string[]>([]);
  const svg = useRef<SVGSVGElement>(null);
  const visible = scene.groups.filter(g => !hidden.includes(g.id)).map(g => g.id);
  const model = useMemo(() => modelFromSteel(scene, scene.groups.filter(g => !hidden.includes(g.id)).map(g => g.id)), [scene, hidden]);
  const axes = view === "XY" ? [0, 1] : view === "YZ" ? [1, 2] : [0, 2];
  const points = scene.solids.flatMap(s => [[s.box.center.x-s.box.size.x/2,s.box.center.y-s.box.size.y/2,s.box.center.z-s.box.size.z/2], [s.box.center.x+s.box.size.x/2,s.box.center.y+s.box.size.y/2,s.box.center.z+s.box.size.z/2]]);
  const low = axes.map(a => Math.min(...points.map(p => p[a]), 0)); const high = axes.map(a => Math.max(...points.map(p => p[a]), 1));
  const margin = Math.max(high[0]-low[0], high[1]-low[1]) * .08;
  function exportSvg() { if (!svg.current) return; const url = URL.createObjectURL(new Blob([new XMLSerializer().serializeToString(svg.current)], { type: "image/svg+xml" })); const link = document.createElement("a"); link.href = url; link.download = `Foundix-acero-${scene.alternative_id}-${view}.svg`; link.click(); URL.revokeObjectURL(url); }
  return <section className="steel-detail" aria-label="Detalle geométrico del acero"><h2>Disposición de acero · {scene.alternative_id}</h2>
    <p className="note warn"><strong>{scene.scope}</strong>. Estado del cálculo de origen: {scene.source_status}. El dibujo no cierra las verificaciones pendientes.</p>
    <nav aria-label="Vistas del acero">{(["XY", "XZ", "YZ", "3D"] as const).map(v => <button key={v} aria-pressed={view === v} onClick={() => setView(v)}>{({ XY: "Planta XY", XZ: "Alzado XZ", YZ: "Corte YZ", "3D": "Acero 3D" })[v]}</button>)}{view !== "3D" && <button onClick={exportSvg}>Descargar vista SVG</button>}</nav>
    <div className="steel-layers">{scene.groups.map((g, i) => <label key={g.id}><input type="checkbox" checked={!hidden.includes(g.id)} onChange={e => setHidden(h => e.target.checked ? h.filter(x => x !== g.id) : [...h, g.id])} /><span style={{ color: colors[i % colors.length] }}>{g.label}</span></label>)}</div>
    {view === "3D" ? <div className="steel-3d"><Suspense fallback={<p>Cargando disposición 3D…</p>}><Viewer modelo={model} nombreArchivo={`Foundix-acero-${scene.alternative_id}`} showSoil={false} initialMode="armadura" /></Suspense></div> : <svg ref={svg} xmlns="http://www.w3.org/2000/svg" className="steel-svg" role="img" aria-label={`Detalle de barras en ${view}`} viewBox={`${low[0]-margin} ${-high[1]-margin} ${high[0]-low[0]+2*margin} ${high[1]-low[1]+2*margin}`}>
      {scene.solids.map(s => { const c = [s.box.center.x,s.box.center.y,s.box.center.z]; const d = [s.box.size.x,s.box.size.y,s.box.size.z]; return <rect key={s.id} x={c[axes[0]]-d[axes[0]]/2} y={-c[axes[1]]-d[axes[1]]/2} width={d[axes[0]]} height={d[axes[1]]} fill="#e8e6e0" fillOpacity=".3" stroke="#8896a2" strokeWidth="1" vectorEffect="non-scaling-stroke" />; })}
      {scene.paths.filter(p => visible.includes(p.group)).map(p => { const color=colors[scene.groups.findIndex(g => g.id === p.group) % colors.length];const cross=p.points.every(q=>Math.abs(q[axes[0]]-p.points[0][axes[0]])<1e-12 && Math.abs(q[axes[1]]-p.points[0][axes[1]])<1e-12);return <g key={p.id}><polyline points={p.points.map(q => `${q[axes[0]]},${-q[axes[1]]}`).join(" ")} fill="none" stroke={color} strokeWidth="2" vectorEffect="non-scaling-stroke"><title>{p.id} · {p.designation} · longitud por eje {p.length_m} m</title></polyline>{cross && <circle cx={p.points[0][axes[0]]} cy={-p.points[0][axes[1]]} r={p.diameter_m/2} fill={color}><title>{p.id} · sección Ø {p.diameter_m*1000} mm</title></circle>}</g>;})}
    </svg>}
    <p className="hint">Coordenadas SI del motor. Colores y grosor de línea 2D son de presentación; la geometría 3D usa los diámetros recibidos. Los tramos de columna fuera de la interfaz pueden ser convenciones de dibujo.</p>
    <div className="steel-table"><table><thead><tr><th>Grupo / opción</th><th>n · Ø (mm)</th><th>s nominal / física (m)</th><th>Longitud por eje (m)</th><th>d origen / propuesto (m)</th><th>Alcance</th></tr></thead><tbody>{scene.groups.map(g => <tr key={g.id}><td>{g.label}{onChoice && g.choices.length > 1 && <label>Propuesta comercial<select aria-label={`Propuesta ${g.id}`} value={g.selected_key ?? ""} onChange={e => onChoice(g.id,e.target.value)}>{g.choices.map(c => <option key={c.key} value={c.key}>{c.designation} · {c.count} barras · s nominal {c.nominal_spacing_m} m</option>)}</select></label>}<small>{g.source_status}</small></td><td>{g.count ?? "—"} · {number(g.diameter_m === null ? null : g.diameter_m*1000)}</td><td>{number(g.nominal_spacing_m)} / <strong>{number(g.physical_spacing_m)}</strong></td><td>{number(g.bar_length_m)}<br />Total grupo: {number(g.total_length_m)}</td><td>{number(g.source_d_m)} / {number(g.proposed_d_m)}</td><td><strong>{g.drawable ? "Representación parcial" : "Sin trayectoria dibujable"}</strong>{g.notes.map((n,i) => <p key={i}>{n}</p>)}</td></tr>)}</tbody></table></div>
    {scene.notes.map((n,i) => <p className="hint" key={i}>{n}</p>)}
    <details><summary>Trayectorias y medidas por barra</summary><div className="steel-table"><table><thead><tr><th>Barra</th><th>Designación</th><th>Longitud por eje m</th><th>Terminación</th><th>Coordenadas m</th></tr></thead><tbody>{scene.paths.map(p => <tr key={p.id}><td>{p.id}</td><td>{p.designation}</td><td>{number(p.length_m)}</td><td>{p.termination}</td><td><code>{p.points.map(q => q.map(number).join(", ")).join(" → ")}</code></td></tr>)}</tbody></table></div></details>
  </section>;
}
