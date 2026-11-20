import { lazy, Suspense, useMemo, useState } from "react";
import Corridas from "../agente/Corridas";
import ProponerTodo from "../agente/ProponerTodo";
import {
  candidatasPlanta, compararPlanta, crearGrupoPlanta, disenarPlanta, regenerarProyectoPlanta,
  type CandidatasPlanta, type ComparacionPlanta, type DisenoPlanta, type FilaGrupoPlanta, type GrupoPlanta,
  type RechazosDelMotor, type ReferenceData, type TipologiaPlanta, type TraceEntry,
} from "../lib/api";
import { NOMBRE_TIPO, poligonos } from "../lib/elementos";
import {
  NOMBRE_TIPOLOGIA_PLANTA, aUnidadProyecto, claseEstado, conGrupos, decidir, faltantesPlantilla, gruposDe,
  gruposHuerfanos, opcionesParaComparar, sinGrupo, tipologiasPosibles, type Plantillas,
} from "../lib/gruposPlanta";
import { limites } from "../lib/lote";
import { desdeProyectoV2, faltantesProyecto, proyectoV2, type BorradorPlanta } from "../lib/proyectoPlanta";
import { abrirMemoriaProyecto } from "../lib/memoria";
import DatosDeGrupo from "./DatosDeGrupo";
import Plano from "./Plano";

const Escena3DProyecto = lazy(() => import("./Escena3DProyecto"));

/**
 * Pestaña 03 · Proyecto en planta (fase 8 de docs/plan_integracion_interfaz_cima.md).
 *
 * Del proyecto en planta a sus cimentaciones, con las herramientas de planta (C2) y el motor:
 * 1. el proyectista AGRUPA: a mano, desde las propuestas de las reglas R1–R3 o desde el
 *    comparador de opciones;
 * 2. APRUEBA cada grupo;
 * 3. DISEÑA la planta: el motor diseña los grupos aprobados y la planta verifica contención en
 *    el lote e interferencias entre cimentaciones (DI-5, DI-11);
 * 4. ve todas las cimentaciones en una sola escena, con el estado de cada una y el del
 *    proyecto en el vocabulario único.
 *
 * La pantalla no calcula: ordena, aprueba y presenta lo que entregan la planta y el motor.
 */

type Lateral = "grupos" | "datos";
const ahora = () => new Date().toISOString();
const mensaje = (e: unknown) => (e instanceof Error ? e.message : String(e));

/**
 * F11-4: por qué el motor no aceptó ninguna geometría, con lo que su respuesta ya entrega
 * (`api/proyecto_planta.py::rechazos_del_motor`). No se interpreta ni se recuenta aquí.
 */
const MOTIVOS_A_LA_VISTA = 5;

function MotivoRechazo({ m }: { m: RechazosDelMotor["motivos"][number] }) {
  return (
    <li>
      <span className="cuenta" title="Geometrías con este motivo">{m.cuenta}</span> <b>{m.motivo}</b>
      {m.causa_principal != null && <span className="hint"> · causa principal en {m.causa_principal}</span>}
      {m.ejemplo && <details><summary className="hint">Ejemplo</summary><div className="hint">{m.ejemplo}</div></details>}
      {m.referencias.length > 0 && <div className="hint">{m.referencias.join(" · ")}</div>}
    </li>
  );
}

export function RechazosMotor({ r }: { r: RechazosDelMotor }) {
  const vista = r.motivos.slice(0, MOTIVOS_A_LA_VISTA);
  const resto = r.motivos.slice(MOTIVOS_A_LA_VISTA);
  return (
    <div className="rechazos-motor" aria-label="Rechazos del motor">
      <h3>Por qué el motor no aceptó ninguna de las {r.evaluadas} geometrías</h3>
      {r.titular && <p className="hint">{r.titular}</p>}
      {r.motivos.length > 0 ? (
        <>
          <ul>{vista.map((m) => <MotivoRechazo key={m.motivo} m={m} />)}</ul>
          {resto.length > 0 && (
            <details className="otros-motivos">
              <summary className="hint">Otros {resto.length} motivos, menos frecuentes</summary>
              <ul>{resto.map((m) => <MotivoRechazo key={m.motivo} m={m} />)}</ul>
            </details>
          )}
        </>
      ) : (
        <p className="hint">La respuesta del motor no trae el reparto de los rechazos.</p>
      )}
      {r.varias_causas_por_geometria && <p className="hint">Una geometría puede tener varias causas: los recuentos no se suman.</p>}
      {r.busqueda_automatica && (
        <div className="note warn">
          Los rangos de la búsqueda los estimó el programa: que no haya hallado una geometría no prueba que no exista.
          En el diseño individual del grupo se pueden declarar rangos manuales. {r.nota_busqueda}
        </div>
      )}
    </div>
  );
}

function Distintivo({ estado, rotulo }: { estado: string | null | undefined; rotulo: string | null | undefined }) {
  if (!rotulo) return <span className="distintivo sin">Sin diseñar</span>;
  return <span className={`distintivo ${claseEstado(estado)}`}>{rotulo}</span>;
}

const NOMBRE_APROBACION = { pendiente: "Pendiente", aprobado: "Aprobado", rechazado: "Rechazado" } as const;

export default function ProyectoCimentaciones({ borrador, onCambio, reference, onIndividual, onDisenoIndividual, onDobleLindero, diseno, onDiseno }: {
  borrador: BorradorPlanta;
  /** Cada llamada es un paso del historial de deshacer. */
  onCambio: (b: BorradorPlanta) => void;
  reference: ReferenceData | null;
  /** Abre la petición efectiva de un grupo en el diseño individual (resultados, 3D, memoria). */
  onIndividual: (tipologia: TipologiaPlanta, peticion: Record<string, unknown>) => Promise<void>;
  /** Pasa al diseño individual sin abrir ningún grupo. */
  onDisenoIndividual: () => void;
  /** Fase 13: dos corridas en linderos opuestos unidas por vigas. */
  onDobleLindero?: () => void;
  /** El último diseño de la planta y la firma del proyecto con que se pidió. Vive en `App`
   * para que no se pierda al ir y volver del diseño individual. */
  diseno: { firma: string; r: DisenoPlanta } | null;
  onDiseno: (d: { firma: string; r: DisenoPlanta } | null) => void;
}) {
  const u = borrador.unidades;
  const aMetro = reference?.units.length?.find((o) => o.value === u.length)?.to_si ?? 1;
  const proyecto = proyectoV2(borrador);
  const faltanProyecto = faltantesProyecto(borrador);
  const grupos = gruposDe(borrador);
  const huerfanos = gruposHuerfanos(borrador);
  const libres = sinGrupo(borrador);
  const plantillas = (borrador.resto.plantillas ?? {}) as Plantillas;
  const criterios = (borrador.resto.criterios ?? {}) as { holgura_minima_m?: number | null; distancia_busqueda_vecino_m?: number | null };
  const faltanPlantilla = faltantesPlantilla(plantillas);

  const [lateral, setLateral] = useState<Lateral>("grupos");
  const [vista, setVista] = useState<"planta" | "3d">("planta");
  const [sel, setSel] = useState<string[]>([]);
  const [grupoSel, setGrupoSel] = useState<string | null>(null);
  const [verAcero, setVerAcero] = useState(false);
  const [ocupado, setOcupado] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [propuestas, setPropuestas] = useState<CandidatasPlanta | null>(null);
  const [comparacion, setComparacion] = useState<{ ids: string[]; r: ComparacionPlanta } | null>(null);

  // El diseño mostrado es el del proyecto tal como estaba al pedirlo: si cambió, se dice.
  const firma = useMemo(() => JSON.stringify(proyecto), [proyecto]);
  const vigente = diseno != null && diseno.firma === firma;
  const filaDe = (gid: string): FilaGrupoPlanta | null => diseno?.r.grupos[gid] ?? null;

  async function ejecutar(que: string, f: () => Promise<void>) {
    setOcupado(que); setError(null);
    try { await f(); } catch (e) { setError(mensaje(e)); } finally { setOcupado(null); }
  }

  const guardarGrupos = (gs: GrupoPlanta[]) => onCambio(conGrupos(borrador, gs));
  const cambiarGrupo = (g: GrupoPlanta) => guardarGrupos(grupos.map((x) => (x.id === g.id ? g : x)));

  const crear = (tipologia: TipologiaPlanta, miembros: string[],
    propuesta: { origen: "proyectista" | "regla"; regla?: string | null; justificacion?: string } = { origen: "proyectista" }) =>
    ejecutar(`Creando el grupo ${NOMBRE_TIPOLOGIA_PLANTA[tipologia].toLowerCase()} de ${miembros.join(", ")}…`, async () => {
      if (!proyecto) return;
      const r = await crearGrupoPlanta(proyecto, tipologia, miembros, propuesta);
      onCambio(desdeProyectoV2(borrador, r.proyecto));
      setGrupoSel(r.grupo);
      setSel([]);
    });

  const disenar = () => ejecutar("Diseñando los grupos aprobados con el motor…", async () => {
    if (!proyecto) return;
    const r = await disenarPlanta(proyecto);
    onDiseno({ firma, r });
  });

  const proponer = () => ejecutar("Diseñando la aislada de cada columna y aplicando las reglas R1–R3…", async () => {
    if (!proyecto) return;
    setPropuestas(await candidatasPlanta(proyecto));
  });

  const comparar = () => ejecutar(`Comparando las opciones para ${sel.join(", ")}…`, async () => {
    if (!proyecto) return;
    setComparacion({ ids: [...sel], r: await compararPlanta(proyecto, opcionesParaComparar(sel)) });
  });

  const ocupados = new Set(grupos.filter((g) => g.aprobacion.estado !== "rechazado").flatMap((g) => g.miembros));
  const posibles = tipologiasPosibles(sel.length);
  const seleccionValida = sel.length > 0 && sel.every((id) => !ocupados.has(id));
  const aprobados = grupos.filter((g) => g.aprobacion.estado === "aprobado");
  const elegido = grupos.find((g) => g.id === grupoSel) ?? null;

  const alternarSel = (id: string) => setSel((s) => (s.includes(id) ? s.filter((x) => x !== id) : [...s, id]));

  // Encuadre: el lote, o los elementos si aún no hay lote.
  const encuadre = borrador.terreno.lote.length >= 3 ? borrador.terreno.lote
    : borrador.elementos.map((e) => ({ x_m: e.x_m, y_m: e.y_m }));

  const totales = vigente ? Object.values(diseno!.r.grupos).reduce(
    (t, f) => ({ v: t.v + (f.volumen_concreto_m3 ?? 0), a: t.a + (f.masa_acero_kg ?? 0) }), { v: 0, a: 0 }) : null;

  return (
    <>
      <div className="cima-cinta" role="toolbar" aria-label="Herramientas del proyecto en planta">
        <div className="cinta-grupo">
          <div className="cinta-fila">
            <ProponerTodo borrador={borrador} onCambio={onCambio} bloqueado={ocupado != null} />
            <button className="cima-btn" disabled={!proyecto || ocupado != null} onClick={proponer}
              title="Diseña la aislada de cada columna y aplica las reglas R1–R3 (DI-4). Solo propone.">
              Proponer agrupaciones
            </button>
            <button className="cima-btn" disabled={!proyecto || !seleccionValida || ocupado != null} onClick={comparar}
              title="Diseña, sin guardar nada, cada forma de cimentar la selección">
              Comparar opciones
            </button>
          </div>
          <span className="cinta-rotulo">Agrupar</span>
        </div>
        <div className="cinta-grupo">
          <div className="cinta-fila">
            {(["aislada", "combinada", "conectada"] as TipologiaPlanta[]).map((t) => (
              <button key={t} className="cima-btn" disabled={!proyecto || !seleccionValida || !posibles.includes(t) || ocupado != null}
                onClick={() => crear(t, sel)} title={`Crea un grupo ${NOMBRE_TIPOLOGIA_PLANTA[t].toLowerCase()} con la selección`}>
                {NOMBRE_TIPOLOGIA_PLANTA[t]}
              </button>
            ))}
          </div>
          <span className="cinta-rotulo">Nuevo grupo con la selección</span>
        </div>
        <div className="cinta-grupo">
          <div className="cinta-fila">
            <button className="cima-btn acento" disabled={!proyecto || aprobados.length === 0 || ocupado != null} onClick={disenar}>
              Diseñar planta
            </button>
            <button className="cima-btn" disabled={!proyecto || aprobados.length === 0}
              title="Memoria de cálculo de todas las cimentaciones aprobadas, en las unidades del proyecto"
              onClick={() => {
                if (!proyecto) return;
                setError(null);
                // La pestaña se abre en el mismo clic; el error, si lo hay, se dice también aquí.
                abrirMemoriaProyecto(proyecto, borrador.nombre).catch((e: unknown) => setError(mensaje(e)));
              }}>
              Memoria del proyecto
            </button>
          </div>
          <span className="cinta-rotulo">Cálculo</span>
        </div>
        <div className="cinta-grupo">
          <div className="cinta-fila">
            <div className="seg sm" role="tablist" aria-label="Vista del proyecto">
              <button role="tab" aria-selected={vista === "planta"} className={vista === "planta" ? "on" : ""} onClick={() => setVista("planta")}>Planta</button>
              <button role="tab" aria-selected={vista === "3d"} className={vista === "3d" ? "on" : ""} onClick={() => setVista("3d")}>3D</button>
            </div>
            <button className="cima-btn" onClick={onDisenoIndividual} title="El diseño de una cimentación suelta, con sus propios datos">
              Diseño individual
            </button>
            {onDobleLindero && (
              <button className="cima-btn" onClick={onDobleLindero} title="Dos corridas en linderos opuestos unidas por vigas">
                Doble lindero
              </button>
            )}
          </div>
          <span className="cinta-rotulo">Vista</span>
        </div>
      </div>

      <section className="terreno proyecto-planta" aria-label="Proyecto en planta">
        <aside className="terreno-lateral" aria-label="Grupos y estado del proyecto">
          <div className="terreno-cab">
            <span className="cinta-rotulo">Proyecto en planta</span>
            <div className="seg sm" role="tablist" aria-label="Contenido del panel del proyecto">
              <button role="tab" aria-selected={lateral === "grupos"} className={lateral === "grupos" ? "on" : ""} onClick={() => setLateral("grupos")}>Grupos</button>
              <button role="tab" aria-selected={lateral === "datos"} className={lateral === "datos" ? "on" : ""} onClick={() => setLateral("datos")}>Datos de grupo</button>
            </div>
          </div>

          {faltanProyecto.length > 0 && (
            <div className="note warn" role="status">Para diseñar falta: {faltanProyecto.join(", ")} (pestaña 01 Terreno).</div>
          )}
          {ocupado && <div className="note info" role="status" aria-live="polite">{ocupado}</div>}
          {error && <div className="note fail" role="alert">{error}</div>}

          {lateral === "datos" && (
            <DatosDeGrupo plantillas={plantillas} criterios={criterios} unidades={u}
              onPlantillas={(p) => onCambio({ ...borrador, resto: { ...borrador.resto, plantillas: p } })}
              onCriterios={(c) => onCambio({ ...borrador, resto: { ...borrador.resto, criterios: c } })} />
          )}

          {lateral === "grupos" && (
            <>
              <EstadoProyecto diseno={diseno?.r ?? null} vigente={vigente} totales={totales} />
              <Corridas borrador={borrador} onCambio={onCambio} />

              {sel.length > 0 && (
                <div className="panel">
                  <h2>Selección: {sel.join(", ")}</h2>
                  <div className="panel-body">
                    {sel.some((id) => ocupados.has(id))
                      ? <div className="note warn">{sel.filter((id) => ocupados.has(id)).join(", ")} ya tiene(n) grupo: quítelo o recházelo antes.</div>
                      : <p className="hint">Cree un grupo con los botones de la cinta, o compare primero las opciones.</p>}
                    {posibles.map((t) => faltanPlantilla[t].length > 0 && (
                      <div key={t} className="note warn">La {t} necesita datos de grupo: {faltanPlantilla[t].join(", ")}.</div>
                    ))}
                    <button className="enlace" onClick={() => setSel([])}>Quitar la selección</button>
                  </div>
                </div>
              )}

              {propuestas && (
                <Propuestas r={propuestas} ocupados={ocupados} ocupado={ocupado != null}
                  onCrear={(c) => crear(c.tipologia, c.miembros, { origen: "regla", regla: c.regla, justificacion: c.motivo })}
                  onCerrar={() => setPropuestas(null)} />
              )}

              {comparacion && (
                <Comparacion c={comparacion} ocupados={ocupados} ocupado={ocupado != null}
                  onCrear={async (grupos) => {
                    if (!proyecto) return;
                    await ejecutar("Creando los grupos de la opción…", async () => {
                      let p: Record<string, unknown> = proyecto;
                      for (const g of grupos) p = (await crearGrupoPlanta(p, g.tipologia, g.miembros, { origen: "proyectista",
                        justificacion: "Elegida en el comparador de opciones." })).proyecto;
                      onCambio(desdeProyectoV2(borrador, p));
                      setComparacion(null);
                      setSel([]);
                    });
                  }}
                  onCerrar={() => setComparacion(null)} />
              )}

              <div className="panel">
                <h2>Grupos ({grupos.length})</h2>
                <div className="panel-body">
                  {grupos.length === 0 && <p className="hint">Elija columnas en la planta y cree un grupo, o pida que el programa proponga agrupaciones.</p>}
                  <ul className="lista-grupos" aria-label="Grupos de cimentación">
                    {grupos.map((g) => {
                      const f = vigente ? filaDe(g.id) : null;
                      return (
                        <li key={g.id}>
                          <button className={`fila-grupo ${grupoSel === g.id ? "on" : ""} ${g.aprobacion.estado}`}
                            onClick={() => setGrupoSel(g.id === grupoSel ? null : g.id)} aria-pressed={grupoSel === g.id}
                            aria-label={`Grupo ${g.id}`}>
                            <b>{g.id}</b>
                            <span>{NOMBRE_TIPOLOGIA_PLANTA[g.tipologia]} · {g.miembros.join(", ")}</span>
                            <span className={`aprobacion ${g.aprobacion.estado}`}>{NOMBRE_APROBACION[g.aprobacion.estado]}</span>
                            {g.aprobacion.estado === "aprobado" && <Distintivo estado={f?.estado} rotulo={f?.status_label} />}
                            {huerfanos.includes(g.id) && <span className="distintivo fail">Elemento borrado</span>}
                          </button>
                        </li>
                      );
                    })}
                  </ul>
                </div>
              </div>

              {elegido && (
                <DetalleGrupo g={elegido} fila={vigente ? filaDe(elegido.id) : null} vigente={vigente}
                  huerfano={huerfanos.includes(elegido.id)} ocupado={ocupado != null}
                  onDecidir={(estado) => cambiarGrupo(decidir(elegido, estado, ahora()))}
                  onAlternativa={(alt) => cambiarGrupo({ ...elegido, alternativa_elegida: alt })}
                  onQuitar={() => { guardarGrupos(grupos.filter((x) => x.id !== elegido.id)); setGrupoSel(null); }}
                  onIndividual={() => ejecutar("Abriendo el grupo en el diseño individual…", async () => {
                    if (!proyecto) return;
                    // La petición vigente del grupo: la guardada puede haber quedado vieja tras editar.
                    const fresco = await regenerarProyectoPlanta(proyecto);
                    const g = (fresco.grupos as GrupoPlanta[]).find((x) => x.id === elegido.id);
                    // El nombre dice de qué proyecto y de qué grupo viene.
                    if (g) await onIndividual(elegido.tipologia,
                      { ...g.peticion, project_name: `${borrador.nombre} · ${elegido.id} (${NOMBRE_TIPOLOGIA_PLANTA[elegido.tipologia].toLowerCase()} ${elegido.miembros.join("+")})` });
                  })} />
              )}

              <div className="panel">
                <h2>Sin cimentación ({libres.length})</h2>
                <div className="panel-body">
                  {libres.length === 0
                    ? <p className="hint">Todas las columnas tienen grupo.</p>
                    : <div className="chips">{libres.map((id) => (
                        <button key={id} className={`chip ${sel.includes(id) ? "on" : ""}`} onClick={() => alternarSel(id)}
                          aria-pressed={sel.includes(id)}>{id}</button>
                      ))}</div>}
                  {borrador.elementos.some((e) => e.tipo !== "columna") && (
                    <p className="hint">Muros regulares y placas rectangulares se conservan en sus grupos. Las placas irregulares siguen fuera de alcance.</p>
                  )}
                </div>
              </div>
            </>
          )}
        </aside>

        {vista === "planta" ? (
          <Plano encuadre={encuadre} aMetro={aMetro} unidad={u.length}
            titulo="Cimentaciones en planta"
            subtitulo={vigente ? `${Object.keys(diseno!.r.grupos).length} grupos diseñados` : diseno ? "diseño de un estado anterior" : "sin diseñar"}
            ariaLabel={`Planta del proyecto con ${borrador.elementos.length} elementos y ${grupos.length} grupos`}
            vacio={borrador.elementos.length === 0 ? "El proyecto no tiene columnas: dibújelas en la pestaña 02." : null}>
            {({ fuente, radio }) => (
              <>
                {borrador.terreno.lote.length >= 3 && (
                  <polygon className="lote fondo" points={borrador.terreno.lote.map((q) => `${q.x_m},${-q.y_m}`).join(" ")} />
                )}
                {vigente && Object.entries(diseno!.r.grupos).map(([gid, f]) => f.huellas.map((h, i) => {
                  const pts = aUnidadProyecto(h.vertices_m, aMetro);
                  const b = limites(pts);
                  return (
                    <g key={`${gid}-${i}`} className={`huella ${claseEstado(f.estado)} ${h.pieza} ${grupoSel === gid ? "sel" : ""}`}
                      role="button" aria-label={`Cimentación ${gid} ${h.pieza.replace("_", " ")}`}
                      onPointerDown={(ev) => { ev.stopPropagation(); setGrupoSel(gid); }}>
                      <polygon points={pts.map((q) => `${q.x_m},${-q.y_m}`).join(" ")} />
                      {i === 0 && <text x={b.x0 + radio} y={-b.y1 + fuente * 1.1} fontSize={fuente * 0.9}>{gid}</text>}
                    </g>
                  );
                }))}
                {borrador.elementos.map((e) => {
                  const enSel = sel.includes(e.id);
                  return (
                    <g key={e.id} role="button" aria-label={`${NOMBRE_TIPO[e.tipo]} ${e.id}`} aria-pressed={enSel}
                      className={`elemento ${e.tipo} ${enSel ? "sel" : ""} ${ocupados.has(e.id) ? "agrupado" : ""}`}
                      onPointerDown={(ev) => { ev.stopPropagation(); if (e.tipo === "columna") alternarSel(e.id); }}>
                      {poligonos(e).map((poli, i) => (
                        <polygon key={i} points={poli.map((q) => `${q.x_m},${-q.y_m}`).join(" ")} />
                      ))}
                      <text x={e.x_m + radio * 2} y={-e.y_m - radio * 2} fontSize={fuente * 0.9} className="rot-elemento">{e.id}</text>
                    </g>
                  );
                })}
              </>
            )}
          </Plano>
        ) : (
          <div className="escena-proyecto" aria-label="Cimentaciones del proyecto en 3D">
            {vigente ? (
              <Suspense fallback={<p className="hint">Cargando la escena…</p>}>
                {!!Object.values(diseno!.r.acero ?? {}).some((a) => a.length) && (
                  <label className="escena-acero">
                    <input type="checkbox" checked={verAcero} onChange={(e) => setVerAcero(e.target.checked)} />
                    Mostrar el acero de los sistemas de zapatas y vigas (propuesta geométrica, no plano de obra)
                  </label>
                )}
                <Escena3DProyecto
                  acero={verAcero ? Object.values(diseno!.r.acero ?? {}).flat() : undefined}
                  piezas={Object.entries(diseno!.r.piezas).flatMap(([gid, ps]) =>
                    ps.map((p) => ({ ...p, grupo: gid, estado: diseno!.r.grupos[gid]?.estado ?? null })))}
                  lote_m={borrador.terreno.lote.map((v) => [v.x_m * aMetro, v.y_m * aMetro] as [number, number])}
                  elegido={grupoSel} onElegir={setGrupoSel} />
              </Suspense>
            ) : (
              <p className="hint escena-vacia">Diseñe la planta para ver todas las cimentaciones en 3D.</p>
            )}
          </div>
        )}
      </section>

      <footer className="cima-estado" aria-label="Barra de estado">
        <span className="acento">PROYECTO EN PLANTA</span>
        <span>{grupos.length} grupos · {aprobados.length} aprobados</span>
        <span className={libres.length ? "aviso" : "bien"}>{libres.length} sin cimentación</span>
        <span>{vigente ? `Estado: ${diseno!.r.status_label ?? "—"}` : diseno ? "Diseño de un estado anterior" : "Sin diseñar"}</span>
        <span className="derecha">Clic en una columna: seleccionar · en una cimentación: ver su grupo</span>
      </footer>
    </>
  );
}

function EstadoProyecto({ diseno, vigente, totales }: {
  diseno: DisenoPlanta | null; vigente: boolean; totales: { v: number; a: number } | null;
}) {
  if (!diseno) {
    return (
      <div className="panel">
        <h2>Estado del proyecto</h2>
        <div className="panel-body"><p className="hint">Apruebe los grupos y pulse «Diseñar planta».</p></div>
      </div>
    );
  }
  return (
    <div className="panel estado-proyecto" aria-label="Estado del proyecto">
      <h2>Estado del proyecto <Distintivo estado={diseno.estado_proyecto} rotulo={diseno.status_label} /></h2>
      <div className="panel-body">
        {!vigente && <div className="note warn" role="status">El proyecto cambió después de este diseño: vuelva a diseñar la planta.</div>}
        {totales && (
          <>
            <div className="dato"><span>Concreto</span><b>{totales.v.toFixed(2)} m³</b></div>
            <div className="dato"><span>Acero</span><b>{totales.a.toFixed(0)} kg</b></div>
            <p className="hint">Suma de las alternativas elegidas, tal como las entrega el motor.</p>
          </>
        )}
        {diseno.pendientes.map((p) => <div key={p} className="note nv">{p}</div>)}
        {Object.entries(diseno.no_disenados).map(([g, m]) => <div key={g} className="note warn">{g}: {m}</div>)}
        {diseno.interferencias.length > 0 && (
          <details open={diseno.interferencias.some((t) => t.status !== "PASS")}>
            <summary>Interferencias entre cimentaciones ({diseno.interferencias.length})</summary>
            <EntradasTraza entradas={diseno.interferencias} />
          </details>
        )}
        <div className={`note ${diseno.aviso_e030_65_1.aplica ? "info" : "pass"}`}>
          <strong>{diseno.aviso_e030_65_1.referencia}</strong> {diseno.aviso_e030_65_1.motivo} {diseno.aviso_e030_65_1.efecto}
        </div>
      </div>
    </div>
  );
}

function EntradasTraza({ entradas }: { entradas: TraceEntry[] }) {
  return (
    <ul className="traza-planta">
      {entradas.map((t) => (
        <li key={`${t.scope}:${t.id}`}>
          <span className={`distintivo ${claseEstado(t.status)}`}>{t.status}</span> {t.description}
          {t.equation_substituted && <div className="mono hint">{t.equation_substituted}</div>}
          {t.hypotheses[0] && <div className="hint">{t.hypotheses[0]}</div>}
        </li>
      ))}
    </ul>
  );
}

/** Los umbrales que faltan llegan con el nombre del campo del archivo; aquí, con el rótulo de
 * Datos de grupo, que es donde el proyectista los declara. */
const UMBRALES: Record<string, string> = {
  "criterios.holgura_minima_m": "holgura mínima entre cimentaciones",
  "criterios.distancia_busqueda_vecino_m": "distancia de búsqueda del vecino",
};

function umbralLegible(t: string): string {
  const campo = Object.keys(UMBRALES).find((k) => t.startsWith(k));
  return campo ? UMBRALES[campo] + t.slice(campo.length) : t;
}

function Propuestas({ r, ocupados, ocupado, onCrear, onCerrar }: {
  r: CandidatasPlanta; ocupados: Set<string>; ocupado: boolean;
  onCrear: (c: CandidatasPlanta["candidatas"][number]) => void; onCerrar: () => void;
}) {
  return (
    <div className="panel" aria-label="Agrupaciones propuestas">
      <h2>Agrupaciones propuestas ({r.candidatas.length})</h2>
      <div className="panel-body">
        {r.umbrales_faltantes.map((t) => <div key={t} className="note warn">Sin declarar: {umbralLegible(t)} (Datos de grupo).</div>)}
        {r.candidatas.length === 0 && <p className="hint">Ninguna regla propone agrupar: las aisladas caben y no se pisan.</p>}
        <ul className="lista-propuestas">
          {r.candidatas.map((c) => {
            const tomado = c.miembros.some((m) => ocupados.has(m));
            return (
              <li key={c.id}>
                <div><span className="regla">{c.regla}</span> <b>{NOMBRE_TIPOLOGIA_PLANTA[c.tipologia]}</b> {c.miembros.join(" + ")}</div>
                <div className="hint">{c.motivo}</div>
                {c.fuera_de_alcance && <div className="note warn">{c.fuera_de_alcance}</div>}
                <button disabled={tomado || ocupado || !!c.fuera_de_alcance} onClick={() => onCrear(c)}
                  title={tomado ? "Alguno de sus elementos ya tiene grupo" : undefined}>Crear grupo</button>
              </li>
            );
          })}
        </ul>
        {r.notas.map((n) => <p key={n} className="hint">{n}</p>)}
        <p className="hint">Las reglas solo proponen (DI-4): el grupo se crea pendiente y lo aprueba usted.</p>
        <button className="enlace" onClick={onCerrar}>Cerrar</button>
      </div>
    </div>
  );
}

function Comparacion({ c, ocupados, ocupado, onCrear, onCerrar }: {
  c: { ids: string[]; r: ComparacionPlanta }; ocupados: Set<string>; ocupado: boolean;
  onCrear: (grupos: { tipologia: TipologiaPlanta; miembros: string[] }[]) => void; onCerrar: () => void;
}) {
  const primera = c.r.orden_del_motor[0];
  return (
    <div className="panel" aria-label="Comparación de opciones">
      <h2>Opciones para {c.ids.join(", ")}</h2>
      <div className="panel-body">
        <div className="tabla-scroll">
          <table className="tabla-etabs">
            <thead><tr><th>Opción</th><th>Estado</th><th>Concreto</th><th>Acero</th><th aria-label="Crear" /></tr></thead>
            <tbody>
              {c.r.opciones.map((o) => {
                const descripcion = o.grupos.map((g) => `${NOMBRE_TIPOLOGIA_PLANTA[g.tipologia]} ${g.miembros.join("+")}`).join(" · ");
                return (
                  <tr key={o.opcion} className={o.opcion === primera ? "primera" : ""}>
                    <td>{descripcion}{o.opcion === primera && <div className="hint">Primera por el orden del motor</div>}
                      {o.grupos.flatMap((g) => [...g.motivos, ...g.datos_faltantes.map((d) => `Falta: ${d}`), ...(g.error_motor ? [g.error_motor] : []),
                        ...(g.rechazos?.motivos[0] ? [`Rechazo más frecuente: ${g.rechazos.motivos[0].motivo} (${g.rechazos.motivos[0].cuenta} de ${g.rechazos.evaluadas})`] : [])])
                        .slice(0, 3).map((m, i) => <div key={i} className="hint">{m}</div>)}</td>
                    <td><Distintivo estado={o.estado} rotulo={o.status_label} /></td>
                    <td className="num">{o.volumen_concreto_m3 != null ? `${o.volumen_concreto_m3.toFixed(2)} m³` : "—"}</td>
                    <td className="num">{o.masa_acero_kg != null ? `${o.masa_acero_kg.toFixed(0)} kg` : "—"}</td>
                    <td><button disabled={ocupado || o.estado == null || o.grupos.some((g) => g.miembros.some((m) => ocupados.has(m)))}
                      onClick={() => onCrear(o.grupos.map((g) => ({ tipologia: g.tipologia, miembros: g.miembros })))}>Crear</button></td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <p className="hint">{c.r.criterio_de_orden} Ordenar no aprueba: el estado de cada opción es el que manda.</p>
        <button className="enlace" onClick={onCerrar}>Cerrar</button>
      </div>
    </div>
  );
}

function DetalleGrupo({ g, fila, vigente, huerfano, ocupado, onDecidir, onAlternativa, onQuitar, onIndividual }: {
  g: GrupoPlanta; fila: FilaGrupoPlanta | null; vigente: boolean; huerfano: boolean; ocupado: boolean;
  onDecidir: (e: GrupoPlanta["aprobacion"]["estado"]) => void;
  onAlternativa: (alt: string | null) => void;
  onQuitar: () => void;
  onIndividual: () => void;
}) {
  const [alt, setAlt] = useState(g.alternativa_elegida ?? "");
  return (
    <div className="panel detalle-grupo" aria-label={`Detalle del grupo ${g.id}`}>
      <h2>{g.id} · {NOMBRE_TIPOLOGIA_PLANTA[g.tipologia]} · {g.miembros.join(", ")}</h2>
      <div className="panel-body">
        {huerfano && <div className="note fail">Nombra un elemento que ya no existe: quite el grupo y vuelva a crearlo.</div>}
        <div className="dato"><span>Propuesto por</span><b>{g.propuesta.origen}{g.propuesta.regla ? ` (${g.propuesta.regla})` : ""}</b></div>
        {g.propuesta.justificacion && <p className="hint">{g.propuesta.justificacion}</p>}
        <div className="fila-botones">
          <button className={g.aprobacion.estado === "aprobado" ? "primary" : ""} disabled={huerfano || g.aprobacion.estado === "aprobado"}
            onClick={() => onDecidir("aprobado")}>Aprobar</button>
          <button disabled={g.aprobacion.estado === "rechazado"} onClick={() => onDecidir("rechazado")}>Rechazar</button>
          <button disabled={g.aprobacion.estado === "pendiente"} onClick={() => onDecidir("pendiente")}>Volver a pendiente</button>
          <button onClick={onQuitar}>Quitar grupo</button>
        </div>
        <div className="combo-field">
          <label>Alternativa del motor</label>
          <div className="fila-botones">
            <input value={alt} placeholder="La elige el programa" onChange={(e) => setAlt(e.target.value)} aria-label="Alternativa elegida" />
            <button disabled={(g.alternativa_elegida ?? "") === alt.trim()} onClick={() => onAlternativa(alt.trim() || null)}>Fijar</button>
          </div>
          <p className="hint">Vacío: la primera del motor que cabe en el lote y no pisa otra sección. Fijada, si deja de existir se dice y no se sustituye.</p>
        </div>

        {!vigente && g.aprobacion.estado === "aprobado" && <p className="hint">Sin diseño vigente: pulse «Diseñar planta».</p>}
        {fila && (
          <>
            <div className="dato"><span>Estado</span><Distintivo estado={fila.estado} rotulo={fila.status_label} /></div>
            {fila.alternativa && <div className="dato"><span>Alternativa</span><b>{fila.alternativa}</b></div>}
            {fila.volumen_concreto_m3 != null && <div className="dato"><span>Concreto</span><b>{fila.volumen_concreto_m3.toFixed(2)} m³</b></div>}
            {fila.masa_acero_kg != null && <div className="dato"><span>Acero</span><b>{fila.masa_acero_kg.toFixed(0)} kg</b></div>}
            <div className="dato"><span>Aceptadas por el motor</span><b>{fila.aceptadas_por_el_motor}</b></div>
            {fila.descartadas_por_planta > 0 && <div className="dato"><span>Descartadas por no caber o pisar</span><b>{fila.descartadas_por_planta}</b></div>}
            {fila.open_tbds.length > 0 && <div className="note nv">Pendientes del motor: {fila.open_tbds.join(", ")}.</div>}
            {fila.motivos.map((m) => <div key={m} className="note warn">{m}</div>)}
            {fila.datos_faltantes.map((d) => <div key={d} className="note warn">Falta: {d}</div>)}
            {fila.fuera_de_alcance && <div className="note warn">{fila.fuera_de_alcance}</div>}
            {fila.error_motor && <div className="note fail">{fila.error_motor}</div>}
            {fila.truncado && <div className="note warn">La búsqueda se truncó: el resultado no es exhaustivo. {fila.nota_busqueda}</div>}
            {fila.rechazos && <RechazosMotor r={fila.rechazos} />}
            {fila.traza.length > 0 && (
              <details>
                <summary>Verificaciones de planta ({fila.traza.length})</summary>
                <EntradasTraza entradas={fila.traza} />
              </details>
            )}
          </>
        )}
        <button className="primary" disabled={ocupado || huerfano} onClick={onIndividual}>Ver en el diseño individual</button>
        <p className="hint">Abre este grupo con todos sus resultados, el 3D, la traza del motor y la memoria.</p>
      </div>
    </div>
  );
}
