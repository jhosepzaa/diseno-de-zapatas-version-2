import { useMemo, useState } from "react";
import type { CheckStatus, TraceEntry } from "../lib/api";
import { EquationBlock, traceKey } from "./TraceView";

/**
 * EXPLORADOR DE TRAZA. Navega la `CalculationTrace` que entrega el motor: buscar, filtrar
 * por estado, por ámbito (`scope`) y por pendiente abierto, y agrupar por norma o por
 * ámbito. Cada bloque es el mismo `EquationBlock` de la memoria.
 *
 * No reordena la lógica del motor ni recalcula nada: filtra y agrupa entradas ya
 * resueltas. El orden dentro de cada grupo es el de la traza.
 */

const ESTADOS: CheckStatus[] = ["FAIL", "NO VERIFICADO", "WARNING", "INFO", "PASS"];

const NOMBRE_SCOPE: Record<string, string> = {
  sistema: "Sistema",
  zap_ext: "Zapata exterior",
  zap_int: "Zapata interior",
  viga: "Viga",
};

type Agrupar = "norma" | "ambito" | "orden";

export interface FuenteTraza {
  /** De qué resultado es esta traza, dicho como lo dice el contrato. */
  titulo: string;
  entradas: TraceEntry[];
}

interface Props {
  fuente: FuenteTraza | null;
  /** Por qué no hay traza que mostrar, cuando no la hay. */
  sinTraza: string;
}

export default function ExploradorTraza(props: Props) {
  // Los filtros pertenecen a la fuente visible. Un TBD de la conectada no debe
  // ocultar la traza de otra tipología donde ese filtro ni siquiera se ofrece.
  return <ContenidoTraza key={props.fuente?.titulo ?? "sin-traza"} {...props} />;
}

function ContenidoTraza({
  fuente,
  sinTraza,
}: Props) {
  const [q, setQ] = useState("");
  const [estados, setEstados] = useState<Set<string>>(new Set());
  const [scope, setScope] = useState<string>("");
  const [soloTbd, setSoloTbd] = useState(false);
  const [agrupar, setAgrupar] = useState<Agrupar>("norma");
  const [todoAbierto, setTodoAbierto] = useState<boolean | null>(null);

  const entradas = useMemo(() => fuente?.entradas ?? [], [fuente]);
  const scopes = useMemo(
    () => [...new Set(entradas.map((e) => e.scope).filter((s): s is string => !!s))],
    [entradas],
  );
  const cuenta = useMemo(() => {
    const c: Record<string, number> = {};
    for (const e of entradas) c[e.status] = (c[e.status] ?? 0) + 1;
    return c;
  }, [entradas]);
  const conTbd = entradas.filter((e) => e.open_tbd).length;
  const nvSinTbd = entradas.filter((e) => e.status === "NO VERIFICADO" && !e.open_tbd).length;

  const filtradas = useMemo(() => {
    const t = q.trim().toLowerCase();
    return entradas.filter((e) => {
      if (estados.size && !estados.has(e.status)) return false;
      if (scope && e.scope !== scope) return false;
      if (soloTbd && !e.open_tbd) return false;
      if (!t) return true;
      return [e.id, e.description, e.code_name, e.code_reference, e.equation_symbolic, e.governing_combo ?? "", e.open_tbd ?? ""]
        .join(" ")
        .toLowerCase()
        .includes(t);
    });
  }, [entradas, q, estados, scope, soloTbd]);

  const grupos = useMemo(() => {
    if (agrupar === "orden") return [{ titulo: "Orden de la traza", items: filtradas }];
    const m = new Map<string, TraceEntry[]>();
    for (const e of filtradas) {
      const k = agrupar === "norma"
        ? (e.code_name ? `${e.code_name}` : "Sin norma citada")
        : (e.scope ? NOMBRE_SCOPE[e.scope] ?? e.scope : "Sin ámbito");
      m.set(k, [...(m.get(k) ?? []), e]);
    }
    return [...m.entries()].map(([titulo, items]) => ({ titulo, items }));
  }, [filtradas, agrupar]);

  if (!fuente || entradas.length === 0) {
    return (
      <div className="vacio">
        <p><b>Sin traza que explorar.</b></p>
        <p className="apagado">{sinTraza}</p>
      </div>
    );
  }

  const alternar = (s: string) =>
    setEstados((prev) => {
      const n = new Set(prev);
      if (n.has(s)) n.delete(s); else n.add(s);
      return n;
    });

  return (
    <div className="explorador">
      <div className="exp-cab">
        <div>
          <div className="k">Traza de cálculo</div>
          <b>{fuente.titulo}</b>
          <span className="apagado"> · {entradas.length} entradas · valores en SI</span>
        </div>
        <div className="exp-herr">
          <input
            className="exp-buscar"
            type="search"
            placeholder="Buscar id, descripción, artículo, ecuación…"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            aria-label="Buscar en la traza"
          />
          <div className="seg sm" aria-label="Agrupar">
            {(["norma", "ambito", "orden"] as Agrupar[]).map((a) => (
              <button key={a} className={agrupar === a ? "on" : ""} onClick={() => setAgrupar(a)}>
                {a === "norma" ? "Por norma" : a === "ambito" ? "Por ámbito" : "Orden"}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="exp-filtros">
        {ESTADOS.filter((s) => cuenta[s]).map((s) => (
          <button
            key={s}
            className={`filtro-est badge ${s} ${estados.has(s) ? "activo" : ""}`}
            aria-pressed={estados.has(s)}
            onClick={() => alternar(s)}
          >
            {s} <b>{cuenta[s]}</b>
          </button>
        ))}
        {scopes.length > 0 && (
          <select value={scope} onChange={(e) => setScope(e.target.value)} aria-label="Ámbito">
            <option value="">Todos los ámbitos</option>
            {scopes.map((s) => <option key={s} value={s}>{NOMBRE_SCOPE[s] ?? s}</option>)}
          </select>
        )}
        {conTbd > 0 && (
          <label className="checkbox inline">
            <input type="checkbox" checked={soloTbd} onChange={(e) => setSoloTbd(e.target.checked)} />
            Solo con pendiente abierto ({conTbd})
          </label>
        )}
        <span className="exp-sp" />
        <button className="cima-btn ghost" onClick={() => setTodoAbierto(true)}>Desplegar todo</button>
        <button className="cima-btn ghost" onClick={() => setTodoAbierto(false)}>Plegar todo</button>
      </div>

      {(conTbd > 0 || nvSinTbd > 0) && (
        <div className="hint">
          Una entrada NO VERIFICADO <b>con</b> código <code>TBD-…</code> identifica un pendiente documentado.
          Su descripción indica qué falta declarar, evaluar o implementar. Las entradas <b>sin</b>{" "}
          código también explican la causa de su estado
          {nvSinTbd > 0 && <> ({nvSinTbd} en esta traza)</>}.
        </div>
      )}

      {filtradas.length === 0 && <p className="apagado">Ninguna entrada coincide con los filtros.</p>}

      {grupos.map((g) => (
        <section key={g.titulo} className="exp-grupo">
          <h3>{g.titulo} <span className="apagado">({g.items.length})</span></h3>
          {g.items.map((e) => (
            <EquationBlock
              key={`${traceKey(e)}-${todoAbierto}`}
              entry={e}
              defaultOpen={todoAbierto ?? e.status !== "PASS"}
            />
          ))}
        </section>
      ))}
    </div>
  );
}
