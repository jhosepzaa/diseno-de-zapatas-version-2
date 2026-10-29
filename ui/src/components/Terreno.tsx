import { useEffect, useMemo, useRef, useState, type PointerEvent as PE, type ReactElement, type WheelEvent as WE } from "react";
import {
  fetchSitioE030, fetchTablasE030,
  type ReferenceData, type SitioE030, type SoilInput, type TablasE030,
} from "../lib/api";
import {
  ajustar, area, formaInicial, insertarEnLado, lado, limites, mover, perimetro, quitar,
  type FormaLote, type Vertice,
} from "../lib/lote";
import { faltantes, type BorradorPlanta, type TerrenoBorrador } from "../lib/proyectoPlanta";
import { Num, SoilPanel } from "./SharedInputs";

/**
 * Pestaña 01 · Terreno (fase 4 de docs/plan_integracion_interfaz_cima.md).
 *
 * Edita la parte `terreno` del proyecto en planta:
 * - tipo de suelo y zona sísmica, con las tablas de E.030 (2026) que sirve el motor;
 * - los datos del suelo, con el mismo formulario de siempre (`SoilPanel`);
 * - el límite del lote como polígono.
 *
 * No calcula nada de ingeniería:
 * - S, TP y TL y el aviso de E.030 art. 65.1 vienen de `/api/e030/sitio`, y solo informan
 *   (DI-6);
 * - lados, área y perímetro son medidas del dibujo (`lib/lote.ts`).
 *
 * Devuelve la cinta, el cuerpo y la barra de estado de la pestaña: ocupan las áreas «k», el
 * cuerpo y «s» de la rejilla del armazón.
 */

const PERFILES = ["S0", "S1", "S2", "S3", "S4"] as const;
const ZONAS = [4, 3, 2, 1] as const;
const FORMAS: { forma: FormaLote; nombre: string }[] = [
  { forma: "rect", nombre: "Rect." }, { forma: "L", nombre: "En L" }, { forma: "trapecio", nombre: "Trapecio" },
];
/** Rejilla del editor, en metros (el diseño usa SNAP 0,05 m). Se lleva a la unidad del proyecto. */
const SNAP_M = 0.05;

type Lateral = "suelo" | "zona" | "terreno";

export default function Terreno({
  borrador, onCambio, onDeshacer, onRehacer, puedeDeshacer, puedeRehacer, reference,
}: {
  borrador: BorradorPlanta;
  /** Cada llamada es un paso del historial de deshacer. */
  onCambio: (b: BorradorPlanta) => void;
  onDeshacer: () => void;
  onRehacer: () => void;
  puedeDeshacer: boolean;
  puedeRehacer: boolean;
  reference: ReferenceData | null;
}) {
  const t = borrador.terreno;
  const u = borrador.unidades;
  const [lateral, setLateral] = useState<Lateral>("suelo");
  const [tablas, setTablas] = useState<TablasE030 | null>(null);
  const [sitio, setSitio] = useState<SitioE030 | null>(null);
  const [errorSitio, setErrorSitio] = useState<string | null>(null);
  const [frente, setFrente] = useState<number | null>(14);
  const [fondo, setFondo] = useState<number | null>(12);
  const [cursor, setCursor] = useState<{ x: number; y: number } | null>(null);

  // Factor de la unidad de longitud del proyecto a metros, el que entrega el motor (§9 bis).
  const aMetro = reference?.units.length?.find((o) => o.value === u.length)?.to_si ?? 1;
  const paso = SNAP_M / aMetro;

  const terreno = (patch: Partial<TerrenoBorrador>) => onCambio({ ...borrador, terreno: { ...t, ...patch } });

  useEffect(() => {
    let vivo = true;
    fetchTablasE030().then((x) => vivo && setTablas(x)).catch(() => undefined);
    return () => { vivo = false; };
  }, []);

  // Parámetros de sitio y aviso del art. 65.1, del motor.
  useEffect(() => {
    if (t.perfil_suelo == null || t.zona_sismica == null) { setSitio(null); setErrorSitio(null); return; }
    let vivo = true;
    const id = window.setTimeout(() => {
      fetchSitioE030({
        zona: t.zona_sismica!, perfil: t.perfil_suelo!, vs30_m_s: t.vs30_m_s,
        qadm: t.suelo.qadm_kPa && t.suelo.qadm_kPa > 0 ? t.suelo.qadm_kPa : null, unidad_presion: u.pressure,
      })
        .then((s) => { if (vivo) { setSitio(s); setErrorSitio(null); } })
        .catch((e: unknown) => { if (vivo) { setSitio(null); setErrorSitio(e instanceof Error ? e.message : String(e)); } });
    }, 250);
    return () => { vivo = false; window.clearTimeout(id); };
  }, [t.perfil_suelo, t.zona_sismica, t.vs30_m_s, t.suelo.qadm_kPa, u.pressure]);

  const pendientes = faltantes(borrador);
  const nombrePerfil = (p: string) => tablas?.nombre_perfil[p] ?? "";

  return (
    <>
      <div className="cima-cinta" role="toolbar" aria-label="Herramientas de Terreno">
        <div className="cinta-grupo">
          <div className="cinta-fila mosaicos" role="radiogroup" aria-label="Tipo de suelo">
            {PERFILES.map((p) => (
              <button key={p} role="radio" aria-checked={t.perfil_suelo === p}
                aria-label={`${p} ${nombrePerfil(p)}`.trim()} title={nombrePerfil(p) || undefined}
                className={`mosaico ${t.perfil_suelo === p ? "on" : ""}`}
                onClick={() => terreno({ perfil_suelo: p, vs30_m_s: null })}>
                <b>{p}</b><span className="nombre">{nombrePerfil(p)}</span>
              </button>
            ))}
          </div>
          <span className="cinta-rotulo">Tipo de suelo · E.030 (2026) Tabla Nº 2</span>
        </div>
        <div className="cinta-grupo">
          <div className="cinta-fila mosaicos" role="radiogroup" aria-label="Zona sísmica">
            {ZONAS.map((z) => (
              <button key={z} role="radio" aria-checked={t.zona_sismica === z}
                aria-label={`Zona ${z}`}
                className={`mosaico ${t.zona_sismica === z ? "on" : ""}`}
                onClick={() => terreno({ zona_sismica: z })}>
                <b>Z{z}</b><span>{tablas ? `Z = ${tablas.factor_Z[String(z)].toFixed(2)}` : ""}</span>
              </button>
            ))}
          </div>
          <span className="cinta-rotulo">Zona sísmica · Tabla Nº 1</span>
        </div>
        <div className="cinta-grupo">
          <div className="cinta-fila">
            {FORMAS.map((f) => (
              <button key={f.forma} className="cima-btn" disabled={!frente || !fondo || frente <= 0 || fondo <= 0}
                title={`Empezar el lote como ${f.nombre.toLowerCase()} de ${frente ?? "—"} × ${fondo ?? "—"} ${u.length}`}
                onClick={() => terreno({ lote: formaInicial(f.forma, frente!, fondo!) })}>
                {f.nombre}
              </button>
            ))}
            <label className="cinta-num">Frente
              <input type="number" step={paso} min={0} value={frente ?? ""} aria-label={`Frente (${u.length})`}
                onChange={(e) => setFrente(e.target.value === "" ? null : Number(e.target.value))} />
            </label>
            <label className="cinta-num">Fondo
              <input type="number" step={paso} min={0} value={fondo ?? ""} aria-label={`Fondo (${u.length})`}
                onChange={(e) => setFondo(e.target.value === "" ? null : Number(e.target.value))} />
            </label>
          </div>
          <span className="cinta-rotulo">Forma del terreno ({u.length})</span>
        </div>
        <div className="cinta-grupo empuja">
          <div className="cinta-fila">
            <button className="cima-btn ghost" onClick={onDeshacer} disabled={!puedeDeshacer} title="Deshacer (Ctrl+Z)">Deshacer</button>
            <button className="cima-btn ghost" onClick={onRehacer} disabled={!puedeRehacer} title="Rehacer (Ctrl+Y)">Rehacer</button>
          </div>
          <span className="cinta-rotulo">Historial</span>
        </div>
      </div>

      <section className="terreno" aria-label="Terreno">
        <aside className="terreno-lateral" aria-label="Contenido seleccionado">
          <div className="terreno-cab">
            <span className="cinta-rotulo">Contenido seleccionado</span>
            <div className="seg sm" role="tablist" aria-label="Contenido del panel de terreno">
              {(["suelo", "zona", "terreno"] as Lateral[]).map((l) => (
                <button key={l} role="tab" aria-selected={lateral === l} className={lateral === l ? "on" : ""}
                  onClick={() => setLateral(l)}>
                  {l === "suelo" ? "Suelo" : l === "zona" ? "Zona" : "Lote"}
                </button>
              ))}
            </div>
          </div>

          {pendientes.length > 0 && (
            <div className="note warn" role="status">Faltan datos del proyecto: {pendientes.join(", ")}.</div>
          )}

          {lateral === "suelo" && (
            <>
              <div className="panel">
                <h2>{t.perfil_suelo ? `${t.perfil_suelo} · ${nombrePerfil(t.perfil_suelo)}` : "Tipo de suelo sin elegir"}</h2>
                <div className="panel-body">
                  <Num label="V̄s30 (m/s), opcional" value={t.vs30_m_s} step={10} min={0}
                    hint="Del EMS. En S2 y S3 permite interpolar S, TP y TL (nota (*) de las Tablas N° 4 y N° 5); sin ella se toma el valor que fija la norma."
                    onChange={(v) => terreno({ vs30_m_s: v != null && v > 0 ? v : null })} />
                  <ParametrosSitio sitio={sitio} error={errorSitio} tablas={tablas} />
                </div>
              </div>
              <SoilPanel soil={t.suelo as unknown as SoilInput} units={u} prefijo="terreno-"
                onChange={(patch) => terreno({ suelo: { ...t.suelo, ...patch } })} />
              <p className="hint">
                qa, γ y Df son datos del estudio de mecánica de suelos: el tipo de suelo no los fija y
                el programa no les da valor por defecto.
              </p>
            </>
          )}

          {lateral === "zona" && (
            <div className="panel">
              <h2>{t.zona_sismica ? `Zona ${t.zona_sismica}` : "Zona sin elegir"}</h2>
              <div className="panel-body">
                {sitio ? (
                  <>
                    <div className="dato"><span>Z</span><b>{sitio.Z.toFixed(2)}</b><small>E.030 (2026) Tabla Nº 1</small></div>
                    <div className={`note ${sitio.art_65_1.aplica ? "info" : "pass"}`}>
                      <strong>{sitio.art_65_1.referencia}{sitio.art_65_1.aplica ? ": pide elementos de conexión" : ""}</strong>
                      {sitio.art_65_1.motivo} {sitio.art_65_1.efecto}
                    </div>
                  </>
                ) : (
                  <p className="hint">Elija la zona y el tipo de suelo para ver Z y el aviso de E.030 art. 65.1.</p>
                )}
              </div>
            </div>
          )}

          {lateral === "terreno" && (
            <TablaVertices lote={t.lote} paso={paso} unidad={u.length}
              onLote={(lote) => terreno({ lote })} />
          )}
        </aside>

        <PlanoLote lote={t.lote} paso={paso} aMetro={aMetro} unidad={u.length}
          onLote={(lote) => terreno({ lote })} onCursor={setCursor}
          onDeshacer={onDeshacer} onRehacer={onRehacer} />
      </section>

      <footer className="cima-estado" aria-label="Barra de estado">
        <span className="acento">TERRENO</span>
        <span>{cursor ? `X ${cursor.x.toFixed(2)} · Y ${cursor.y.toFixed(2)} ${u.length}` : "X — · Y —"}</span>
        <span>SNAP {paso.toFixed(paso < 0.1 ? 2 : 0)} {u.length}</span>
        <span>{t.lote.length >= 3 ? `${t.lote.length} vértices · ${area(t.lote).toFixed(2)} ${u.length}²` : "Sin lote"}</span>
        <span className={pendientes.length ? "aviso" : "bien"}>
          {pendientes.length ? `Faltan: ${pendientes.join(", ")}` : "Terreno completo"}
        </span>
        <span className="derecha">Arrastre vértices · «+» añade · doble clic quita · rueda: zoom · F: ajustar</span>
      </footer>
    </>
  );
}

function ParametrosSitio({ sitio, error, tablas }: { sitio: SitioE030 | null; error: string | null; tablas: TablasE030 | null }) {
  if (error) return <div className="note fail" role="alert">{error}</div>;
  if (!sitio) return <p className="hint">Elija el tipo de suelo y la zona para ver S, TP y TL de E.030 (2026).</p>;
  return (
    <div className="sitio-e030" aria-label="Parámetros de sitio de E.030">
      <div className="dato"><span>S</span><b>{sitio.S != null ? sitio.S.toFixed(2) : "—"}</b><small>Tabla N° 4</small></div>
      <div className="dato"><span>T<sub>P</sub></span><b>{sitio.TP_s.toFixed(2)} s</b><small>Tabla N° 5</small></div>
      <div className="dato"><span>T<sub>L</sub></span><b>{sitio.TL_s.toFixed(2)} s</b><small>Tabla N° 5</small></div>
      {sitio.S == null && tablas && <div className="note warn">{tablas.texto_S_sin_valor}.</div>}
      <p className="hint">{sitio.nota}</p>
    </div>
  );
}

function TablaVertices({ lote, paso, unidad, onLote }: {
  lote: Vertice[]; paso: number; unidad: string; onLote: (v: Vertice[]) => void;
}) {
  return (
    <div className="panel">
      <h2>Vértices del límite</h2>
      <div className="panel-body">
        {lote.length < 3 ? (
          <p className="hint">Elija una forma en la cinta para empezar el lote; después ajuste sus vértices aquí o en la planta.</p>
        ) : (
          <>
            <table className="tabla-vertices">
              <thead><tr><th>Vértice</th><th>X ({unidad})</th><th>Y ({unidad})</th><th aria-label="Quitar" /></tr></thead>
              <tbody>
                {lote.map((p, i) => (
                  <tr key={i}>
                    <td>V{i + 1}</td>
                    <td><input type="number" step={paso} value={p.x_m} aria-label={`X de V${i + 1}`}
                      onChange={(e) => e.target.value !== "" && onLote(mover(lote, i, Number(e.target.value), p.y_m))} /></td>
                    <td><input type="number" step={paso} value={p.y_m} aria-label={`Y de V${i + 1}`}
                      onChange={(e) => e.target.value !== "" && onLote(mover(lote, i, p.x_m, Number(e.target.value)))} /></td>
                    <td><button className="enlace" disabled={lote.length <= 3} onClick={() => onLote(quitar(lote, i))}
                      aria-label={`Quitar V${i + 1}`}>Quitar</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="dato"><span>Área</span><b>{area(lote).toFixed(2)} {unidad}²</b></div>
            <div className="dato"><span>Perímetro</span><b>{perimetro(lote).toFixed(2)} {unidad}</b></div>
            <p className="hint">Medidas del dibujo. Que el polígono sea simple lo comprueba el programa al guardar el proyecto.</p>
          </>
        )}
      </div>
    </div>
  );
}

/** Planta del lote en SVG: X a la derecha, Y hacia arriba (norte). */
function PlanoLote({ lote, paso, aMetro, unidad, onLote, onCursor, onDeshacer, onRehacer }: {
  lote: Vertice[]; paso: number; aMetro: number; unidad: string;
  onLote: (v: Vertice[]) => void;
  onCursor: (c: { x: number; y: number } | null) => void;
  onDeshacer: () => void; onRehacer: () => void;
}) {
  const svgRef = useRef<SVGSVGElement>(null);
  const [arrastre, setArrastre] = useState<{ i: number; v: Vertice[] } | null>(null);
  const [vista, setVista] = useState<{ x: number; y: number; w: number; h: number } | null>(null);
  const [paneo, setPaneo] = useState<{ cx: number; cy: number; vx: number; vy: number } | null>(null);
  const dibujado = arrastre?.v ?? lote;

  const ajustada = useMemo(() => {
    const b = limites(lote.length ? lote : [{ x_m: 0, y_m: 0 }, { x_m: 20 / aMetro, y_m: 15 / aMetro }]);
    const w = Math.max(b.x1 - b.x0, 1 / aMetro), h = Math.max(b.y1 - b.y0, 1 / aMetro);
    const m = Math.max(w, h) * 0.18;
    return { x: b.x0 - m, y: -(b.y1 + m), w: w + 2 * m, h: h + 2 * m };
  }, [lote, aMetro]);
  const v = vista ?? ajustada;
  const esc = Math.max(v.w, v.h);
  const fuente = esc / 55, radio = esc / 110;

  // Atajos de la planta; no actúan mientras se escribe en un campo.
  useEffect(() => {
    const tecla = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement | null;
      if (el && (el.tagName === "INPUT" || el.tagName === "SELECT" || el.tagName === "TEXTAREA")) return;
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z" && !e.shiftKey) { e.preventDefault(); onDeshacer(); }
      else if ((e.ctrlKey || e.metaKey) && (e.key.toLowerCase() === "y" || (e.key.toLowerCase() === "z" && e.shiftKey))) { e.preventDefault(); onRehacer(); }
      else if (!e.ctrlKey && !e.metaKey && e.key.toLowerCase() === "f") setVista(null);
    };
    window.addEventListener("keydown", tecla);
    return () => window.removeEventListener("keydown", tecla);
  }, [onDeshacer, onRehacer]);

  const mundo = (e: { clientX: number; clientY: number }) => {
    const svg = svgRef.current;
    const m = svg?.getScreenCTM();
    if (!svg || !m) return { x: 0, y: 0 };
    const p = new DOMPoint(e.clientX, e.clientY).matrixTransform(m.inverse());
    return { x: p.x, y: -p.y };
  };

  const alMover = (e: PE<SVGSVGElement>) => {
    const p = mundo(e);
    onCursor({ x: ajustar(p.x, paso), y: ajustar(p.y, paso) });
    if (arrastre) setArrastre({ ...arrastre, v: mover(arrastre.v, arrastre.i, ajustar(p.x, paso), ajustar(p.y, paso)) });
    else if (paneo) {
      const svg = svgRef.current!;
      const k = v.w / svg.clientWidth;
      setVista({ ...v, x: paneo.vx - (e.clientX - paneo.cx) * k, y: paneo.vy - (e.clientY - paneo.cy) * k });
    }
  };
  const alSoltar = () => {
    // Un clic sin mover no es un paso del historial.
    if (arrastre) { if (arrastre.v !== lote) onLote(arrastre.v); setArrastre(null); }
    setPaneo(null);
  };
  const rueda = (e: WE<SVGSVGElement>) => {
    const p = mundo(e);
    const f = e.deltaY > 0 ? 1.15 : 1 / 1.15;
    const px = p.x, py = -p.y;
    setVista({ x: px - (px - v.x) * f, y: py - (py - v.y) * f, w: v.w * f, h: v.h * f });
  };

  const rejilla = 1 / aMetro; // 1 m
  const lineas: ReactElement[] = [];
  if (esc / rejilla < 400) {
    for (let x = Math.floor(v.x / rejilla) * rejilla; x <= v.x + v.w; x += rejilla)
      lineas.push(<line key={`x${x}`} x1={x} y1={v.y} x2={x} y2={v.y + v.h} className="rej" />);
    for (let y = Math.floor(v.y / rejilla) * rejilla; y <= v.y + v.h; y += rejilla)
      lineas.push(<line key={`y${y}`} x1={v.x} y1={y} x2={v.x + v.w} y2={y} className="rej" />);
  }
  const b = limites(dibujado);
  const barra = Math.pow(10, Math.floor(Math.log10(esc / 4)));

  return (
    <div className="terreno-plano">
      <div className="plano-cab">
        <b>Vista en planta</b><span>Edición del límite del terreno</span>
        <button className="cima-btn ghost" onClick={() => setVista(null)} title="Ajustar la vista (F)">Ajustar</button>
      </div>
      <svg ref={svgRef} viewBox={`${v.x} ${v.y} ${v.w} ${v.h}`} preserveAspectRatio="xMidYMid meet"
        role="img" aria-label={dibujado.length >= 3 ? `Límite del terreno de ${dibujado.length} vértices` : "Planta sin lote"}
        onPointerMove={alMover} onPointerUp={alSoltar} onPointerLeave={() => { onCursor(null); alSoltar(); }}
        onPointerDown={(e) => { if (e.target === svgRef.current || (e.target as Element).classList.contains("rej")) setPaneo({ cx: e.clientX, cy: e.clientY, vx: v.x, vy: v.y }); }}
        onWheel={rueda}>
        {lineas}
        {dibujado.length >= 3 && (
          <>
            <polygon className="lote" points={dibujado.map((p) => `${p.x_m},${-p.y_m}`).join(" ")} />
            {dibujado.map((p, i) => {
              const q = dibujado[(i + 1) % dibujado.length];
              const mx = (p.x_m + q.x_m) / 2, my = -(p.y_m + q.y_m) / 2;
              return (
                <g key={`l${i}`}>
                  <text x={mx} y={my - fuente * 0.6} fontSize={fuente} className="cota" textAnchor="middle">
                    {lado(dibujado, i).toFixed(2)} {unidad}
                  </text>
                  <g className="mas" role="button" aria-label={`Añadir un vértice entre V${i + 1} y V${(i + 1) % dibujado.length + 1}`}
                    onPointerDown={(e) => { e.stopPropagation(); onLote(insertarEnLado(lote, i, paso)); }}>
                    <circle cx={mx} cy={my} r={radio * 0.9} />
                    <text x={mx} y={my + fuente * 0.32} fontSize={fuente} textAnchor="middle">+</text>
                  </g>
                </g>
              );
            })}
            {dibujado.map((p, i) => (
              <g key={`v${i}`} className="vertice" role="button" aria-label={`Vértice V${i + 1}`}
                onPointerDown={(e) => { e.stopPropagation(); (e.currentTarget.ownerSVGElement as SVGSVGElement).setPointerCapture?.(e.pointerId); setArrastre({ i, v: lote }); }}
                onDoubleClick={(e) => { e.stopPropagation(); onLote(quitar(lote, i)); }}>
                <circle cx={p.x_m} cy={-p.y_m} r={radio} />
                <text x={p.x_m + radio * 1.4} y={-p.y_m - radio * 1.4} fontSize={fuente * 0.9}>V{i + 1}</text>
              </g>
            ))}
            <text x={(b.x0 + b.x1) / 2} y={-(b.y0 + b.y1) / 2} fontSize={fuente * 1.1} textAnchor="middle" className="rotulo-lote">
              Límite del terreno
            </text>
            <text x={(b.x0 + b.x1) / 2} y={-(b.y0 + b.y1) / 2 + fuente * 1.4} fontSize={fuente} textAnchor="middle" className="cota">
              {area(dibujado).toFixed(2)} {unidad}²
            </text>
          </>
        )}
        {/* Norte y escala gráfica, en la esquina inferior izquierda de la vista */}
        <g className="norte">
          <path d={`M ${v.x + esc * 0.04} ${v.y + v.h - esc * 0.06} l ${esc * 0.012} ${-esc * 0.05} l ${esc * 0.012} ${esc * 0.05} z`} />
          <text x={v.x + esc * 0.052} y={v.y + v.h - esc * 0.015} fontSize={fuente * 0.9} textAnchor="middle">N</text>
          <line x1={v.x + esc * 0.09} y1={v.y + v.h - esc * 0.03} x2={v.x + esc * 0.09 + barra} y2={v.y + v.h - esc * 0.03} />
          <text x={v.x + esc * 0.09 + barra / 2} y={v.y + v.h - esc * 0.012} fontSize={fuente * 0.8} textAnchor="middle">
            {barra} {unidad}
          </text>
        </g>
      </svg>
      {dibujado.length < 3 && (
        <div className="plano-vacio">Elija una forma en la cinta —rectángulo, en L o trapecio— para empezar el lote.</div>
      )}
    </div>
  );
}
