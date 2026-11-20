import hook90 from "../steel/hook90.json";
import hook180 from "../steel/hook180.json";
import SteelDetailView from "../steel/SteelDetailView";
import type { SteelScene } from "../steel/types";
import { post, type Check } from "./client";
import { useState, type Dispatch, type SetStateAction } from "react";
import { SchemaField, blank, type Schema } from "./SchemaForm";
import { associatedBody, check, context, copySupport, download, report, type Context, type Mode, type RecordValue, type Result, type Source } from "./client";
import transferData from "./transfer.json";
import beamData from "./beam.json";
import "./detail.css";
const schemas = { transfer: transferData.schema as Schema, beam: beamData.schema as Schema };
const names: Record<Mode, string> = { transfer: "C3 · Interfaz local", associated: "C3 · Asociación al diseño", beam: "C4 · Sección comercial" };
const message = (error: unknown) => error instanceof Error ? error.message : String(error);
export interface DetailSession {
  mode: Mode; transfer: RecordValue; beam: RecordValue;
  ctx: { source: Source; value: Context } | null; ak: string; ek: string; sk: string;
  done: { mode: Mode; body: object; result: Result; scene?: SteelScene } | null;
}
export function emptySession(): DetailSession { return { mode: "transfer", transfer: blank(schemas.transfer, schemas.transfer) as RecordValue, beam: blank(schemas.beam, schemas.beam) as RecordValue, ctx: null, ak: "", ek: "", sk: "", done: null }; }
export default function DetailChecks({ source, onClose, session, onSessionChange }: { source?: Source; onClose: () => void; session?: DetailSession; onSessionChange?: Dispatch<SetStateAction<DetailSession>> }) {
  const [localSession, setLocalSession] = useState(emptySession);
  const { mode, transfer, beam, ctx, ak, ek, sk, done } = session ?? localSession;
  const update = onSessionChange ?? setLocalSession;
  const setMode = (mode: Mode) => update(s => ({ ...s, mode }));
  const setTransfer = (transfer: RecordValue) => update(s => ({ ...s, transfer }));
  const setBeam = (beam: RecordValue) => update(s => ({ ...s, beam }));
  const setCtx = (ctx: DetailSession["ctx"]) => update(s => ({ ...s, ctx }));
  const setAk = (ak: string) => update(s => ({ ...s, ak }));
  const setEk = (ek: string) => update(s => ({ ...s, ek }));
  const setSk = (sk: string) => update(s => ({ ...s, sk }));
  const setDone = (done: DetailSession["done"]) => update(s => ({ ...s, done }));
  const [busy, setBusy] = useState(false); const [error, setError] = useState<string | null>(null);
  const contextStale = !!ctx && JSON.stringify(ctx.source) !== JSON.stringify(source);
  const alt = ctx?.value.alternatives.find(a => a.key === ak);
  const elem = ctx?.value.elements.find(e => e.key === ek);
  const support = alt?.supports.find(s => s.key === sk && s.element_key === ek);
  const input = mode === "beam" ? beam : transfer;
  const change = mode === "beam" ? setBeam : setTransfer;
  const schema = mode === "beam" ? schemas.beam : schemas.transfer;
  function body(): object {
    if (mode !== "associated") return input;
    if (contextStale) throw new Error("El proyecto calculado cambió. Obtenga de nuevo el contexto del motor.");
    if (!ctx || !alt || !elem || !support) throw new Error("Seleccione alternativa, elemento y apoyo del contexto del motor.");
    return associatedBody(ctx.source, ctx.value, alt, elem, support, transfer);
  }
  async function run() { setBusy(true); setError(null); try { const snapshot = structuredClone(body()); const result = await check(mode, snapshot); setDone({ mode, body: snapshot, result }); } catch (e) { setError(message(e)); } finally { setBusy(false); } }
  async function loadContext() { if (!source) return; setBusy(true); setError(null); try { const snapshot = structuredClone(source); const value = await context(snapshot); setCtx({ source: snapshot, value }); setAk(""); setEk(""); setSk(""); } catch (e) { setError(message(e)); } finally { setBusy(false); } }
  function sample() { change(structuredClone((mode === "beam" ? beamData.example : transferData.example) as RecordValue)); setError(null); }
  const checks = done ? [...(done.result.association_checks ?? []), ...(done.result.checks ?? []), ...(done.result.verification?.checks ?? [])] : [];
  const stale = done && (done.mode !== mode || (() => { try { return JSON.stringify(done.body) !== JSON.stringify(body()); } catch { return true; } })());
  return <main className="detalle-workspace">
    <header className="detalle-heading"><div><div className="k">Foundix · Verificaciones de detalle</div><h1>Transmisión y armado comercial</h1><p>Resultados del motor en SI: m, mm, kN, kN·m y MPa. Alcance parcial; consulte hipótesis y pendientes.</p></div><button onClick={onClose}>Volver al proyecto</button></header>
    <nav className="detalle-tabs" aria-label="Verificaciones de detalle">{(Object.keys(names) as Mode[]).map(m => <button key={m} aria-pressed={mode === m} disabled={busy} onClick={() => { setMode(m); setError(null); }}>{names[m]}</button>)}</nav>
    <div className="note warn">C3 local no demuestra conformidad global de la cimentación. C4 verifica una sección; el diseño completo de la viga sigue pendiente de anclajes, continuidad y otros detalles aplicables. Los datos ausentes nunca se completan como conformes.</div>
    {mode === "associated" && <section className="detalle-association"><h2>Vincular con el cálculo del proyecto</h2><p>Se usa la petición calculada del proyecto. Los cambios posteriores del formulario no se incorporan.</p><button disabled={busy || !source} onClick={loadContext}>Obtener contexto del motor</button>{!source && <p>Calcule una cimentación para habilitar su asociación. La viga auxiliar no proporciona contexto de cimentación.</p>}
      {contextStale && <p role="status" className="note warn">El proyecto calculado cambió. Obtenga de nuevo el contexto antes de asociar.</p>}
      {ctx && <><p className="detalle-key">{ctx.value.calculation_key}</p><div className="detalle-grid">
        <label>Alternativa<select aria-label="Alternativa del detalle" value={ak} disabled={busy} onChange={e => { setAk(e.target.value); setSk(""); }}><option value="">Seleccione…</option>{ctx.value.alternatives.map(a => <option key={a.key} value={a.key}>{a.display_id} · {a.status}</option>)}</select></label>
        <label>Elemento<select aria-label="Elemento del detalle" value={ek} disabled={busy} onChange={e => { setEk(e.target.value); setSk(""); }}><option value="">Seleccione…</option>{ctx.value.elements.map(e => <option key={e.key} value={e.key}>{e.label} · {e.element_type}</option>)}</select></label>
        <label>Apoyo receptor<select aria-label="Apoyo del detalle" value={sk} disabled={busy} onChange={e => setSk(e.target.value)}><option value="">Seleccione…</option>{alt?.supports.filter(s => s.element_key === ek).map(s => <option key={s.key} value={s.key}>{s.role} · {s.support_x_m} × {s.support_y_m} × {s.support_depth_m} m</option>)}</select></label>
      </div><button disabled={busy || !alt || !elem || !support} onClick={() => setTransfer(copySupport(transfer, ctx.value, alt!, elem!, support!))}>Copiar geometría y acciones del apoyo</button><p className="hint">La copia conserva altura disponible, recubrimiento, materiales del elemento, barras y anclajes. Revise los campos todavía sin declarar.</p>{ctx.value.limitations.map(x => <p className="hint" key={x}>{x}</p>)}</>}
    </section>}
    <section className="detalle-editor"><h2>{names[mode]} · Datos declarados</h2><div className="detalle-actions"><button disabled={busy} onClick={sample}>Usar ejemplo sintético</button>{mode === "transfer" && <>{([hook90,hook180]).map((example,i) => <button key={i} disabled={busy} onClick={() => { setTransfer(structuredClone(example) as RecordValue); setError(null); }}>Ejemplo sintético · gancho {i === 0 ? "90°" : "180°"}</button>)}</>}<button disabled={busy} onClick={() => download(`Foundix-detalle-${mode}.json`, { format: "CIMA-detalle-1", mode, input })}>Guardar datos de detalle</button><label className="detalle-import">Abrir datos de detalle<input type="file" accept=".json" disabled={busy} onChange={async e => { const file = e.target.files?.[0]; if (!file) return; try { const value = JSON.parse(await file.text()); if (value.format !== "CIMA-detalle-1" || !["transfer", "associated", "beam"].includes(value.mode) || !value.input || typeof value.input !== "object" || Array.isArray(value.input)) throw new Error("Archivo de detalle no reconocido."); setCtx(null); setAk(""); setEk(""); setSk(""); setMode(value.mode); (value.mode === "beam" ? setBeam : setTransfer)(value.input); setError(null); } catch (err) { setError(message(err)); } e.target.value = ""; }} /></label></div><p className="hint">El ejemplo contiene datos de prueba; no representa su obra. El archivo guarda únicamente entradas locales; la asociación debe seleccionarse de nuevo desde el proyecto calculado.</p>
      <fieldset disabled={busy}><SchemaField name={mode === "beam" ? "beam" : "transfer"} schema={schema} root={schema} value={input} onChange={v => change(v as RecordValue)} /></fieldset>
      <button className="primary" disabled={busy} onClick={run}>{busy ? "Consultando motor…" : "Verificar detalle"}</button>{error && <div className="note fail" role="alert">{error}</div>}
    </section>
    {done && <section className="detalle-result" aria-label="Resultado del detalle"><h2>Resultado: {done.result.status_label}</h2><p>Estado del motor: <strong>{done.result.overall_status}</strong> · {names[done.mode]}</p>{stale && <div role="status" className="note warn">Los datos cambiaron después de esta verificación. El resultado y su memoria conservan la petición calculada.</div>}<div className="detalle-actions"><button disabled={busy} onClick={async () => { setBusy(true); setError(null); try { await report(done.mode, done.body); } catch (e) { setError(message(e)); } finally { setBusy(false); } }}>Memoria del detalle calculado</button><button onClick={() => download("Foundix-resultado-detalle.json", done)}>Descargar resultado y petición calculada</button></div>
      <button disabled={busy} onClick={async () => { setBusy(true); setError(null); try { const routes = { transfer: "/api/column-transfer/scene", associated: "/api/column-transfer/associated/scene", beam: "/api/beam-layout/scene" }; const scene = await post<SteelScene>(routes[done.mode],done.body); setDone({ ...done, scene }); } catch(e) { setError(message(e)); } finally { setBusy(false); } }}>Ver disposición y anclajes</button>
      {done.scene && <><button disabled={busy} onClick={async () => { setBusy(true);setError(null);try { await report(done.mode,done.body,true); } catch(e) {setError(message(e));} finally {setBusy(false);} }}>Memoria gráfica del acero</button><SteelDetailView scene={done.scene} /></>}
      <ResumenNoVerificado checks={checks} faltantes={done.result.missing_data ?? []} />
      <div className="detalle-table"><table><thead><tr><th>Mecanismo / combinación</th><th>Estado</th><th>Demanda</th><th>Capacidad</th><th>Detalle del motor</th></tr></thead><tbody>{checks.map(c => <tr key={`${c.scope}:${c.id}`}><td>{c.mechanism}<br />{c.combination ?? "Sin combinación"}<br /><code>{c.scope}:{c.id}</code></td><td>{c.status}<br />{c.open_tbd}</td><td>{c.demand ?? "—"} {c.demand === null ? "" : c.unit}</td><td>{c.capacity ?? "—"} {c.capacity === null ? "" : c.unit}</td><td><details><summary>{c.message || "Ver cálculo e hipótesis"}</summary><p>{c.equation_symbolic}</p><p>{c.equation_substituted}</p><p>{c.code_reference}</p>{c.hypotheses.map((x, i) => <p key={i}>{x}</p>)}{c.missing_data.map(x => <p key={x}>Falta: {x}</p>)}</details></td></tr>)}</tbody></table></div>
      {[...done.result.limitations, ...(done.result.verification?.limitations ?? []), ...(done.result.missing_data ?? [])].map((x, i) => <p key={i} className="hint">{x}</p>)}
      {done.result.provenance !== undefined && <details><summary>Procedencia de la asociación</summary><pre>{JSON.stringify(done.result.provenance, null, 2)}</pre></details>}<details><summary>Traza completa del motor (SI)</summary><pre>{JSON.stringify(done.result.trace, null, 2)}</pre></details>
    </section>}
  </main>;
}

/**
 * Resumen de los NO VERIFICADO del detalle (2026-10-24, A9). Los datos que faltan ya los entrega
 * el motor en `missing_data` de cada verificación, pero quedaban dentro de un desplegable. Aquí
 * se juntan arriba; lo que no depende de un dato se dice aparte. No cambia ningún estado.
 */
function ResumenNoVerificado({ checks, faltantes }: { checks: Check[]; faltantes: string[] }) {
  const datos = [...new Set([...faltantes, ...checks.flatMap((c) => c.missing_data)])];
  const sinDato = checks.filter((c) => c.status === "NO VERIFICADO" && c.missing_data.length === 0);
  if (datos.length === 0 && sinDato.length === 0) return null;
  return (
    <div className="note nv" role="region" aria-label="Pendientes NO VERIFICADO del detalle">
      <strong>Por qué hay NO VERIFICADO y cómo se resuelve</strong>
      {datos.length > 0 && (
        <p>
          Faltan datos (declárelos en el formulario y vuelva a verificar):{" "}
          {datos.map((d, i) => <span key={d}>{i > 0 && ", "}<code>{d}</code></span>)}.
        </p>
      )}
      {sinDato.length > 0 && (
        <p>
          {sinDato.length} verificación(es) NO VERIFICADA(s) no dependen de un dato: son mecanismos
          que el programa todavía no tiene implementados ({[...new Set(sinDato.map((c) => c.open_tbd).filter(Boolean))].join(", ") || "alcance pendiente"}).
        </p>
      )}
    </div>
  );
}
