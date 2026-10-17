import { useState } from "react";
import type { CombinationDefinitionInput, LoadCaseInput } from "../lib/api";
import { ErrorDeApi } from "../lib/errores";
import {
  colisiones,
  identidadesDe,
  incorporar,
  obtenerPlantillas,
  previsualizarPropuesta,
  rolDeUnSoloCaso,
  rolesDe,
  type CatalogoPlantillas,
  type PlantillaCarga,
  type Propuesta,
  type TipoCaso,
} from "../lib/productividad";

/**
 * Propuestas de combinaciones de E.060 §9.2 servidas por el motor (C2-UI1).
 *
 * El flujo es siempre: elegir ecuación → vincular casos (lo hace el usuario; nada se
 * preselecciona) → vista previa del SERVIDOR → revisar y, si se quiere, editar nombres y
 * factores → confirmar expresamente → añadir. Cancelar en cualquier punto no cambia el
 * proyecto. Las definiciones previas se conservan y todo entra en UNA sola actualización.
 * La interfaz no calcula factores: los copia de la respuesta.
 */
interface Props {
  casos: LoadCaseInput[][];
  definiciones: CombinationDefinitionInput[];
  onIncorporar: (definiciones: CombinationDefinitionInput[]) => void;
}

type Estado =
  | { fase: "cerrado" }
  | { fase: "cargando" }
  | { fase: "no-disponible" }
  | { fase: "error"; mensaje: string }
  | { fase: "abierto"; catalogo: CatalogoPlantillas };

export default function PropuestaCombinaciones({ casos, definiciones, onIncorporar }: Props) {
  const [estado, setEstado] = useState<Estado>({ fase: "cerrado" });
  const [plantillaId, setPlantillaId] = useState("");
  const [vinculos, setVinculos] = useState<Partial<Record<TipoCaso, string[]>>>({});
  const [sinCV, setSinCV] = useState(false);
  const [prefijo, setPrefijo] = useState("");
  const [propuesta, setPropuesta] = useState<Propuesta | null>(null);
  const [revisadas, setRevisadas] = useState<CombinationDefinitionInput[]>([]);
  const [errorVista, setErrorVista] = useState<{ mensaje: string; campos: string[] } | null>(null);
  const [confirmado, setConfirmado] = useState(false);
  const [pidiendo, setPidiendo] = useState(false);

  const { identidades, problema } = identidadesDe(casos);

  const reiniciar = () => {
    setPlantillaId(""); setVinculos({}); setSinCV(false); setPrefijo("");
    setPropuesta(null); setRevisadas([]); setErrorVista(null); setConfirmado(false);
  };

  const abrir = async () => {
    setEstado({ fase: "cargando" });
    try {
      const c = await obtenerPlantillas();
      setEstado(c ? { fase: "abierto", catalogo: c } : { fase: "no-disponible" });
    } catch (e) {
      setEstado({ fase: "error", mensaje: e instanceof Error ? e.message : String(e) });
    }
  };

  const cerrar = () => { reiniciar(); setEstado({ fase: "cerrado" }); };

  if (estado.fase === "cerrado") {
    return (
      <button className="tiny" onClick={abrir} disabled={problema !== null} title={problema ?? undefined}>
        Proponer combinaciones de E.060 §9.2…
      </button>
    );
  }
  if (estado.fase === "cargando") return <p className="apagado" role="status">Cargando el catálogo de plantillas…</p>;
  if (estado.fase === "no-disponible" || estado.fase === "error") {
    return (
      <div className={`note ${estado.fase === "error" ? "fail" : "warn"}`} role="status">
        <strong>{estado.fase === "error" ? "No se pudo leer el catálogo de plantillas" : "Propuestas no disponibles"}</strong>
        {estado.fase === "error"
          ? estado.mensaje
          : "El servidor conectado no ofrece la ruta /api/load-templates. Declare las combinaciones a mano."}
        <div><button className="tiny" onClick={cerrar}>Cerrar</button></div>
      </div>
    );
  }

  const catalogo = estado.catalogo;
  const plantilla: PlantillaCarga | undefined = catalogo.templates.find((t) => t.id === plantillaId);
  const roles = plantilla ? rolesDe(plantilla) : [];
  const casosDe = (rol: TipoCaso) => identidades.filter((c) => c.kind === rol);
  const hayCV = identidades.some((c) => c.kind === "CV");

  const alternar = (rol: TipoCaso, nombre: string) => {
    setPropuesta(null); setConfirmado(false);
    setVinculos((v) => {
      const actual = v[rol] ?? [];
      if (rolDeUnSoloCaso(rol)) return { ...v, [rol]: actual[0] === nombre ? [] : [nombre] };
      return { ...v, [rol]: actual.includes(nombre) ? actual.filter((n) => n !== nombre) : [...actual, nombre] };
    });
  };

  const peticionBindings = () => {
    const b: Partial<Record<TipoCaso, string[]>> = {};
    for (const rol of roles) b[rol] = rol === "CV" && sinCV ? [] : vinculos[rol] ?? [];
    return b;
  };

  const pedirVista = async () => {
    if (!plantilla) return;
    setPidiendo(true); setErrorVista(null); setPropuesta(null); setConfirmado(false);
    try {
      const p = await previsualizarPropuesta({
        template_id: plantilla.id, name_prefix: prefijo.trim(), cases: identidades, bindings: peticionBindings(),
      });
      setPropuesta(p);
      setRevisadas(p.definitions.map((d) => ({ ...d, factors: { ...d.factors } })));
    } catch (e) {
      const campos = e instanceof ErrorDeApi ? e.info.campos.map((c) => c.ruta) : [];
      setErrorVista({ mensaje: e instanceof Error ? e.message : String(e), campos });
    } finally {
      setPidiendo(false);
    }
  };

  const editar = (k: number, patch: Partial<CombinationDefinitionInput>) => {
    setConfirmado(false);
    setRevisadas((r) => r.map((d, j) => (j === k ? { ...d, ...patch } : d)));
  };
  const choques = colisiones(revisadas, definiciones);
  const editada = (k: number) =>
    propuesta !== null && JSON.stringify(revisadas[k]) !== JSON.stringify(propuesta.definitions[k]);

  const anadir = () => {
    onIncorporar(incorporar(definiciones, revisadas));
    cerrar();
  };

  return (
    <section className="panel" aria-label="Propuesta de combinaciones">
      <h4>Propuesta de combinaciones — {catalogo.code ?? "E.060"}</h4>
      <div className="panel-body">
        <div className="note warn">
          <strong>Propuesta editable, no conjunto de diseño</strong>
          {catalogo.note}
          {catalogo.source_pages && <> Fuente: páginas {catalogo.source_pages.join(" y ")} del PDF designado.</>}
        </div>

        <div className="combo-field">
          <label htmlFor="plantilla">Ecuación</label>
          <select id="plantilla" value={plantillaId} onChange={(e) => { reiniciar(); setPlantillaId(e.target.value); }}>
            <option value="">— Elija una ecuación —</option>
            {catalogo.templates.map((t) => (
              <option key={t.id} value={t.id}>
                ec. {t.equation} (§{t.article}): {t.expression}{t.action_level ? ` — acción a nivel de ${t.action_level.toLowerCase()}` : ""}
              </option>
            ))}
          </select>
        </div>

        {plantilla && (
          <>
            <p className="hint">
              {plantilla.application} Páginas {plantilla.source_pages.join(", ")}.
              {plantilla.required_companion && <> Requiere también la propuesta complementaria <code>{plantilla.required_companion}</code>.</>}
            </p>

            {roles.map((rol) => (
              <fieldset key={rol} className="combo-field">
                <legend>
                  {rol} × {plantilla.factors_by_kind[rol]}{rolDeUnSoloCaso(rol) ? " — un caso (una dirección) por propuesta" : ""}
                </legend>
                {casosDe(rol).length === 0 && <span className="apagado">No hay casos de tipo {rol} declarados.</span>}
                {casosDe(rol).map((c) => (
                  <label key={c.name} className="checkbox inline">
                    <input
                      type={rolDeUnSoloCaso(rol) ? "radio" : "checkbox"}
                      name={`rol-${rol}`}
                      checked={(vinculos[rol] ?? []).includes(c.name)}
                      disabled={rol === "CV" && sinCV}
                      onChange={() => alternar(rol, c.name)}
                    />
                    {c.name}{c.level ? ` (${c.level.toLowerCase()})` : ""}
                  </label>
                ))}
                {rol === "CV" && (
                  <label className="checkbox inline" title={hayCV ? "Hay casos CV declarados: el servidor rechazará la ausencia expresa." : undefined}>
                    <input type="checkbox" checked={sinCV} onChange={(e) => { setSinCV(e.target.checked); setPropuesta(null); setConfirmado(false); }} />
                    Sin carga viva (ausencia expresa)
                  </label>
                )}
              </fieldset>
            ))}

            <div className="combo-field">
              <label htmlFor="prefijo">Prefijo de los nombres</label>
              <input id="prefijo" value={prefijo} onChange={(e) => { setPrefijo(e.target.value); setPropuesta(null); setConfirmado(false); }} placeholder="p. ej. U-X" />
            </div>

            <div>
              <button className="cima-btn" onClick={pedirVista} disabled={pidiendo || prefijo.trim() === ""}>
                {pidiendo ? "Pidiendo la propuesta…" : "Ver propuesta del motor"}
              </button>{" "}
              <button className="cima-btn ghost" onClick={cerrar}>Cancelar</button>
            </div>

            {errorVista && (
              <div className="note fail" role="alert">
                <strong>El motor no aceptó la vinculación</strong>
                {errorVista.mensaje}
                {errorVista.campos.length > 0 && <div className="mono">Campo: {errorVista.campos.join(", ")}</div>}
              </div>
            )}
          </>
        )}

        {propuesta && (
          <div aria-label="Definiciones propuestas">
            <h4>Definiciones propuestas ({revisadas.length})</h4>
            <div style={{ overflowX: "auto" }}>
              <table className="mini">
                <thead>
                  <tr>
                    <th>Nombre</th><th>Tipo</th>
                    {identidades.map((c) => <th key={c.name} className="num">{c.name}</th>)}
                  </tr>
                </thead>
                <tbody>
                  {revisadas.map((d, k) => (
                    <tr key={k}>
                      <td>
                        <input value={d.name} aria-label={`Nombre de la propuesta ${k + 1}`} onChange={(e) => editar(k, { name: e.target.value })} />
                        {choques.includes(d.name) && <div className="note fail">Ya existe una combinación con este nombre.</div>}
                        {editada(k) && <div className="apagado">modificada respecto de la propuesta</div>}
                      </td>
                      <td>{d.type}</td>
                      {identidades.map((c) => (
                        <td key={c.name} className="num">
                          <input
                            type="number" step="any" aria-label={`Factor de ${c.name} en ${d.name}`}
                            value={d.factors[c.name] ?? ""} placeholder="—"
                            onChange={(e) => {
                              const factors = { ...d.factors };
                              if (e.target.value === "") delete factors[c.name]; else factors[c.name] = Number(e.target.value);
                              editar(k, { factors });
                            }}
                          />
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {propuesta.unused_case_names.length > 0 && (
              <p className="hint">
                Casos que esta fórmula no usa: {propuesta.unused_case_names.join(", ")}. No significa que puedan omitirse del proyecto.
              </p>
            )}
            {propuesta.explicitly_absent_kinds.length > 0 && (
              <p className="hint">Declarado expresamente ausente: {propuesta.explicitly_absent_kinds.join(", ")}.</p>
            )}
            {propuesta.note && <div className="note info">{propuesta.note}</div>}
            <label className="checkbox">
              <input type="checkbox" checked={confirmado} onChange={(e) => setConfirmado(e.target.checked)} />
              He revisado la aplicabilidad, los casos vinculados y los sentidos de esta propuesta.
            </label>
            <div>
              <button className="cima-btn acento" onClick={anadir} disabled={!confirmado || choques.length > 0 || revisadas.length === 0}>
                Añadir {revisadas.length} {revisadas.length === 1 ? "definición" : "definiciones"}
              </button>{" "}
              <button className="cima-btn ghost" onClick={cerrar}>Cancelar</button>
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
