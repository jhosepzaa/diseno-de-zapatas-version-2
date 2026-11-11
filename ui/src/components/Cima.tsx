import { useRef, type ReactNode } from "react";
import type { Tipologia } from "../lib/api";
import type { Propiedades } from "../viewer3d/datos";
import BotonTema from "./BotonTema";
import IndiceSecciones from "./IndiceSecciones";
import { INERTE } from "../lib/inerte";

/**
 * Armazón con el formato del diseño CIMA: cabecera oscura, pestañas del proyecto, cinta de
 * herramientas con el selector de tipología, barra de estado, panel de propiedades, dock de
 * resultados y cajón de datos (fase 2 de docs/plan_integracion_interfaz_cima.md).
 *
 * Solo presenta. Toda la lógica —qué tipología, qué resultado, qué alternativa— vive en
 * `App.tsx`; los datos del panel llegan ya resueltos de `viewer3d/datos.ts`.
 */

// --- Glifos de planta del selector (30×18, como el diseño) ---------------------

const Glifo = ({ children }: { children: ReactNode }) => <span className="gl" aria-hidden="true">{children}</span>;

const GLIFOS: Record<Tipologia, ReactNode> = {
  aislada: (
    <Glifo>
      <i className="f" style={{ left: 9, width: 12 }} />
      <i className="c" style={{ left: 13 }} />
    </Glifo>
  ),
  combinada: (
    <Glifo>
      <i className="f" style={{ left: 1, width: 28 }} />
      <i className="c" style={{ left: 6 }} />
      <i className="c" style={{ left: 20 }} />
    </Glifo>
  ),
  conectada: (
    <Glifo>
      <i className="f" style={{ left: 0, width: 10 }} />
      <i className="f" style={{ left: 20, width: 10 }} />
      <i className="b" style={{ left: 10, width: 10 }} />
      <i className="c" style={{ left: 3 }} />
      <i className="c" style={{ left: 23 }} />
    </Glifo>
  ),
  viga: (
    <Glifo>
      <i className="b" style={{ left: 2, width: 26, height: 4, top: 7 }} />
      <i className="c" style={{ left: 2, top: 11 }} />
      <i className="c" style={{ left: 24, top: 11 }} />
    </Glifo>
  ),
};

const NOMBRES: Record<Tipologia, string> = {
  aislada: "Aislada",
  combinada: "Combinada",
  conectada: "Conectada",
  viga: "Viga",
};

const DESCRIPCION: Record<Tipologia, string> = {
  aislada: "Zapata aislada",
  combinada: "Zapata combinada",
  conectada: "Zapata conectada",
  viga: "Viga de conexión",
};

export type Pestana = "terreno" | "columnas" | "cimentacion" | "agente";

/** Pestañas del diseño CIMA. 01 y 02 editan el proyecto en planta; 03 es el diseño individual
 * hasta la fase 8. */
const PESTANAS: { id: Pestana; num: string; nombre: string; lista: boolean }[] = [
  { id: "terreno", num: "01", nombre: "Terreno", lista: true },
  { id: "columnas", num: "02", nombre: "Columnas y Placas", lista: true },
  { id: "cimentacion", num: "03", nombre: "Cimentaciones", lista: true },
  { id: "agente", num: "04", nombre: "Agente", lista: true },
];

// --- Cabecera -----------------------------------------------------------------

export function CimaHeader({
  proyecto,
  tipologia,
  onTipologia,
  unidades,
  datosAbiertos,
  onDatos,
  onGuardar,
  onAbrir,
  onCalcular,
  puedeCalcular,
  calculando,
  textoCalcular,
  conResultado,
  salud,
  ejemplo,
  onInicio,
  pestana = "cimentacion",
  onPestana,
  vistaProyecto = false,
  onVistaProyecto,
  onConvertirEnPlanta,
  planta,
  subtitulo,
  archivos,
  guia,
}: {
  proyecto: string;
  tipologia: Tipologia;
  onTipologia: (t: Tipologia) => void;
  unidades: string;
  datosAbiertos: boolean;
  onDatos: () => void;
  onGuardar: () => void;
  onAbrir: (f: File) => void;
  onCalcular: () => void;
  puedeCalcular: boolean;
  calculando: boolean;
  textoCalcular: string;
  conResultado: Record<Tipologia, boolean>;
  /** Estado de GET /api/health. Opcional: sin él no se muestra el indicador. */
  salud?: { estado: "comprobando" | "ok" | "error"; version?: string; detalle?: string };
  /** true mientras la petición de la tipología activa sea la de ejemplo. */
  ejemplo?: boolean;
  onInicio?: () => void;
  /** Pestaña visible. Con otra que no sea la 03, su cinta la pone la propia pestaña. */
  pestana?: Pestana;
  onPestana?: (p: Pestana) => void;
  /** Pestaña 03 en el proyecto en planta (fase 8): su cinta la pone esa pantalla. */
  vistaProyecto?: boolean;
  /** Vuelve del diseño individual al proyecto en planta. */
  onVistaProyecto?: () => void;
  /** Convierte el diseño individual activo en un proyecto en planta de un grupo. */
  onConvertirEnPlanta?: () => void;
  /** En las pestañas del proyecto en planta: guardar y abrir su archivo. */
  planta?: { sinGuardar: boolean; onGuardar: () => void; onAbrir: (f: File) => void };
  /** Sustituye a «Diseño individual · …» (en las pestañas del proyecto en planta). */
  subtitulo?: string;
  archivos?: ReactNode;
  guia?: ReactNode;
}) {
  return (
    <>
      <header className="cima-header">
        <div className="brand">
          <div className="mark" aria-hidden="true" />
          {onInicio ? (
            <button className="brand-btn" onClick={onInicio} title="Ir a Terreno"><b>CIMA</b></button>
          ) : (
            <b>CIMA</b>
          )}
          <div className="div" />
          <div className="brand-proyecto">
            <span className="sub" title={proyecto}>{proyecto || "Proyecto sin nombre"}</span>
            <span className="sub2">{subtitulo ?? `Diseño individual · ${DESCRIPCION[tipologia]}`}</span>
          </div>
          {ejemplo && (
            <span className="marca-ejemplo" title="La petición es la de ejemplo que trae el programa: no es un proyecto real">
              Datos de ejemplo
            </span>
          )}
          {guia}
        </div>

        <div className="acciones">
          {archivos}
          {salud && (
            <span className={`salud mini ${salud.estado}`} role="status"
              aria-label={salud.estado==='ok'?'Motor conectado':salud.estado==='error'?`Motor sin conexión${salud.detalle?`: ${salud.detalle}`:''}`:'Comprobando conexión con el motor'}
              title={salud.detalle ?? (salud.version ? `API v${salud.version}` : undefined)}>
              <span className="led" aria-hidden="true" />
              <span className="salud-txt">
                {salud.estado === "ok" ? "Motor" : salud.estado === "error" ? "Sin motor" : "…"}
              </span>
            </span>
          )}
          {planta ? (
            <>
              {planta.sinGuardar && <span className="sin-guardar" title="Hay cambios que no están en ningún archivo">● Sin guardar</span>}
              <button className="cima-btn ghost hdr" onClick={planta.onGuardar} aria-label="Guardar proyecto" title="Guardar el proyecto en planta en un archivo"><span className="bt-largo">Guardar proyecto</span><span className="bt-corto-txt" aria-hidden="true">Guardar</span></button>
              <label className="cima-btn ghost hdr" title="Abrir un proyecto en planta guardado">
                <span className="bt-largo">Abrir proyecto</span><span className="bt-corto-txt" aria-hidden="true">Abrir</span>
                <input type="file" accept=".json,application/json" hidden aria-label="Abrir un proyecto en planta"
                  onChange={(e) => {
                    const f = e.target.files?.[0];
                    e.target.value = "";
                    if (f) planta.onAbrir(f);
                  }} />
              </label>
            </>
          ) : (
            <span className="units">{unidades}</span>
          )}
          <BotonTema />
        </div>
      </header>

      <nav className="cima-pestanas" role="tablist" aria-label="Pestañas del proyecto" onKeyDown={e=>{
        if(e.altKey||e.ctrlKey||e.metaKey)return;
        if(!['ArrowRight','ArrowLeft','Home','End'].includes(e.key))return;
        const botones=Array.from(e.currentTarget.querySelectorAll<HTMLButtonElement>('button[role="tab"]:not(:disabled)'));
        const i=botones.indexOf(e.target as HTMLButtonElement);if(i<0)return;
        e.preventDefault();const j=e.key==='Home'?0:e.key==='End'?botones.length-1:(i+(e.key==='ArrowRight'?1:-1)+botones.length)%botones.length;
        botones[j]?.click();botones[j]?.focus();
      }}>
        {PESTANAS.map((p) => (
          <button
            key={p.num}
            role="tab"
            aria-selected={pestana === p.id}
            tabIndex={pestana === p.id ? 0 : -1}
            disabled={!p.lista || !onPestana && p.id !== pestana}
            title={p.lista ? undefined : "Llega con la fase 5 del plan"}
            onClick={() => onPestana?.(p.id)}
          >
            <span className="num">{p.num}</span>
            {p.nombre}
          </button>
        ))}
      </nav>

      {pestana === "cimentacion" && !vistaProyecto && <div className="cima-cinta" role="toolbar" aria-label="Herramientas de Cimentaciones">
        {onVistaProyecto && (
          <div className="cinta-grupo">
            <div className="cinta-fila">
              <button className="cima-btn" onClick={onVistaProyecto} title="Todas las cimentaciones del proyecto en planta">
                Proyecto en planta
              </button>
              {onConvertirEnPlanta && (
                <button className="cima-btn ghost" onClick={onConvertirEnPlanta}
                  title="Lleva esta cimentación al proyecto en planta como un grupo">
                  Convertir en proyecto
                </button>
              )}
            </div>
            <span className="cinta-rotulo">Proyecto</span>
          </div>
        )}
        <div className="cinta-grupo">
          <div className="cinta-fila">
            <div className="seg big" role="tablist" aria-label="Tipo de cimentación">
              {(Object.keys(NOMBRES) as Tipologia[]).map((t) => (
                <button
                  key={t}
                  role="tab"
                  aria-selected={tipologia === t}
                  className={tipologia === t ? "on" : ""}
                  onClick={() => onTipologia(t)}
                >
                  {GLIFOS[t]}
                  {NOMBRES[t]}
                  {conResultado[t] && <span className="hecho" title="Con resultado" />}
                </button>
              ))}
            </div>
          </div>
          <span className="cinta-rotulo">Tipo de cimentación</span>
        </div>

        <div className="cinta-grupo">
          <div className="cinta-fila">
            <button className={`cima-btn datos ${datosAbiertos ? "on" : ""}`} onClick={onDatos} aria-pressed={datosAbiertos}>
              Datos
            </button>
            <button className="cima-btn ghost" onClick={onGuardar} title="Guardar el proyecto en un archivo">Guardar</button>
            <label className="cima-btn ghost" title="Abrir un proyecto guardado">
              Abrir
              <input
                type="file"
                accept=".json,application/json"
                hidden
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  e.target.value = "";
                  if (f) onAbrir(f);
                }}
              />
            </label>
          </div>
          <span className="cinta-rotulo">Proyecto</span>
        </div>

        <div className="cinta-grupo empuja">
          <div className="cinta-fila">
            <button
              className="cima-btn acento"
              onClick={onCalcular}
              disabled={!puedeCalcular || calculando}
              title={puedeCalcular ? undefined : "Faltan datos obligatorios: el cajón Datos indica cuáles"}
            >
              {calculando ? "Calculando…" : textoCalcular}
            </button>
          </div>
          <span className="cinta-rotulo">Cálculo</span>
        </div>
      </div>}
    </>
  );
}

// --- Barra de estado ---------------------------------------------------------------

/** Barra inferior del diseño CIMA. Solo repite estados que la aplicación ya conoce: no
 * calcula nada ni interpreta resultados. */
export function CimaEstado({
  tipologia,
  unidades,
  listo,
  avisos,
  ejemplo,
  conResultado,
}: {
  tipologia: Tipologia;
  unidades: string;
  /** Hay datos suficientes para calcular (el mismo criterio que habilita «Calcular»). */
  listo: boolean;
  /** Avisos de datos del cajón, si los hay. */
  avisos: number;
  ejemplo: boolean;
  conResultado: boolean;
}) {
  return (
    <footer className="cima-estado" aria-label="Barra de estado">
      <span className="acento">{DESCRIPCION[tipologia].toUpperCase()}</span>
      <span>{unidades}</span>
      <span className={listo ? "bien" : "aviso"}>
        {listo ? "Datos suficientes para calcular" : "Faltan datos obligatorios"}
        {avisos > 0 ? ` · ${avisos} aviso${avisos === 1 ? "" : "s"}` : ""}
      </span>
      {ejemplo && <span className="aviso">Datos de ejemplo</span>}
      <span className="derecha">{conResultado ? "Con resultado" : "Sin resultado"}</span>
    </footer>
  );
}

// --- Panel de propiedades --------------------------------------------------------

const CLASE_ESTADO: Record<string, string> = {
  PASS: "ok", INFO: "ok", CONFORME: "ok",
  WARNING: "warn", "ACEPTADA CON OBSERVACIONES": "warn",
  "NO VERIFICADO": "nv", "NO VERIFICADA": "nv",
  FAIL: "bad", RECHAZADA: "bad",
};

export function PanelPropiedades({ p, onEditar }: { p: Propiedades; onEditar: () => void }) {
  return (
    <aside className="props" aria-label="Propiedades">
      <div className="ph">
        <div className="k">{p.codigo}</div>
        <div className="t">{p.titulo}</div>
        <div className="d">{p.descripcion}</div>
        {(p.alternativa || p.estado) && (
          <div className="ph-estado">
            {p.alternativa && <span className="alt">{p.alternativa}</span>}
            {p.estado && <span className={`est ${CLASE_ESTADO[p.estado] ?? "nv"}`}>{p.estado}</span>}
          </div>
        )}
        {p.aviso && <div className="ph-aviso">{p.aviso}</div>}
      </div>

      {p.secciones.map((s) => (
        <section key={s.titulo} className={s.resumen ? "sum" : ""}>
          <h3>{s.titulo}</h3>
          {s.filas.map((f, i) => (
            <div className="row" key={f.lb + i}>
              <span className="sym">{f.sym}</span>
              <span className="lb" title={f.lb}>{f.lb}</span>
              <span className={`ro ${f.nota ? "ro-nota" : ""}`}>{f.valor}</span>
            </div>
          ))}
        </section>
      ))}

      <div className="props-pie">
        Los valores son del motor y de sus datos de entrada: aquí no se editan. Para cambiar un
        dato, <button className="enlace" onClick={onEditar}>ábralo en Datos</button> y vuelva a calcular.
      </div>
    </aside>
  );
}

// --- Dock de resultados ------------------------------------------------------------

export type EstadoDock = "cerrado" | "medio" | "completo";

export function DockResultados({
  estado,
  onEstado,
  resumen,
  pestanas,
  children,
}: {
  estado: EstadoDock;
  onEstado: (e: EstadoDock) => void;
  resumen: ReactNode;
  /** Pestañas del contenido del dock (resultados, alternativas, traza). Opcional. */
  pestanas?: ReactNode;
  children: ReactNode;
}) {
  return (
    <section className={`dock ${estado}`} aria-label="Resultados">
      <div className="dock-bar">
        <button
          className="dock-titulo"
          onClick={() => onEstado(estado === "cerrado" ? "medio" : "cerrado")}
          aria-expanded={estado !== "cerrado"}
        >
          <span className={`chev ${estado === "cerrado" ? "" : "abierto"}`} aria-hidden="true" />
          Resultados
        </button>
        {pestanas}
        <div className="dock-resumen">{resumen}</div>
        <div className="seg sm">
          <button className={estado === "medio" ? "on" : ""} onClick={() => onEstado("medio")}>Mitad</button>
          <button className={estado === "completo" ? "on" : ""} onClick={() => onEstado("completo")}>Completo</button>
          <button className={estado === "cerrado" ? "on" : ""} onClick={() => onEstado("cerrado")}>Ocultar</button>
        </div>
      </div>
      {estado !== "cerrado" && <div className="dock-cuerpo">{children}</div>}
    </section>
  );
}

// --- Cajón de datos ------------------------------------------------------------------

export function CajonDatos({
  abierto,
  onCerrar,
  children,
  listo,
  onAvisos,
}: {
  abierto: boolean;
  onCerrar: () => void;
  children: ReactNode;
  /** Si se da, se muestra el índice de secciones con este estado de «listo para calcular». */
  listo?: boolean;
  onAvisos?: (n: number) => void;
}) {
  const cuerpo = useRef<HTMLDivElement>(null);
  return (
    // Cerrado, `inert` y no `aria-hidden`: lo saca del orden de foco y de la lectura a la vez. Con
    // `aria-hidden` el foco se quedaba dentro (en «Cerrar datos») y el navegador lo bloqueaba.
    <aside className={`cajon ${abierto ? "abierto" : ""}`} aria-label="Datos del proyecto" {...(abierto ? {} : INERTE)}>
      <div className="cajon-cab">
        <div>
          <div className="k">Entradas</div>
          <div className="t">Datos del proyecto</div>
        </div>
        <button className="cima-btn ghost" onClick={onCerrar} aria-label="Cerrar datos">Cerrar</button>
      </div>
      {listo !== undefined && <IndiceSecciones raiz={cuerpo} listo={listo} onAvisos={onAvisos} />}
      <div className="cajon-cuerpo" ref={cuerpo}>{children}</div>
    </aside>
  );
}
