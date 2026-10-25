import { useEffect, useState } from "react";
import type { CombinationDefinitionInput, LoadCaseInput, SoilInput } from "../lib/api";
import { fetchStandardCombinations } from "../lib/api";

/**
 * Cargas por TIPO, combinaciones del programa (decisión del proyectista, 2026-10-23).
 *
 * El proyectista escribe por columna la carga muerta, la viva y el sismo en X y en Y —P, Mx
 * y My, este último a nivel de resistencia, como sale del análisis E.030— y el MOTOR forma
 * todas las combinaciones (`combination_set = "E060_E030"`,
 * `engine/domain/load_templates.py::standard_combination_set`). Aquí no se combina nada: se
 * recogen los casos y se muestra la lista que devuelve el motor.
 *
 * La cortante del sismo solo se pide si el proyectista quiere verificar el deslizamiento y
 * el volteo por fuerza horizontal: sin ella esas verificaciones no aplican.
 */

/** Los cuatro casos de este modo, con nombre, tipo y nivel fijos. */
export const CASOS_POR_TIPO: { name: string; kind: string; level: string | null; rotulo: string; sismo: boolean }[] = [
  { name: "CM", kind: "CM", level: null, rotulo: "Carga muerta (CM)", sismo: false },
  { name: "CV", kind: "CV", level: null, rotulo: "Carga viva (CV)", sismo: false },
  { name: "SX", kind: "CS", level: "RESISTENCIA", rotulo: "Sismo X (SX)", sismo: true },
  { name: "SY", kind: "CS", level: "RESISTENCIA", rotulo: "Sismo Y (SY)", sismo: true },
];

export const COMBINATION_SET = "E060_E030" as const;

/** Casos de una columna en este modo, todos en cero. */
export function casosPorTipo(): LoadCaseInput[] {
  return CASOS_POR_TIPO.map((c) => ({
    name: c.name, kind: c.kind, level: c.level, P_kN: 0, Mx_kNm: 0, My_kNm: 0, Hx_kN: 0, Hy_kN: 0,
  }));
}

const tieneCortante = (casos: LoadCaseInput[][]) =>
  casos.some((col) => col.some((c) => c.kind === "CS" && (c.Hx_kN !== 0 || c.Hy_kN !== 0)));

interface Props {
  etiquetas: string[];
  casos: LoadCaseInput[][];
  onChange: (casos: LoadCaseInput[][]) => void;
  unidadFuerza: string;
  unidadMomento: string;
  /**
   * Suelo, para pedir μ —y la cohesión— junto a la casilla de estabilidad (2026-10-24, A2):
   * sin μ el deslizamiento queda NO VERIFICADO, y el dato estaba lejos, en Suelo. Es el MISMO
   * campo de la petición; no hay una segunda copia.
   */
  suelo?: Pick<SoilInput, "mu_friction_soil_concrete" | "cohesion_kPa">;
  onSuelo?: (patch: Partial<SoilInput>) => void;
  unidadPresion?: string;
}

export default function CargasPorTipo({
  etiquetas, casos, onChange, unidadFuerza, unidadMomento, suelo, onSuelo, unidadPresion,
}: Props) {
  const [estabilidad, setEstabilidad] = useState(() => tieneCortante(casos));
  const [definiciones, setDefiniciones] = useState<CombinationDefinitionInput[] | null>(null);
  const [nota, setNota] = useState("");
  const [error, setError] = useState<string | null>(null);

  // La lista la forma el motor; la estructura de casos es fija, así que basta pedirla una vez.
  useEffect(() => {
    let vivo = true;
    fetchStandardCombinations(CASOS_POR_TIPO.map((c) => ({ name: c.name, kind: c.kind, level: c.level })))
      .then((r) => { if (vivo) { setDefiniciones(r.definitions); setNota(r.note); } })
      .catch((e) => { if (vivo) setError(e instanceof Error ? e.message : String(e)); });
    return () => { vivo = false; };
  }, []);

  const setValor = (ci: number, nombre: string, campo: keyof LoadCaseInput, v: number) =>
    onChange(casos.map((col, k) => (k !== ci ? col : col.map((c) => (c.name === nombre ? { ...c, [campo]: v } : c)))));

  const alternarEstabilidad = (activa: boolean) => {
    setEstabilidad(activa);
    // Sin la verificación, la cortante vuelve a cero: no se deja un dato oculto que el
    // motor siga usando.
    if (!activa) onChange(casos.map((col) => col.map((c) => (c.kind === "CS" ? { ...c, Hx_kN: 0, Hy_kN: 0 } : c))));
  };

  const campo = (ci: number, caso: LoadCaseInput, nombre: keyof LoadCaseInput, rotulo: string) => (
    <td>
      <input
        type="number" step="any" aria-label={`${etiquetas[ci]} ${caso.name} ${rotulo}`}
        value={Number(caso[nombre] ?? 0)}
        onChange={(e) => setValor(ci, caso.name, nombre, e.target.value === "" ? 0 : Number(e.target.value))}
      />
    </td>
  );

  return (
    <div className="cargas-tipo">
      <p className="hint">
        Escriba las cargas de cada caso tal como salen del análisis. El sismo es el de E.030, a
        nivel de resistencia: el programa lo reduce al 80 % para el suelo (E.030 art. 29) y lo
        usa completo en la estabilidad (art. 64.2). Mx desplaza la resultante a lo largo de X y
        My a lo largo de Y (E.050 art. 28.1).
      </p>
      {casos.map((col, ci) => (
        <div key={etiquetas[ci] ?? ci} className="cargas-tipo-col">
          {casos.length > 1 && <h4>{etiquetas[ci]}</h4>}
          <table className="mini cargas-tipo-tabla">
            <thead>
              <tr>
                <th>Caso</th>
                <th className="num">P ({unidadFuerza})</th>
                <th className="num">Mx ({unidadMomento})</th>
                <th className="num">My ({unidadMomento})</th>
                {estabilidad && <th className="num">Hx ({unidadFuerza})</th>}
                {estabilidad && <th className="num">Hy ({unidadFuerza})</th>}
              </tr>
            </thead>
            <tbody>
              {CASOS_POR_TIPO.map((t) => {
                const caso = col.find((c) => c.name === t.name);
                if (!caso) return null;
                return (
                  <tr key={t.name}>
                    <th scope="row">{t.rotulo}</th>
                    {campo(ci, caso, "P_kN", "P")}
                    {campo(ci, caso, "Mx_kNm", "Mx")}
                    {campo(ci, caso, "My_kNm", "My")}
                    {estabilidad && (t.sismo ? campo(ci, caso, "Hx_kN", "Hx") : <td className="num">—</td>)}
                    {estabilidad && (t.sismo ? campo(ci, caso, "Hy_kN", "Hy") : <td className="num">—</td>)}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      ))}

      <label className="check">
        <input type="checkbox" checked={estabilidad} onChange={(e) => alternarEstabilidad(e.target.checked)} />
        Verificar deslizamiento y volteo (pide la cortante del sismo)
      </label>
      {estabilidad && (
        <p className="hint">
          Escriba la cortante en la base de la columna para cada sismo. Hace falta también el
          coeficiente de fricción μ del estudio de suelos: sin él, el deslizamiento queda NO
          VERIFICADO, porque el programa no lo supone (E.020 art. 22.2).
        </p>
      )}
      {estabilidad && suelo && onSuelo && (
        <div className="combo-fields">
          <div className="combo-field">
            <label htmlFor="cargas-tipo-mu">μ suelo-concreto (estudio de suelos)</label>
            <input
              id="cargas-tipo-mu" type="number" step="0.01" min="0"
              value={suelo.mu_friction_soil_concrete ?? ""}
              aria-invalid={suelo.mu_friction_soil_concrete == null}
              onChange={(e) => onSuelo({ mu_friction_soil_concrete: e.target.value === "" ? null : Number(e.target.value) })}
            />
          </div>
          <div className="combo-field">
            <label htmlFor="cargas-tipo-cohesion">Cohesión, si la hay ({unidadPresion ?? "kPa"})</label>
            <input
              id="cargas-tipo-cohesion" type="number" step="any" min="0"
              value={suelo.cohesion_kPa ?? ""}
              onChange={(e) => onSuelo({ cohesion_kPa: e.target.value === "" ? null : Number(e.target.value) })}
            />
          </div>
        </div>
      )}

      <details className="cargas-tipo-combos">
        <summary>
          Combinaciones que formará el programa{definiciones ? ` (${definiciones.length})` : ""}
        </summary>
        {error && <p className="note fail" role="alert">{error}</p>}
        {!definiciones && !error && <p className="hint">Consultando al motor…</p>}
        {definiciones && (
          <>
            <ul>
              {definiciones.map((d) => (
                <li key={d.name}><b>{d.name}</b> — {d.description}</li>
              ))}
            </ul>
            <p className="hint">{nota}</p>
          </>
        )}
      </details>
    </div>
  );
}
