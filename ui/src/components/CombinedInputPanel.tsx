import { useEffect } from "react";
import { ElementoSoportado } from "./ElementoSoportado";
import SiteLimitsPanel from "./SiteLimitsPanel";
import { TOP_COVER_CASES } from "../lib/opcionesDeclaraciones";
import { conDimension, conForma } from "../lib/columna";
import { conSeparacion, distanciaParaNueva, problemasDeSeparacion, separacionesDe } from "../lib/separaciones";
import type {
  CombinedColumnInput,
  CombinedDesignRequest,
  LoadCombinationInput,
  MaterialsInput,
  ReferenceData,
  SoilInput,
  UnitsInput,
} from "../lib/api";
import { DeclaredBarField, MaterialsPanel, ProjectPanel, SoilPanel, UnitsPanel } from "./SharedInputs";
import LoadCasesEditor, {
  SelectorModoCargas,
  casosConEstructura,
  casosIniciales,
  definicionesIniciales,
  modoDeCargas,
  type ModoCargas,
} from "./LoadCasesEditor";
import CargasPorTipo, { COMBINATION_SET, casosPorTipo } from "./CargasPorTipo";

/**
 * Panel de entrada de zapata combinada.
 *
 * Dos decisiones de diseño que conviene conocer al leer este archivo:
 *
 * 1. Las columnas se sitúan por su DISTANCIA A LA PRIMERA, no por desplazamiento
 *    respecto del centro. Durante el barrido la longitud varía, y un
 *    desplazamiento constante dejaría de describir la misma estructura.
 *
 * 2. El recubrimiento superior NO tiene valor por defecto. La tabla de E.060
 *    §7.7.1 no da uno único para esa cara —depende de la exposición—, así que se
 *    pide explícitamente y el cálculo se rechaza si falta.
 */

interface Props {
  value: CombinedDesignRequest;
  onChange: (next: CombinedDesignRequest) => void;
  onRun: () => void;
  running: boolean;
  reference: ReferenceData | null;
  /** Cambio de unidades: lo resuelve el motor, no este panel. */
  onUnitsChange: (units: UnitsInput) => void;
  converting: boolean;
  /**
   * Avisa si los datos permiten calcular: el botón de la cabecera usa exactamente la
   * misma condición que el botón de este panel, sin repetirla en otro sitio.
   */
  onListo?: (listo: boolean) => void;
  /** Guardar el proyecto en archivo y abrirlo; lo resuelve `App` (ver `lib/project.ts`). */
  proyecto: {
    guardar: () => void;
    abrir: (archivo: File) => void;
    aviso: string | null;
  };
}

function nuevaColumna(indice: number, distancia = indice === 0 ? 0 : 5): CombinedColumnInput {
  return {
    label: `C${indice + 1}`,
    shape: "cuadrada",
    bx_m: 0.5,
    by_m: 0.5,
    distance_from_first_m: distancia,
    transverse_offset_m: 0,
    combinations: [
      {
        name: "S1", type: "SERVICIO", P_kN: 800, Mx_kNm: 0, My_kNm: 0,
        Hx_kN: 0, Hy_kN: 0, includes_seismic_loads: false, includes_wind_loads: false,
      },
      {
        name: "U1", type: "FACTORIZADA", P_kN: 1160, Mx_kNm: 0, My_kNm: 0,
        Hx_kN: 0, Hy_kN: 0, includes_seismic_loads: false, includes_wind_loads: false,
      },
    ],
  };
}

export default function CombinedInputPanel({
  value, onChange, onRun, running, reference, onUnitsChange, converting, proyecto, onListo,
}: Props) {
  const u = value.units;

  // Materiales y suelo son los MISMOS DTOs que en la aislada (`SharedInputs`). Hasta
  // 2026-09-23 esta pantalla no los exponía y la combinada calculaba siempre con los
  // valores del ejemplo, sin que el usuario pudiera verlos: un dato de proyecto que no
  // se puede introducir es un resultado que no es del proyecto.
  const setMateriales = (patch: Partial<MaterialsInput>) =>
    onChange({ ...value, materials: { ...value.materials, ...patch } });
  const setSuelo = (patch: Partial<SoilInput>) =>
    onChange({ ...value, soil: { ...value.soil, ...patch } });

  const hayHorizontales = value.columns.some(
    (c) =>
      c.combinations.some((k) => k.Hx_kN !== 0 || k.Hy_kN !== 0) ||
      (c.load_cases ?? []).some((k) => k.Hx_kN !== 0 || k.Hy_kN !== 0),
  );

  const setColumna = (i: number, patch: Partial<CombinedColumnInput>) => {
    const columns = value.columns.map((c, j) => (j === i ? { ...c, ...patch } : c));
    onChange({ ...value, columns });
  };

  const setCombo = (i: number, j: number, patch: Partial<LoadCombinationInput>) => {
    const columns = value.columns.map((c, ci) =>
      ci === i
        ? { ...c, combinations: c.combinations.map((k, kj) => (kj === j ? { ...k, ...patch } : k)) }
        : c
    );
    onChange({ ...value, columns });
  };

  // Modo de cargas, común a todas las columnas (2026-10-23: «tipos» es el predeterminado).
  const modo = modoDeCargas({
    combination_set: value.combination_set,
    combination_definitions: value.combination_definitions,
    load_cases: value.columns[0]?.load_cases,
  });
  const conCasos = modo !== "directo";
  const cambiarModo = (nuevo: ModoCargas) => {
    if (nuevo === modo) return;
    onChange({
      ...value,
      combination_set: nuevo === "tipos" ? COMBINATION_SET : null,
      combination_definitions: nuevo === "casos" ? definicionesIniciales() : null,
      columns: value.columns.map((c) => ({
        ...c,
        combinations: nuevo === "directo" ? nuevaColumna(0).combinations : [],
        load_cases: nuevo === "tipos" ? casosPorTipo() : nuevo === "casos" ? casosIniciales() : null,
      })),
    });
  };

  const addColumna = () => {
    // La nueva columna va al final y repite la última separación entre ejes.
    const nueva = nuevaColumna(value.columns.length, distanciaParaNueva(value.columns, 5));
    if (conCasos) {
      nueva.combinations = [];
      nueva.load_cases = casosConEstructura(value.columns[0]?.load_cases ?? (modo === "tipos" ? casosPorTipo() : casosIniciales()));
    }
    onChange({ ...value, columns: [...value.columns, nueva] });
  };

  const removeColumna = (i: number) => {
    if (value.columns.length <= 2) return; // §15.10.1: más de una columna
    onChange({ ...value, columns: value.columns.filter((_, j) => j !== i) });
  };

  const setSearch = (patch: Partial<CombinedDesignRequest["search"]>) =>
    onChange({ ...value, search: { ...value.search, ...patch } });

  const num = (
    label: string,
    v: number,
    on: (n: number) => void,
    hint?: string,
    step = 0.05
  ) => (
    <div className="combo-field">
      <label title={hint}>
        {label}
        {hint ? <span className="hint-mark" aria-hidden="true">?</span> : null}
      </label>
      <input
        type="number"
        step={step}
        value={v}
        onChange={(e) => on(e.target.value === "" ? 0 : Number(e.target.value))}
      />
    </div>
  );

  const sinRecubrimiento = !value.top_cover.case && !value.top_cover.explicit_mm;
  const separaciones = separacionesDe(value.columns);
  const problemasSep = problemasDeSeparacion(value.columns, value.search.longitudinal_direction ?? "X");
  const separacionInvalida = problemasSep.some((x) => x.nivel === "error");
  const listo = !sinRecubrimiento && !separacionInvalida;
  useEffect(() => { onListo?.(listo); }, [listo, onListo]);

  return (
    <div className="input-panel">
      <UnitsPanel
        units={value.units}
        reference={reference}
        onChange={onUnitsChange}
        converting={converting}
      />

      <ProjectPanel
        nombre={value.project_name}
        onNombre={(v) => onChange({ ...value, project_name: v })}
        onGuardar={proyecto.guardar}
        onAbrir={proyecto.abrir}
        aviso={proyecto.aviso}
      />

      <MaterialsPanel materials={value.materials} units={u} onChange={setMateriales} />

      <SoilPanel
        soil={value.soil}
        units={u}
        onChange={setSuelo}
        missingStability={hayHorizontales && value.soil.mu_friction_soil_concrete === null}
        prefijo="comb-"
        reduccionFija={modo === "tipos"}
      />

      <div className="panel">
        <h2>Columnas sobre la zapata</h2>
        <div className="panel-body">
          <div className="note info">
            <strong>Cómo se sitúan las columnas</strong>
            Las columnas van en orden a lo largo de la zapata, separadas por la distancia entre
            sus ejes, que impone la estructura y no cambia durante la búsqueda. La distancia del
            extremo de la zapata a la primera columna se declara más abajo: para una columna en
            límite de propiedad vale la mitad de su ancho, porque la cara queda al ras del lindero.
          </div>

          <div className="separaciones" aria-labelledby="sep-titulo">
            <h3 id="sep-titulo">Separación entre ejes de columnas</h3>
            {separaciones.map((s) => (
              <div className="sep-fila" key={s.k}>
                <label htmlFor={`sep-${s.k}`}>
                  Eje {s.desde} <span aria-hidden="true">↔</span> eje {s.hasta}
                </label>
                <input
                  id={`sep-${s.k}`}
                  type="number"
                  step={0.1}
                  min={0}
                  value={s.valor}
                  onChange={(e) =>
                    onChange({ ...value, columns: conSeparacion(value.columns, s.k, e.target.value === "" ? 0 : Number(e.target.value)) })
                  }
                />
                <span className="sep-unidad">{u.length}</span>
              </div>
            ))}
            {value.columns.length > 1 && (
              <div className="hint">
                Entre ejes extremos ({value.columns[0].label} → {value.columns[value.columns.length - 1].label}):{" "}
                {value.columns[value.columns.length - 1].distance_from_first_m} {u.length}. Cambiar una
                separación desplaza esa columna y las siguientes; las demás separaciones no cambian.
              </div>
            )}
            {problemasSep.map((x, i) => (
              <div key={i} className={`note ${x.nivel === "error" ? "fail" : "warn"}`} role={x.nivel === "error" ? "alert" : undefined}>
                {x.mensaje}
              </div>
            ))}
          </div>

          {value.columns.map((c, i) => (
            <div className="combo-card" key={i}>
              <div className="combo-card-head">
                <input
                  className="combo-name"
                  value={c.label}
                  onChange={(e) => setColumna(i, { label: e.target.value })}
                />
                <select
                  value={c.shape}
                  onChange={(e) => setColumna(i, conForma(c, e.target.value))}
                >
                  <option value="cuadrada">Cuadrada</option>
                  <option value="rectangular">Rectangular</option>
                </select>
                {value.columns.length > 2 && (
                  <button className="tiny" onClick={() => removeColumna(i)} title="Quitar columna">
                    ×
                  </button>
                )}
              </div>

              <div className="combo-fields">
                {num(`bx (${u.length})`, c.bx_m, (n) => setColumna(i, conDimension(c, { bx_m: n })))}
                {num(`by (${u.length})`, c.by_m, (n) => setColumna(i, conDimension(c, { by_m: n })))}
              </div>
              <ElementoSoportado valor={c} permitirApoyo onChange={(cambio) => setColumna(i, cambio)} />

              {modo === "directo" && c.combinations.map((k, j) => (
                <div className="combo-fields" key={j}>
                  <div className="combo-field">
                    <label>{k.type === "SERVICIO" ? "Servicio" : "Factorizada"}</label>
                    <input value={k.name} onChange={(e) => setCombo(i, j, { name: e.target.value })} />
                  </div>
                  {num(`P (${u.force})`, k.P_kN, (n) => setCombo(i, j, { P_kN: n }), undefined, 1)}
                  {num(
                    `Mx (${u.moment})`,
                    k.Mx_kNm,
                    (n) => setCombo(i, j, { Mx_kNm: n }),
                    "Momento que desplaza la resultante a lo largo del eje X (E.050 art. 28.1: ex = Mx/Q).",
                    1
                  )}
                  {num(
                    `My (${u.moment})`,
                    k.My_kNm,
                    (n) => setCombo(i, j, { My_kNm: n }),
                    "Momento que desplaza la resultante a lo largo del eje Y (ey = My/Q).",
                    1
                  )}
                </div>
              ))}
            </div>
          ))}

          <button className="secondary" onClick={addColumna}>
            + Añadir columna
          </button>

          <SelectorModoCargas modo={modo} onChange={cambiarModo} />
          {modo === "tipos" && (
            <CargasPorTipo
              etiquetas={value.columns.map((c) => c.label)}
              casos={value.columns.map((c) => c.load_cases ?? [])}
              onChange={(casos) =>
                onChange({ ...value, columns: value.columns.map((c, i) => ({ ...c, load_cases: casos[i] })) })
              }
              unidadFuerza={u.force}
              unidadMomento={u.moment}
              suelo={value.soil}
              onSuelo={setSuelo}
              unidadPresion={u.pressure}
            />
          )}
          {modo === "casos" && (
            <LoadCasesEditor
              etiquetas={value.columns.map((c) => c.label)}
              casos={value.columns.map((c) => c.load_cases ?? [])}
              definiciones={value.combination_definitions ?? []}
              onChange={(casos, defs) =>
                onChange({
                  ...value,
                  combination_definitions: defs,
                  columns: value.columns.map((c, i) => ({ ...c, load_cases: casos[i] })),
                })
              }
              unidadFuerza={u.force}
              unidadMomento={u.moment}
            />
          )}
        </div>
      </div>

      <div className="panel">
        <h2>Zapata corrida</h2>
        <div className="panel-body">
          <div className="checkbox">
            <input id="comb-corrida" type="checkbox" checked={!!value.strip}
              onChange={(e) => onChange({
                ...value,
                strip: e.target.checked
                  ? { wall_label: "M1", wall_thickness_m: 0.15, rigid_body_declaration: "NO_EVALUADA", wall_vertical_bar: null }
                  : null,
              })} />
            <label htmlFor="comb-corrida">Diseñar como zapata corrida bajo un muro recto (E.050 5.17: L &gt; 10·B)</label>
          </div>
          {value.strip && (
            <>
              <div className="combo-fields">
                <div className="combo-field">
                  <label htmlFor="comb-muro">Muro</label>
                  <input id="comb-muro" value={value.strip.wall_label}
                    onChange={(e) => onChange({ ...value, strip: { ...value.strip!, wall_label: e.target.value } })} />
                </div>
                {num(`Espesor del muro (${u.length})`, value.strip.wall_thickness_m, (n) =>
                  onChange({ ...value, strip: { ...value.strip!, wall_thickness_m: n } })
                )}
              </div>
              <div className="combo-field">
                <label htmlFor="comb-rigidez" title="E.060 §15.2.6 pide evaluar la rigidez de la conexión y no da método: la respuesta es suya. Sin declararla, la corrida queda NO VERIFICADA.">
                  Rigidez longitudinal (E.060 §15.2.6)<span className="hint-mark" aria-hidden="true">?</span>
                </label>
                <select id="comb-rigidez" value={value.strip.rigid_body_declaration}
                  onChange={(e) => onChange({ ...value, strip: { ...value.strip!, rigid_body_declaration: e.target.value as "NO_EVALUADA" | "CUERPO_RIGIDO" } })}>
                  <option value="NO_EVALUADA">Sin evaluar</option>
                  <option value="CUERPO_RIGIDO">Muro, sobrecimiento y corrida son un cuerpo rígido</option>
                </select>
              </div>
              <div className="combo-field">
                <label htmlFor="comb-muro-barra">Refuerzo vertical del muro</label>
                <select id="comb-muro-barra" value={value.strip.wall_vertical_bar ?? ""}
                  onChange={(e) => onChange({ ...value, strip: { ...value.strip!, wall_vertical_bar: e.target.value || null } })}>
                  <option value="">Sin dato</option>
                  <option value="SIN_REFUERZO">Sin refuerzo vertical propio (confinada)</option>
                </select>
              </div>
              <div className="note info">
                <strong>Cómo se declaran las cargas</strong>
                Cada nudo del muro va arriba como «Apoyo sin sección», y cada columna que cae en el
                muro, como columna. El sentido transversal se diseña por metro con la presión pico.
                Esta versión es de concreto armado.
              </div>
            </>
          )}
        </div>
      </div>

      <div className="panel">
        <h2>Anclaje de la parrilla inferior</h2>
        <div className="panel-body">
          <div className="grid2">
            {([["hook_type_longitudinal", "Barras longitudinales"], ["hook_type_transverse", "Barras transversales"]] as const)
              .map(([campo, etiqueta]) => (
                <div className="combo-field" key={campo}>
                  <label htmlFor={`comb-${campo}`}>{etiqueta}</label>
                  <select id={`comb-${campo}`} value={value.search[campo] ?? "ninguno"}
                    onChange={(e) => setSearch({ [campo]: e.target.value as "ninguno" | "90" | "180" })}>
                    <option value="ninguno">Barra recta</option>
                    <option value="90">Gancho 90°</option>
                    <option value="180">Gancho 180°</option>
                  </select>
                </div>
              ))}
          </div>
          <div className="hint">El gancho nunca se supone (E.060 §15.6.2): sin declararlo, la barra es recta.</div>
          <div className="grid2">
            {([["declared_bottom_longitudinal", "Armado inferior longitudinal"],
               ["declared_top_longitudinal", "Armado superior longitudinal"],
               ["declared_transverse", "Armado transversal"]] as const).map(([campo, etiqueta]) => (
              <DeclaredBarField key={campo} id={`comb-${campo}`} label={etiqueta} value={value.search[campo]}
                catalog={reference?.rebar_catalog ?? []} unidad={u.length}
                onChange={(v) => setSearch({ [campo]: v })} />
            ))}
          </div>
          <div className="hint">Armado declarado: se verifica y no se sustituye; lo que no declare lo elige el programa.</div>
          <label className="check" style={{ marginTop: 10 }}>
            <input type="checkbox" checked={!!value.search.tee}
              onChange={(e) => {
                // Rangos de partida en metros, escritos en la unidad de longitud de la petición con el factor del motor.
                const m = 1 / (reference?.units.length?.find((o) => o.value === u.length)?.to_si ?? 1);
                setSearch({ tee: e.target.checked ? {
                  web_width_min_m: 0.30 * m, web_width_max_m: 1.00 * m, web_width_step_m: 0.05 * m,
                  flange_min_m: 0.40 * m, flange_max_m: 0.80 * m, flange_step_m: 0.05 * m } : null });
              }} />
            Sección T invertida (ala y alma)
          </label>
          {value.search.tee && (
            <div className="grid2">
              {([["web_width_min_m", "Alma mín."], ["web_width_max_m", "Alma máx."], ["web_width_step_m", "Paso del alma"],
                 ["flange_min_m", "Ala mín."], ["flange_max_m", "Ala máx."], ["flange_step_m", "Paso del ala"]] as const)
                .map(([campo, etiqueta]) => (
                  <div className="combo-field" key={campo}>
                    <label htmlFor={`comb-t-${campo}`}>{etiqueta} ({u.length})</label>
                    <input id={`comb-t-${campo}`} type="number" min={0} step={0.05} value={value.search.tee![campo]}
                      onChange={(e) => setSearch({ tee: { ...value.search.tee!, [campo]: Number(e.target.value) || 0 } })} />
                  </div>
                ))}
            </div>
          )}
          <label className="check" style={{ marginTop: 10 }}>
            <input type="checkbox" checked={!!value.search.winkler}
              onChange={(e) => setSearch({ winkler: e.target.checked ? { k_s_kNm3: 0 } : null })} />
            Análisis longitudinal de Winkler (coeficiente de balasto del estudio de suelos)
          </label>
          {value.search.winkler && (
            <div className="combo-field">
              <label htmlFor="comb-ks">k_s ({u.unit_weight})</label>
              <input id="comb-ks" type="number" min={0} step={100} value={value.search.winkler.k_s_kNm3 || ""}
                placeholder="dato del EMS"
                onChange={(e) => setSearch({ winkler: { k_s_kNm3: Number(e.target.value) || 0 } })} />
              <div className="hint">
                Sin valor por defecto: lo da el estudio de suelos. Viga sobre resortes con Ec de E.060 §8.5.2 e Ig; el
                suelo no tracciona. El diseño longitudinal usa su diagrama, la presión se verifica con la mayor de
                Winkler y cuerpo rígido, y responde la evaluación de rigidez de §15.2.6.
              </div>
            </div>
          )}
          {value.search.tee && (
            <div className="hint">
              Flexión longitudinal en T (el ala comprime entre columnas), cortante del alma con estribos de 3/8&quot; de dos
              ramas (supuesto editable), el ala en voladizo por metro desde la cara del alma, §15.7 en el ala, y punzonamiento
              con el peralte total solo si el alma cubre la columna más d.
            </div>
          )}
        </div>
      </div>

      <div className="panel">
        <h2>Recubrimiento de la cara superior</h2>
        <div className="panel-body">
          <div className="combo-field">
            <label>Condición de exposición (E.060 §7.7.1)</label>
            <select
              value={value.top_cover.case ?? ""}
              onChange={(e) =>
                onChange({
                  ...value,
                  top_cover: { case: e.target.value || null, explicit_mm: null },
                })
              }
            >
              {TOP_COVER_CASES.map((o) => (
                <option key={o.value} value={o.value}>
                  {o.label}
                </option>
              ))}
            </select>
          </div>
          <div className={`note ${sinRecubrimiento ? "warn" : "info"}`}>
            <strong>
              {sinRecubrimiento ? "Falta declararlo" : "Por qué hay que declararlo"}
            </strong>
            La cara inferior se vacía contra el suelo y le corresponden 75 mm. La superior{" "}
            <em>no</em>, y la tabla de §7.7.1 no da un valor único para ella: depende de si
            queda enterrada bajo relleno o protegida. Es un dato de proyecto, así que el
            programa no lo elige — sin declararlo, el cálculo se rechaza.
          </div>
          {modo === "directo" && (
            <div className="combo-field" style={{ marginTop: 10 }}>
              <label htmlFor="comb-f-cm" title="Modo directo: el programa no sabe qué parte de las cargas es muerta. Sin este factor, si la zapata despega, la cara superior queda NO VERIFICADA (P12-15).">
                Factor de carga muerta del peso propio<span className="hint-mark" aria-hidden="true">?</span>
              </label>
              <input id="comb-f-cm" type="number" min={0} step={0.05}
                value={value.search.self_weight_dead_load_factor ?? ""}
                onChange={(e) => {
                  const n = e.target.value === "" ? null : Number(e.target.value);
                  setSearch({ self_weight_dead_load_factor: n != null && n > 0 ? n : null });
                }} />
            </div>
          )}
        </div>
      </div>

      <SiteLimitsPanel
        value={value.site_limits}
        onChange={(site_limits) => onChange({ ...value, site_limits })}
        unidad={u.length}
        campos={[
          { campo: "start_clearance_m", etiqueta: "Lindero tras la primera columna",
            ayuda: "De la cara de la primera columna al lindero, en la dirección en que se alinean las columnas." },
          { campo: "end_clearance_m", etiqueta: "Lindero tras la última columna",
            ayuda: "De la cara de la última columna al lindero del otro extremo." },
          { campo: "side_neg_clearance_m", etiqueta: "Lindero lateral (lado −)",
            ayuda: "De la cara lateral de las columnas al lindero del lado negativo del eje transversal." },
          { campo: "side_pos_clearance_m", etiqueta: "Lindero lateral (lado +)",
            ayuda: "De la cara lateral de las columnas al lindero del lado positivo del eje transversal." },
        ]}
        nota={
          <>
            El programa coloca la zapata para centrar la resultante de la combinación
            permanente y la recorta contra estos linderos: con la columna al lindero, la
            zapata queda al ras. Una planta que no cabe en el terreno no se evalúa.
          </>
        }
      />

      <div className="panel">
        <h2>Búsqueda de geometría</h2>
        <div className="panel-body">
          <div className="combo-field">
            <label htmlFor="comb-top-n" title="Cuántas alternativas detalla el motor —con su escena 3D, su traza y su memoria—, en el orden de la puntuación. Las demás aceptadas siguen en la tabla comparativa. Entre 1 y 20.">
              Alternativas a detallar (Top-N)<span className="hint-mark" aria-hidden="true">?</span>
            </label>
            <input id="comb-top-n" type="number" min={1} max={20} step={1} value={value.top_n}
              onChange={(e) => onChange({ ...value, top_n: Math.min(20, Math.max(1, Math.round(Number(e.target.value) || 1))) })} />
          </div>
          <div className="checkbox">
            <input
              id="comb-auto"
              type="checkbox"
              checked={!!value.search.auto_ranges}
              onChange={(e) =>
                setSearch(
                  e.target.checked
                    ? { auto_ranges: true, first_column_edge_distance_m: null }
                    : { auto_ranges: false }
                )
              }
            />
            <label htmlFor="comb-auto">El programa elige los rangos y la posición de la zapata (recomendado)</label>
          </div>
          {value.search.auto_ranges ? (
            <div className="auto-note">
              Largo, ancho y peralte se estiman con A ≈ ΣP / q<sub>disponible</sub>, con margen
              para la excentricidad y el sismo, y se recortan por los linderos. Es una heurística
              de búsqueda: cada geometría se verifica igual. Si la mejor alternativa queda contra
              un borde del rango, el resultado lo avisa y puede ajustarlo en modo manual.
            </div>
          ) : (
          <>
          <div className="combo-fields">
            {num(`L mín (${u.length})`, value.search.length_min_m ?? 0, (n) =>
              setSearch({ length_min_m: n })
            )}
            {num(`L máx (${u.length})`, value.search.length_max_m ?? 0, (n) =>
              setSearch({ length_max_m: n })
            )}
            {num(`Paso L (${u.length})`, value.search.length_step_m, (n) =>
              setSearch({ length_step_m: n })
            )}
          </div>
          <div className="combo-fields">
            {num(`B mín (${u.length})`, value.search.width_min_m ?? 0, (n) =>
              setSearch({ width_min_m: n })
            )}
            {num(`B máx (${u.length})`, value.search.width_max_m ?? 0, (n) =>
              setSearch({ width_max_m: n })
            )}
            {num(`Paso B (${u.length})`, value.search.width_step_m, (n) =>
              setSearch({ width_step_m: n })
            )}
          </div>
          <div className="combo-fields">
            {num(`h mín (${u.length})`, value.search.h_min_m, (n) => setSearch({ h_min_m: n }))}
            {num(`h máx (${u.length})`, value.search.h_max_m, (n) => setSearch({ h_max_m: n }))}
            {num(`Paso h (${u.length})`, value.search.h_step_m, (n) => setSearch({ h_step_m: n }))}
          </div>
          <div className="checkbox">
            <input
              id="comb-pos"
              type="checkbox"
              checked={value.search.first_column_edge_distance_m === null}
              onChange={(e) => setSearch({ first_column_edge_distance_m: e.target.checked ? null : 0.25 })}
            />
            <label htmlFor="comb-pos">Posición de la zapata elegida por el programa</label>
          </div>
          {value.search.first_column_edge_distance_m !== null && (
            <div className="combo-fields">
              {num(
                `Extremo a C1 (${u.length})`,
                value.search.first_column_edge_distance_m,
                (n) => setSearch({ first_column_edge_distance_m: n }),
                "Distancia del borde de la zapata al eje de la primera columna. Para columna en límite de propiedad: la mitad de su ancho.",
                0.05
              )}
            </div>
          )}
          </>
          )}
        </div>
      </div>

      <button className="primary" onClick={onRun} disabled={running || !listo}>
        {running ? "Calculando…" : "Calcular zapata combinada"}
      </button>
      {sinRecubrimiento && (
        <div className="hint">Declare el recubrimiento superior para poder calcular.</div>
      )}
      {separacionInvalida && (
        <div className="hint">Corrija la separación entre ejes de columnas para poder calcular.</div>
      )}
    </div>
  );
}
