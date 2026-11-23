import { useEffect, useState } from "react";
import { verificarElementos, type ReferenceData, type VerificacionElemento } from "../lib/api";
import {
  NOMBRE_TIPO, TIPOS_CARGA, alasEnL, carga, casosFaltantes, completarConCero, conCarga, duplicar,
  ejesAutomaticos, enCero, medidasL, nuevoElemento, poligonos, rotar90, sinCargas, textoSeccion,
  type ElementoPlanta, type SeccionPorDefecto, type TipoCarga, type TipoElemento,
} from "../lib/elementos";
import { ajustar, limites } from "../lib/lote";
import type { BorradorPlanta } from "../lib/proyectoPlanta";
import EtabsPanel from "./EtabsPanel";
import TablaCargasPanel from "./TablaCargasPanel";
import Plano, { capturarPuntero, useAtajosHistorial } from "./Plano";

/**
 * Pestaña 02 · Columnas y Placas (fase 5 de docs/plan_integracion_interfaz_cima.md).
 *
 * Edita los `elementos` del proyecto en planta: columnas, placas y placas en L, con su sección,
 * su posición y giro, y sus cargas por tipo CM, CV, SX y SY. Las combinaciones las forma el
 * motor cuando se diseña (`combination_set = "E060_E030"`); aquí no se suma ni se combina nada.
 *
 * Qué NO hace, por decisión:
 * - no verifica si un elemento sale del lote o se superpone a otro: lo hace la planta
 *   (`verificarElementos`), y mientras la ruta no exista la pestaña lo dice;
 * - no calcula el área tributaria (DI-8: queda como geometría informativa para después);
 * - no diseña placas: se dibujan y se leen sus cargas, pero están fuera de alcance (DI-3);
 * - no lee ETABS: es la fase 6.
 */

type Modo = "seleccionar" | TipoElemento;
const SNAP_M = 0.05;
const CAMPOS: { clave: "P_kN" | "Mx_kNm" | "My_kNm" | "Hx_kN" | "Hy_kN"; rotulo: string; mag: "force" | "moment" }[] = [
  { clave: "P_kN", rotulo: "P", mag: "force" },
  { clave: "Mx_kNm", rotulo: "Mx", mag: "moment" },
  { clave: "My_kNm", rotulo: "My", mag: "moment" },
  { clave: "Hx_kN", rotulo: "Hx", mag: "force" },
  { clave: "Hy_kN", rotulo: "Hy", mag: "force" },
];
const NOMBRE_CARGA: Record<TipoCarga, string> = { CM: "Carga muerta", CV: "Carga viva", SX: "Sismo X", SY: "Sismo Y" };

export default function ColumnasPlacas({
  borrador, onCambio, onDeshacer, onRehacer, puedeDeshacer, puedeRehacer, reference,
}: {
  borrador: BorradorPlanta;
  onCambio: (b: BorradorPlanta) => void;
  onDeshacer: () => void;
  onRehacer: () => void;
  puedeDeshacer: boolean;
  puedeRehacer: boolean;
  reference: ReferenceData | null;
}) {
  const u = borrador.unidades;
  const elementos = borrador.elementos;
  const lote = borrador.terreno.lote;
  const aMetro = reference?.units.length?.find((o) => o.value === u.length)?.to_si ?? 1;
  const paso = SNAP_M / aMetro;

  const [modo, setModo] = useState<Modo>("seleccionar");
  const [sel, setSel] = useState<string | null>(null);
  const [def, setDef] = useState<SeccionPorDefecto>({ col_b: 0.4 / aMetro, col_h: 0.4 / aMetro, placa_L: 1.5 / aMetro, placa_t: 0.25 / aMetro });
  const [capas, setCapas] = useState({ ejes: true, cotas: true, cargas: true });
  const [etabs, setEtabs] = useState(false);
  const [tabla, setTabla] = useState(false);
  const [cursor, setCursor] = useState<{ x: number; y: number } | null>(null);
  const [arrastre, setArrastre] = useState<{ id: string; dx: number; dy: number; x: number; y: number } | null>(null);
  const [verif, setVerif] = useState<VerificacionElemento[] | null | "sin-ruta">(null);

  const cambiarElementos = (nuevos: ElementoPlanta[]) => onCambio({ ...borrador, elementos: nuevos });
  const cambiar = (e: ElementoPlanta) => cambiarElementos(elementos.map((x) => (x.id === sel ? e : x)));
  const elegido = elementos.find((e) => e.id === sel) ?? null;

  // La verificación de lote y superposición la hace la planta.
  useEffect(() => {
    // Si la planta respondió que la ruta no existe, no se insiste en cada edición.
    if (verif === "sin-ruta") return;
    let vivo = true;
    const id = window.setTimeout(() => {
      verificarElementos({ lote: lote.length >= 3 ? lote : null, elementos, unidades: u })
        .then((r) => { if (vivo) setVerif(r ?? "sin-ruta"); })
        .catch(() => { if (vivo) setVerif(null); });
    }, 300);
    return () => { vivo = false; window.clearTimeout(id); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [elementos, lote, u]);
  const verifDe = (id: string) => (Array.isArray(verif) ? verif.find((v) => v.id === id) : undefined);

  const quitarSel = () => { if (sel) { cambiarElementos(elementos.filter((e) => e.id !== sel)); setSel(null); } };
  const duplicarSel = () => {
    if (!elegido) return;
    const copia = duplicar(elegido, elementos, 1 / aMetro);
    cambiarElementos([...elementos, copia]);
    setSel(copia.id);
  };
  const rotarSel = () => { if (elegido) cambiar(rotar90(elegido)); };

  useAtajosHistorial(onDeshacer, onRehacer);
  useEffect(() => {
    const tecla = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement | null;
      if (el && (el.tagName === "INPUT" || el.tagName === "SELECT" || el.tagName === "TEXTAREA")) return;
      const k = e.key.toLowerCase();
      if ((e.ctrlKey || e.metaKey) && k === "d") { e.preventDefault(); duplicarSel(); return; }
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      if (k === "v" || k === "escape") setModo("seleccionar");
      else if (k === "c") setModo("columna");
      else if (k === "p") setModo("placa");
      else if (k === "l") setModo("placa_L");
      else if (k === "r") rotarSel();
      else if (k === "delete" || k === "supr") quitarSel();
    };
    window.addEventListener("keydown", tecla);
    return () => window.removeEventListener("keydown", tecla);
  });

  const nSinCargas = elementos.filter(sinCargas).length;
  const faltan = casosFaltantes(elementos);
  const nIncompletas = Object.keys(faltan).length;
  const [completadas, setCompletadas] = useState<string | null>(null);
  const completar = () => {
    setCompletadas(Object.entries(faltan).map(([id, f]) => `${id} (${f.join(", ")})`).join(", "));
    cambiarElementos(completarConCero(elementos));
  };
  const ejes = ejesAutomaticos(elementos, paso * 2);
  const puntosEncuadre = [...lote, ...elementos.map((e) => ({ x_m: e.x_m, y_m: e.y_m }))];

  return (
    <>
      <div className="cima-cinta" role="toolbar" aria-label="Herramientas de Columnas y Placas">
        <div className="cinta-grupo">
          <div className="cinta-fila">
            {(["columna", "placa", "placa_L"] as TipoElemento[]).map((t) => (
              <button key={t} className={`cima-btn ${modo === t ? "datos on" : ""}`} aria-pressed={modo === t}
                title={`Insertar ${NOMBRE_TIPO[t].toLowerCase()}: pulse sobre la planta (${t === "columna" ? "C" : t === "placa" ? "P" : "L"})`}
                onClick={() => setModo(modo === t ? "seleccionar" : t)}>
                {NOMBRE_TIPO[t]}
              </button>
            ))}
          </div>
          <span className="cinta-rotulo">Insertar</span>
        </div>
        <div className="cinta-grupo">
          <div className="cinta-fila">
            <button className={`cima-btn ${modo === "seleccionar" ? "datos on" : ""}`} aria-pressed={modo === "seleccionar"}
              title="Seleccionar y mover (V)" onClick={() => setModo("seleccionar")}>Seleccionar</button>
            <button className="cima-btn ghost" disabled={!elegido} onClick={rotarSel} title="Rotar 90° (R)">Rotar 90°</button>
            <button className="cima-btn ghost" disabled={!elegido} onClick={duplicarSel} title="Duplicar (Ctrl+D)">Duplicar</button>
            <button className="cima-btn ghost" disabled={!elegido} onClick={quitarSel} title="Eliminar (Supr)">Eliminar</button>
          </div>
          <span className="cinta-rotulo">Editar</span>
        </div>
        <div className="cinta-grupo">
          <div className="cinta-fila">
            {([["col_b", "Col. b"], ["col_h", "Col. h"], ["placa_L", "Placa L"], ["placa_t", "Placa t"]] as const).map(([k, r]) => (
              <label key={k} className="cinta-num">{r}
                <input type="number" step={paso} min={0} value={def[k]} aria-label={`${r} (${u.length})`}
                  onChange={(e) => { const v = Number(e.target.value); if (v > 0) setDef({ ...def, [k]: v }); }} />
              </label>
            ))}
          </div>
          <span className="cinta-rotulo">Sección de los nuevos ({u.length})</span>
        </div>
        <div className="cinta-grupo">
          <div className="cinta-fila">
            {(["ejes", "cotas", "cargas"] as const).map((c) => (
              <label key={c} className="cinta-check">
                <input type="checkbox" checked={capas[c]} onChange={(e) => setCapas({ ...capas, [c]: e.target.checked })} />
                {c === "ejes" ? "Ejes" : c === "cotas" ? "Cotas" : "Cargas"}
              </label>
            ))}
          </div>
          <span className="cinta-rotulo">Capas</span>
        </div>
        <div className="cinta-grupo empuja">
          <div className="cinta-fila">
            <button className="cima-btn ghost" onClick={onDeshacer} disabled={!puedeDeshacer} title="Deshacer (Ctrl+Z)">Deshacer</button>
            <button className="cima-btn ghost" onClick={onRehacer} disabled={!puedeRehacer} title="Rehacer (Ctrl+Y)">Rehacer</button>
          </div>
          <span className="cinta-rotulo">Historial</span>
        </div>
      </div>

      <section className="terreno" aria-label="Columnas y Placas">
        <aside className="terreno-lateral" aria-label="Contenido seleccionado">
          <span className="cinta-rotulo">Contenido seleccionado</span>
          {etabs ? (
            <EtabsPanel borrador={borrador} onCambio={onCambio} onCerrar={() => setEtabs(false)} />
          ) : tabla ? (
            <TablaCargasPanel borrador={borrador} onCambio={onCambio} onCerrar={() => setTabla(false)} />
          ) : elegido ? (
            <PanelElemento e={elegido} u={u} paso={paso} verif={verifDe(elegido.id)} faltan={faltan[elegido.id]}
              ids={elementos.map((x) => x.id)}
              onCambio={(e) => { cambiar(e); if (e.id !== sel) setSel(e.id); }}
              onVolver={() => setSel(null)} onRotar={rotarSel} onDuplicar={duplicarSel} onEliminar={quitarSel} />
          ) : (
            <ListaElementos elementos={elementos} u={u} verifDe={verifDe} sinRuta={verif === "sin-ruta"}
              faltan={faltan} completadas={completadas} onCompletar={completar}
              onElegir={(id) => { setSel(id); setModo("seleccionar"); }} />
          )}
          {!etabs && !tabla && (
            <button className="cima-btn" onClick={() => { setEtabs(true); setSel(null); }}>
              Extraer de ETABS 22
            </button>
          )}
          {!etabs && !tabla && elementos.length > 0 && (
            <button className="cima-btn ghost" onClick={() => { setTabla(true); setSel(null); }}>
              Importar tabla de cargas
            </button>
          )}
        </aside>

        <Plano encuadre={puntosEncuadre} aMetro={aMetro} unidad={u.length}
          titulo="Vista en planta" subtitulo={`${elementos.length} elementos · ejes automáticos`}
          ariaLabel={`Planta con ${elementos.length} elementos`}
          vacio={elementos.length === 0 ? "Elija Columna, Placa o Placa en L en la cinta y pulse sobre la planta para insertar." : null}
          onMover={(p) => {
            const x = ajustar(p.x, paso), y = ajustar(p.y, paso);
            setCursor({ x, y });
            if (arrastre) setArrastre({ ...arrastre, x: ajustar(p.x - arrastre.dx, paso), y: ajustar(p.y - arrastre.dy, paso) });
          }}
          onSoltar={() => {
            if (!arrastre) return;
            const e = elementos.find((x) => x.id === arrastre.id);
            // Un clic sin mover no es un paso del historial.
            if (e && (e.x_m !== arrastre.x || e.y_m !== arrastre.y)) {
              cambiarElementos(elementos.map((x) => (x.id === arrastre.id ? { ...x, x_m: arrastre.x, y_m: arrastre.y } : x)));
            }
            setArrastre(null);
          }}
          onSalir={() => setCursor(null)}
          onFondo={(p) => {
            if (modo === "seleccionar") { setSel(null); return false; }
            const nuevo = nuevoElemento(modo, ajustar(p.x, paso), ajustar(p.y, paso), def, elementos);
            cambiarElementos([...elementos, nuevo]);
            setSel(nuevo.id);
            return true;
          }}>
          {({ fuente, radio }) => {
            const b = limites(puntosEncuadre.length ? puntosEncuadre : [{ x_m: 0, y_m: 0 }]);
            const margen = fuente * 3;
            return (
              <>
                {lote.length >= 3 && <polygon className="lote fondo" points={lote.map((q) => `${q.x_m},${-q.y_m}`).join(" ")} />}
                {capas.ejes && ejes.x.map((a) => (
                  <g key={`ex${a.rotulo}`} className="eje">
                    <line x1={a.pos} y1={-(b.y1 + margen * 0.5)} x2={a.pos} y2={-(b.y0 - margen)} />
                    <circle cx={a.pos} cy={-(b.y0 - margen)} r={fuente * 0.8} />
                    <text x={a.pos} y={-(b.y0 - margen) + fuente * 0.35} fontSize={fuente} textAnchor="middle">{a.rotulo}</text>
                  </g>
                ))}
                {capas.ejes && ejes.y.map((a) => (
                  <g key={`ey${a.rotulo}`} className="eje">
                    <line x1={b.x0 - margen} y1={-a.pos} x2={b.x1 + margen * 0.5} y2={-a.pos} />
                    <circle cx={b.x0 - margen} cy={-a.pos} r={fuente * 0.8} />
                    <text x={b.x0 - margen} y={-a.pos + fuente * 0.35} fontSize={fuente} textAnchor="middle">{a.rotulo}</text>
                  </g>
                ))}
                {capas.cotas && ejes.x.slice(1).map((a, i) => (
                  <text key={`cx${i}`} className="cota" fontSize={fuente * 0.8} textAnchor="middle"
                    x={(a.pos + ejes.x[i].pos) / 2} y={-(b.y0 - margen) - fuente * 0.6}>
                    {(a.pos - ejes.x[i].pos).toFixed(2)}
                  </text>
                ))}
                {capas.cotas && ejes.y.slice(1).map((a, i) => (
                  <text key={`cy${i}`} className="cota" fontSize={fuente * 0.8} textAnchor="middle"
                    transform={`rotate(-90 ${b.x0 - margen + fuente * 1.6} ${-(a.pos + ejes.y[i].pos) / 2})`}
                    x={b.x0 - margen + fuente * 1.6} y={-(a.pos + ejes.y[i].pos) / 2}>
                    {(a.pos - ejes.y[i].pos).toFixed(2)}
                  </text>
                ))}
                {elementos.map((e0) => {
                  const e = arrastre?.id === e0.id ? { ...e0, x_m: arrastre.x, y_m: arrastre.y } : e0;
                  const v = verifDe(e.id);
                  const mal = v ? v.dentro_del_lote === false || v.superpuesto_con.length > 0 : false;
                  const cm = carga(e, "CM");
                  return (
                    <g key={e.id} role="button" aria-label={`${NOMBRE_TIPO[e.tipo]} ${e.id}`}
                      className={`elemento ${e.tipo} ${sel === e.id ? "sel" : ""} ${mal ? "mal" : ""}`}
                      onPointerDown={(ev) => {
                        if (modo !== "seleccionar") return;
                        ev.stopPropagation();
                        setSel(e.id);
                        if (!capturarPuntero(ev.currentTarget.ownerSVGElement, ev.pointerId)) return;
                        const m = (ev.currentTarget.ownerSVGElement as SVGSVGElement).getScreenCTM();
                        const p = m ? new DOMPoint(ev.clientX, ev.clientY).matrixTransform(m.inverse()) : { x: e.x_m, y: -e.y_m };
                        setArrastre({ id: e.id, dx: p.x - e.x_m, dy: -p.y - e.y_m, x: e.x_m, y: e.y_m });
                      }}>
                      {e.tipo === "apoyo_sin_seccion" && <circle cx={e.x_m} cy={-e.y_m} r={radio} />}
                      {poligonos(e).map((poli, i) => (
                        <polygon key={i} points={poli.map((q) => `${q.x_m},${-q.y_m}`).join(" ")} />
                      ))}
                      <text x={e.x_m + radio * 2} y={-e.y_m - radio * 2} fontSize={fuente * 0.95} className="rot-elemento">{e.id}</text>
                      {capas.cargas && (
                        <text x={e.x_m + radio * 2} y={-e.y_m - radio * 2 + fuente} fontSize={fuente * 0.75}
                          className={sinCargas(e) ? "aviso-plano" : "cota"}>
                          {sinCargas(e) ? "sin cargas" : cm ? `CM P ${cm.P_kN.toFixed(1)} ${u.force}` : "con cargas"}
                        </text>
                      )}
                    </g>
                  );
                })}
              </>
            );
          }}
        </Plano>
      </section>

      <footer className="cima-estado" aria-label="Barra de estado">
        <span className="acento">COLUMNAS Y PLACAS</span>
        <span>{cursor ? `X ${cursor.x.toFixed(2)} · Y ${cursor.y.toFixed(2)} ${u.length}` : "X — · Y —"}</span>
        <span>SNAP {paso.toFixed(paso < 0.1 ? 2 : 0)} {u.length}</span>
        <span>{elementos.length} elementos</span>
        <span className={nSinCargas ? "aviso" : "bien"}>{nSinCargas ? `${nSinCargas} sin cargas` : "Todos con cargas"}</span>
        {nIncompletas > 0 && <span className="aviso">{nIncompletas} con casos incompletos</span>}
        <span className="derecha">
          {modo === "seleccionar" ? "SELECCIÓN · arrastre para mover · V C P L R · Ctrl+D · Supr" : `INSERTAR ${NOMBRE_TIPO[modo].toUpperCase()} · pulse sobre la planta · Esc termina`}
        </span>
      </footer>
    </>
  );
}

function avisos(e: ElementoPlanta, v: VerificacionElemento | undefined, faltan?: TipoCarga[]): string[] {
  const a: string[] = [];
  if (sinCargas(e)) a.push("sin cargas");
  if (faltan?.length) a.push(`sin ${faltan.join(", ")} (otras columnas los declaran)`);
  if (v?.dentro_del_lote === false) a.push("fuera del terreno");
  if (v && v.superpuesto_con.length) a.push(`se superpone con ${v.superpuesto_con.join(", ")}`);
  if (e.tipo === "placa_L") a.push("fuera de alcance (DI-3)");
  return a;
}

function ListaElementos({ elementos, u, verifDe, sinRuta, faltan, completadas, onCompletar, onElegir }: {
  elementos: ElementoPlanta[]; u: BorradorPlanta["unidades"];
  verifDe: (id: string) => VerificacionElemento | undefined; sinRuta: boolean;
  faltan: Record<string, TipoCarga[]>; completadas: string | null; onCompletar: () => void;
  onElegir: (id: string) => void;
}) {
  const nCol = elementos.filter((e) => e.tipo === "columna").length;
  const nMuros = elementos.filter((e) => e.tipo === 'muro').length;
  const nApoyos = elementos.filter((e) => e.tipo === 'apoyo_sin_seccion').length;
  return (
    <div className="panel">
      <h2>{elementos.length} elementos · {nCol} columnas · {nMuros} muros · {nApoyos} apoyos sin sección · {elementos.length - nCol - nMuros - nApoyos} placas</h2>
      <div className="panel-body">
        {elementos.length === 0 ? (
          <p className="hint">Todavía no hay elementos. Elija Columna, Placa o Placa en L en la cinta y pulse sobre la planta.</p>
        ) : (
          <table className="tabla-vertices tabla-elementos">
            <thead><tr><th>ID</th><th>Sección ({u.length})</th><th>Avisos</th></tr></thead>
            <tbody>
              {elementos.map((e) => {
                const a = avisos(e, verifDe(e.id), faltan[e.id]);
                return (
                  <tr key={e.id} onClick={() => onElegir(e.id)} className="fila-elemento">
                    <td><button className="enlace" onClick={() => onElegir(e.id)}>{e.id}</button></td>
                    <td>{NOMBRE_TIPO[e.tipo]} {textoSeccion(e)}</td>
                    <td className={a.length ? "aviso-lista" : ""}>{a.join(" · ") || "—"}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
        {Object.keys(faltan).length > 0 && (
          <div className="note warn" role="status">
            <p>
              Una cimentación agrupa columnas con los mismos casos de carga. Les faltan casos que otras
              columnas declaran: {Object.entries(faltan).map(([id, f]) => `${id} (${f.join(", ")})`).join(", ")}.
              Escríbalos en cada columna o, si de verdad valen cero, declárelos en cero.
            </p>
            <button className="cima-btn" onClick={onCompletar}>Completar con cero los casos que faltan</button>
          </div>
        )}
        {completadas && Object.keys(faltan).length === 0 && (
          <div className="note pass" role="status">
            Declarados en cero: {completadas}. Quedan como cargas a mano; Deshacer los quita.
          </div>
        )}
        {sinRuta && elementos.length > 0 && (
          <p className="hint">
            Si un elemento queda fuera del terreno o se superpone a otro lo comprueba la planta del
            programa, y esa comprobación todavía no está disponible en esta versión.
          </p>
        )}
      </div>
    </div>
  );
}

function PanelElemento({ e, u, paso, verif, faltan, ids, onCambio, onVolver, onRotar, onDuplicar, onEliminar }: {
  e: ElementoPlanta; u: BorradorPlanta["unidades"]; paso: number; verif: VerificacionElemento | undefined;
  faltan?: TipoCarga[];
  ids: string[];
  onCambio: (e: ElementoPlanta) => void;
  onVolver: () => void; onRotar: () => void; onDuplicar: () => void; onEliminar: () => void;
}) {
  const [id, setId] = useState(e.id);
  useEffect(() => setId(e.id), [e.id]);
  const idRepetido = id !== e.id && ids.includes(id);
  const num = (v: string) => (v === "" ? null : Number(v));
  const L = medidasL(e.seccion);
  const a = avisos(e, verif, faltan);

  return (
    <div className="panel">
      <h2>{NOMBRE_TIPO[e.tipo]} {e.id}</h2>
      <div className="panel-body">
        {a.length > 0 && <div className="note warn" role="status">{a.join(" · ")}</div>}
        {e.tipo === "placa_L" && (
          <p className="hint">
            Las placas se dibujan y se leen sus cargas, pero su cimentación está fuera del alcance del
            programa (DI-3): no se diseñan.
          </p>
        )}
        <div className="field">
          <label htmlFor="el-id">Identificador</label>
          <input id="el-id" value={id} onChange={(ev) => setId(ev.target.value)}
            onBlur={() => { if (id && !idRepetido) onCambio({ ...e, id }); else setId(e.id); }} />
          {idRepetido && <div className="hint">Ya existe un elemento {id}.</div>}
        </div>

        <h4>Sección ({u.length})</h4>
        {e.tipo === "apoyo_sin_seccion" ? <p className="hint">Carga sin sección: solo se admite en una combinada; no tiene punzonamiento ni barra que anclar.</p> : e.seccion.forma === "L" && L ? (
          <div className="grid2">
            <Campo id="el-L" rotulo="Lado de cada ala" valor={L.L} paso={paso}
              onCambio={(v) => v && v > L.t && onCambio({ ...e, seccion: { ...e.seccion, alas: alasEnL(v, L.t) } })} />
            <Campo id="el-t" rotulo="Espesor" valor={L.t} paso={paso}
              onCambio={(v) => v && v < L.L && onCambio({ ...e, seccion: { ...e.seccion, alas: alasEnL(L.L, v) } })} />
          </div>
        ) : (
          <div className="grid2">
            <Campo id="el-b" rotulo="b (X local)" valor={e.seccion.bx_m} paso={paso}
              onCambio={(v) => v && v > 0 && onCambio({ ...e, seccion: { ...e.seccion, bx_m: v, forma: e.tipo === "columna" && v === e.seccion.by_m ? "cuadrada" : "rectangular" } })} />
            <Campo id="el-h" rotulo="h (Y local)" valor={e.seccion.by_m} paso={paso}
              onCambio={(v) => v && v > 0 && onCambio({ ...e, seccion: { ...e.seccion, by_m: v, forma: e.tipo === "columna" && v === e.seccion.bx_m ? "cuadrada" : "rectangular" } })} />
          </div>
        )}

        {e.tipo === "muro" && <label><input type="checkbox" checked={e.confinado === true} onChange={ev => onCambio({ ...e, confinado: ev.target.checked })} />Confirmo que este paño es de albañilería confinada</label>}
        <h4>Ubicación</h4>
        <div className="grid3">
          <Campo id="el-x" rotulo={`X (${u.length})`} valor={e.x_m} paso={paso} onCambio={(v) => v != null && onCambio({ ...e, x_m: v })} />
          <Campo id="el-y" rotulo={`Y (${u.length})`} valor={e.y_m} paso={paso} onCambio={(v) => v != null && onCambio({ ...e, y_m: v })} />
          <Campo id="el-th" rotulo="θ (°)" valor={e.theta_deg} paso={1} onCambio={(v) => v != null && onCambio({ ...e, theta_deg: ((v % 360) + 360) % 360 })} />
        </div>

        <h4>Cargas sin factorizar</h4>
        <div className="tabla-cargas-scroll">
          <table className="tabla-vertices tabla-cargas" aria-label={`Cargas de ${e.id}`}>
            <thead>
              <tr><th>Caso</th>{CAMPOS.map((c) => <th key={c.clave}>{c.rotulo} ({c.mag === "force" ? u.force : u.moment})</th>)}</tr>
            </thead>
            <tbody>
              {TIPOS_CARGA.map((t) => {
                const c = carga(e, t);
                return (
                  <tr key={t}>
                    <td><b>{t}</b><small>{NOMBRE_CARGA[t]}</small>{c && enCero(c) && <small className="en-cero">declarado en cero</small>}</td>
                    {CAMPOS.map((f) => (
                      <td key={f.clave}>
                        <input type="number" value={c ? c[f.clave] : ""} placeholder="0" aria-label={`${f.rotulo} de ${t}`}
                          onChange={(ev) => onCambio(conCarga(e, t, { [f.clave]: num(ev.target.value) ?? 0 }))} />
                      </td>
                    ))}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <p className="hint">
          SX y SY van a nivel de RESISTENCIA. Mx es el momento que desplaza la resultante a lo largo de
          X (E.050 art. 28.1), no el momento alrededor del eje X. Las combinaciones de servicio y
          factorizadas las forma el motor al diseñar.
        </p>

        <div className="cinta-fila">
          <button className="cima-btn ghost" onClick={onVolver}>Volver a la lista</button>
          <button className="cima-btn ghost" onClick={onRotar}>Rotar 90°</button>
          <button className="cima-btn ghost" onClick={onDuplicar}>Duplicar</button>
          <button className="cima-btn ghost" onClick={onEliminar}>Eliminar</button>
        </div>
      </div>
    </div>
  );
}

function Campo({ id, rotulo, valor, paso, onCambio }: {
  id: string; rotulo: string; valor: number | null; paso: number; onCambio: (v: number | null) => void;
}) {
  return (
    <div className="field">
      <label htmlFor={id}>{rotulo}</label>
      <input id={id} type="number" step={paso} value={valor ?? ""}
        onChange={(ev) => onCambio(ev.target.value === "" ? null : Number(ev.target.value))} />
    </div>
  );
}
