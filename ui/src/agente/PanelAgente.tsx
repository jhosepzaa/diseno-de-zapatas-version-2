import { useEffect, useRef, useState } from "react";
import {
  abrirSesion,
  enviarMensaje,
  estadoAgente,
  herramientaEnCurso,
  responderTarjeta,
  sincronizarProyecto,
  type EstadoAgente,
  type HerramientaUsada,
  type TarjetaAgente,
} from "./api";
import "./agente.css";
import BarrasVerticales from './BarrasVerticales';
import InicioAgente from './InicioAgente';

/**
 * Panel del agente de proyecto (C3, DI-12).
 *
 * - Se ACTIVA A PROPÓSITO: antes de activarlo dice qué sale de la máquina.
 * - Sin clave en el servidor o sin conexión, lo dice y el programa sigue en modo manual.
 * - Las propuestas llegan como tarjetas con Aceptar y Rechazar. Solo el proyectista responde;
 *   el agente no tiene forma de aplicar nada por su cuenta.
 * - No calcula ni reinterpreta: muestra el texto del agente y lo que devolvieron las
 *   herramientas del programa.
 *
 * Se integra por contrato: recibe el proyecto v2 y avisa con `onProyecto` cuando una tarjeta
 * aceptada lo cambia. Las pestañas y el dock no se tocan.
 */

const NOMBRE_HERRAMIENTA: Record<string, string> = {
  leer_proyecto: "Leyendo el proyecto",
  leer_etabs: "Leyendo ETABS (1–4 min)",
  listar_candidatas: "Diseñando aisladas y buscando candidatas",
  comparar_alternativas: "Comparando alternativas con el motor",
  disenar_planta: "Diseñando los grupos aprobados",
  leer_pendientes: "Leyendo pendientes NO VERIFICADO",
  explicar_rechazo: "Leyendo la traza del rechazo",
  proponer: "Preparando una propuesta",
};

const ACCION: Record<string, string> = {
  importar_archivos: 'Importar F2K y Excel revisados',
  declarar_barras: 'Declarar barras verticales',
  aplicar_lindero: 'Aplicar el lindero revisado',
  aplicar_cargas_etabs: "Aplicar cargas de ETABS",
  confirmar_correspondencia: "Confirmar la correspondencia de casos",
  crear_grupo: "Crear un grupo de cimentación",
  deshacer_grupo: "Deshacer un grupo",
  elegir_alternativa: "Elegir la alternativa de un grupo",
  cambiar_dato: "Cambiar datos",
};

interface Turno {
  rol: "proyectista" | "agente";
  texto: string;
  herramientas?: HerramientaUsada[];
  errorApi?: boolean;
}

function Detalle({ t }: { t: TarjetaAgente }) {
  const filas: [string, string][] = [];
  if (t.tipologia) filas.push(["Tipología", t.tipologia]);
  if (t.miembros) filas.push(["Elementos", t.miembros.join(", ")]);
  if (t.grupo) filas.push(["Grupo", t.grupo]);
  if (t.alternativa) filas.push(["Alternativa", t.alternativa]);
  if (t.lectura_etabs) filas.push(["Lectura de ETABS", t.lectura_etabs]);
  if (t.barra_vertical) filas.push(['Barra vertical', t.barra_vertical]);
  if (t.gancho_vertical != null) filas.push(['Gancho', t.gancho_vertical ? 'Con gancho' : 'Sin gancho']);
  if (t.todos_elementos) filas.push(['Alcance', 'Todos los elementos']);
  if (t.elementos) filas.push(["Elementos", t.elementos.join(", ")]);
  if (t.correspondencia) {
    for (const k of ["CM", "CV", "SX", "SY"] as const) {
      filas.push([k, t.correspondencia[k].join(" + ") || "—"]);
    }
  }
  for (const c of t.cambios ?? []) filas.push([c.ruta, String(c.valor)]);
  if (filas.length === 0) return null;
  return (
    <dl className="agente-detalle">
      {filas.map(([k, v], i) => (
        <div key={i}>
          <dt>{k}</dt>
          <dd>{v}</dd>
        </div>
      ))}
    </dl>
  );
}

export function TarjetaPropuesta({
  t,
  onResponder,
  ocupado,
  obsoleta = false,
}: {
  t: TarjetaAgente;
  onResponder: (aceptar: boolean) => void;
  ocupado: boolean;
  obsoleta?: boolean;
}) {
  return (
    <article className={`agente-tarjeta ${t.estado}`} aria-label={`Propuesta ${t.id}`}>
      <header>
        <span className="agente-accion">{ACCION[t.accion] ?? t.accion}</span>
        <span className="agente-id">{t.id} · propuesta del agente</span>
      </header>
      <strong>{t.resumen}</strong>
      <p className="agente-justificacion">{t.justificacion}</p>
      <Detalle t={t} />
      {t.detalle_importacion && <details><summary>Elementos, cargas y traza de la importación</summary>
        <pre>{JSON.stringify(t.detalle_importacion, null, 2)}</pre>
      </details>}
      {t.detalle_lindero && <details><summary>Contorno, escala y errores de la propuesta</summary>
        <pre>{JSON.stringify(t.detalle_lindero, null, 2)}</pre>
      </details>}
      {obsoleta && t.estado === 'pendiente' && <p className="note warning">Los datos cambiaron: solicite una propuesta actualizada antes de aceptar.</p>}
      {t.estado === "pendiente" ? (
        <div className="agente-botones">
          <button type="button" className="primary" disabled={ocupado || obsoleta} onClick={() => onResponder(true)}>
            Aceptar
          </button>
          <button type="button" disabled={ocupado} onClick={() => onResponder(false)}>
            Rechazar
          </button>
        </div>
      ) : (
        <p className="hint">
          {t.estado === "aceptada" ? "Aceptada" : "Rechazada"} por el proyectista
          {t.respondida_en ? ` el ${new Date(t.respondida_en).toLocaleString()}` : ""}. Queda en el registro del proyecto.
        </p>
      )}
    </article>
  );
}

export default function PanelAgente({
  proyecto,
  onProyecto,
  prepararProyecto,
  bloqueado = false,
}: {
  proyecto: unknown;
  onProyecto: (proyecto: unknown) => void;
  prepararProyecto?: () => Promise<unknown>;
  bloqueado?: boolean;
}) {
  const [estado, setEstado] = useState<EstadoAgente | null>(null);
  const [errorEstado, setErrorEstado] = useState<string | null>(null);
  const [consultando,setConsultando]=useState(false);
  const [sesion, setSesion] = useState<{ id: string; revision: string; firma: string } | null>(null);
  const [turnos, setTurnos] = useState<Turno[]>([]);
  const [tarjetas, setTarjetas] = useState<TarjetaAgente[]>([]);
  const [texto, setTexto] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [enCurso, setEnCurso] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const sondeo = useRef<number | null>(null);
  const entrada=useRef<HTMLTextAreaElement>(null);
  const operando = useRef(false);
  const vivo = useRef(true);
  const proyectoActual = useRef(proyecto); proyectoActual.current = proyecto;
  const firma = serializar(proyecto);
  const firmaActual = useRef(firma); firmaActual.current = firma;
  const sesionActual = useRef(sesion);
  const prepararActual = useRef(prepararProyecto); prepararActual.current = prepararProyecto;

  function guardarSesion(s: typeof sesion) { sesionActual.current = s; setSesion(s); }
  async function consultarEstado(){
    setConsultando(true);
    try {const r=await estadoAgente();if(vivo.current){setEstado(r);setErrorEstado(null);}}
    catch(e){if(vivo.current)setErrorEstado(e instanceof Error?e.message:String(e));}
    finally{if(vivo.current)setConsultando(false);}
  }
  function comprobarActual(f: string) {
    if (!vivo.current || firmaActual.current !== f) throw new Error('El proyecto cambió durante la operación. No se aplicó la respuesta; sincronice con los datos actuales.');
  }
  async function validar(f: string) {
    const p = prepararActual.current ? await prepararActual.current() : proyectoActual.current;
    comprobarActual(f); return p;
  }
  async function sincronizar(f: string) {
    let s = sesionActual.current;
    if (!s) throw new Error('Active primero el agente.');
    if (s.firma !== f) {
      const p = await validar(f);
      const r = await sincronizarProyecto(s.id, p, s.revision);
      s = { ...s, revision: r.revision, firma: f };
      guardarSesion(s); comprobarActual(f);
    }
    return s;
  }

  useEffect(() => {
    vivo.current = true;
    estadoAgente().then(r => { if (vivo.current) setEstado(r); }, (e: Error) => { if (vivo.current) setErrorEstado(e.message); });
    return () => { vivo.current = false; };
  }, []);

  useEffect(() => {
    if (!enviando || !sesion) return;
    sondeo.current = window.setInterval(() => {
      herramientaEnCurso(sesion.id).then(r => { if (vivo.current) setEnCurso(r); }, () => undefined);
    }, 1000);
    return () => {
      if (sondeo.current !== null) window.clearInterval(sondeo.current);
      setEnCurso(null);
    };
  }, [enviando, sesion]);

  async function activar() {
    if (operando.current || bloqueado) return;
    operando.current = true; setEnviando(true); setError(null);
    const f = firmaActual.current;
    try {
      const p = await validar(f);
      const r = await abrirSesion(p);
      comprobarActual(f);
      guardarSesion({ id: r.sesion, revision: r.revision, firma: f });
    } catch (e) {
      if (vivo.current) setError((e as Error).message);
    } finally { operando.current = false; if (vivo.current) setEnviando(false); }
  }

  async function enviar() {
    if (!sesion || !texto.trim() || operando.current || bloqueado) return;
    operando.current = true;
    const pregunta = texto.trim();
    const f = firmaActual.current;
    setEnviando(true);
    setError(null);
    try {
      const s = await sincronizar(f);
      comprobarActual(f); setTexto('');
      setTurnos((t) => [...t, { rol: 'proyectista', texto: pregunta }]);
      const r = await enviarMensaje(s.id, pregunta, s.revision);
      comprobarActual(f);
      guardarSesion({ ...s, revision: r.revision });
      setTurnos((t) => [...t, { rol: "agente", texto: r.respuesta, herramientas: r.herramientas, errorApi: r.error_api }]);
      setTarjetas((ts) => [...ts, ...r.tarjetas_nuevas]);
    } catch (e) {
      if (vivo.current) { setError((e as Error).message); setTexto(pregunta); }
    } finally {
      operando.current = false; if (vivo.current) setEnviando(false);
    }
  }

  async function responder(id: string, aceptar: boolean) {
    if (!sesion || operando.current || bloqueado) return;
    operando.current = true;
    const f = firmaActual.current;
    setEnviando(true);
    setError(null);
    try {
      const t = tarjetas.find(t => t.id === id);
      const anterior = sesionActual.current;
      if (aceptar && (!anterior || anterior.firma !== f || t?.revision_proyecto !== anterior.revision)) {
        throw new Error('La propuesta corresponde a otros datos. Solicite una propuesta actualizada.');
      }
      const s = await sincronizar(f);
      const r = await responderTarjeta(s.id, id, aceptar, s.revision);
      guardarSesion({ ...s, revision: r.revision, firma: '' });
      comprobarActual(f);
      onProyecto(r.proyecto);
      guardarSesion({ ...s, revision: r.revision, firma: serializar(r.proyecto) });
      setTarjetas((ts) => ts.map((t) => (t.id === id ? r.tarjeta : t)));
    } catch (e) {
      if (vivo.current) setError((e as Error).message);
    } finally {
      operando.current = false; if (vivo.current) setEnviando(false);
    }
  }

  if (errorEstado) {
    return (
      <section className="agente" aria-label="Agente de proyecto">
        <p className="note">El agente no responde: {errorEstado}. El programa sigue completo en modo manual.</p>
        <button type="button" disabled={consultando} onClick={()=>void consultarEstado()}>{consultando?'Comprobando…':'Reintentar conexión'}</button>
      </section>
    );
  }
  if (!estado) return <section className="agente" aria-label="Agente de proyecto" aria-busy="true"><p role="status">Comprobando la disponibilidad del agente…</p></section>;

  if (!sesion) {
    return (
      <section className="agente" aria-label="Agente de proyecto">
        <InicioAgente/>
        <BarrasVerticales proyecto={proyecto} onProyecto={onProyecto} bloqueado={bloqueado || enviando} />
        <p>
          Lee el proyecto y ETABS, prueba alternativas con el motor y te propone cambios en tarjetas.
          No calcula ni decide: cada número sale del motor y cada cambio lo aceptas tú.
        </p>
        <p className="agente-privacidad" role="note">
          {estado.privacidad}
        </p>
        {estado.disponible ? (
          <>
            <p className="hint">
              Modelo {estado.modelo}, esfuerzo {estado.esfuerzo}.
            </p>
            <button type="button" className="primary" disabled={enviando || bloqueado} onClick={activar}>
              Activar el agente
            </button>
          </>
        ) : (
          <div className="agente-preparacion"><h4>El diseño manual ya está disponible</h4><p className="note">
            No hay clave de API en el servidor (variable ANTHROPIC_API_KEY): el agente no está disponible.{" "}
            {estado.sin_agente}
          </p><ol><li>En Windows, abre Configuración y busca «Editar las variables de entorno de esta cuenta». Crea la variable de usuario <code>ANTHROPIC_API_KEY</code> con tu clave, fuera del programa.</li><li>Cierra el programa y vuelve a abrir <code>Abrir programa.bat</code> para que el servidor reciba la variable.</li><li>Pulsa «Comprobar disponibilidad» y revisa el aviso de privacidad antes de activar el agente. La clave no se pega aquí. Tampoco en el chat ni en el proyecto.</li></ol><button type="button" disabled={consultando} onClick={()=>void consultarEstado()}>{consultando?'Comprobando…':'Comprobar disponibilidad'}</button></div>
        )}
        {error && <p className="note error">{error}</p>}
      </section>
    );
  }

  const pendientes = tarjetas.filter((t) => t.estado === "pendiente");
  return (
    <section className="agente" aria-label="Agente de proyecto">
      <h3>Agente de proyecto</h3>
      <BarrasVerticales proyecto={proyecto} onProyecto={onProyecto} bloqueado={bloqueado || enviando} />
      <button type="button" disabled={enviando} onClick={() => { guardarSesion(null); setTurnos([]); setTarjetas([]); setError(null); }}>Finalizar conversación</button>
      {sesion.firma !== firma && <p className="note warning">El proyecto cambió. El próximo mensaje sincronizará los datos actuales; las propuestas anteriores deben revisarse de nuevo.</p>}
      <ol className="agente-conversacion">
        {turnos.map((t, i) => (
          <li key={i} className={`agente-turno ${t.rol}`}>
            <span className="agente-rol">{t.rol === "agente" ? "Agente" : "Tú"}</span>
            <p role={t.errorApi ? 'alert' : undefined} className={t.errorApi ? 'note error' : undefined}>{t.texto}</p>
            {t.herramientas && t.herramientas.length > 0 && (
              <ul className="agente-herramientas" aria-label="Herramientas usadas">
                {t.herramientas.map((h, j) => (
                  <li key={j} className={h.ok ? "ok" : "error"}>
                    {NOMBRE_HERRAMIENTA[h.herramienta] ?? h.herramienta}
                    {!h.ok && h.error ? ` — ${h.error}` : ""}
                  </li>
                ))}
              </ul>
            )}
          </li>
        ))}
      </ol>
      {turnos.length===0&&<div className="agente-sugerencias" aria-label="Ideas para iniciar la conversación">{['Resume mi proyecto y los datos pendientes.','Explica las limitaciones antes de diseñar.','¿Qué debo revisar antes de aprobar un grupo?'].map(p=><button type="button" key={p} disabled={enviando||bloqueado} onClick={()=>{setTexto(p);entrada.current?.focus();}}>{p}</button>)}</div>}
      {enviando && (
        <p className="agente-en-curso" role="status">
          {enCurso ? NOMBRE_HERRAMIENTA[enCurso] ?? enCurso : "El agente está pensando"}…
        </p>
      )}
      {tarjetas.length > 0 && (
        <div className="agente-tarjetas" aria-label="Propuestas del agente">
          {pendientes.length > 0 && <p className="hint">{pendientes.length} propuesta(s) esperan tu respuesta.</p>}
          {tarjetas.map((t) => (
            <TarjetaPropuesta key={t.id} t={t} ocupado={enviando || bloqueado}
              obsoleta={sesion.firma !== firma || t.revision_proyecto !== sesion.revision} onResponder={(a) => responder(t.id, a)} />
          ))}
        </div>
      )}
      {error && <p className="note error">{error}</p>}
      <form
        className="agente-entrada"
        onSubmit={(e) => {
          e.preventDefault();
          void enviar();
        }}
      >
        <textarea
          ref={entrada}
          aria-label="Mensaje para el agente"
          value={texto}
          onChange={(e) => setTexto(e.target.value)}
          placeholder="Por ejemplo: ¿conviene combinar C2 y C3?"
          rows={3}
          disabled={enviando || bloqueado}
        />
        <button type="submit" className="primary" disabled={enviando || bloqueado || !texto.trim()}>
          Enviar
        </button>
      </form>
    </section>
  );
}

function serializar(p: unknown): string {
  return JSON.stringify(p, (_k, v) => v && typeof v === 'object' && !Array.isArray(v)
    ? Object.fromEntries(Object.keys(v).sort().map(k => [k, v[k]])) : v);
}
