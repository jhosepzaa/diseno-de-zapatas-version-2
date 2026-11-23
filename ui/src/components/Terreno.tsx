import { useEffect, useState } from "react";
import {
  fetchSitioE030, fetchTablasE030, unidadesProyectoPlanta,
  type ReferenceData, type SitioE030, type SoilInput, type TablasE030, type UnitsInput,
} from "../lib/api";
import { borradorDesdeArchivo } from "../lib/archivoPlanta";
import {
  anadirTramo, anadirTramoAlInicio, cambiarTramo, ejeCercano, ejesEnUnidad, encajarLote, grillaDesdeLote, grillaRegular,
  moverEje, posiciones, quitarPrimerTramo, quitarTramo, rotuloX, rotuloY, seguirEjes, type EjeGrilla, type Grilla,
} from "../lib/grilla";
import {
  ajustar, area, centroide, formaInicial, insertarEnLado, lado, limites, mover, perimetro, quitar,
  type FormaLote, type Vertice,
} from "../lib/lote";
import { contenidoDelBorrador, faltantes, type BorradorPlanta, type TerrenoBorrador } from "../lib/proyectoPlanta";
import Plano, { capturarPuntero, useAtajosHistorial } from "./Plano";
import { Num, SoilPanel, SteelGradeField, UnitsPanel } from "./SharedInputs";
import { INERTE } from "../lib/inerte";
import RevisionLindero from '../agente/RevisionLindero';

/**
 * Pestaña 01 · Terreno (fase 4 de docs/plan_integracion_interfaz_cima.md).
 *
 * Edita la parte `terreno` del proyecto en planta:
 * - los datos del suelo, con el mismo formulario de siempre (`SoilPanel`);
 * - el límite del lote como polígono, con una grilla de ejes que ayuda a dibujarlo;
 * - el tipo de suelo y la zona sísmica de E.030, opcionales: solo alimentan el aviso del
 *   art. 65.1 (DI-6). S, TP, TL, V̄s30 y Z no se muestran: la cimentación no los usa.
 *
 * No calcula nada de ingeniería:
 * - el aviso de E.030 art. 65.1 viene de `/api/e030/sitio` y solo informa;
 * - lados, área y perímetro son medidas del dibujo (`lib/lote.ts`);
 * - la grilla es una ayuda de dibujo (`lib/grilla.ts`): ningún cálculo la lee.
 *
 * Devuelve la cinta, el cuerpo y la barra de estado de la pestaña: ocupan las áreas «k», el
 * cuerpo y «s» de la rejilla del armazón.
 */

const PERFILES = ["S0", "S1", "S2", "S3", "S4"] as const;
const ZONAS = [4, 3, 2, 1] as const;
/** Sistemas de E.030 que decide la remisión de E.060 §21.12.3.3 (21.4 o 21.5); albañilería: solo §21.12.3.2 (AC-4). */
const SISTEMAS = [
  { v: "porticos", n: "Pórticos", t: "R0 = 8 · vigas de cimentación con E.060 §21.5" },
  { v: "dual", n: "Dual", t: "R0 = 7 · vigas de cimentación con E.060 §21.5" },
  { v: "muros_estructurales", n: "Muros", t: "Muros estructurales, R0 = 6 · vigas de cimentación con E.060 §21.4" },
  { v: "albanileria", n: "Albañilería", t: "E.070 · §21.2 no lo asigna a 21.4 ni a 21.5: solo §21.12.3.2" },
] as const;
const FORMAS: { forma: FormaLote; nombre: string }[] = [
  { forma: "rect", nombre: "Rect." }, { forma: "L", nombre: "En L" }, { forma: "trapecio", nombre: "Trapecio" },
];
/** Rejilla fina del editor, en metros (el diseño usa SNAP 0,05 m). Se lleva a la unidad del proyecto. */
const SNAP_M = 0.05;
/** Un vértice a menos de esto de un eje está «sobre» él y lo sigue cuando el eje se mueve. */
const SOBRE_EJE_M = 0.001;
/** Separación de partida de una grilla regular: un valor de dibujo, no un dato del proyecto. */
const TRAMO_INICIAL_M = 5;

type Lateral = "datos" | "terreno" | "grilla";
type Cursor = { x: number; y: number; ejeX: string | null; ejeY: string | null };

const r6 = (v: number) => Math.round(v * 1e6) / 1e6;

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
  const g = borrador.grilla ?? null;
  const [lateral, setLateral] = useState<Lateral>("datos");
  const [tablas, setTablas] = useState<TablasE030 | null>(null);
  const [sitio, setSitio] = useState<SitioE030 | null>(null);
  const [errorSitio, setErrorSitio] = useState<string | null>(null);
  const [frente, setFrente] = useState<number | null>(14);
  const [fondo, setFondo] = useState<number | null>(12);
  const [cursor, setCursor] = useState<Cursor | null>(null);
  const [revisionAbierta, setRevisionAbierta] = useState(false);
  const [convirtiendo, setConvirtiendo] = useState(false);
  const [errorUnidades, setErrorUnidades] = useState<string | null>(null);
  const [nombre, setNombre] = useState(borrador.nombre);
  useEffect(() => { setNombre(borrador.nombre); }, [borrador.nombre]);

  // Cambiar de unidades lo resuelve el motor para el proyecto entero —elementos, lote, suelo,
  // materiales, grupos y plantillas—, también a medias: el valor físico no cambia (§9 bis).
  // La grilla está en metros y no viaja en el archivo: se conserva tal cual.
  const cambiarUnidades = async (unidades: UnitsInput) => {
    setConvirtiendo(true); setErrorUnidades(null);
    try {
      const r = await unidadesProyectoPlanta(contenidoDelBorrador(borrador), unidades);
      onCambio({ ...borradorDesdeArchivo(r.proyecto), grilla: borrador.grilla });
    } catch (e) {
      setErrorUnidades(e instanceof Error ? e.message : String(e));
    } finally {
      setConvirtiendo(false);
    }
  };

  // Factor de la unidad de longitud del proyecto a metros, el que entrega el motor (§9 bis).
  const aMetro = reference?.units.length?.find((o) => o.value === u.length)?.to_si ?? 1;
  const paso = SNAP_M / aMetro;
  const ejes = g ? ejesEnUnidad(g, aMetro) : null;

  const terreno = (patch: Partial<TerrenoBorrador>) => onCambio({ ...borrador, terreno: { ...t, ...patch } });

  /** Pone, cambia o quita la grilla en UN paso del historial. Con `seguir`, los vértices que
   * estaban sobre un eje se mueven con él. */
  const ponerGrilla = (nueva: Grilla | undefined, seguir = false) => {
    let lote = t.lote;
    if (seguir && g && nueva && nueva.arrastra) {
      const antes = ejesEnUnidad(g, aMetro), despues = ejesEnUnidad(nueva, aMetro);
      const tol = SOBRE_EJE_M / aMetro;
      lote = seguirEjes(seguirEjes(lote, antes.x, despues.x, "x", tol), antes.y, despues.y, "y", tol);
    }
    onCambio({ ...borrador, grilla: nueva, terreno: lote === t.lote ? t : { ...t, lote } });
  };
  const crearDesdeLote = () => { const n = grillaDesdeLote(t.lote, aMetro); if (n) ponerGrilla(n); };

  useEffect(() => {
    let vivo = true;
    fetchTablasE030().then((x) => vivo && setTablas(x)).catch(() => undefined);
    return () => { vivo = false; };
  }, []);

  // Aviso del art. 65.1, del motor. Solo se consulta con el tipo de suelo y la zona elegidos.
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

  // Mientras la API reescribe el proyecto en las nuevas unidades, la pestaña no se edita: la
  // respuesta reemplaza el borrador entero, y lo escrito en ese intervalo se perdía (F11-14).
  const bloqueo = convirtiendo ? INERTE : {};

  return (
    <>
      <div className="cima-cinta" role="toolbar" aria-label="Herramientas de Terreno" {...bloqueo}>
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
            <button className="cima-btn" onClick={() => setRevisionAbierta(true)}>Revisar lindero</button>
          </div>
          <span className="cinta-rotulo">Forma del terreno ({u.length})</span>
        </div>
        <div className="cinta-grupo">
          <div className="cinta-fila">
            {g ? (
              <>
                <button className={`cima-btn ${g.visible ? "on" : ""}`} aria-pressed={g.visible}
                  title="Mostrar u ocultar los ejes de la grilla" onClick={() => ponerGrilla({ ...g, visible: !g.visible })}>
                  Ver ejes
                </button>
                <button className={`cima-btn ${g.iman ? "on" : ""}`} aria-pressed={g.iman}
                  title="Al arrastrar un vértice, se pega al eje más cercano"
                  onClick={() => ponerGrilla({ ...g, iman: !g.iman })}>
                  Imán
                </button>
                <button className="cima-btn" disabled={t.lote.length < 3}
                  title="Lleva cada vértice del lote a su eje más cercano"
                  onClick={() => terreno({ lote: encajarLote(t.lote, ejes!) })}>
                  Encajar lote
                </button>
              </>
            ) : (
              <button className="cima-btn" disabled={t.lote.length < 3}
                title={t.lote.length < 3 ? "Dibuje primero el lote, o cree una grilla regular en el panel «Grilla»"
                  : "Coloca un eje por cada vértice del lote"}
                onClick={() => { crearDesdeLote(); setLateral("grilla"); }}>
                Grilla del lote
              </button>
            )}
            <button className="cima-btn" title="Colocar ejes y cambiar sus separaciones" onClick={() => setLateral("grilla")}>
              Editar grilla
            </button>
          </div>
          <span className="cinta-rotulo">Grilla de ejes · ayuda de dibujo</span>
        </div>
        <div className="cinta-grupo empuja">
          <div className="cinta-fila">
            <button className="cima-btn ghost" onClick={onDeshacer} disabled={!puedeDeshacer} title="Deshacer (Ctrl+Z)">Deshacer</button>
            <button className="cima-btn ghost" onClick={onRehacer} disabled={!puedeRehacer} title="Rehacer (Ctrl+Y)">Rehacer</button>
          </div>
          <span className="cinta-rotulo">Historial</span>
        </div>
      </div>

      {revisionAbierta ? <RevisionLindero borrador={borrador} onCambio={onCambio} reference={reference}
        bloqueado={convirtiendo} onCerrar={() => setRevisionAbierta(false)} /> : <section className="terreno" aria-label="Terreno" aria-busy={convirtiendo} {...bloqueo}>
        <aside className="terreno-lateral" aria-label="Contenido seleccionado">
          <div className="terreno-cab">
            <span className="cinta-rotulo">Contenido seleccionado</span>
            <div className="seg sm" role="tablist" aria-label="Contenido del panel de terreno">
              {(["datos", "terreno", "grilla"] as Lateral[]).map((l) => (
                <button key={l} role="tab" aria-selected={lateral === l} className={lateral === l ? "on" : ""}
                  onClick={() => setLateral(l)}>
                  {l === "datos" ? "Datos" : l === "terreno" ? "Lote" : "Grilla"}
                </button>
              ))}
            </div>
          </div>

          {pendientes.length > 0 && (
            <div className="note warn" role="status">Faltan datos del proyecto: {pendientes.join(", ")}.</div>
          )}

          {lateral === "datos" && (
            <>
              <div className="panel">
                <h2>Proyecto</h2>
                <div className="panel-body">
                  <label className="campo-ancho">
                    <span>Nombre del proyecto</span>
                    <input value={nombre} aria-label="Nombre del proyecto" onChange={(e) => setNombre(e.target.value)}
                      onBlur={() => { if (nombre.trim() && nombre !== borrador.nombre) onCambio({ ...borrador, nombre: nombre.trim() }); }} />
                  </label>
                </div>
              </div>
              <UnitsPanel units={u} reference={reference} converting={convirtiendo} onChange={cambiarUnidades} />
              {errorUnidades && <div className="note fail" role="alert">{errorUnidades}</div>}
              <SoilPanel soil={t.suelo as unknown as SoilInput} units={u} prefijo="terreno-"
                onChange={(patch) => terreno({ suelo: { ...t.suelo, ...patch } })} />
              <p className="hint">
                qa, γ y Df son datos del estudio de mecánica de suelos: el programa no les da valor por defecto.
              </p>
              <div className="panel">
                <h2>Materiales del proyecto</h2>
                <div className="panel-body">
                  <Num label={`f'c (${u.strength})`} value={borrador.materiales.fc_MPa} step={1} min={0}
                    onChange={(v) => onCambio({ ...borrador, materiales: { ...borrador.materiales, fc_MPa: v != null && v > 0 ? v : null } })} />
                  <Num label={`fy (${u.strength})`} value={borrador.materiales.fy_MPa} step={1} min={0}
                    onChange={(v) => onCambio({ ...borrador, materiales: { ...borrador.materiales, fy_MPa: v != null && v > 0 ? v : null } })} />
                  <SteelGradeField prefijo="terreno-" value={borrador.materiales.steel_grade ?? null}
                    onChange={(g) => onCambio({ ...borrador, materiales: { ...borrador.materiales, steel_grade: g } })} />
                  <p className="hint">Sin valor por defecto. Los pide el archivo del proyecto, por ejemplo para
                    importar de ETABS.</p>
                </div>
              </div>
              <div className="panel">
                <h2>Sitio sísmico · opcional</h2>
                <div className="panel-body sitio-sismico">
                  <div className="seg sm" role="radiogroup" aria-label="Tipo de suelo">
                    {PERFILES.map((p) => (
                      <button key={p} role="radio" aria-checked={t.perfil_suelo === p}
                        aria-label={`${p} ${nombrePerfil(p)}`.trim()} title={nombrePerfil(p) || undefined}
                        className={t.perfil_suelo === p ? "on" : ""}
                        onClick={() => terreno({ perfil_suelo: t.perfil_suelo === p ? null : p, vs30_m_s: null })}>
                        {p}
                      </button>
                    ))}
                  </div>
                  <div className="seg sm" role="radiogroup" aria-label="Zona sísmica">
                    {ZONAS.map((z) => (
                      <button key={z} role="radio" aria-checked={t.zona_sismica === z} aria-label={`Zona ${z}`}
                        className={t.zona_sismica === z ? "on" : ""}
                        onClick={() => terreno({ zona_sismica: t.zona_sismica === z ? null : z })}>
                        Z{z}
                      </button>
                    ))}
                  </div>
                  {(["x", "y"] as const).map((eje) => {
                    const clave = eje === "x" ? "sistema_x" : "sistema_y";
                    const actual = t[clave] ?? null;
                    return (
                      <div key={eje} className="seg sm" role="radiogroup" aria-label={`Sistema sismorresistente en ${eje.toUpperCase()}`}>
                        <span className="seg-label">Sistema en {eje.toUpperCase()}</span>
                        {SISTEMAS.map((s) => (
                          <button key={s.v} role="radio" aria-checked={actual === s.v} title={s.t}
                            className={actual === s.v ? "on" : ""}
                            onClick={() => terreno({ [clave]: actual === s.v ? null : s.v })}>
                            {s.n}
                          </button>
                        ))}
                      </div>
                    );
                  })}
                  {(!t.sistema_x || !t.sistema_y) && (
                    <p className="hint">Declare el sistema de E.030 en cada dirección: decide si las vigas de cimentación
                      siguen E.060 §21.4 o §21.5 (§21.12.3.3). Sin él, su confinamiento y su cortante por capacidad quedan
                      NO VERIFICADOS.</p>
                  )}
                  {errorSitio && <div className="note fail" role="alert">{errorSitio}</div>}
                  {sitio ? (
                    <div className={`note ${sitio.art_65_1.aplica ? "info" : "pass"}`}>
                      <strong>{sitio.art_65_1.referencia}{sitio.art_65_1.aplica ? ": pide elementos de conexión" : ""}</strong>{" "}
                      {sitio.art_65_1.motivo} {sitio.art_65_1.efecto}
                    </div>
                  ) : !errorSitio && (
                    <p className="hint">
                      Tipo de suelo (E.030 Tabla Nº 2) y zona (Tabla Nº 1). Solo sirven para el aviso de
                      E.030 art. 65.1 sobre elementos de conexión: no cambian ningún cálculo de la cimentación.
                    </p>
                  )}
                </div>
              </div>
            </>
          )}

          {lateral === "terreno" && (
            <TablaVertices lote={t.lote} paso={paso} unidad={u.length}
              onLote={(lote) => terreno({ lote })} />
          )}

          {lateral === "grilla" && (
            <PanelGrilla grilla={g} aMetro={aMetro} unidad={u.length} paso={paso} hayLote={t.lote.length >= 3}
              onGrilla={ponerGrilla} onDesdeLote={crearDesdeLote}
              onEncajar={() => terreno({ lote: encajarLote(t.lote, ejes!) })}
              onContorno={() => {
                const b = { x0: ejes!.x[0], x1: ejes!.x[ejes!.x.length - 1], y0: ejes!.y[0], y1: ejes!.y[ejes!.y.length - 1] };
                terreno({ lote: [{ x_m: b.x0, y_m: b.y0 }, { x_m: b.x1, y_m: b.y0 }, { x_m: b.x1, y_m: b.y1 }, { x_m: b.x0, y_m: b.y1 }] });
              }} />
          )}
        </aside>

        <PlanoLote lote={t.lote} paso={paso} aMetro={aMetro} unidad={u.length}
          ejes={g?.visible ? ejes : null} iman={g?.iman ? ejes : null}
          onLote={(lote) => terreno({ lote })} onCursor={setCursor}
          onDeshacer={onDeshacer} onRehacer={onRehacer} />
      </section>}

      <footer className="cima-estado" aria-label="Barra de estado">
        <span className="acento">TERRENO</span>
        <span>{cursor ? `X ${cursor.x.toFixed(2)} · Y ${cursor.y.toFixed(2)} ${u.length}` : "X — · Y —"}</span>
        <span>{cursor && (cursor.ejeX || cursor.ejeY)
          ? `Sobre el eje ${[cursor.ejeX, cursor.ejeY].filter(Boolean).join(" · ")}`
          : `SNAP ${paso.toFixed(paso < 0.1 ? 2 : 0)} ${u.length}${g?.iman ? " + ejes" : ""}`}</span>
        <span>{t.lote.length >= 3 ? `${t.lote.length} vértices · ${area(t.lote).toFixed(2)} ${u.length}²` : "Sin lote"}</span>
        <span className={pendientes.length ? "aviso" : "bien"}>
          {pendientes.length ? `Faltan: ${pendientes.join(", ")}` : "Datos del terreno declarados"}
        </span>
        <span className="derecha">Arrastre vértices · «+» añade · doble clic quita · rueda: zoom · F: ajustar</span>
      </footer>
    </>
  );
}

/** Campo numérico que confirma al salir o con Intro: escribir «12.5» es UN paso del historial. */
function CampoNumero({ valor, etiqueta, paso, positivo = false, onConfirmar }: {
  valor: number; etiqueta: string; paso: number; positivo?: boolean;
  /** Devuelve `false` si rechaza el valor: el campo vuelve al vigente. */
  onConfirmar: (v: number) => void | boolean;
}) {
  const [texto, setTexto] = useState(String(valor));
  useEffect(() => { setTexto(String(valor)); }, [valor]);
  const confirmar = () => {
    const n = Number(texto);
    if (texto.trim() === "" || !Number.isFinite(n) || (positivo && n <= 0)) { setTexto(String(valor)); return; }
    if (n !== valor && onConfirmar(n) === false) setTexto(String(valor));
  };
  return (
    <input type="number" step={paso} value={texto} aria-label={etiqueta}
      onChange={(e) => setTexto(e.target.value)} onBlur={confirmar}
      onKeyDown={(e) => { if (e.key === "Enter") e.currentTarget.blur(); }} />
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
                    <td><CampoNumero valor={p.x_m} paso={paso} etiqueta={`X de V${i + 1}`}
                      onConfirmar={(x) => onLote(mover(lote, i, x, p.y_m))} /></td>
                    <td><CampoNumero valor={p.y_m} paso={paso} etiqueta={`Y de V${i + 1}`}
                      onConfirmar={(y) => onLote(mover(lote, i, p.x_m, y))} /></td>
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

/** Panel de la grilla de ejes: crearla, cambiar sus separaciones y encajar el lote en ella. */
function PanelGrilla({ grilla, aMetro, unidad, paso, hayLote, onGrilla, onDesdeLote, onEncajar, onContorno }: {
  grilla: Grilla | null; aMetro: number; unidad: string; paso: number; hayLote: boolean;
  onGrilla: (g: Grilla | undefined, seguir?: boolean) => void;
  onDesdeLote: () => void; onEncajar: () => void; onContorno: () => void;
}) {
  const [nX, setNX] = useState(3);
  const [nY, setNY] = useState(3);
  const [dX, setDX] = useState(r6(TRAMO_INICIAL_M / aMetro));
  const [dY, setDY] = useState(r6(TRAMO_INICIAL_M / aMetro));
  const enUnidad = (m: number) => r6(m / aMetro);

  if (!grilla) {
    const valida = nX >= 1 && nY >= 1 && dX > 0 && dY > 0;
    return (
      <div className="panel">
        <h2>Grilla de ejes</h2>
        <div className="panel-body grilla-panel">
          <p className="hint">
            Coloque ejes con las medidas de su plano y los vértices del lote se pegarán a ellos. Es una ayuda de
            dibujo: no entra en ningún cálculo.
          </p>
          <button className="cima-btn" disabled={!hayLote} onClick={onDesdeLote}
            title={hayLote ? "Coloca un eje por cada vértice del lote" : "Dibuje primero el lote"}>
            Crear desde el lote
          </button>
          <h3>Grilla regular</h3>
          <div className="grilla-regular">
            <label>Tramos en X
              <input type="number" min={1} step={1} value={nX} aria-label="Tramos en X"
                onChange={(e) => setNX(Math.floor(Number(e.target.value)))} />
            </label>
            <label>Separación ({unidad})
              <input type="number" min={0} step={paso} value={dX} aria-label={`Separación en X (${unidad})`}
                onChange={(e) => setDX(Number(e.target.value))} />
            </label>
            <label>Tramos en Y
              <input type="number" min={1} step={1} value={nY} aria-label="Tramos en Y"
                onChange={(e) => setNY(Math.floor(Number(e.target.value)))} />
            </label>
            <label>Separación ({unidad})
              <input type="number" min={0} step={paso} value={dY} aria-label={`Separación en Y (${unidad})`}
                onChange={(e) => setDY(Number(e.target.value))} />
            </label>
          </div>
          <button className="cima-btn" disabled={!valida}
            onClick={() => onGrilla(grillaRegular(nX, r6(dX * aMetro), nY, r6(dY * aMetro)))}>
            Crear grilla regular
          </button>
        </div>
      </div>
    );
  }

  const tabla = (eje: EjeGrilla) => {
    const tramos = eje === "x" ? grilla.tramosX_m : grilla.tramosY_m;
    const ejes = posiciones(eje === "x" ? grilla.x0_m : grilla.y0_m, tramos);
    const rotulo = eje === "x" ? rotuloX : rotuloY;
    const nombre = eje === "x" ? "vertical" : "horizontal";
    const total = tramos.reduce((s, v) => s + v, 0);
    return (
      <>
        <h3>{eje === "x" ? "Ejes verticales (a lo largo de X)" : "Ejes horizontales (a lo largo de Y)"}</h3>
        <div className="grilla-acciones">
          <button className="enlace" onClick={() => onGrilla(anadirTramoAlInicio(grilla, eje, TRAMO_INICIAL_M))}
            aria-label={`Anteponer un eje ${nombre} al primero`}>+ Añadir eje antes del {rotulo(0)}</button>
          <button className="enlace" disabled={tramos.length === 0} onClick={() => onGrilla(quitarPrimerTramo(grilla, eje))}
            aria-label={`Quitar el primer eje ${nombre}`}>− Quitar el primero</button>
        </div>
        <table className="tabla-vertices tabla-grilla">
          <thead><tr><th>Eje</th><th>{eje === "x" ? "X" : "Y"} ({unidad})</th><th>Separación al siguiente ({unidad})</th></tr></thead>
          <tbody>
            {ejes.map((p, i) => (
              <tr key={i}>
                <td>{rotulo(i)}</td>
                <td><CampoNumero valor={enUnidad(p)} paso={paso}
                  etiqueta={`Coordenada ${eje === "x" ? "X" : "Y"} del eje ${rotulo(i)}`}
                  onConfirmar={(n) => {
                    const nueva = moverEje(grilla, eje, i, r6(n * aMetro));
                    if (!nueva) return false;                 // pasaría a su vecino: se rechaza
                    onGrilla(nueva, true);
                  }} /></td>
                <td>{i < tramos.length
                  ? <CampoNumero valor={enUnidad(tramos[i])} paso={paso} positivo
                      etiqueta={`Separación entre los ejes ${rotulo(i)} y ${rotulo(i + 1)}`}
                      onConfirmar={(n) => onGrilla(cambiarTramo(grilla, eje, i, r6(n * aMetro)), true)} />
                  : <span className="hint">—</span>}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="grilla-acciones">
          <button className="enlace" onClick={() => onGrilla(anadirTramo(grilla, eje, TRAMO_INICIAL_M))}
            aria-label={`Añadir un eje ${nombre}`}>+ Añadir eje al final</button>
          <button className="enlace" disabled={tramos.length === 0} onClick={() => onGrilla(quitarTramo(grilla, eje))}
            aria-label={`Quitar el último eje ${nombre}`}>− Quitar el último</button>
          <span>Total {enUnidad(total).toFixed(2)} {unidad}</span>
        </div>
      </>
    );
  };

  return (
    <div className="panel">
      <h2>Grilla de ejes</h2>
      <div className="panel-body grilla-panel">
        <label className="check"><input type="checkbox" checked={grilla.visible}
          onChange={(e) => onGrilla({ ...grilla, visible: e.target.checked })} /> Mostrar los ejes</label>
        <label className="check"><input type="checkbox" checked={grilla.iman}
          onChange={(e) => onGrilla({ ...grilla, iman: e.target.checked })} /> Imán: los vértices se pegan a los ejes al arrastrarlos</label>
        <label className="check"><input type="checkbox" checked={grilla.arrastra}
          onChange={(e) => onGrilla({ ...grilla, arrastra: e.target.checked })} /> Al cambiar una separación, los vértices sobre un eje se mueven con él</label>

        <h3>Origen (eje A y eje 1)</h3>
        <div className="grilla-regular">
          <label>X ({unidad})
            <CampoNumero valor={enUnidad(grilla.x0_m)} paso={paso} etiqueta={`Origen X de la grilla (${unidad})`}
              onConfirmar={(n) => onGrilla({ ...grilla, x0_m: r6(n * aMetro) }, true)} />
          </label>
          <label>Y ({unidad})
            <CampoNumero valor={enUnidad(grilla.y0_m)} paso={paso} etiqueta={`Origen Y de la grilla (${unidad})`}
              onConfirmar={(n) => onGrilla({ ...grilla, y0_m: r6(n * aMetro) }, true)} />
          </label>
        </div>

        {tabla("x")}
        {tabla("y")}

        <div className="grilla-botones">
          <button className="cima-btn" disabled={!hayLote} onClick={onEncajar}
            title="Lleva cada vértice del lote a su eje más cercano">Encajar los vértices del lote</button>
          <button className="cima-btn" disabled={grilla.tramosX_m.length === 0 || grilla.tramosY_m.length === 0}
            onClick={onContorno} title="El lote pasa a ser el rectángulo exterior de la grilla">
            Usar el contorno de la grilla como lote
          </button>
          <button className="cima-btn ghost" onClick={() => onGrilla(undefined)}>Quitar la grilla</button>
        </div>
        <p className="hint">
          Las coordenadas de los ejes pueden ser negativas: si el terreno se extiende detrás del punto (0, 0) que trae
          ETABS, añada ejes antes del primero o escriba su coordenada, y use «Usar el contorno de la grilla como lote».
          Un eje no puede pasar a su vecino. Al añadir o quitar el primer eje, los rótulos se corren.
        </p>
        <p className="hint">
          La grilla es una ayuda de dibujo y se guarda en este navegador; el archivo del proyecto guarda el lote.
        </p>
      </div>
    </div>
  );
}

/** Planta del lote, sobre la planta común (`Plano`). */
function PlanoLote({ lote, paso, aMetro, unidad, ejes, iman, onLote, onCursor, onDeshacer, onRehacer }: {
  lote: Vertice[]; paso: number; aMetro: number; unidad: string;
  /** Ejes que se dibujan (grilla visible) y ejes a los que se pega el arrastre (imán), o null. */
  ejes: { x: number[]; y: number[] } | null;
  iman: { x: number[]; y: number[] } | null;
  onLote: (v: Vertice[]) => void;
  onCursor: (c: Cursor | null) => void;
  onDeshacer: () => void; onRehacer: () => void;
}) {
  const [arrastre, setArrastre] = useState<{ i: number; v: Vertice[] } | null>(null);
  const [pegado, setPegado] = useState<{ x: number | null; y: number | null }>({ x: null, y: null });
  const dibujado = arrastre?.v ?? lote;
  useAtajosHistorial(onDeshacer, onRehacer);
  const b = limites(dibujado);
  const c = centroide(dibujado);
  // La vista ajustada muestra también la grilla.
  const esquinas: Vertice[] = [];
  if (ejes && (ejes.x.length || ejes.y.length)) {
    const lim = dibujado.length >= 3 ? b : null;
    const xs = [...ejes.x, ...(lim ? [lim.x0, lim.x1] : [])], ys = [...ejes.y, ...(lim ? [lim.y0, lim.y1] : [])];
    const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    const globos = Math.max(x1 - x0, y1 - y0, 1 / aMetro) * 0.12;
    esquinas.push({ x_m: x0 - globos, y_m: y0 - globos }, { x_m: x1, y_m: y1 });
  }
  const hayAlgo = dibujado.length >= 3 || esquinas.length > 0;

  return (
    <Plano encuadre={dibujado.length >= 3 || esquinas.length ? [...lote, ...esquinas] : lote} aMetro={aMetro} unidad={unidad}
      titulo="Vista en planta" subtitulo={ejes ? "Edición del límite del terreno · grilla de ejes" : "Edición del límite del terreno"}
      ariaLabel={dibujado.length >= 3 ? `Límite del terreno de ${dibujado.length} vértices` : "Planta sin lote"}
      vacio={!hayAlgo ? "Elija una forma en la cinta —rectángulo, en L o trapecio— para empezar el lote, o cree una grilla de ejes." : null}
      onMover={(p, _e, ctx) => {
        // Cada coordenada se pega a su eje si está cerca; si no, a la rejilla fina.
        const tol = ctx.radio * 1.8;
        const ex = iman ? ejeCercano(p.x, iman.x, tol) : null, ey = iman ? ejeCercano(p.y, iman.y, tol) : null;
        const x = ex ? ex.pos : ajustar(p.x, paso), y = ey ? ey.pos : ajustar(p.y, paso);
        onCursor({ x, y, ejeX: ex ? rotuloX(ex.i) : null, ejeY: ey ? rotuloY(ey.i) : null });
        if (arrastre) {
          setArrastre({ ...arrastre, v: mover(arrastre.v, arrastre.i, x, y) });
          setPegado({ x: ex ? ex.i : null, y: ey ? ey.i : null });
        }
      }}
      // Un clic sin mover no es un paso del historial.
      onSoltar={() => { if (arrastre) { if (arrastre.v !== lote) onLote(arrastre.v); setArrastre(null); setPegado({ x: null, y: null }); } }}
      onSalir={() => onCursor(null)}>
      {({ fuente, radio }) => (
        <>
          {ejes && <EjesGrilla ejes={ejes} limites={dibujado.length >= 3 ? b : null} fuente={fuente} unidad={unidad}
            pegado={arrastre ? pegado : { x: null, y: null }} />}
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
                  onPointerDown={(e) => { e.stopPropagation(); if (capturarPuntero(e.currentTarget.ownerSVGElement, e.pointerId)) setArrastre({ i, v: lote }); }}
                  onDoubleClick={(e) => { e.stopPropagation(); onLote(quitar(lote, i)); }}>
                  <circle cx={p.x_m} cy={-p.y_m} r={radio} />
                  <text x={p.x_m + radio * 1.4} y={-p.y_m - radio * 1.4} fontSize={fuente * 0.9}>V{i + 1}</text>
                </g>
              ))}
              <text x={c.x} y={-c.y} fontSize={fuente * 1.1} textAnchor="middle" className="rotulo-lote">
                Límite del terreno
              </text>
              <text x={c.x} y={-c.y + fuente * 1.4} fontSize={fuente} textAnchor="middle" className="cota">
                {area(dibujado).toFixed(2)} {unidad}²
              </text>
            </>
          )}
        </>
      )}
    </Plano>
  );
}

/** Los ejes de la grilla con sus globos y las separaciones entre ellos. No reciben el puntero. */
function EjesGrilla({ ejes, limites: lim, fuente, unidad, pegado }: {
  ejes: { x: number[]; y: number[] }; limites: { x0: number; y0: number; x1: number; y1: number } | null;
  fuente: number; unidad: string; pegado: { x: number | null; y: number | null };
}) {
  // Cada eje cruza todo lo dibujado: los otros ejes y, si lo hay, el lote.
  const xs = [...ejes.x, ...(lim ? [lim.x0, lim.x1] : [])], ys = [...ejes.y, ...(lim ? [lim.y0, lim.y1] : [])];
  if (xs.length === 0 || ys.length === 0) return null;
  const X0 = Math.min(...xs), X1 = Math.max(...xs), Y0 = Math.min(...ys), Y1 = Math.max(...ys);
  const ext = fuente * 2.4, rb = fuente * 1.15;
  const yGlobo = -(Y0 - ext) + rb, xGlobo = X0 - ext - rb;
  return (
    <g className="grilla" pointerEvents="none" aria-label={`Grilla de ${ejes.x.length} por ${ejes.y.length} ejes`}>
      {ejes.x.map((x, i) => (
        <g key={`gx${i}`} className={pegado.x === i ? "eje on" : "eje"}>
          <line x1={x} y1={-(Y1 + ext)} x2={x} y2={-(Y0 - ext)} />
          <circle cx={x} cy={yGlobo} r={rb} />
          <text x={x} y={yGlobo + fuente * 0.34} fontSize={fuente} textAnchor="middle">{rotuloX(i)}</text>
        </g>
      ))}
      {ejes.x.slice(1).map((x, i) => (
        <text key={`dx${i}`} className="tramo" x={(x + ejes.x[i]) / 2} y={yGlobo + rb + fuente * 1.1} fontSize={fuente * 0.9}
          textAnchor="middle">{(x - ejes.x[i]).toFixed(2)}</text>
      ))}
      {ejes.y.map((y, j) => (
        <g key={`gy${j}`} className={pegado.y === j ? "eje on" : "eje"}>
          <line x1={X0 - ext} y1={-y} x2={X1 + ext} y2={-y} />
          <circle cx={xGlobo} cy={-y} r={rb} />
          <text x={xGlobo} y={-y + fuente * 0.34} fontSize={fuente} textAnchor="middle">{rotuloY(j)}</text>
        </g>
      ))}
      {ejes.y.slice(1).map((y, j) => {
        const cx = xGlobo - rb - fuente * 0.7, cy = -(y + ejes.y[j]) / 2;
        return (
          <text key={`dy${j}`} className="tramo" x={cx} y={cy} fontSize={fuente * 0.9} textAnchor="middle"
            transform={`rotate(-90 ${cx} ${cy})`}>{(y - ejes.y[j]).toFixed(2)}</text>
        );
      })}
      <title>{`Grilla de ejes, separaciones en ${unidad}`}</title>
    </g>
  );
}
