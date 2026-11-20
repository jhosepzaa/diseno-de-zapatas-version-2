import { useMemo, useState } from "react";
import type { Tipologia } from "../lib/api";
import { NOMBRE_CAPACIDAD, type CatalogoTipologias, type TipologiaCatalogo } from "../lib/catalogo";
import { resumenVigente, type ProyectoReciente } from "../lib/recientes";
import type { RecientePlanta } from "../lib/archivoPlanta";
import BotonTema from "./BotonTema";
import GlifoTipologia from "./GlifoTipologia";
import DocumentacionEnlaces from "./DocumentacionEnlaces";
import MarcaFoundix from "./MarcaFoundix";

/**
 * INICIO: proyectos recientes, selector de tipología y documentación.
 *
 * Lo que sale del motor se rotula como tal —estado de la conexión, catálogo de
 * tipologías, resumen del último cálculo— y lo que es texto de la interfaz (qué hay que
 * declarar en cada tipología) solo DESCRIBE los formularios: no fija ningún criterio.
 */

export interface SaludUI {
  estado: "comprobando" | "ok" | "error";
  version?: string;
  detalle?: string;
}

export interface EstadoTipologiaUI {
  nombre: string;
  ejemplo: boolean;
  conResultado: boolean;
}

export const NOMBRE_TIPO: Record<Tipologia, string> = {
  aislada: "Zapata aislada",
  combinada: "Zapata combinada",
  conectada: "Zapata conectada",
  viga: "Viga de conexión",
};

/** Qué pide cada formulario. Descripción de la interfaz, no de la norma. */
const FICHA: Record<Tipologia, { lema: string; declara: string[]; ojo?: string }> = {
  aislada: {
    lema: "Una columna sobre su propia zapata.",
    declara: [
      "Sección de la columna",
      "Combinaciones de servicio y factorizadas, o casos de carga con sus factores",
      "Materiales, suelo y profundidad de cimentación Df",
      "Rangos de B, L y h — opcionales: sin ellos el motor los estima",
    ],
  },
  combinada: {
    lema: "Dos o más columnas sobre una zapata común.",
    declara: [
      "Columnas con su distancia a la primera y sus cargas",
      "Recubrimiento de la cara superior — obligatorio",
      "Materiales, suelo y Df",
      "Linderos y posición — o dejar que el programa la elija",
    ],
    ojo: "El recubrimiento superior no tiene valor por omisión: sin él no se puede calcular.",
  },
  conectada: {
    lema: "Zapata de lindero unida a una interior por una viga de conexión.",
    declara: [
      "Las dos columnas, la distancia entre ejes y el lindero",
      "Sección de la viga — es dato, no se optimiza",
      "Modelo de análisis y reparto del par",
      "Apoyo y peso propio de la viga; declaración de rigidez (E.060 §15.2.6)",
    ],
    ojo: "Las declaraciones de modelación no tienen valor por omisión. Sin la de rigidez, las ternas quedan NO VERIFICADAS.",
  },
  viga: {
    lema: "Verificación de la sección de una viga de conexión.",
    declara: [
      "Sección, luz libre y recubrimientos",
      "Mu negativo y positivo, Vu y ΣPu — datos: el motor no los deriva",
      "Perfil de suelo, zona sísmica y sistema, si aplican",
    ],
  },
};

const CLASE_ESTADO: Record<string, string> = {
  PASS: "ok", INFO: "ok", CONFORME: "ok",
  WARNING: "warn", "ACEPTADA CON OBSERVACIONES": "warn",
  "NO VERIFICADO": "nv", "NO VERIFICADA": "nv",
  FAIL: "bad", RECHAZADA: "bad",
};

function fecha(iso: string): string {
  try {
    return new Date(iso).toLocaleString("es-PE", { dateStyle: "medium", timeStyle: "short" });
  } catch {
    return iso;
  }
}

function Chip({ texto, title }: { texto: string; title?: string }) {
  return <span className={`est ${CLASE_ESTADO[texto] ?? "nv"}`} title={title}>{texto}</span>;
}

function TarjetaTipologia({
  tipo,
  cat,
  estado,
  onDisenar,
  onEjemplo,
}: {
  tipo: Tipologia;
  cat: TipologiaCatalogo | undefined;
  estado: EstadoTipologiaUI;
  onDisenar: () => void;
  onEjemplo: () => void;
}) {
  const f = FICHA[tipo];
  return (
    <article className={`tt tt-${tipo}`}>
      <header>
        <GlifoTipologia tipo={tipo} size={56} />
        <div>
          <h3>{NOMBRE_TIPO[tipo]}</h3>
          <p>{f.lema}</p>
        </div>
      </header>

      <div className="tt-cuerpo">
        <div className="k">Qué declara usted</div>
        <ul>{f.declara.map((d) => <li key={d}>{d}</li>)}</ul>
        {f.ojo && <div className="tt-ojo">{f.ojo}</div>}

        {cat ? (
          <div className="tt-cat" title="Catálogo del motor: GET /api/typologies">
            <div className="k">Según el motor</div>
            <div className="tt-normas">
              {cat.normative_basis.map((n) => <span key={n} className="cite">{n}</span>)}
            </div>
            <div className="tt-linea">
              Regla de aceptación <code>{cat.acceptance_rule}</code>
            </div>
            {cat.open_tbds.length > 0 && (
              <div className="tt-linea">
                Pendientes en el catálogo: {cat.open_tbds.map((t) => <code key={t}>{t}</code>)}
              </div>
            )}
            <div className="tt-caps">
              {Object.entries(cat.capabilities).map(([k, v]) => (
                <span key={k} className={v ? "si" : "no"}>{NOMBRE_CAPACIDAD[k] ?? k}</span>
              ))}
            </div>
          </div>
        ) : tipo === "viga" ? (
          <div className="tt-cat apagado">Herramienta de verificación de sección; no figura en el catálogo de tipologías.</div>
        ) : null}
      </div>

      <footer>
        <div className="tt-estado">
          {estado.ejemplo ? <span className="marca-ejemplo">Datos de ejemplo</span> : <span className="apagado" title={estado.nombre}>{estado.nombre || "Sin nombre"}</span>}
          {estado.conResultado && <span className="punto-ok" title="Hay un resultado en esta sesión">calculado</span>}
        </div>
        <div className="tt-acciones">
          {!estado.ejemplo && (
            <button className="cima-btn ghost" onClick={onEjemplo} title="Reemplaza los datos actuales de esta tipología por los de ejemplo">
              Cargar ejemplo
            </button>
          )}
          <button className="cima-btn acento" onClick={onDisenar}>
            {estado.ejemplo ? "Empezar" : "Continuar"}
          </button>
        </div>
      </footer>
    </article>
  );
}

export default function Inicio({
  salud,
  catalogo,
  errorCatalogo,
  recientes,
  actual,
  onDisenar,
  onCargarEjemplo,
  onAbrirReciente,
  onQuitarReciente,
  onAbrirArchivo,
  recientesPlanta = [],
  onAbrirRecientePlanta,
  onQuitarRecientePlanta,
  aviso,
  abriendo,
  esEjemplo,
}: {
  salud: SaludUI;
  catalogo: CatalogoTipologias | null;
  errorCatalogo: string | null;
  recientes: ProyectoReciente[];
  actual: Record<Tipologia, EstadoTipologiaUI>;
  onDisenar: (t: Tipologia) => void;
  onCargarEjemplo: (t: Tipologia) => void;
  onAbrirReciente: (p: ProyectoReciente) => void;
  onQuitarReciente: (id: string) => void;
  onAbrirArchivo: (f: File) => void;
  /** Proyectos en planta guardados o abiertos hace poco (2026-11-02). */
  recientesPlanta?: RecientePlanta[];
  onAbrirRecientePlanta?: (r: RecientePlanta) => void;
  onQuitarRecientePlanta?: (id: string) => void;
  aviso: string | null;
  abriendo: string | null;
  esEjemplo: (t: Tipologia, peticion: unknown) => boolean;
}) {
  const [filtro, setFiltro] = useState<Tipologia | "todas">("todas");
  const cat = useMemo(
    () => Object.fromEntries((catalogo?.typologies ?? []).map((t) => [t.id, t])) as Record<string, TipologiaCatalogo>,
    [catalogo],
  );
  const lista = filtro === "todas" ? recientes : recientes.filter((p) => p.tipologia === filtro);

  return (
    <div className="inicio">
      <header className="inicio-cab">
        <div className="brand">
          <MarcaFoundix />
          <div className="div" />
          <span className="sub">Diseño de cimentaciones de concreto armado · RNE E.050 · E.060 · E.030</span>
        </div>
        <div className={`salud ${salud.estado}`} role="status" title={salud.detalle}>
          <span className="led" aria-hidden="true" />
          <span className="salud-txt">
            {salud.estado === "comprobando" && "Conectando con el motor…"}
            {salud.estado === "ok" && <>Motor conectado{salud.version ? <> · v{salud.version}</> : null}</>}
            {salud.estado === "error" && "Motor sin conexión"}
          </span>
        </div>
        <BotonTema />
      </header>

      <div className="inicio-cuerpo">
        {salud.estado === "error" && (
          <div className="note fail">
            <strong>No hay conexión con el motor de cálculo</strong>
            Puede preparar los datos, pero no calcular. Inicie el servidor (<code>Abrir programa.bat</code>, o{" "}
            <code>py -3 -m uvicorn api.server:app --port 8000</code>) y recargue la página.
            {salud.detalle && <div className="apagado mono">{salud.detalle}</div>}
          </div>
        )}

        <section className="inicio-sec">
          <div className="sec-cab">
            <div>
              <div className="k">Nuevo diseño</div>
              <h2>Elija la tipología</h2>
            </div>
            <p className="apagado">
              Cada tipología tiene su propio formulario y su propio motor. Los datos de cada una se
              conservan por separado en este navegador.
            </p>
          </div>
          <div className="tt-rejilla">
            {(["aislada", "combinada", "conectada"] as Tipologia[]).map((t) => (
              <TarjetaTipologia
                key={t}
                tipo={t}
                cat={cat[t]}
                estado={actual[t]}
                onDisenar={() => onDisenar(t)}
                onEjemplo={() => onCargarEjemplo(t)}
              />
            ))}
          </div>
          <div className="tt-viga">
            <GlifoTipologia tipo="viga" size={40} />
            <div>
              <b>Viga de conexión</b> — {FICHA.viga.lema} Con M<sub>u</sub> y V<sub>u</sub> dados; no los deriva.
            </div>
            <button className="cima-btn" onClick={() => onDisenar("viga")}>Abrir</button>
          </div>
          {errorCatalogo && (
            <div className="hint">El catálogo de tipologías no respondió ({errorCatalogo}); las tarjetas muestran solo la descripción de los formularios.</div>
          )}
        </section>

        <section className="inicio-sec">
          <div className="sec-cab">
            <div>
              <div className="k">Proyectos</div>
              <h2>Recientes en este navegador</h2>
            </div>
            <div className="sec-acc" style={{ minWidth: 0, maxWidth: "100%" }}>
              {/* A 390 px los cinco filtros miden 377 px y desbordaban la página 3 px: el control se
                  desplaza dentro de su caja en vez de empujar la página. */}
              <div className="seg sm" role="tablist" aria-label="Filtrar por tipología" style={{ maxWidth: "100%", overflowX: "auto" }}>
                {(["todas", "aislada", "combinada", "conectada", "viga"] as const).map((t) => (
                  <button key={t} className={filtro === t ? "on" : ""} onClick={() => setFiltro(t)}>
                    {t === "todas" ? "Todas" : NOMBRE_TIPO[t].replace("Zapata ", "")}
                  </button>
                ))}
              </div>
              <label className="cima-btn">
                Abrir archivo…
                <input
                  type="file"
                  accept=".json,application/json"
                  hidden
                  onChange={(e) => {
                    const f = e.target.files?.[0];
                    e.target.value = "";
                    if (f) onAbrirArchivo(f);
                  }}
                />
              </label>
            </div>
          </div>

          {aviso && <div className="note fail"><strong>No se pudo abrir el proyecto</strong>{aviso}</div>}

          {recientesPlanta.length > 0 && (
            <>
              <h3 className="rec-sub">Proyectos en planta</h3>
              <ul className="recientes" aria-label="Proyectos en planta recientes">
                {recientesPlanta.map((r) => (
                  <li key={r.id} className="rec">
                    <div className="glifo-planta" aria-hidden="true" />
                    <div className="rec-id">
                      <b title={r.nombre}>{r.nombre || "(sin nombre)"}</b>
                      <span className="apagado">Proyecto en planta · guardado {fecha(r.guardado_en)}</span>
                    </div>
                    <div className="rec-estado">
                      <div className="rec-chips">
                        {r.borrador
                          ? <span className="est warn" title="Le faltan datos: no se puede diseñar hasta completarlo">borrador</span>
                          : <span className="est ok">completo</span>}
                      </div>
                      <div className="rec-cifras">
                        <span>Elementos <b>{r.elementos}</b></span>
                        <span>Grupos <b>{r.grupos}</b></span>
                      </div>
                    </div>
                    <div className="rec-acc">
                      <button className="cima-btn acento" onClick={() => onAbrirRecientePlanta?.(r)}>Abrir</button>
                      <button className="cima-btn ghost" onClick={() => onQuitarRecientePlanta?.(r.id)} aria-label={`Quitar ${r.nombre} de recientes`}>
                        Quitar
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
              <h3 className="rec-sub">Cimentaciones sueltas</h3>
            </>
          )}

          {lista.length === 0 ? (
            <div className="vacio">
              <p>
                {recientes.length === 0
                  ? "Aún no hay proyectos recientes. Empiece por una tipología o abra un archivo .zapata.json."
                  : "No hay proyectos recientes de esta tipología."}
              </p>
            </div>
          ) : (
            <ul className="recientes">
              {lista.map((p) => {
                const r = p.ultimo_calculo;
                const vigente = resumenVigente(p);
                return (
                  <li key={p.id} className="rec">
                    <GlifoTipologia tipo={p.tipologia} size={40} />
                    <div className="rec-id">
                      <b title={p.nombre}>{p.nombre || "(sin nombre)"}</b>
                      <span className="apagado">{NOMBRE_TIPO[p.tipologia]} · modificado {fecha(p.actualizado_en)}</span>
                      {esEjemplo(p.tipologia, p.peticion) && <span className="marca-ejemplo rec-ej">Datos de ejemplo</span>}
                    </div>
                    <div className="rec-estado">
                      {!r && <span className="apagado">Sin calcular</span>}
                      {r && (
                        <>
                          <div className="rec-chips">
                            {r.rotulo && <Chip texto={r.rotulo} title="Rótulo de la mejor alternativa, entregado por el motor" />}
                            {r.estado && <Chip texto={r.estado} title="Estado global entregado por el motor" />}
                            {r.puede_afirmar_conformidad === false && (
                              <span className="est nv" title="can_claim_compliance = false">sin conformidad</span>
                            )}
                            {!vigente && <span className="est warn" title="Los datos cambiaron después de este cálculo">desactualizado</span>}
                          </div>
                          <div className="rec-cifras">
                            {r.cifras.slice(0, 4).map((c) => (
                              <span key={c.etiqueta}>{c.etiqueta} <b>{c.valor}</b></span>
                            ))}
                          </div>
                          <div className="apagado rec-fecha">Último cálculo {fecha(r.calculado_en)}</div>
                        </>
                      )}
                    </div>
                    <div className="rec-acc">
                      <button className="cima-btn acento" onClick={() => onAbrirReciente(p)} disabled={abriendo !== null}>
                        {abriendo === p.id ? "Validando…" : "Abrir"}
                      </button>
                      <button className="cima-btn ghost" onClick={() => onQuitarReciente(p.id)} aria-label={`Quitar ${p.nombre} de recientes`}>
                        Quitar
                      </button>
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
          <div className="hint">
            Registro local: vive solo en este navegador y no sustituye a <b>Guardar</b> el archivo. Se guarda la
            petición y un resumen literal del último resultado; al abrir, el proyecto se valida contra el contrato
            de la API y se recalcula cuando usted lo pida.
          </div>
        </section>

        <section className="inicio-sec">
          <div className="sec-cab">
            <div>
              <div className="k">Documentación</div>
              <h2>Referencia</h2>
            </div>
          </div>
          <div className="docs-rejilla">
            <DocumentacionEnlaces />
            <div className="doc">
              <b>Memoria de cálculo</b>
              <span className="apagado">Se genera por alternativa desde la vista de resultados de cada tipología.</span>
            </div>
            <div className="doc">
              <b>Traza de cálculo</b>
              <span className="apagado">Ecuaciones, sustituciones, hipótesis y artículo, en el explorador de traza del espacio de diseño.</span>
            </div>
          </div>

          {catalogo && catalogo.known_differences.length > 0 && (
            <details className="difs">
              <summary>Diferencias conocidas entre tipologías ({catalogo.known_differences.length}) — catálogo del motor</summary>
              {catalogo.known_differences.map((d) => (
                <div key={d.id} className="dif">
                  <div><code>{d.id}</code> <span className="apagado">{d.typologies.join(" · ")}</span></div>
                  <p>{d.description}</p>
                  {d.resolution ? <p className="dif-res">{d.resolution}</p> : <p className="dif-pend">Decisión pendiente: {d.decision_needed}</p>}
                </div>
              ))}
            </details>
          )}
        </section>
      </div>
    </div>
  );
}
