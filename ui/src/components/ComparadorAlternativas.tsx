import { useMemo, useState } from "react";
import type {
  CombinedDesignRequest,
  CombinedDesignResponse,
  ConnectedDesignRequest,
  ConnectedDesignResponse,
  DesignRequest,
  DesignResponse,
  Tipologia,
} from "../lib/api";
import type { Formateador } from "../lib/units";

/**
 * COMPARADOR DE ALTERNATIVAS, común a las tres tipologías.
 *
 * Toma las filas que el motor ya entrega —`table` de la aislada, `comparison` de la
 * combinada y de la conectada— y las pone lado a lado. Cada tipología conserva SUS
 * columnas: no se fuerzan a un esquema común, porque una terna conectada no tiene «B y
 * L» y una combinada no tiene «zapata interior».
 *
 * Nada se calcula: ni el estado, ni el rótulo, ni el Pareto, ni el puntaje. El rótulo
 * del vocabulario único solo aparece donde el motor lo manda (`status_label`); donde no
 * lo manda —la aislada— se muestra el `CheckStatus` crudo y se dice por qué.
 */

interface Columna { clave: string; etiqueta: string; }

interface Fila {
  id: string;
  rank: number | null;
  estado: string;
  rotulo: string | null;
  pareto: boolean | null;
  pendientes: string[];
  valores: Record<string, string>;
}

interface Motivo { titulo: string; cuenta: number; detalle?: string; refs?: string[]; }

interface Vista {
  columnas: Columna[];
  filas: Fila[];
  recuento: { etiqueta: string; valor: number | string | undefined | null }[];
  motivos: Motivo[];
  motivosTitulo: string;
  notas: { titulo: string; texto: string }[];
  hipotesis: { etiqueta: string; valor: string }[];
  sinRotulo?: string;
}

const CLASE: Record<string, string> = {
  PASS: "ok", INFO: "ok", CONFORME: "ok",
  WARNING: "warn", "ACEPTADA CON OBSERVACIONES": "warn",
  "NO VERIFICADO": "nv", "NO VERIFICADA": "nv",
  FAIL: "bad", RECHAZADA: "bad",
};

const decl = (v: string | null | undefined) => (v ? v : "sin declarar");

function vistaAislada(d: DesignResponse, req: DesignRequest, f: Formateador): Vista {
  const L = (m: number) => f.texto(m, "length", 2);
  return {
    columnas: [
      { clave: "B", etiqueta: `B (${f.unidad("length")})` },
      { clave: "L", etiqueta: `L (${f.unidad("length")})` },
      { clave: "h", etiqueta: `h (${f.unidad("length")})` },
      { clave: "d", etiqueta: `d (${f.unidad("length")})` },
      { clave: "ax", etiqueta: "Acero X" },
      { clave: "ay", etiqueta: "Acero Y" },
      { clave: "q", etiqueta: `q máx (${f.unidad("pressure")})` },
      { clave: "vc", etiqueta: "Concreto (m³)" },
      { clave: "ms", etiqueta: "Acero (kg)" },
      { clave: "dm", etiqueta: `Dim. máx. (${f.unidad("length")})` },
      { clave: "cx", etiqueta: "Complejidad" },
      { clave: "sc", etiqueta: "Puntaje" },
    ],
    filas: d.table.map((r) => ({
      id: r.id,
      rank: r.rank,
      estado: r.status,
      rotulo: null,
      pareto: r.in_pareto,
      pendientes: [],
      valores: {
        B: L(r.B_m), L: L(r.L_m), h: L(r.h_m), d: L(r.d_m),
        ax: r.steel_x, ay: r.steel_y,
        q: f.texto(r.qmax_kPa, "pressure"),
        vc: r.concrete_volume_m3.toFixed(2), ms: r.steel_mass_kg.toFixed(0),
        dm: L(r.max_dimension_m), cx: String(r.complexity),
        sc: r.score === null ? "—" : r.score.toFixed(3),
      },
    })),
    recuento: [
      { etiqueta: "Evaluadas", valor: d.summary.n_evaluated },
      { etiqueta: "Aceptadas", valor: d.summary.n_valid },
      { etiqueta: "Descartadas", valor: d.summary.n_discarded },
      { etiqueta: "Frente de Pareto", valor: d.summary.pareto_size },
    ],
    motivosTitulo: "Motivos de descarte",
    motivos: d.discarded.map((g) => ({
      titulo: g.reason,
      cuenta: g.count,
      detalle: `Ejemplo ${g.example_id} (B ${L(g.example_B_m)} × L ${L(g.example_L_m)} ${f.unidad("length")}): ${g.example_explanation}`,
    })),
    notas: [
      { titulo: "Rango de búsqueda", texto: d.summary.search_range_note },
      { titulo: "Poda por L/B", texto: d.summary.pruned_note ?? "" },
      { titulo: "Borde del rango", texto: d.summary.search_boundary_note ?? "" },
    ].filter((n) => n.texto),
    hipotesis: [
      { etiqueta: "Norma", valor: d.summary.code_name },
      { etiqueta: "Interpretación de §15.7", valor: d.summary.min_depth_interpretation },
      { etiqueta: "Relación L/B máxima de búsqueda", valor: String(req.search.max_LB_ratio) },
      { etiqueta: "Área efectiva E.050 art. 28", valor: req.soil.use_effective_area_e050_art28 ? "sí" : "no" },
      { etiqueta: "Incremento 30 % (§15.2.4)", valor: req.soil.allow_temporary_increase_30pct ? "habilitado" : "no" },
      { etiqueta: "Ganchos X / Y", valor: `${req.search.hook_type_x} / ${req.search.hook_type_y}` },
    ],
    sinRotulo:
      "La API de la aislada no entrega `status_label`: se muestra el estado crudo del motor (CheckStatus). " +
      "El rótulo del vocabulario único no se deriva en la interfaz.",
  };
}

function vistaCombinada(d: CombinedDesignResponse, req: CombinedDesignRequest, f: Formateador): Vista {
  const L = (m: number) => f.texto(m, "length", 2);
  const filas = d.comparison ?? [];
  return {
    columnas: [
      { clave: "lg", etiqueta: `Largo (${f.unidad("length")})` },
      { clave: "an", etiqueta: `Ancho (${f.unidad("length")})` },
      { clave: "h", etiqueta: `h (${f.unidad("length")})` },
      { clave: "pos", etiqueta: `Borde–C1 (${f.unidad("length")})` },
      { clave: "ar", etiqueta: "Área (m²)" },
      { clave: "vc", etiqueta: "Concreto (m³)" },
      { clave: "ms", etiqueta: "Acero (kg)" },
      { clave: "dm", etiqueta: `Dim. máx. (${f.unidad("length")})` },
      { clave: "sc", etiqueta: "Puntaje" },
    ],
    filas: filas.map((r, i) => {
      const x = r as typeof r & { status_label?: string; first_column_edge_distance_m?: number | null };
      return {
        id: r.id,
        rank: i + 1,
        estado: r.status,
        rotulo: x.status_label || null,
        pareto: r.in_pareto,
        pendientes: [],
        valores: {
          lg: L(r.length_m), an: L(r.width_m), h: L(r.h_m),
          pos: x.first_column_edge_distance_m == null ? "—" : L(x.first_column_edge_distance_m),
          ar: r.footing_area_m2.toFixed(2), vc: r.concrete_volume_m3.toFixed(2),
          ms: r.steel_mass_kg.toFixed(0), dm: L(r.max_plan_dimension_m), sc: r.score.toFixed(3),
        },
      };
    }),
    recuento: [
      { etiqueta: "Evaluadas", valor: d.evaluated_count },
      { etiqueta: "Aceptadas", valor: d.accepted_count ?? d.top.length },
      { etiqueta: "Conformes", valor: d.accepted_and_compliant_count },
      { etiqueta: "Con observaciones", valor: d.accepted_with_findings_count },
      { etiqueta: "No verificadas", valor: d.not_verified_count },
      { etiqueta: "Descartadas", valor: d.discarded_count },
    ],
    motivosTitulo: "Motivos de descarte",
    motivos: (d.discard_groups ?? []).map((g) => ({
      titulo: `${g.label} — ${g.aspect}`,
      cuenta: g.count,
      detalle: `Causa principal en ${g.primary_count}. Estado ${g.status}.` +
        (g.example ? ` Ejemplo ${L(g.example.length_m)} × ${L(g.example.width_m)} × ${L(g.example.h_m)}: ${g.example.texts.join(" ")}` : ""),
      refs: g.code_references,
    })),
    notas: [
      { titulo: "Búsqueda", texto: d.search_note },
      { titulo: "Borde del rango", texto: d.search_boundary_note ?? "" },
      { titulo: "Posición", texto: d.centering_note },
      { titulo: "Ejes", texto: d.axis_convention_note },
      { titulo: "Truncada", texto: d.truncated ? "La búsqueda se truncó: el resultado no es exhaustivo." : "" },
    ].filter((n) => n.texto),
    hipotesis: [
      { etiqueta: "Columnas", valor: req.columns.map((c) => c.label).join(" · ") },
      { etiqueta: "Dirección longitudinal", valor: req.search.longitudinal_direction },
      { etiqueta: "Rangos", valor: req.search.auto_ranges ? "estimados por el motor" : "manuales" },
      { etiqueta: "Posición de C1", valor: req.search.first_column_edge_distance_m == null ? "la elige el programa" : "declarada" },
      { etiqueta: "Recubrimiento superior", valor: decl(req.top_cover.case ?? (req.top_cover.explicit_mm != null ? `${req.top_cover.explicit_mm} mm` : null)) },
      { etiqueta: "Área efectiva E.050 art. 28", valor: req.soil.use_effective_area_e050_art28 ? "sí" : "no" },
    ],
  };
}

function vistaConectada(d: ConnectedDesignResponse, req: ConnectedDesignRequest, f: Formateador): Vista {
  const L = (m: number) => f.texto(m, "length", 2);
  const filas = d.comparison ?? d.accepted;
  return {
    columnas: [
      { clave: "ext", etiqueta: `Exterior B×L×h (${f.unidad("length")})` },
      { clave: "int", etiqueta: `Interior B×L×h (${f.unidad("length")})` },
      { clave: "vano", etiqueta: `Vano libre (${f.unidad("length")})` },
      { clave: "lsis", etiqueta: `Long. sistema (${f.unidad("length")})` },
      { clave: "dp", etiqueta: `ΔP (${f.unidad("force")})` },
      { clave: "imp", etiqueta: "Lo implementado" },
      { clave: "vc", etiqueta: "Concreto (m³)" },
      { clave: "ms", etiqueta: "Acero (kg)" },
      { clave: "sc", etiqueta: "Puntaje" },
    ],
    filas: filas.map((a, i) => ({
      id: a.id,
      rank: i + 1,
      estado: a.overall_status,
      rotulo: a.status_label,
      pareto: a.in_pareto ?? null,
      pendientes: a.open_tbds,
      valores: {
        ext: `${L(a.exterior_B_m)} × ${L(a.exterior_L_m)} × ${L(a.exterior_h_m)}`,
        int: `${L(a.interior_B_m)} × ${L(a.interior_L_m)} × ${L(a.interior_h_m)}`,
        vano: L(a.beam_span_m), lsis: L(a.system_length_m),
        dp: f.texto(a.delta_P_kN, "force"),
        imp: a.implemented_checks_status,
        vc: a.concrete_volume_m3.toFixed(2), ms: a.steel_mass_kg.toFixed(0), sc: a.score.toFixed(3),
      },
    })),
    recuento: [
      { etiqueta: "Ternas evaluadas", valor: d.evaluated_count },
      { etiqueta: "Aceptadas", valor: d.accepted_count },
      { etiqueta: "Conformes", valor: d.accepted_and_compliant_count },
      { etiqueta: "Con observaciones", valor: d.accepted_with_findings_count },
      { etiqueta: "No verificadas", valor: d.not_verified_count },
      { etiqueta: "Rechazadas", valor: d.rejected_count },
    ],
    motivosTitulo: "Rechazos por motivo",
    motivos: Object.entries(d.rejections_by_reason).map(([motivo, cuenta]) => {
      const ej = d.rejected.find((r) => r.reason === motivo);
      return {
        titulo: motivo,
        cuenta,
        detalle: ej
          ? `Ejemplo: ext ${L(ej.exterior_B_m)}×${L(ej.exterior_L_m)}×${L(ej.exterior_h_m)}, int ${L(ej.interior_B_m)}×${L(ej.interior_L_m)}×${L(ej.interior_h_m)}. ${ej.detail}`
          : undefined,
      };
    }),
    notas: [
      { titulo: "Estado global", texto: d.headline },
      { titulo: "Búsqueda", texto: d.search_note },
      { titulo: "Borde del rango", texto: d.search_boundary_note ?? "" },
      { titulo: "Truncada", texto: d.truncated ? "La búsqueda se truncó: el resultado no es exhaustivo." : "" },
      ...d.open_tbds.map((t) => ({ titulo: t.id, texto: `${t.description} (afecta a ${t.affected_alternatives})` })),
    ].filter((n) => n.texto),
    hipotesis: [
      { etiqueta: "Modelo de análisis", valor: decl(req.analysis_model) },
      { etiqueta: "Reparto del par", valor: decl(req.couple_transfer_mode) },
      { etiqueta: "Apoyo de la viga", valor: decl(req.beam.support_mode) },
      { etiqueta: "Peso propio de la viga", valor: decl(req.beam.self_weight_mode) },
      { etiqueta: "Rigidez (E.060 §15.2.6)", valor: decl(req.beam.stiffness_declaration) },
      // Es una ENTRADA: viene en la unidad de la petición, no en SI. Se escribe tal cual.
      { etiqueta: "Sección de la viga", valor: `${req.beam.b_m} × ${req.beam.h_m} ${req.units.length} (dato)` },
      { etiqueta: "Mismo peralte en ambas", valor: req.search.same_depth_both_footings ? "sí (restricción del usuario)" : "no" },
      { etiqueta: "Tope de sistemas", valor: String(req.search.max_systems) },
    ],
  };
}

function Estado({ fila }: { fila: Fila }) {
  return (
    <span className="cmp-estado">
      {fila.rotulo && <span className={`est ${CLASE[fila.rotulo] ?? "nv"}`}>{fila.rotulo}</span>}
      <span className={`badge ${fila.estado}`} title="CheckStatus crudo del motor">{fila.estado}</span>
    </span>
  );
}

export default function ComparadorAlternativas({
  tipologia,
  aislada,
  combinada,
  conectada,
  fmt,
  idsConEscena,
  onVerEnModelo,
  onMemoria,
}: {
  tipologia: Tipologia;
  aislada: { data: DesignResponse; req: DesignRequest } | null;
  combinada: { data: CombinedDesignResponse; req: CombinedDesignRequest } | null;
  conectada: { data: ConnectedDesignResponse; req: ConnectedDesignRequest } | null;
  fmt: Formateador;
  /** Alternativas que tienen escena del motor y pueden llevarse al visor. */
  idsConEscena: string[];
  onVerEnModelo?: (id: string) => void;
  /**
   * Abre la memoria de ESA alternativa con el endpoint de informe de su tipología. Los
   * tres admiten cualquier alternativa aceptada (`alternative_id`) y responden con error
   * explícito si no la encuentran: nunca sustituyen otra (CLAUDE.md §14).
   */
  onMemoria?: (id: string) => Promise<void>;
}) {
  const vista = useMemo<Vista | null>(() => {
    if (tipologia === "aislada" && aislada) return vistaAislada(aislada.data, aislada.req, fmt);
    if (tipologia === "combinada" && combinada) return vistaCombinada(combinada.data, combinada.req, fmt);
    if (tipologia === "conectada" && conectada) return vistaConectada(conectada.data, conectada.req, fmt);
    return null;
  }, [tipologia, aislada, combinada, conectada, fmt]);

  const [sel, setSel] = useState<string[]>([]);
  const [soloPareto, setSoloPareto] = useState(false);
  const [estadoFiltro, setEstadoFiltro] = useState<string>("");
  const [generando, setGenerando] = useState<string | null>(null);
  const [errorMemoria, setErrorMemoria] = useState<{ id: string; msg: string } | null>(null);

  if (tipologia === "viga") {
    return (
      <div className="vacio">
        <p><b>La viga de conexión no genera alternativas.</b></p>
        <p className="apagado">Su motor verifica UNA sección declarada; no hay búsqueda que comparar.</p>
      </div>
    );
  }
  if (!vista) {
    return (
      <div className="vacio">
        <p><b>Aún no hay alternativas.</b></p>
        <p className="apagado">Calcule para que el motor genere y clasifique las alternativas de esta tipología.</p>
      </div>
    );
  }

  const claveEstado = (f: Fila) => f.rotulo ?? f.estado;
  const estadosPresentes = [...new Set(vista.filas.map(claveEstado))];
  const filas = vista.filas.filter(
    (f) => (!soloPareto || f.pareto) && (!estadoFiltro || claveEstado(f) === estadoFiltro),
  );
  const elegidas = sel.map((id) => vista.filas.find((f) => f.id === id)).filter((f): f is Fila => !!f);
  const pedirMemoria = async (id: string) => {
    if (!onMemoria) return;
    setGenerando(id);
    setErrorMemoria(null);
    try {
      await onMemoria(id);
    } catch (e) {
      setErrorMemoria({ id, msg: e instanceof Error ? e.message : String(e) });
    } finally {
      setGenerando(null);
    }
  };

  const alternar = (id: string) =>
    setSel((s) => (s.includes(id) ? s.filter((x) => x !== id) : s.length >= 3 ? [...s.slice(1), id] : [...s, id]));

  return (
    <div className="comparador">
      <div className="cmp-recuento">
        {vista.recuento.filter((r) => r.valor !== undefined && r.valor !== null).map((r) => (
          <div key={r.etiqueta} className="kpi">
            <span>{r.etiqueta}</span>
            <b>{r.valor}</b>
          </div>
        ))}
      </div>

      {vista.sinRotulo && <div className="hint">{vista.sinRotulo}</div>}

      <div className="cmp-cuerpo">
        <section className="cmp-lista">
          <div className="cmp-herr">
            <b>Alternativas aceptadas ({vista.filas.length})</b>
            <span className="exp-sp" />
            <select value={estadoFiltro} onChange={(e) => setEstadoFiltro(e.target.value)} aria-label="Filtrar por estado">
              <option value="">Todos los estados</option>
              {estadosPresentes.map((e) => <option key={e} value={e}>{e}</option>)}
            </select>
            <label className="checkbox inline">
              <input type="checkbox" checked={soloPareto} onChange={(e) => setSoloPareto(e.target.checked)} />
              Solo Pareto
            </label>
          </div>
          <div className="hint">
            Marque hasta tres para compararlas lado a lado. El orden es el del motor. Cada columna
            permite abrir su memoria de cálculo.
          </div>
          <ul>
            {filas.map((f) => (
              <li key={f.id} className={sel.includes(f.id) ? "elegida" : ""}>
                <label>
                  <input type="checkbox" checked={sel.includes(f.id)} onChange={() => alternar(f.id)} />
                  <span className="cmp-id mono">{f.rank ?? "·"} · {f.id}</span>
                  {f.pareto && <span className="pareto" title="Frente no dominado por costo; no cambia el estado">Pareto</span>}
                  <Estado fila={f} />
                </label>
                <div className="cmp-mini mono">
                  {vista.columnas.slice(0, 3).map((c) => f.valores[c.clave]).join(" · ")}
                </div>
              </li>
            ))}
          </ul>
        </section>

        <section className="cmp-lado">
          {elegidas.length === 0 ? (
            <div className="vacio"><p className="apagado">Seleccione alternativas en la lista para compararlas.</p></div>
          ) : (
            <table className="cmp-tabla">
              <thead>
                <tr>
                  <th />
                  {elegidas.map((f) => (
                    <th key={f.id}>
                      <div className="mono">{f.id}</div>
                      <Estado fila={f} />
                      {f.pendientes.length > 0 && (
                        <div className="cmp-tbd">{f.pendientes.map((t) => <code key={t} className="tbd">{t}</code>)}</div>
                      )}
                      <div className="cmp-acc">
                        {onMemoria && (
                          <button
                            className="cima-btn"
                            onClick={() => pedirMemoria(f.id)}
                            disabled={generando !== null}
                            title="El motor repite la búsqueda con la petición calculada y redacta la memoria de esta alternativa"
                          >
                            {generando === f.id ? "Generando…" : "Memoria"}
                          </button>
                        )}
                        {onVerEnModelo && idsConEscena.includes(f.id) && (
                          <button className="cima-btn ghost" onClick={() => onVerEnModelo(f.id)}>Ver en el modelo</button>
                        )}
                      </div>
                      {errorMemoria?.id === f.id && <div className="cmp-error" role="alert">{errorMemoria.msg}</div>}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {vista.columnas.map((c) => (
                  <tr key={c.clave}>
                    <th>{c.etiqueta}</th>
                    {elegidas.map((f) => <td key={f.id} className="mono">{f.valores[c.clave]}</td>)}
                  </tr>
                ))}
                <tr>
                  <th>Pareto</th>
                  {elegidas.map((f) => <td key={f.id}>{f.pareto === null ? "—" : f.pareto ? "sí" : "no"}</td>)}
                </tr>
              </tbody>
            </table>
          )}
        </section>
      </div>

      <div className="cmp-pie">
        <section>
          <h3>Hipótesis y restricciones declaradas</h3>
          <dl className="cmp-dl">
            {vista.hipotesis.map((h) => (
              <div key={h.etiqueta}>
                <dt>{h.etiqueta}</dt>
                <dd className={h.valor === "sin declarar" ? "falta" : ""}>{h.valor}</dd>
              </div>
            ))}
          </dl>
          {vista.notas.map((n) => (
            <div key={n.titulo} className="cmp-nota"><b>{n.titulo}.</b> {n.texto}</div>
          ))}
        </section>
        <section>
          <h3>{vista.motivosTitulo}</h3>
          {vista.motivos.length === 0 ? (
            <p className="apagado">El motor no informó descartes.</p>
          ) : (
            <ul className="motivos">
              {vista.motivos.map((m) => (
                <li key={m.titulo}>
                  <div className="motivo-cab"><b>{m.titulo}</b><span className="mono">{m.cuenta}</span></div>
                  {m.detalle && <div className="apagado">{m.detalle}</div>}
                  {m.refs && m.refs.length > 0 && (
                    <div>{m.refs.map((r) => <span key={r} className="cite">{r}</span>)}</div>
                  )}
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}
