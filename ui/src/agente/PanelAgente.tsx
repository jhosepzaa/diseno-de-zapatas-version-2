import { useEffect, useRef, useState } from "react";
import {
  abrirSesion,
  enviarMensaje,
  estadoAgente,
  herramientaEnCurso,
  responderTarjeta,
  type EstadoAgente,
  type HerramientaUsada,
  type TarjetaAgente,
} from "./api";
import "./agente.css";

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
}

function Detalle({ t }: { t: TarjetaAgente }) {
  const filas: [string, string][] = [];
  if (t.tipologia) filas.push(["Tipología", t.tipologia]);
  if (t.miembros) filas.push(["Elementos", t.miembros.join(", ")]);
  if (t.grupo) filas.push(["Grupo", t.grupo]);
  if (t.alternativa) filas.push(["Alternativa", t.alternativa]);
  if (t.lectura_etabs) filas.push(["Lectura de ETABS", t.lectura_etabs]);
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
}: {
  t: TarjetaAgente;
  onResponder: (aceptar: boolean) => void;
  ocupado: boolean;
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
      {t.estado === "pendiente" ? (
        <div className="agente-botones">
          <button type="button" className="primary" disabled={ocupado} onClick={() => onResponder(true)}>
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
}: {
  proyecto: unknown;
  onProyecto: (proyecto: unknown) => void;
}) {
  const [estado, setEstado] = useState<EstadoAgente | null>(null);
  const [errorEstado, setErrorEstado] = useState<string | null>(null);
  const [sesion, setSesion] = useState<string | null>(null);
  const [turnos, setTurnos] = useState<Turno[]>([]);
  const [tarjetas, setTarjetas] = useState<TarjetaAgente[]>([]);
  const [texto, setTexto] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [enCurso, setEnCurso] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const sondeo = useRef<number | null>(null);

  useEffect(() => {
    estadoAgente().then(setEstado, (e: Error) => setErrorEstado(e.message));
  }, []);

  useEffect(() => {
    if (!enviando || !sesion) return;
    sondeo.current = window.setInterval(() => {
      herramientaEnCurso(sesion).then(setEnCurso, () => undefined);
    }, 1000);
    return () => {
      if (sondeo.current !== null) window.clearInterval(sondeo.current);
      setEnCurso(null);
    };
  }, [enviando, sesion]);

  async function activar() {
    setError(null);
    try {
      const r = await abrirSesion(proyecto);
      setSesion(r.sesion);
    } catch (e) {
      setError((e as Error).message);
    }
  }

  async function enviar() {
    if (!sesion || !texto.trim()) return;
    const pregunta = texto.trim();
    setTexto("");
    setTurnos((t) => [...t, { rol: "proyectista", texto: pregunta }]);
    setEnviando(true);
    setError(null);
    try {
      const r = await enviarMensaje(sesion, pregunta);
      setTurnos((t) => [...t, { rol: "agente", texto: r.respuesta, herramientas: r.herramientas }]);
      setTarjetas((ts) => [...ts, ...r.tarjetas_nuevas]);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setEnviando(false);
    }
  }

  async function responder(id: string, aceptar: boolean) {
    if (!sesion) return;
    setEnviando(true);
    setError(null);
    try {
      const r = await responderTarjeta(sesion, id, aceptar);
      setTarjetas((ts) => ts.map((t) => (t.id === id ? r.tarjeta : t)));
      onProyecto(r.proyecto);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setEnviando(false);
    }
  }

  if (errorEstado) {
    return (
      <section className="agente" aria-label="Agente de proyecto">
        <p className="note">El agente no responde: {errorEstado}. El programa sigue completo en modo manual.</p>
      </section>
    );
  }
  if (!estado) return <section className="agente" aria-label="Agente de proyecto" aria-busy="true" />;

  if (!sesion) {
    return (
      <section className="agente" aria-label="Agente de proyecto">
        <h3>Agente de proyecto</h3>
        <p>
          Lee el proyecto y ETABS, prueba alternativas con el motor y te propone cambios en tarjetas.
          No calcula ni decide: cada número sale del motor y cada cambio lo aceptas tú.
        </p>
        <p className="note" role="note">
          {estado.privacidad}
        </p>
        {estado.disponible ? (
          <>
            <p className="hint">
              Modelo {estado.modelo}, esfuerzo {estado.esfuerzo}.
            </p>
            <button type="button" className="primary" onClick={activar}>
              Activar el agente
            </button>
          </>
        ) : (
          <p className="note">
            No hay clave de API en el servidor (variable ANTHROPIC_API_KEY): el agente no está disponible.{" "}
            {estado.sin_agente}
          </p>
        )}
        {error && <p className="note error">{error}</p>}
      </section>
    );
  }

  const pendientes = tarjetas.filter((t) => t.estado === "pendiente");
  return (
    <section className="agente" aria-label="Agente de proyecto">
      <h3>Agente de proyecto</h3>
      <ol className="agente-conversacion">
        {turnos.map((t, i) => (
          <li key={i} className={`agente-turno ${t.rol}`}>
            <span className="agente-rol">{t.rol === "agente" ? "Agente" : "Tú"}</span>
            <p>{t.texto}</p>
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
      {enviando && (
        <p className="agente-en-curso" role="status">
          {enCurso ? NOMBRE_HERRAMIENTA[enCurso] ?? enCurso : "El agente está pensando"}…
        </p>
      )}
      {tarjetas.length > 0 && (
        <div className="agente-tarjetas" aria-label="Propuestas del agente">
          {pendientes.length > 0 && <p className="hint">{pendientes.length} propuesta(s) esperan tu respuesta.</p>}
          {tarjetas.map((t) => (
            <TarjetaPropuesta key={t.id} t={t} ocupado={enviando} onResponder={(a) => responder(t.id, a)} />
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
          aria-label="Mensaje para el agente"
          value={texto}
          onChange={(e) => setTexto(e.target.value)}
          placeholder="Por ejemplo: ¿conviene combinar C2 y C3?"
          rows={3}
          disabled={enviando}
        />
        <button type="submit" className="primary" disabled={enviando || !texto.trim()}>
          Enviar
        </button>
      </form>
    </section>
  );
}
