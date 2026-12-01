import { UNIDADES_APUNTES } from "./lib/unidadesPredeterminadas";
import SteelWorkspace, { emptySteel } from "./steel/SteelWorkspace";
import { Suspense, lazy, useCallback, useEffect, useMemo, useRef, useState } from "react";
import DetailChecks, { emptySession } from "./detail/DetailChecks";
import InputPanel from "./components/InputPanel";
import BeamInputPanel from "./components/BeamInputPanel";
import BeamResultsView from "./components/BeamResultsView";
import CombinedInputPanel from "./components/CombinedInputPanel";
import CombinedResultsView from "./components/CombinedResultsView";
import ConnectedInputPanel from "./components/ConnectedInputPanel";
import ConnectedResultsView from "./components/ConnectedResultsView";
import ResultsView from "./components/ResultsView";
import DobleProyecto from "./agente/DobleProyecto";
import GuiaProyecto from './agente/GuiaProyecto';
import './agente/experiencia.css';
import { CajonDatos, CimaEstado, CimaHeader, DockResultados, PanelPropiedades, type EstadoDock, type Pestana } from "./components/Cima";
import ColumnasPlacas from "./components/ColumnasPlacas";
import PestanaAgente from "./components/PestanaAgente";
import ProyectoCimentaciones from "./components/ProyectoCimentaciones";
import DocumentacionEnlaces from "./components/DocumentacionEnlaces";
import "./agente/archivos.css";
import {
  anotarRecientePlanta, borradorDesdeArchivo, contenidoDelBorrador, descargar, leerRecientesPlanta, marcarGuardado,
  nombreDeArchivoPlanta, quitarRecientePlanta, sinGuardar, type RecientePlanta,
} from "./lib/archivoPlanta";
import Terreno from "./components/Terreno";
import { deshacer, historial, registrar, rehacer } from "./lib/lote";
import { borradorVacio, recordarPlanta, recuperarPlanta, type BorradorPlanta } from "./lib/proyectoPlanta";
// Carga diferida: three y @react-three se descargan solo al dibujar.
const FoundationViewer = lazy(() => import("./components/FoundationViewer"));
import { type SaludUI } from "./components/Inicio";
import RielTecnico, { type DestinoRiel } from "./components/RielTecnico";
import ComparadorAlternativas from "./components/ComparadorAlternativas";
import MetradosView from "./components/MetradosView";
import ExploradorTraza, { type FuenteTraza } from "./components/ExploradorTraza";
import {
  alternativasCombinada,
  alternativasConectada,
  modeloAislada,
  modeloCombinada,
  modeloConectada,
  modeloViga,
  propiedadesAislada,
  propiedadesCombinada,
  propiedadesConectada,
  propiedadesViga,
} from "./viewer3d/datos";
import {
  fetchReference,
  runBeamDesign,
  runCombinedDesign,
  runConnectedDesign,
  runDesign,
  rewriteUnits,
  type BeamDesignRequest,
  type BeamDesignResponse,
  type CombinedDesignRequest,
  type CombinedDesignResponse,
  type ConnectedDesignRequest,
  type DisenoPlanta,
  abrirArchivoPlanta,
  prepararArchivoPlanta,
  type ConnectedDesignResponse,
  type DesignRequest,
  type DesignResponse,
  type ReferenceData,
  type Tipologia,
  type TipologiaPlanta,
  type UnitsInput,
} from "./lib/api";
import { crearFormateador } from "./lib/units";
import { FORMATO, abrirProyecto, guardarProyecto, recordar, recuperar } from "./lib/project";
import { normalizarColumnas } from "./lib/columna";
import { coincideConEjemplo } from "./lib/ejemplos";
import {
  anotarCalculo,
  anotarPeticion,
  leerRecientes,
  quitarReciente,
  resumenAislada,
  resumenCombinada,
  resumenConectada,
  resumenViga,
  type ProyectoReciente,
} from "./lib/recientes";
import { fetchSalud } from "./lib/catalogo";
import { abrirMemoria } from "./lib/memoria";

/** Cómo se llama cada tipología en la pantalla. Un solo sitio. */
const NOMBRE_TIPOLOGIA: Record<Tipologia, string> = {
  aislada: "Zapata aislada",
  combinada: "Zapata combinada",
  conectada: "Cimentación conectada",
  viga: "Viga de conexión",
};


/** Materiales de los apuntes: f'c = 210 y fy = 4200 kgf/cm², concreto de 2,4 tonf/m³. */
const MATERIALES_APUNTES = { fc_MPa: 210, fy_MPa: 4200, bar_type: "corrugada", concrete_unit_weight_kNm3: 2.4 };

/**
 * Suelo de los ejemplos de los apuntes: σadm bruta, γ = 1,8 tonf/m³ y el +30 % de σadm en
 * los estados con sismo que aplican los apuntes (E.060 §15.2.4).
 */
function sueloApuntes(qadm: number, Df: number, notas: string) {
  return {
    qadm_kPa: qadm, pressure_basis: "BRUTA" as const, gamma_kNm3: 1.8, Df_m: Df,
    mu_friction_soil_concrete: null, cohesion_kPa: null,
    FS_sliding_required: null, FS_overturning_required: null,
    use_effective_area_e050_art28: false, qadm_declared_for_effective_area: false,
    allow_temporary_increase_30pct: true, allow_seismic_reduction_80pct: false,
    founded_on_rock: false,
    surcharge_kPa: 0,
    source_notes: notas,
  };
}

/**
 * Casos de ejemplo del modo por tipos (2026-10-23): CM, CV y sismo en X y en Y, cada uno con
 * P, Mx y My, en las unidades de la petición. Desde el 2026-10-27 los ejemplos son los
 * problemas resueltos de Aragón CR2 (proyectos en `proyectos/Aragon-CR2-*`, contraste en
 * `docs/aragon_ejemplos_2026_10_27.md`). El sismo va a nivel de RESISTENCIA: cuando los
 * apuntes lo dan en servicio, se carga ×1,25, que reproduce E.060 §9.2.3 (9-4a) y (9-4b).
 */
type Terna = [number, number, number];
function casosEjemplo(cm: Terna, cv: Terna, sx: Terna, sy: Terna) {
  const caso = (name: string, kind: string, level: string | null, [P, Mx, My]: Terna) => ({
    name, kind, level, P_kN: P, Mx_kNm: Mx, My_kNm: My, Hx_kN: 0, Hy_kN: 0,
  });
  return [
    caso("CM", "CM", null, cm), caso("CV", "CV", null, cv),
    caso("SX", "CS", "RESISTENCIA", sx), caso("SY", "CS", "RESISTENCIA", sy),
  ];
}

const DEFAULT_COMBINED: CombinedDesignRequest = {
  project_name: "Aragón CR2 §3.5 — zapata combinada",
  columns: [
    {
      label: "C1", shape: "cuadrada", bx_m: 0.5, by_m: 0.5,
      distance_from_first_m: 0, transverse_offset_m: 0,
      combinations: [],
      // Sismo de servicio de los apuntes (P −10, M 50) ×1,25.
      load_cases: casosEjemplo([80, 6, 0], [30, 2.5, 0], [-12.5, 62.5, 0], [0, 0, 0]),
    },
    {
      label: "C2", shape: "cuadrada", bx_m: 0.5, by_m: 0.5,
      distance_from_first_m: 5, transverse_offset_m: 0,
      combinations: [],
      // Sismo de servicio de los apuntes (P 10, M 70) ×1,25.
      load_cases: casosEjemplo([160, -2, 0], [60, -0.5, 0], [12.5, 87.5, 0], [0, 0, 0]),
    },
  ],
  combination_set: "E060_E030",
  materials: MATERIALES_APUNTES,
  soil: sueloApuntes(1.5, 1.5, "Aragón CR2 §3.5: σadm = 1,5 kg/cm² a 1,50 m. Sismo de los apuntes en servicio, cargado ×1,25 (E.060 §9.2.3)."),
  search: {
    length_min_m: 6.8, length_max_m: 7.8, length_step_m: 0.2,
    width_min_m: 3.6, width_max_m: 4.4, width_step_m: 0.2,
    h_min_m: 0.65, h_max_m: 0.95, h_step_m: 0.05,
    // C1 al ras del lindero, como en los apuntes: su cara exterior es el borde de la zapata.
    first_column_edge_distance_m: 0.25,
    longitudinal_direction: "X",
    auto_ranges: true,
  },
  // Sin declarar a propósito: la tabla de §7.7.1 no da un valor único para la cara
  // superior, así que el usuario debe elegir antes de poder calcular.
  top_cover: { case: null, explicit_mm: null },
  units: UNIDADES_APUNTES,
  top_n: 5,
};

/**
 * Cimentacion conectada por defecto.
 *
 * Las CUATRO declaraciones de modelacion quedan VACIAS a proposito: el modelo de
 * analisis (TBD-C1), el reparto del par (TBD-C11) y los dos modos de la viga (TBD-C4 y
 * TBD-C5) no los elige el programa, porque ninguna norma arbitra entre las opciones.
 * El panel deshabilita el boton de calcular hasta que el proyectista las declare.
 * Rellenarlas con un valor por defecto seria decidir por el sin decirselo.
 */
const DEFAULT_CONNECTED: ConnectedDesignRequest = {
  project_name: "Aragón CR2 §3.6 problema 1 — zapata conectada",
  analysis_model: "",
  couple_transfer_mode: "",
  exterior: {
    label: "Z1", shape: "cuadrada", bx_m: 0.5, by_m: 0.5,
    // Gancho declarado en la zapata de lindero, como la petición de contrato: sin él
    // ninguna barra recta se desarrolla hacia el lindero (E.060 §15.6.2) y el ejemplo no
    // tenía solución (docs/diagnostico_conectada_ejemplo_2026_10_23.md).
    hook_type_x: "90", hook_type_y: "90",
    combinations: [],
    // Sismo de servicio de los apuntes (Ms = 90 tonf·m) ×1,25.
    load_cases: casosEjemplo([60, 4, 0], [25, 1.5, 0], [0, 112.5, 0], [0, 0, 0]),
  },
  interior: {
    label: "Z2", shape: "cuadrada", bx_m: 0.5, by_m: 0.5,
    combinations: [],
    load_cases: casosEjemplo([120, 0, 0], [50, 0, 0], [0, 0, 0], [0, 0, 0]),
  },
  combination_set: "E060_E030",
  anchor: { edge: "X_MIN", face_clearance_m: 0 },
  beam: { b_m: 0.35, h_m: 1.2, d_m: 1.1, support_mode: "", self_weight_mode: "",
    stiffness_declaration: null,
          concrete_unit_weight_kNm3: 2.4 },
  axis_distance_m: 6,
  longitudinal_axis: "X",
  materials: MATERIALES_APUNTES,
  soil: sueloApuntes(1.8, 0.8, "Aragón CR2 §3.6 problema 1: σadm = 1,8 kg/cm². Los apuntes no dan Df: se usa 0,80 m, el mínimo de E.050 art. 26.2. Sismo en servicio, cargado ×1,25 (E.060 §9.2.3)."),
  search: {
    // Rango MANUAL alrededor de la geometría de los apuntes: la búsqueda automática de la
    // conectada no encuentra ternas en este problema (hallazgo AR-3,
    // docs/aragon_ejemplos_2026_10_27.md). Mismo peralte en las dos zapatas, como el libro.
    ext_long_min_m: 1.2, ext_long_max_m: 2.0, ext_long_step_m: 0.2,
    ext_transv_min_m: 3.6, ext_transv_max_m: 5.0, ext_transv_step_m: 0.2,
    int_long_min_m: 2.8, int_long_max_m: 3.6, int_long_step_m: 0.2,
    int_transv_min_m: 2.8, int_transv_max_m: 3.6, int_transv_step_m: 0.2,
    h_min_m: 0.6, h_max_m: 0.8, h_step_m: 0.1,
    // Editable, y a la vista en el panel: no es un limite del producto.
    max_systems: 3000,
    same_depth_both_footings: true,
    auto_ranges: false,
  },
  units: UNIDADES_APUNTES,
  top_n: 5,
};

/**
 * Viga de conexion por defecto. Los momentos y el cortante corresponden al problema 1
 * de Aragon §3.6, que se mantiene como benchmark permanente del motor.
 *
 * El perfil de suelo y la zona sismica se dejan SIN DECLARAR a proposito: E.030 art.
 * 65.1 se dispara con (S3 o S4) Y (Zona 3 o 4), y suponerlos ocultaria al usuario que
 * esa condicion no se comprobo.
 */
const DEFAULT_BEAM: BeamDesignRequest = {
  project_name: "Viga de conexion VC-1",
  b_m: 0.35,
  h_m: 1.2,
  d_m: 1.1,
  clear_span_m: 5.5,
  // Valores físicos de siempre, expresados en tonf (Mu⁻ = 140,6 tonf·m, el de los apuntes).
  Mu_negative_kNm: 140.6,
  Mu_positive_kNm: 30.6,
  Vu_kN: 22.4,
  sum_Pu_kN: 126.4,
  longitudinal_db_mm: 25.4,
  stirrup_diameter_mm: 9.525,
  n_legs: 2,
  fyt_MPa: null,
  materials: MATERIALES_APUNTES,
  soil: sueloApuntes(1.8, 0.8, "Aragón CR2 §3.6 problema 1."),
  seismic: {
    soil_profile: null,
    seismic_zone: null,
    part_of_lateral_force_system: false,
    lateral_system: null,
  },
  units: UNIDADES_APUNTES,
};

const DEFAULT_REQUEST: DesignRequest = {
  project_name: "Aragón CR2 §3.4.1 — zapata aislada",
  column: { shape: "cuadrada", bx_m: 0.45, by_m: 0.45 },
  materials: MATERIALES_APUNTES,
  soil: sueloApuntes(2.2, 1.0, "Aragón CR2 §3.4.1: σadm = 2,2 kg/cm² a 1 m de profundidad. Sismo del enunciado en condición última."),
  search: {
    // null = automatico. Por defecto se dejan libres B, L y h.
    B_min_m: null, B_max_m: null, B_step_m: 0.1,
    L_min_m: null, L_max_m: null, L_step_m: 0.1,
    max_LB_ratio: 2.0,
    h_min_m: null, h_max_m: null, h_step_m: 0.05,
    cover_override_mm: null,
    hook_type_x: "ninguno", hook_type_y: "ninguno",
  },
  units: UNIDADES_APUNTES,
  combinations: [],
  // Sismo del enunciado en condición ÚLTIMA: entra tal cual.
  load_cases: casosEjemplo([100, 8, 0], [60, 5, 0], [15, 65, 0], [10, 0, 50]),
  combination_set: "E060_E030",
  top_n: 5,
  min_depth_interpretation: "EFFECTIVE_DEPTH",
};

/**
 * Datos de EJEMPLO de cada tipología: los que se cargan la primera vez o con «Cargar
 * ejemplo». No son un proyecto real; la interfaz los rotula mientras no se modifiquen.
 */
const EJEMPLO: Record<Tipologia, unknown> = {
  aislada: DEFAULT_REQUEST,
  combinada: DEFAULT_COMBINED,
  conectada: DEFAULT_CONNECTED,
  viga: DEFAULT_BEAM,
};
const esEjemplo = (t: Tipologia, peticion: unknown) => coincideConEjemplo(EJEMPLO[t], peticion);

export default function App() {
  const [request, setRequest] = useState<DesignRequest>(() => recuperar<DesignRequest>("aislada") ?? DEFAULT_REQUEST);
  const [result, setResult] = useState<DesignResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [running, setRunning] = useState(false);
  const [reference, setReference] = useState<ReferenceData | null>(null);

  // Tipología activa. La aislada y la combinada tienen modelos de entrada distintos
  // —una columna frente a N— así que cada una lleva su propio estado en vez de
  // forzarlas a compartir uno.
  const [tipologia, setTipologia] = useState<
    "aislada" | "combinada" | "conectada" | "viga"
  >("aislada");
  const [combRequest, setCombRequest] = useState<CombinedDesignRequest>(() => recuperar<CombinedDesignRequest>("combinada") ?? DEFAULT_COMBINED);
  const [combResult, setCombResult] = useState<CombinedDesignResponse | null>(null);
  const [connRequest, setConnRequest] = useState<ConnectedDesignRequest>(() => recuperar<ConnectedDesignRequest>("conectada") ?? DEFAULT_CONNECTED);
  const [connResult, setConnResult] = useState<ConnectedDesignResponse | null>(null);
  const [beamRequest, setBeamRequest] = useState<BeamDesignRequest>(() => recuperar<BeamDesignRequest>("viga") ?? DEFAULT_BEAM);
  const [beamResult, setBeamResult] = useState<BeamDesignResponse | null>(null);

  // Cambio de unidades (2026-09-23). La interfaz NO convierte: manda la peticion al
  // motor y la recibe reescrita, de modo que el valor fisico del dato no cambia. Si la
  // conversion falla, la peticion se queda como estaba —incluidas las unidades—: cambiar
  // el rotulo sin convertir el numero seria cambiar el dato en silencio.
  const [convirtiendo, setConvirtiendo] = useState(false);

  // --- Guardar y abrir proyectos (2026-09-24) -------------------------------
  // Un proyecto es la PETICIÓN de una tipología: lo que el motor necesita para
  // reproducir el cálculo. No se guardan los resultados, que se recalculan al abrirlo;
  // así lo que se ve corresponde siempre al motor de hoy. Ver `lib/project.ts`.
  const [avisoProyecto, setAvisoProyecto] = useState<string | null>(null);
  // --- Armazón CIMA ---
  const [datosAbiertos, setDatosAbiertos] = useState(true);
  const [dock, setDock] = useState<EstadoDock>("cerrado");
  const [selAislada, setSelAislada] = useState(0);
  // Alternativa de la combinada que muestran el visor, las propiedades y la traza: una sola
  // selección, como `selAislada` (2026-10-22).
  const [selCombinada, setSelCombinada] = useState(0);
  // Terna de la conectada que muestran el visor y las propiedades (fase 5, 2026-10-23).
  const [selConectada, setSelConectada] = useState(0);
  // --- Interfaz integral (2026-10-13): inicio, riel, pestañas del dock ---

  // Fase 4: la pestaña visible y el borrador del proyecto en planta, con su historial de
  // deshacer (80 pasos). La pestaña 03 sigue siendo el diseño individual.
  const [pestana, setPestana] = useState<Pestana>(() => (new URLSearchParams(location.search).has("etabs") ? "columnas" : "terreno")); // deep link from PIRQA
  // La pestaña 04 se monta la primera vez que se abre y ya no se desmonta.
  const [agenteAbierto, setAgenteAbierto] = useState(false);
  if (pestana === "agente" && !agenteAbierto) setAgenteAbierto(true);
  // Pestaña 03 (fase 8): las cimentaciones del proyecto en planta, o el diseño individual de
  // una cimentación. Arranca en el proyecto si ya tiene columnas.
  const [vista03, setVista03] = useState<"proyecto" | "individual" | "doble">(
    () => (recuperarPlanta()?.elementos.length ? "proyecto" : "individual"));
  const [peticionDoble,setPeticionDoble]=useState<Record<string,unknown>|null>(null);
  // Último diseño de la planta: sobrevive a ir y volver del diseño individual.
  const [disenoPlanta, setDisenoPlanta] = useState<{ firma: string; r: DisenoPlanta } | null>(null);
  const [planta, setPlanta] = useState(() => historial(recuperarPlanta() ?? borradorVacio()));
  // La grilla de dibujo del terreno no va en el archivo del proyecto: lo que devuelve la API o una
  // tarjeta del agente no la trae. Se conserva la vigente, salvo que el cambio la nombre (Terreno).
  const cambiarPlanta = useCallback((b: BorradorPlanta) => setPlanta((h) => registrar(
    h, "grilla" in b ? b : { ...b, grilla: h.presente.grilla })), []);
  useEffect(() => { recordarPlanta(planta.presente); }, [planta.presente]);
  // Un proyecto que empezó sin columnas y recibe la primera (a mano, de ETABS o del agente) pasa
  // a abrir la pestaña 03 en el proyecto, como si se hubiera abierto ya con columnas. Antes se
  // quedaba en el diseño individual del ejemplo hasta recargar (fase 11, F11-13).
  const columnasPlanta = planta.presente.elementos.some((e) => e.tipo === "columna");
  const habiaColumnas = useRef(columnasPlanta);
  useEffect(() => {
    if (columnasPlanta && !habiaColumnas.current) setVista03("proyecto");
    habiaColumnas.current = columnasPlanta;
  }, [columnasPlanta]);
  // Archivo del proyecto en planta (2026-11-02): guardado manual con aviso de cambios sin
  // guardar, recientes y un aviso breve de lo que pasó al guardar o abrir.
  const [recientesPlanta, setRecientesPlanta] = useState<RecientePlanta[]>(leerRecientesPlanta);
  const [avisoPlanta, setAvisoPlanta] = useState<{ texto: string; tipo: "ok" | "warn" | "fail" } | null>(null);
  const [, setGuardadoEn] = useState(0);
  const plantaSinGuardar = sinGuardar(planta.presente);
  const [detailSession, setDetailSession] = useState(emptySession);
  const [steelSession, setSteelSession] = useState(emptySteel);
  const [panelDock, setPanelDock] = useState<"resultados" | "alternativas" | "metrados" | "traza" | "detalle" | "acero">("resultados");
  // Los rechazos deben poder leerse aunque el dock estuviera cerrado u otra pestaña activa.
  useEffect(() => {
    if (!error) return;
    setPanelDock("resultados");
    setDock(state => state === "cerrado" ? "medio" : state);
  }, [error]);
  const [propsVisibles, setPropsVisibles] = useState(true);
  const [salud, setSalud] = useState<SaludUI>({ estado: "comprobando" });
  const [recientes, setRecientes] = useState<ProyectoReciente[]>(() => leerRecientes());
  const [abriendo, setAbriendo] = useState<string | null>(null);
  // Secciones del formulario activo que muestran un aviso o un error (índice del cajón).
  const [avisosDatos, setAvisosDatos] = useState(0);
  // Petición EXACTA con la que se obtuvo cada resultado (la que se envió al motor). Los
  // resultados, el comparador y la memoria se refieren a ella, no a la que hay ahora en
  // el formulario: si el usuario cambia un dato después de calcular, pedir la memoria con
  // la petición vigente daría el cálculo de OTROS datos bajo la misma alternativa.
  const [calculada, setCalculada] = useState<{
    aislada?: DesignRequest; combinada?: CombinedDesignRequest;
    conectada?: ConnectedDesignRequest; viga?: BeamDesignRequest;
  }>({});
  // Cada panel dice si sus datos permiten calcular; el botón de la cabecera lo respeta.
  const [listo, setListo] = useState<Record<Tipologia, boolean>>({
    aislada: true, combinada: false, conectada: false, viga: true,
  });
  const listoPara = useCallback(
    (t: Tipologia) => (v: boolean) => setListo((l) => (l[t] === v ? l : { ...l, [t]: v })),
    [],
  );
  const listoAislada = useMemo(() => listoPara("aislada"), [listoPara]);
  const listoCombinada = useMemo(() => listoPara("combinada"), [listoPara]);
  const esCorrida = tipologia === "combinada" && !!combRequest.strip;
  const listoConectada = useMemo(() => listoPara("conectada"), [listoPara]);
  const listoViga = useMemo(() => listoPara("viga"), [listoPara]);

  const peticionDe: Record<Tipologia, { units: UnitsInput; project_name: string }> = {
    aislada: request,
    combinada: combRequest,
    conectada: connRequest,
    viga: beamRequest,
  };
  const aplicarPeticion: Record<Tipologia, (p: never) => void> = {
    aislada: setRequest as (p: never) => void,
    combinada: setCombRequest as (p: never) => void,
    conectada: setConnRequest as (p: never) => void,
    viga: setBeamRequest as (p: never) => void,
  };

  const proyectoDe = (tipo: Tipologia) => ({
    guardar: () => {
      setAvisoProyecto(null);
      guardarProyecto(tipo, peticionDe[tipo]);
    },
    abrir: async (archivo: File) => {
      setAvisoProyecto(null);
      try {
        // Un proyecto en planta abierto desde el diseño individual va a sus pestañas.
        try {
          if ((JSON.parse(await archivo.text()) as { version?: number })?.version === 2) {
            await abrirPlantaDesdeArchivo(archivo);
            return;
          }
        } catch {
          /* no es JSON: lo dice el lector de siempre */
        }
        const { tipologia: leida, peticion } = await abrirProyecto(archivo);
        aplicarPeticion[leida](peticion as never);
        // El archivo manda: si es de otra tipología, se abre en la suya en vez de
        // rechazarlo. Abrir un proyecto es abrir ESE proyecto.
        if (leida !== tipologia) setTipologia(leida);
      } catch (e) {
        setAvisoProyecto(e instanceof Error ? e.message : String(e));
      }
    },
    aviso: avisoProyecto,
  });

  const cambiarUnidades = async <T extends { units: UnitsInput }>(
    tipo: Tipologia,
    actual: T,
    aplicar: (siguiente: T) => void,
    nuevas: UnitsInput,
  ) => {
    setConvirtiendo(true);
    setError(null);
    try {
      aplicar(await rewriteUnits(tipo, actual, nuevas));
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setConvirtiendo(false);
    }
  };

  const runCombinada = async () => {
    setRunning(true);
    setError(null);
    try {
      // `combRequest` es el valor de este render: la instantánea coincide con lo enviado.
      const enviada = normalizarColumnas(combRequest);
      const r = await runCombinedDesign(normalizarColumnas(combRequest));
      setCombResult(r);
      setCalculada((c) => ({ ...c, combinada: enviada }));
      setRecientes(anotarCalculo("combinada", combRequest, resumenCombinada(r)));
    } catch (e) {
      setCombResult(null);
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setRunning(false);
    }
  };

  const runConectada = async () => {
    setRunning(true);
    setError(null);
    try {
      // La respuesta se muestra SIEMPRE, aunque no haya ninguna alternativa aceptada
      // o todas esten NO VERIFICADAS: ese es justamente el estado que el usuario
      // necesita leer, y tratarlo como error lo ocultaria.
      // `connRequest` es el valor de este render: la instantánea coincide con lo enviado.
      const enviada = normalizarColumnas(connRequest);
      const r = await runConnectedDesign(normalizarColumnas(connRequest));
      setConnResult(r);
      setCalculada((c) => ({ ...c, conectada: enviada }));
      setRecientes(anotarCalculo("conectada", connRequest, resumenConectada(r)));
    } catch (e) {
      setConnResult(null);
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setRunning(false);
    }
  };

  const runViga = async () => {
    setRunning(true);
    setError(null);
    try {
      const enviada = beamRequest;
      const r = await runBeamDesign(enviada);
      setBeamResult(r);
      setCalculada((c) => ({ ...c, viga: enviada }));
      setRecientes(anotarCalculo("viga", beamRequest, resumenViga(r)));
    } catch (e) {
      setBeamResult(null);
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setRunning(false);
    }
  };

  // Un formateador por tipología: cada una lleva sus propias unidades, igual que su
  // propia petición. Solo decide en qué unidad se ESCRIBE un resultado que el motor
  // entrega en SI; no recalcula nada.
  const fmtAislada = useMemo(() => crearFormateador(request.units, reference), [request.units, reference]);
  const fmtCombinada = useMemo(() => crearFormateador(combRequest.units, reference), [combRequest.units, reference]);
  const fmtConectada = useMemo(() => crearFormateador(connRequest.units, reference), [connRequest.units, reference]);
  const fmtViga = useMemo(() => crearFormateador(beamRequest.units, reference), [beamRequest.units, reference]);

  useEffect(() => {
    fetchReference()
      .then(setReference)
      .catch(() => setReference(null));
  }, []);

  // Lo último escrito en cada tipología se recupera en el ESTADO INICIAL de cada petición
  // (más arriba), no en un efecto: un efecto de montaje corre dos veces en modo estricto y
  // el segundo leía lo que `recordar` ya había pisado con el ejemplo. Si no hay nada
  // guardado —o el navegador no lo permite— se queda el ejemplo, como antes. El ejemplo
  // intacto no se guarda: así un ejemplo nuevo del programa llega a todos los navegadores.

  useEffect(() => { recordar("aislada", request, esEjemplo("aislada", request)); }, [request]);
  useEffect(() => { recordar("combinada", combRequest, esEjemplo("combinada", combRequest)); }, [combRequest]);
  useEffect(() => { recordar("conectada", connRequest, esEjemplo("conectada", connRequest)); }, [connRequest]);
  useEffect(() => { recordar("viga", beamRequest, esEjemplo("viga", beamRequest)); }, [beamRequest]);

  // Proyectos recientes: se anota la petición vigente con una pausa, para no escribir en
  // cada tecla. Los datos de ejemplo intactos no se anotan: no son un proyecto.
  useEffect(() => {
    const peticion = peticionDe[tipologia];
    if (esEjemplo(tipologia, peticion)) return;
    const t = setTimeout(() => setRecientes(anotarPeticion(tipologia, peticion)), 700);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tipologia, request, combRequest, connRequest, beamRequest]);

  // Conexión con el motor (GET /api/health), y de nuevo cada 20 s: si el servidor se cae
  // o se levanta, la cabecera lo dice antes de que el usuario pulse Calcular.
  useEffect(() => {
    let vivo = true;
    const comprobar = () =>
      fetchSalud()
        .then((h) => vivo && setSalud({ estado: h.status === "ok" ? "ok" : "error", version: h.version, detalle: h.status === "ok" ? undefined : `estado «${h.status}»` }))
        .catch((e) => vivo && setSalud({ estado: "error", detalle: e instanceof Error ? e.message : String(e) }));
    comprobar();
    const id = setInterval(comprobar, 20000);
    return () => { vivo = false; clearInterval(id); };
  }, []);

  const run = async () => {
    setRunning(true);
    setError(null);
    try {
      // `request` es el valor de este render: la instantánea coincide con lo enviado.
      const enviada = normalizarColumnas(request);
      const r = await runDesign(normalizarColumnas(request));
      setResult(r);
      setCalculada((c) => ({ ...c, aislada: enviada }));
      setRecientes(anotarCalculo("aislada", request, resumenAislada(r)));
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
      setResult(null);
    } finally {
      setRunning(false);
    }
  };

  const resultadoDe: Record<Tipologia, unknown> = {
    aislada: result, combinada: combResult, conectada: connResult, viga: beamResult,
  };
  const unidadesActivas = peticionDe[tipologia].units;
  const proyectoActivo = proyectoDe(tipologia);

  // La pestaña del navegador identifica Foundix y la vista activa.
  useEffect(() => {
    const contexto = pestana === "cimentacion" && vista03 === "individual"
      ? NOMBRE_TIPOLOGIA[tipologia]
      : "Proyecto en planta";
    document.title = `Foundix · ${contexto}`;
  }, [tipologia, pestana, vista03]);

  // Cada resultado nuevo abre el dock a media altura; en la aislada, además, se vuelve a
  // la alternativa recomendada.
  // Donde el cajón flota sobre el visor (≤ 1500 px, ver styles.css) se cierra para que
  // el modelo recién calculado quede a la vista.
  const alLlegarResultado = useCallback(() => {
    setDock("medio");
    setPanelDock("resultados");
    if (window.matchMedia("(max-width: 1500px) and (min-width: 901px)").matches) setDatosAbiertos(false);
  }, []);
  useEffect(() => { if (result) { setSelAislada(0); alLlegarResultado(); } }, [result, alLlegarResultado]);
  useEffect(() => { if (combResult) { setSelCombinada(0); alLlegarResultado(); } }, [combResult, alLlegarResultado]);
  useEffect(() => { if (connResult) { setSelConectada(0); alLlegarResultado(); } }, [connResult, alLlegarResultado]);
  useEffect(() => { if (beamResult) alLlegarResultado(); }, [beamResult, alLlegarResultado]);

  // Modelo del visor y panel de propiedades de la tipología activa. Solo adaptan datos
  // del motor y entradas del usuario: `viewer3d/datos.ts`.
  const modelo = useMemo(() => {
    switch (tipologia) {
      case "aislada": return modeloAislada(request, result, selAislada, fmtAislada);
      case "combinada": return modeloCombinada(combRequest, combResult, selCombinada, fmtCombinada);
      case "conectada": return modeloConectada(connRequest, connResult, selConectada, fmtConectada);
      default: return modeloViga(beamRequest, beamResult, fmtViga);
    }
  }, [tipologia, request, result, selAislada, fmtAislada, combRequest, combResult, selCombinada, fmtCombinada,
    connRequest, connResult, selConectada, fmtConectada, beamRequest, beamResult, fmtViga]);

  const propiedades = useMemo(() => {
    switch (tipologia) {
      case "aislada": return propiedadesAislada(request, result, selAislada, fmtAislada);
      case "combinada": return propiedadesCombinada(combRequest, combResult, selCombinada, fmtCombinada);
      case "conectada": return propiedadesConectada(connRequest, connResult, selConectada, fmtConectada);
      default: return propiedadesViga(beamRequest, beamResult, fmtViga);
    }
  }, [tipologia, request, result, selAislada, fmtAislada, combRequest, combResult, selCombinada, fmtCombinada,
    connRequest, connResult, selConectada, fmtConectada, beamRequest, beamResult, fmtViga]);

  const calcular: Record<Tipologia, () => void> = {
    aislada: run, combinada: runCombinada, conectada: runConectada, viga: runViga,
  };
  const TEXTO_CALCULAR: Record<Tipologia, string> = {
    aislada: "Generar alternativas",
    combinada: "Calcular",
    conectada: "Calcular",
    viga: "Diseñar viga",
  };

  const resumenDock = (() => {
    if (running) return <span>Calculando…</span>;
    if (tipologia === "aislada" && result) {
      return (
        <span>
          <b>{result.summary.n_evaluated}</b> geometrías · <b>{result.summary.n_valid}</b> alternativas
          {Object.keys(result.summary.status_histogram ?? {}).length > 0 && (
            <span title="Estado crudo (CheckStatus) de las aceptadas, tal como lo cuenta el motor">
              {" "}({Object.entries(result.summary.status_histogram).map(([k, v]) => `${k} ${v}`).join(" · ")})
            </span>
          )} · mejor <b>{result.top[0]?.id ?? "—"}</b>
        </span>
      );
    }
    if (tipologia === "combinada" && combResult) {
      return (
        <span>
          <b>{combResult.evaluated_count}</b> evaluadas · <b>{combResult.accepted_count ?? combResult.top.length}</b> aceptadas,
          de ellas <b>{combResult.accepted_and_compliant_count ?? "—"}</b> conformes ·
          mejor <b>{combResult.top[0]?.id ?? "—"}</b>
          {combResult.can_claim_compliance === false && <span className="est nv resumen-chip" title="can_claim_compliance = false">sin conformidad demostrada</span>}
        </span>
      );
    }
    if (tipologia === "conectada" && connResult) {
      return (
        <span>
          <b>{connResult.evaluated_count}</b> ternas · <b>{connResult.accepted_count}</b> aceptadas,
          de ellas <b>{connResult.accepted_and_compliant_count}</b> conformes
          {connResult.truncated ? " · búsqueda truncada" : ""}
          {!connResult.can_claim_compliance && <span className="est nv resumen-chip" title="can_claim_compliance = false">sin conformidad demostrada</span>}
        </span>
      );
    }
    if (tipologia === "viga" && beamResult) return <span>Estado <b>{beamResult.status}</b></span>;
    if (error) return <span className="apagado">El último cálculo no se completó</span>;
    return <span className="apagado">Sin resultados · complete los datos y pulse {TEXTO_CALCULAR[tipologia]}</span>;
  })();

  // Nombre de archivo para exportar el modelo: el del proyecto, sin acentos ni símbolos.
  const nombreArchivo =
    (peticionDe[tipologia].project_name || "cimentacion")
      .normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^\w.-]+/g, "_").slice(0, 60)
    + "_" + tipologia;

  // --- Inicio: abrir, empezar y cargar ejemplo ---------------------------------
  const limpiarResultado: Record<Tipologia, () => void> = {
    aislada: () => { setResult(null); setCalculada((c) => ({ ...c, aislada: undefined })); },
    combinada: () => { setCombResult(null); setCalculada((c) => ({ ...c, combinada: undefined })); },
    conectada: () => { setConnResult(null); setCalculada((c) => ({ ...c, conectada: undefined })); },
    viga: () => { setBeamResult(null); setCalculada((c) => ({ ...c, viga: undefined })); },
  };
  // Fuera del diseño individual: las pestañas 01, 02 y 04, y la 03 en el proyecto en planta.
  const enPlanta = pestana !== "cimentacion" || vista03 !== "individual";
  const [visorIniciado,setVisorIniciado]=useState(false);
  useEffect(()=>{if(!enPlanta)setVisorIniciado(true);},[enPlanta]);
  // Un grupo del proyecto en el diseño individual: su petición efectiva, validada y reescrita
  // por el motor a sus propias unidades como cualquier proyecto que se abre.
  const abrirGrupoEnIndividual = async (tipoGrupo: TipologiaPlanta, peticion: Record<string, unknown>) => {
    if(tipoGrupo==="doble_lindero"){setPeticionDoble(peticion);setVista03("doble");return;}
    if(tipoGrupo==="grupo_zapatas"){
      setAvisoPlanta({tipo:"warn",texto:"El sistema de zapatas y vigas no tiene diseño individual: sus zapatas, vigas y verificaciones están en la memoria del proyecto y en «Proponer toda la cimentación»."});
      return;
    }
    const t = tipoGrupo === "corrida" ? "combinada" : tipoGrupo;
    const unidades = peticion.units as UnitsInput;
    const validada = await rewriteUnits(t, peticion as { units: UnitsInput }, unidades);
    aplicarPeticion[t](validada as never);
    limpiarResultado[t]();
    setError(null);
    setTipologia(t);
    setVista03("individual");
    setDatosAbiertos(true);
  };
  // --- Archivo del proyecto en planta ------------------------------------------------
  const errorTexto = (e: unknown) => (e instanceof Error ? e.message : String(e));
  const guardarPlanta = async () => {
    try {
      const r = await prepararArchivoPlanta(contenidoDelBorrador(planta.presente));
      descargar(r.archivo, nombreDeArchivoPlanta(planta.presente.nombre, !r.completo));
      marcarGuardado(planta.presente);
      setGuardadoEn(Date.now());
      setRecientesPlanta(anotarRecientePlanta(r.archivo, !r.completo));
      setAvisoPlanta(r.completo
        ? { texto: "Proyecto guardado.", tipo: "ok" }
        : { tipo: "warn", texto: "Guardado como BORRADOR: no se puede diseñar hasta completarlo." +
            (r.faltantes.length ? ` Falta: ${r.faltantes.join(", ")}.` : "") +
            (r.problemas.length ? ` Por revisar: ${r.problemas.join(" ")}` : "") });
    } catch (e) {
      setAvisoPlanta({ texto: `No se guardó: ${errorTexto(e)}`, tipo: "fail" });
    }
  };
  const confirmarReemplazo = () => !plantaSinGuardar ||
    window.confirm("El proyecto en planta actual tiene cambios sin guardar y se va a reemplazar. ¿Continuar?");
  // Carga un archivo ya leído (v2, borrador v2 o v1 a convertir) como el proyecto en planta.
  const cargarPlanta = async (contenido: unknown, quien: string) => {
    const r = await abrirArchivoPlanta(contenido);
    const b = borradorDesdeArchivo(r.proyecto);
    setPlanta(historial(b));
    marcarGuardado(b);
    setGuardadoEn(Date.now());
    setDisenoPlanta(null);
    const incompleto = r.borrador || r.faltantes.length > 0;
    setRecientesPlanta(anotarRecientePlanta(incompleto ? { ...r.proyecto, borrador: true } : r.proyecto, incompleto));
    const partes = [`${quien} abierto${r.convertido_de_v1 ? " y convertido en un proyecto de un grupo" : ""}.`];
    if (r.faltantes.length) partes.push(`Falta: ${r.faltantes.join(", ")}.`);
    if (r.problemas.length) partes.push(`Por revisar: ${r.problemas.join(" ")}`);
    setAvisoPlanta({ texto: partes.join(" "), tipo: r.faltantes.length || r.problemas.length ? "warn" : "ok" });

    // Lo primero que hace falta: el terreno si está incompleto; si no, las cimentaciones.
    if (r.faltantes.length) setPestana("terreno");
    else { setPestana("cimentacion"); setVista03("proyecto"); }
  };
  const abrirPlantaDesdeArchivo = async (f: File, crudo?: unknown) => {
    if (!confirmarReemplazo()) return;
    try {
      const datos = crudo ?? JSON.parse(await f.text());
      if ((datos as { version?: number }).version === 1 &&
        !window.confirm("Este archivo es de una sola cimentación. ¿Convertirlo en un proyecto en planta de un grupo?")) return;
      await cargarPlanta(datos, `«${f.name}»`);
    } catch (e) {
      setAvisoPlanta({ texto: e instanceof SyntaxError ? "El archivo no es un JSON legible." : errorTexto(e), tipo: "fail" });
    }
  };
  // Proyecto nuevo: un borrador vacío, como al abrir el programa por primera vez. Pide confirmación si el actual
  // tiene cambios sin guardar; los recientes y el último archivo guardado no se tocan.
  const nuevoProyectoPlanta = () => {
    if (!confirmarReemplazo()) return;
    const b = borradorVacio();
    setPlanta(historial(b));
    marcarGuardado(b);
    setGuardadoEn(Date.now());
    setDisenoPlanta(null);
    setPestana("terreno");
    setVista03("proyecto");
    setAvisoPlanta({ texto: "Proyecto nuevo: empiece por el terreno.", tipo: "ok" });
  };
  const abrirRecientePlanta = async (r: RecientePlanta) => {
    if (!confirmarReemplazo()) return;
    try {
      await cargarPlanta(r.archivo, `«${r.nombre}»`);
    } catch (e) {
      setAvisoPlanta({ texto: `«${r.nombre}» no pasó la validación: ${errorTexto(e)}`, tipo: "fail" });
    }
  };
  // El diseño individual de la tipología activa, convertido en un proyecto en planta de un
  // grupo (la conversión de un v1 la hace la planta: `modelo.migrar_v1`).
  const convertirEnPlanta = async () => {
    if (tipologia === "viga" || !confirmarReemplazo()) return;
    const v1 = { formato: FORMATO, version: 1, tipologia, guardado_en: new Date().toISOString(), peticion: peticionDe[tipologia] };
    try {
      await cargarPlanta(v1, `«${peticionDe[tipologia].project_name || NOMBRE_TIPOLOGIA[tipologia]}»`);
    } catch (e) {
      setAvisoPlanta({ texto: `No se pudo convertir: ${errorTexto(e)}`, tipo: "fail" });
    }
  };

  const entrarEnDiseno = (t: Tipologia) => {
    setTipologia(t);
    setPestana("cimentacion");
    setVista03("individual");
    setDatosAbiertos(true);
  };
  const cargarEjemplo = (t: Tipologia) => {
    // Reemplaza datos del usuario: se pide confirmación salvo que ya fueran el ejemplo.
    if (!esEjemplo(t, peticionDe[t]) &&
      !window.confirm(`Se reemplazarán los datos actuales de «${NOMBRE_TIPOLOGIA[t]}» por los de ejemplo. Si quiere conservarlos, guárdelos antes en un archivo. ¿Continuar?`)) {
      return;
    }
    aplicarPeticion[t](structuredClone(EJEMPLO[t]) as never);
    limpiarResultado[t]();
    setError(null);
  };
  // Un reciente es un dato guardado en el navegador: se valida contra el contrato de la
  // API igual que un archivo, reescribiéndolo a sus propias unidades (`project.ts`).
  const abrirReciente = async (p: ProyectoReciente) => {
    setAbriendo(p.id);
    setAvisoProyecto(null);
    try {
      const peticion = normalizarColumnas(p.peticion) as { units: UnitsInput };
      const validada = await rewriteUnits(p.tipologia, peticion, peticion.units);
      aplicarPeticion[p.tipologia](validada as never);
      limpiarResultado[p.tipologia]();
      setError(null);
      entrarEnDiseno(p.tipologia);
    } catch (e) {
      setAvisoProyecto(
        `«${p.nombre || "(sin nombre)"}» no pasó la validación del motor` +
          (salud.estado === "error" ? " (el motor no está conectado)." : ". Si el formato cambió, ábralo desde su archivo.") +
          (e instanceof Error ? ` ${e.message}` : ""),
      );
    } finally {
      setAbriendo(null);
    }
  };
  const abrirArchivoDesdeInicio = async (archivo: File) => {
    setAvisoProyecto(null);
    // Un proyecto en planta (v2) va a sus pestañas; una cimentación suelta (v1), al diseño
    // individual, como siempre.
    try {
      const crudo = JSON.parse(await archivo.text()) as { version?: number };
      if (crudo?.version === 2) { await abrirPlantaDesdeArchivo(archivo, crudo); return; }
    } catch {
      /* no es JSON: lo dice el lector de siempre */
    }
    try {
      const { tipologia: leida, peticion } = await abrirProyecto(archivo);
      aplicarPeticion[leida](peticion as never);
      limpiarResultado[leida]();
      entrarEnDiseno(leida);
    } catch (e) {
      setAvisoProyecto(e instanceof Error ? e.message : String(e));
    }
  };

  // --- Riel técnico ------------------------------------------------------------
  const irA = (d: DestinoRiel) => {
    switch (d) {
      case "inicio": setPestana("terreno"); break;
      case "datos": setDatosAbiertos((v) => !v); break;
      case "modelo": setDock("cerrado"); break;
      case "propiedades": setPropsVisibles((v) => !v); break;
      case "resultados":
        setPanelDock("resultados");
        setDock((e) => (e === "cerrado" ? "medio" : e));
        break;
      default:
        setPanelDock(d);
        setDock("completo");
    }
  };
  const activosRiel: Partial<Record<DestinoRiel, boolean>> = {
    datos: datosAbiertos,
    modelo: dock === "cerrado",
    resultados: dock !== "cerrado" && panelDock === "resultados",
    alternativas: dock !== "cerrado" && panelDock === "alternativas",
    traza: dock !== "cerrado" && panelDock === "traza",
    propiedades: propsVisibles,
  };

  // --- Traza para el explorador: la que entrega cada contrato, sin más ---------------
  const fuenteTraza: FuenteTraza | null = (() => {
    if (tipologia === "aislada" && result?.top[selAislada]) {
      const a = result.top[selAislada];
      return { titulo: `Alternativa ${a.id} (posición ${selAislada + 1} del Top-${result.top.length})`, entradas: a.trace };
    }
    if (tipologia === "combinada" && combResult?.top[selCombinada]?.trace?.length) {
      const a = combResult.top[selCombinada];
      return { titulo: `Alternativa ${a.id} (posición ${selCombinada + 1} del Top-${combResult.top.length})`, entradas: a.trace! };
    }
    if (tipologia === "conectada" && connResult) {
      return { titulo: `Mejor alternativa por costo${connResult.accepted[0] ? ` (${connResult.accepted[0].id})` : ""} y sistema`, entradas: connResult.trace };
    }
    if (tipologia === "viga" && beamResult) return { titulo: `Viga ${beamResult.project_name}`, entradas: beamResult.trace };
    return null;
  })();
  const sinTraza =
    tipologia === "combinada"
      ? combResult
        ? "No hay traza disponible para esta alternativa; consulte su memoria de cálculo."
        : "Calcule para que el motor entregue la traza de cada alternativa."
      : "Calcule para que el motor entregue la traza.";

  const idsConEscena =
    tipologia === "aislada" ? (result?.top.map((a) => a.id) ?? [])
      : tipologia === "combinada" ? (combResult?.top.filter((a, i) => a.scene || (i === 0 && combResult.scene)).map((a) => a.id) ?? [])
        : tipologia === "conectada" ? (connResult?.accepted.filter((a, i) => a.scene || (i === 0 && connResult.scene)).map((a) => a.id) ?? [])
          : [];
  const verEnModelo = (id: string) => {
    if (tipologia === "aislada" && result) {
      const i = result.top.findIndex((a) => a.id === id);
      if (i >= 0) setSelAislada(i);
    }
    if (tipologia === "combinada" && combResult) {
      const i = combResult.top.findIndex((a) => a.id === id);
      if (i >= 0) setSelCombinada(i);
    }
    if (tipologia === "conectada" && connResult) {
      const i = connResult.accepted.findIndex((a) => a.id === id);
      if (i >= 0) setSelConectada(i);
    }
    setDock("medio");
    setPanelDock("resultados");
  };

  // ¿La petición del formulario se apartó de la calculada? Comparación literal, con la
  // misma normalización que se aplica al enviar. Cambiar de unidades también cuenta:
  // el valor físico no cambia, pero la petición sí, y el aviso lo dice.
  const enviable: Record<Tipologia, unknown> = {
    aislada: normalizarColumnas(request), combinada: normalizarColumnas(combRequest),
    conectada: normalizarColumnas(connRequest), viga: beamRequest,
  };
  const datosCambiados = (t: Tipologia) =>
    resultadoDe[t] != null && calculada[t] !== undefined &&
    JSON.stringify(calculada[t]) !== JSON.stringify(enviable[t]);

  // Memoria de una alternativa, siempre con la petición CALCULADA (ver `calculada`).
  const memoriaDe = async (id: string) => {
    const enviada = calculada[tipologia];
    if (!enviada) throw new Error("No hay una petición calculada para esta tipología: calcule primero.");
    return abrirMemoria(tipologia, enviada, id);
  };

  const menuArchivos = (
      <details className="archivos-menu">
        <summary>Archivos recientes</summary>
        <div className="archivos-contenido">
        <label className="cima-btn">Abrir archivo
          <input type="file" accept=".json,application/json" hidden aria-label="Abrir archivo de cimentación o proyecto"
            onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ""; e.currentTarget.closest("details")?.removeAttribute("open"); if (f) void abrirArchivoDesdeInicio(f); }} />
        </label>
        {avisoProyecto && <p role="alert">{avisoProyecto}</p>}
        <div aria-label="Proyectos en planta recientes">
        {recientesPlanta.map((r) => <div key={r.id}>
          <button disabled={!!abriendo} onClick={() => void abrirRecientePlanta(r)}>{r.nombre}</button>
          <span>{r.borrador ? "borrador" : "completo"}</span>
          <button aria-label={`Quitar ${r.nombre} de recientes`} onClick={() => setRecientesPlanta(quitarRecientePlanta(r.id))}>Quitar</button>
        </div>)}
        </div>
        {recientes.map((r) => <div key={r.id}>
          <button disabled={!!abriendo} onClick={() => void abrirReciente(r)}>{r.nombre || "Sin nombre"} · {r.tipologia}</button>
          <button aria-label={`Quitar ${r.nombre} de recientes`} onClick={() => setRecientes(quitarReciente(r.id))}>Quitar</button>
        </div>)}
        {!enPlanta && <button onClick={() => cargarEjemplo(tipologia)}>Cargar datos de ejemplo</button>}
        <div className="docs-rejilla"><DocumentacionEnlaces /></div>
        </div>
      </details>
  );

  const pestanasDock = (
    <div className="seg sm dock-pestanas" role="tablist" aria-label="Contenido del dock">
      {(["resultados", "alternativas", "metrados", "traza", "detalle", "acero"] as const).map((p) => (
        <button
          key={p}
          role="tab"
          aria-selected={panelDock === p}
          className={panelDock === p ? "on" : ""}
          onClick={() => { setPanelDock(p); if (dock === "cerrado") setDock("medio"); }}
        >
          {p === "resultados" ? "Resultados" : p === "alternativas" ? "Alternativas" : p === "metrados" ? "Metrados" : p === "detalle" ? "C3 / C4" : p === "acero" ? "Acero" : "Traza"}
        </button>
      ))}
    </div>
  );

  return (
    <div className={`cima con-riel ${datosAbiertos ? "con-datos" : ""} ${propsVisibles ? "" : "sin-props"} ${enPlanta ? "en-terreno" : ""}`}>
      <CimaHeader
        proyecto={enPlanta ? planta.presente.nombre : peticionDe[tipologia].project_name}
        subtitulo={enPlanta ? "Proyecto en planta" : undefined}
        tipologia={tipologia}
        onTipologia={setTipologia}
        unidades={`${unidadesActivas.force} · ${unidadesActivas.length} · ${unidadesActivas.pressure} · ${unidadesActivas.strength}`}
        datosAbiertos={datosAbiertos}
        onDatos={() => setDatosAbiertos((v) => !v)}
        onGuardar={proyectoActivo.guardar}
        onAbrir={proyectoActivo.abrir}
        onCalcular={calcular[tipologia]}
        puedeCalcular={listo[tipologia]}
        calculando={running || convirtiendo}
        textoCalcular={TEXTO_CALCULAR[tipologia]}
        conResultado={{
          aislada: resultadoDe.aislada != null, combinada: resultadoDe.combinada != null,
          conectada: resultadoDe.conectada != null, viga: resultadoDe.viga != null,
        }}
        salud={salud}
        archivos={menuArchivos}
        guia={enPlanta?<GuiaProyecto borrador={planta.presente} actual={pestana} onIr={p=>{if(p==='cimentacion')setVista03('proyecto');setPestana(p);}}/>:undefined}
        ejemplo={!enPlanta && esEjemplo(tipologia, peticionDe[tipologia])}
        onInicio={() => setPestana("terreno")}
        pestana={pestana}
        onPestana={setPestana}
        vistaProyecto={pestana === "cimentacion" && vista03 !== "individual"}
        onVistaProyecto={() => setVista03("proyecto")}
        // Fase 13: la planta y el detalle de acero aún no conocen la corrida; no se les manda.
        onConvertirEnPlanta={tipologia !== "viga" && !esCorrida ? convertirEnPlanta : undefined}
        planta={enPlanta ? { sinGuardar: plantaSinGuardar, onGuardar: guardarPlanta, onAbrir: (f) => abrirPlantaDesdeArchivo(f), onNuevo: nuevoProyectoPlanta } : undefined}
      />
      {avisoPlanta && (
        <div className={`aviso-flotante ${avisoPlanta.tipo}`} role="status">
          <span>{avisoPlanta.texto}</span>
          <button className="enlace" onClick={() => setAvisoPlanta(null)} aria-label="Cerrar el aviso">Cerrar</button>
        </div>
      )}

      {pestana === "cimentacion" && vista03 === "proyecto" && (
        <ProyectoCimentaciones
          borrador={planta.presente}
          onCambio={cambiarPlanta}
          reference={reference}
          onIndividual={abrirGrupoEnIndividual}
          onDisenoIndividual={() => setVista03("individual")}
          onDobleLindero={() => {setPeticionDoble(null);setVista03("doble");}}
          diseno={disenoPlanta}
          onDiseno={setDisenoPlanta}
        />
      )}

      {pestana === "cimentacion" && vista03 === "doble" && (
        <DobleProyecto borrador={planta.presente} onCambio={cambiarPlanta} peticionInicial={peticionDoble} onVolver={() => setVista03("proyecto")} />
      )}

      {pestana === "columnas" && (
        <ColumnasPlacas
          borrador={planta.presente}
          onCambio={cambiarPlanta}
          onDeshacer={() => setPlanta(deshacer)}
          onRehacer={() => setPlanta(rehacer)}
          puedeDeshacer={planta.pasado.length > 0}
          puedeRehacer={planta.futuro.length > 0}
          reference={reference}
        />
      )}

      {/* Abierta una vez, la pestaña del agente queda montada y oculta: al volver no se pierden la
          sesión, la conversación ni las tarjetas pendientes (integración de claude/agente, 2026-11-03). */}
      {agenteAbierto && (
        <div style={{ display: pestana === "agente" ? "contents" : "none" }}>
          <PestanaAgente
            borrador={planta.presente}
            onCambio={cambiarPlanta}
          />
        </div>
      )}

      {pestana === "terreno" && (
        <Terreno
          borrador={planta.presente}
          onCambio={cambiarPlanta}
          onDeshacer={() => setPlanta(deshacer)}
          onRehacer={() => setPlanta(rehacer)}
          puedeDeshacer={planta.pasado.length > 0}
          puedeRehacer={planta.futuro.length > 0}
          reference={reference}
        />
      )}

      <RielTecnico
        activos={activosRiel}
        onIr={irA}
        insignias={{ datos: avisosDatos > 0 ? String(avisosDatos) : listo[tipologia] ? undefined : "!" }}
      />

      <CajonDatos
        abierto={datosAbiertos}
        onCerrar={() => setDatosAbiertos(false)}
        listo={listo[tipologia]}
        onAvisos={setAvisosDatos}
      >

          {tipologia === "aislada" && (
            <InputPanel
              value={request}
              onChange={setRequest}
              onRun={run}
              running={running}
              reference={reference}
              onUnitsChange={(u) => cambiarUnidades("aislada", request, setRequest, u)}
              converting={convirtiendo}
              proyecto={proyectoDe("aislada")}
              onListo={listoAislada}
            />
          )}
          {tipologia === "combinada" && (
            <CombinedInputPanel
              value={combRequest}
              onChange={setCombRequest}
              onRun={runCombinada}
              running={running}
              reference={reference}
              onUnitsChange={(u) => cambiarUnidades("combinada", combRequest, setCombRequest, u)}
              converting={convirtiendo}
              proyecto={proyectoDe("combinada")}
              onListo={listoCombinada}
            />
          )}
          {tipologia === "conectada" && (
            <ConnectedInputPanel
              value={connRequest}
              onChange={setConnRequest}
              onRun={runConectada}
              running={running}
              reference={reference}
              onUnitsChange={(u) => cambiarUnidades("conectada", connRequest, setConnRequest, u)}
              converting={convirtiendo}
              proyecto={proyectoDe("conectada")}
              onListo={listoConectada}
            />
          )}
          {tipologia === "viga" && (
            <BeamInputPanel
              value={beamRequest}
              onChange={setBeamRequest}
              onRun={runViga}
              running={running}
              reference={reference}
              onUnitsChange={(u) => cambiarUnidades("viga", beamRequest, setBeamRequest, u)}
              converting={convirtiendo}
              proyecto={proyectoDe("viga")}
              onListo={listoViga}
            />
          )}
      </CajonDatos>

      <main className="cima-centro">
        {(!enPlanta||visorIniciado)&&<Suspense fallback={<div className="visor-cargando" role="status">Cargando visor 3D…</div>}><FoundationViewer modelo={modelo} nombreArchivo={nombreArchivo} onSteelDetails={() => { setPanelDock("acero"); setDock("completo"); }}
          {...(tipologia === "combinada" && combResult && combResult.top.length > 0 ? {
            alternativas: alternativasCombinada(combResult, fmtCombinada),
            seleccion: selCombinada,
            onSeleccion: setSelCombinada,
          } : tipologia === "conectada" && connResult && connResult.accepted.length > 0 ? {
            alternativas: alternativasConectada(connResult, fmtConectada),
            seleccion: selConectada,
            onSeleccion: setSelConectada,
          } : {})} /></Suspense>}

        <DockResultados estado={dock} onEstado={setDock} resumen={resumenDock} pestanas={pestanasDock}>
          {panelDock === "alternativas" && (
            <ComparadorAlternativas
              tipologia={tipologia}
              aislada={result && calculada.aislada ? { data: result, req: calculada.aislada } : null}
              combinada={combResult && calculada.combinada ? { data: combResult, req: calculada.combinada } : null}
              conectada={connResult && calculada.conectada ? { data: connResult, req: calculada.conectada } : null}
              fmt={tipologia === "aislada" ? fmtAislada : tipologia === "combinada" ? fmtCombinada : fmtConectada}
              idsConEscena={idsConEscena}
              onVerEnModelo={verEnModelo}
              onMemoria={memoriaDe}
            />
          )}
          {panelDock === "acero" && <SteelWorkspace
            session={steelSession} update={setSteelSession}
            source={tipologia !== "viga" && !esCorrida && calculada[tipologia] ? { foundation_type: tipologia, design: calculada[tipologia]! } : undefined}
            alternatives={tipologia === "aislada" ? (result?.top ?? []) : tipologia === "combinada" ? (combResult?.top ?? []) : tipologia === "conectada" ? (connResult?.accepted ?? []).map(a => ({ id: a.id, status: a.overall_status })) : []}
          />}
          {panelDock === "detalle" && (
            <DetailChecks
              session={detailSession}
              onSessionChange={setDetailSession}
              source={tipologia !== "viga" && !esCorrida && calculada[tipologia] ? { foundation_type: tipologia, design: calculada[tipologia]! } : undefined}
              onClose={() => setPanelDock("resultados")}
            />
          )}
          {panelDock === "metrados" && (
            <MetradosView
              tipologia={tipologia}
              aislada={calculada.aislada ? result : null}
              combinada={calculada.combinada ? combResult : null}
              conectada={calculada.conectada ? connResult : null}
              fmt={tipologia === "aislada" ? fmtAislada : tipologia === "combinada" ? fmtCombinada : fmtConectada}
            />
          )}
          {datosCambiados(tipologia) && (
            <div className="note warn aviso-desfase" role="status">
              <strong>Los datos cambiaron después del cálculo</strong>
              Resultados, alternativas, traza y memoria corresponden a la petición CALCULADA, no a la
              que hay ahora en el formulario (datos o unidades). Vuelva a calcular para actualizarlos.
              El visor dibuja las entradas vigentes.
            </div>
          )}
          {panelDock === "traza" && <>
            {tipologia === "combinada" && combResult && combResult.top.length > 1 && (
              <div className="panel-body">
                <label>Alternativa de traza
                  <select value={selCombinada} onChange={(e) => setSelCombinada(Number(e.target.value))}>
                    {combResult.top.map((a, i) => <option key={a.id} value={i}>{a.id}</option>)}
                  </select>
                </label>
                <p className="hint">Es la misma alternativa que muestra el modelo 3D.</p>
              </div>
            )}
            {tipologia === "conectada" && connResult && selConectada !== 0 && connResult.accepted[selConectada] && (
              <p className="note warn" role="status">
                La traza es la de la terna recomendada ({connResult.accepted[0]?.id}); el modelo 3D
                muestra {connResult.accepted[selConectada].id}. La memoria de cada terna se abre desde
                Alternativas.
              </p>
            )}
            <ExploradorTraza fuente={fuenteTraza} sinTraza={sinTraza} />
          </>}
          {panelDock === "resultados" && <>
          {error && (
            <div className="note fail" role="alert">
              <strong>No se pudo completar el cálculo</strong>
              {error}
            </div>
          )}

          {tipologia === "viga" && !beamResult && !error && (
            <div className="panel">
              <h2>Viga de conexión entre zapatas</h2>
              <div className="panel-body">
                <p>
                  Complete la sección, la luz libre y las solicitaciones, y pulse{" "}
                  <strong>Diseñar viga</strong>. El motor verifica la dimensión
                  mínima de E.060 §21.12.3.2, el acero longitudinal y su mínimo de §10.5, el
                  cortante y los estribos de §11.5, el confinamiento cerrado de §21.12.3.2 y,
                  cuando corresponde, la fuerza axial de E.030 art. 65.1 con su interacción
                  axial-flexión completa.
                </p>

                <h4>Lo que este motor NO hace</h4>
                <ul style={{ marginTop: 0 }}>
                  <li>
                    <strong>No deriva M<sub>u</sub> ni V<sub>u</sub></strong>. El reparto del par
                    de la zapata medianera depende del modelo completo de la estructura; aquí
                    son datos de entrada.
                  </li>
                  <li>
                    <strong>No supone el perfil de suelo ni la zona sísmica.</strong> Si no los
                    declara, el motor dirá que solo pudo evaluar el criterio de q<sub>adm</sub>,
                    en vez de dar por supuesto que el artículo no aplica.
                  </li>
                  <li>
                    <strong>No supone el sistema sismorresistente.</strong> §21.12.3.3 remite a
                    §21.4 o a §21.5 según cuál sea; sin declararlo, los requisitos adicionales
                    quedan <span className="badge NO VERIFICADO">NO VERIFICADO</span>.
                  </li>
                </ul>

                <div className="note info">
                  <strong>Sobre la interacción axial-flexión</strong>
                  Cuando E.030 art. 65.1 se dispara, la comprobación no es «φMn ≥ Mu» con el
                  M<sub>n</sub> de flexión pura: se busca la capacidad a momento con esa misma
                  P<sub>u</sub> sobre el diagrama de interacción, y en los dos sentidos, porque
                  el artículo dice «en tracción o compresión» y no fija el signo.
                </div>
              </div>
            </div>
          )}

          {tipologia === "conectada" && !connResult && !error && (
            <div className="panel">
              <h2>Cimentación conectada</h2>
              <div className="panel-body">
                <p>
                  Una zapata en límite de propiedad no puede centrarse bajo su columna, y
                  esa excentricidad genera un par. La cimentación conectada lo resuelve
                  uniendo la zapata de lindero con una zapata interior mediante una{" "}
                  <strong>viga de conexión</strong> que transporta el par. Declare las dos
                  columnas, la viga y los rangos de búsqueda, y pulse{" "}
                  <strong>Calcular</strong>.
                </p>

                <h4>Lo que tiene que declarar usted</h4>
                <ul style={{ marginTop: 0 }}>
                  <li>
                    <strong>Modelo de análisis</strong> — articulado o cuerpo rígido.
                    Ninguna norma dice cuál corresponde.
                  </li>
                  <li>
                    <strong>Reparto del par</strong> — dónde va la rama cercana del par que
                    reparte la viga.
                  </li>
                  <li>
                    <strong>Apoyo y peso propio de la viga</strong> — en esta versión solo se
                    admite la viga sin apoyo en el terreno: el apoyo en el suelo se rechaza,
                    porque su modelo resistente no está definido.
                  </li>
                </ul>

                <div className="note nv">
                  <strong>La rigidez de la viga la responde usted</strong>
                  E.060 §15.2.6 exige evaluar la premisa de presión uniforme y no da método. Se
                  responde con la declaración de rigidez de la viga (<code>TBD-C1</code>): sin
                  declararla, la terna queda <strong>NO VERIFICADA</strong>. Declararla levanta
                  ese bloqueo y ningún otro; para ser CONFORME, todo lo demás debe salir PASS o INFO.
                </div>

                <h4>Lo que este motor NO hace</h4>
                <ul style={{ marginTop: 0 }}>
                  <li>
                    No admite el <strong>despegue de una zapata entera</strong>. Si alguna
                    combinación la levanta, ese sistema se rechaza por{" "}
                    <code>DESPEGUE</code> y la búsqueda continúa con los demás.
                  </li>
                  <li>
                    No optimiza la <strong>sección de la viga</strong>: es dato suyo, no
                    un eje de la búsqueda.
                  </li>
                </ul>
              </div>
            </div>
          )}

          {(tipologia === "aislada" || tipologia === "combinada") &&
            (tipologia === "aislada" ? !result : !combResult) &&
            !error && (
            <div className="panel">
              <h2>Cómo usar este programa</h2>
              <div className="panel-body">
                <p>
                  Complete los datos en el cajón <strong>Datos</strong> y pulse{" "}
                  <strong>
                    {TEXTO_CALCULAR[tipologia]}
                  </strong>. El motor recorrerá la malla de geometrías B–L, resolverá para cada una
                  el peralte mínimo viable y le mostrará las mejores soluciones junto con las
                  razones exactas por las que descartó las demás.
                </p>

                <h4>Lo que verá en los resultados</h4>
                <ul style={{ marginTop: 0 }}>
                  <li><strong>Mejores alternativas</strong> — Top-5 con esquema acotado, armado y memoria de cálculo.</li>
                  <li><strong>Tabla comparativa</strong> — todas las aceptadas, ordenables, con el frente de Pareto marcado.</li>
                  <li><strong>Descartes</strong> — cada motivo, cuántas geometrías afectó y un ejemplo detallado.</li>
                  <li><strong>Alcance</strong> — las limitaciones declaradas y cuándo el programa puede emitir PASS.</li>
                </ul>

                <h4>Unidades y rangos</h4>
                <ul style={{ marginTop: 0 }}>
                  <li>
                    Puede introducir cargas en <strong>toneladas fuerza, kilogramos fuerza,
                    libras o kips</strong>, y la presión del suelo en <strong>kg/cm² o t/m²</strong>.
                    El motor convierte a SI internamente.
                  </li>
                  <li>
                    Los límites de <strong>B, L y h son opcionales</strong>: si los deja en blanco,
                    el motor estima el rango a partir de A ≈ P/q<sub>adm</sub>.
                  </li>
                </ul>

                <h4>Criterios que conviene tener presentes</h4>
                <ul style={{ marginTop: 0 }}>
                  <li>
                    Las combinaciones de <strong>servicio</strong> dimensionan contra el suelo; las
                    <strong> factorizadas</strong> diseñan el concreto. El programa nunca las mezcla.
                  </li>
                  <li>
                    Si declara fuerzas horizontales debe aportar μ y los factores de seguridad: sin
                    ellos, deslizamiento y volcamiento quedan <span className="badge NO VERIFICADO">NO VERIFICADO</span>.
                  </li>
                  <li>
                    Los <strong>ganchos nunca se asumen</strong>. Si el refuerzo no se desarrolla con
                    barra recta, la alternativa se descarta salvo que Ud. declare el gancho.
                  </li>
                </ul>

                <div className="note info">
                  <strong>Sobre la interpretación de E.060 §15.7</strong>
                  La frase «altura medida sobre el refuerzo inferior» se interpreta por defecto como
                  el peralte efectivo d ≥ 300 mm. Es una lectura razonada y documentada, no una
                  certeza normativa: puede cambiarla en el panel de criterios.
                </div>
              </div>
            </div>
          )}

          {tipologia === "aislada" && result && (
            <ResultsView
              data={result} request={calculada.aislada ?? request} fmt={fmtAislada}
              seleccion={selAislada} onSeleccion={setSelAislada}
            />
          )}
          {tipologia === "combinada" && combResult && (
            <CombinedResultsView data={combResult} request={calculada.combinada ?? combRequest} fmt={fmtCombinada} />
          )}
          {tipologia === "conectada" && connResult && (
            <ConnectedResultsView data={connResult} request={calculada.conectada ?? connRequest} fmt={fmtConectada} />
          )}
          {tipologia === "viga" && beamResult && (
            <BeamResultsView data={beamResult} request={calculada.viga ?? beamRequest} fmt={fmtViga} />
          )}
          </>}
        </DockResultados>
      </main>

      {propsVisibles && <PanelPropiedades p={propiedades} onEditar={() => setDatosAbiertos(true)} />}

      {!enPlanta && <CimaEstado
        tipologia={tipologia}
        unidades={`${unidadesActivas.force} · ${unidadesActivas.length} · ${unidadesActivas.pressure} · ${unidadesActivas.strength}`}
        listo={listo[tipologia]}
        avisos={avisosDatos}
        ejemplo={esEjemplo(tipologia, peticionDe[tipologia])}
        conResultado={resultadoDe[tipologia] != null}
      />}
    </div>
  );
}
