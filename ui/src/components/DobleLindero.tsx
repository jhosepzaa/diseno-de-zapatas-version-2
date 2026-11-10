import { useState } from "react";
import {
  abrirMemoriaDoble, disenarDobleLindero, leerPeticionDoble,
  type AlternativaDoble, type PeticionDobleLindero, type RespuestaDobleLindero,
} from "../lib/dobleLindero";
import { claseEstado } from "../lib/gruposPlanta";

/**
 * Doble lindero (Fase 13, paso 5): dos corridas en linderos opuestos unidas por vigas.
 *
 * Abre la petición de un archivo, la manda al motor y presenta lo que devuelve. No calcula ni
 * reinterpreta ningún estado, y las magnitudes están en SI, como las entrega la respuesta.
 */

const mensaje = (e: unknown) => (e instanceof Error ? e.message : String(e));
const n2 = (v: number) => v.toFixed(2);

function Alternativa({ a }: { a: AlternativaDoble }) {
  return (
    <>
      <h3 className="doble-titulo">Vigas de conexión</h3>
      <div className="doble-tabla">
        <table>
          <thead><tr><th>Viga</th><th>Vano libre (m)</th><th>Mu⁻ (kN·m)</th><th>Vu (kN)</th><th>As⁻ / As⁺ (cm²)</th><th>Estado</th></tr></thead>
          <tbody>
            {a.beams.map((v) => (
              <tr key={v.label}>
                <td>{v.label}</td><td>{n2(v.clear_span_m)}</td><td>{n2(v.Mu_negative_kNm)}</td><td>{n2(v.Vu_kN)}</td>
                <td>{n2(v.As_negative_m2 * 1e4)} / {n2(v.As_positive_m2 * 1e4)}</td>
                <td><span className={`distintivo ${claseEstado(v.status)}`}>{v.status_label}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {a.far_footings.length > 0 && (
        <>
          <h3 className="doble-titulo">Zapatas concéntricas</h3>
          <div className="doble-tabla">
            <table>
              <thead><tr><th>Zapata</th><th>B × L (m)</th><th>h (m)</th><th>Estado</th></tr></thead>
              <tbody>
                {a.far_footings.map((z) => (
                  <tr key={z.label}>
                    <td>{z.label}</td><td>{n2(z.B_m)} × {n2(z.L_m)}</td><td>{n2(z.h_m)}</td>
                    <td><span className={`distintivo ${claseEstado(z.status)}`}>{z.status_label}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
      {(a.far_lines ?? []).length > 0 && (
        <>
          <h3 className="doble-titulo">Combinadas en el extremo de las vigas</h3>
          <div className="doble-tabla">
            <table>
              <thead><tr><th>Combinada</th><th>Largo × ancho (m)</th><th>h (m)</th><th>Lindero a 1.ª columna (m)</th><th>Estado</th></tr></thead>
              <tbody>
                {(a.far_lines ?? []).map((z) => (
                  <tr key={z.label}>
                    <td>{z.label}</td><td>{n2(z.length_m)} × {n2(z.width_m)}</td><td>{n2(z.h_m)}</td>
                    <td>{z.start_to_first_column_m == null ? "—" : n2(z.start_to_first_column_m)}</td>
                    <td><span className={`distintivo ${claseEstado(z.status)}`}>{z.status_label}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
      <h3 className="doble-titulo">Verificaciones no conformes</h3>
      {a.not_conforming.length === 0 ? (
        <p>Ninguna. Parte de los estados puede descansar en lo que declaró el proyectista: la memoria lo detalla.</p>
      ) : (
        <ul className="doble-lista">
          {a.not_conforming.map((c) => (
            <li key={`${c.scope}/${c.id}`}>
              <span className={`distintivo ${claseEstado(c.status)}`}>{c.status}</span> <code>{c.scope ?? "sistema"}/{c.id}</code>
              {c.open_tbd ? <> · <code>{c.open_tbd}</code></> : null}. {c.description}
            </li>
          ))}
        </ul>
      )}
    </>
  );
}

export default function DobleLindero({ onVolver }: { onVolver: () => void }) {
  const [peticion, setPeticion] = useState<PeticionDobleLindero | null>(null);
  const [respuesta, setRespuesta] = useState<RespuestaDobleLindero | null>(null);
  const [elegida, setElegida] = useState(0);
  const [ocupado, setOcupado] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function abrir(archivo: File | undefined) {
    if (!archivo) return;
    setRespuesta(null);
    setElegida(0);
    setError(null);
    try {
      setPeticion(leerPeticionDoble(await archivo.text()));
    } catch (e) {
      setPeticion(null);
      setError(mensaje(e));
    }
  }

  async function calcular() {
    if (!peticion) return;
    setOcupado(true);
    setError(null);
    try {
      setRespuesta(await disenarDobleLindero(peticion));
      setElegida(0);
    } catch (e) {
      setRespuesta(null);
      setError(mensaje(e));
    } finally {
      setOcupado(false);
    }
  }

  async function memoria(id: string) {
    if (!peticion) return;
    setError(null);
    try {
      await abrirMemoriaDoble(peticion, id);
    } catch (e) {
      setError(mensaje(e));
    }
  }

  const a = respuesta?.alternatives[elegida];
  return (
    <>
      <div className="cima-cinta" role="toolbar" aria-label="Herramientas del doble lindero">
        <div className="cinta-grupo">
          <div className="cinta-fila">
            <label className="cima-btn">
              Abrir petición
              <input type="file" accept=".json,application/json" hidden aria-label="Abrir petición de doble lindero"
                onChange={(e) => { void abrir(e.target.files?.[0]); e.target.value = ""; }} />
            </label>
            <button className="cima-btn acento" disabled={!peticion || ocupado} onClick={() => void calcular()}>
              {ocupado ? "Calculando…" : "Calcular"}
            </button>
          </div>
          <span className="cinta-rotulo">Doble lindero</span>
        </div>
        <div className="cinta-grupo">
          <div className="cinta-fila">
            <button className="cima-btn" onClick={onVolver}>Volver al proyecto</button>
          </div>
          <span className="cinta-rotulo">Vista</span>
        </div>
      </div>

      <section className="doble-lindero" aria-label="Doble lindero">
        {error && <div className="note fail" role="alert">{error}</div>}
        {!peticion && !error && (
          <div className="note info">
            <strong>Dos corridas en linderos opuestos unidas por vigas</strong>
            Abra un archivo JSON con la petición de <code>/api/design-double-edge</code>. Con los datos declarados en
            él, el motor busca un ancho por línea y verifica las corridas, las vigas y las zapatas. Con cargas por
            casos, el barrido puede tardar varios minutos.
          </div>
        )}
        {peticion && (
          <p className="doble-resumen">
            <b>{peticion.project_name ?? "Sin nombre"}</b>: líneas {peticion.line_a.label} ({peticion.line_a.edge}) y{" "}
            {peticion.line_b.label} ({peticion.line_b.edge}), {peticion.beams.length} vigas.
          </p>
        )}
        {respuesta && (
          <>
            <p className="doble-resumen">
              {respuesta.evaluated_count} sistemas evaluados: {respuesta.accepted_count} aceptados,{" "}
              {respuesta.discarded_count} descartados y {respuesta.unresolved_count} sin plantear.{" "}
              {respuesta.truncated && <b>Búsqueda truncada: no es exhaustiva. </b>}
              Aceptada no es conforme: manda el estado de cada una.
            </p>
            <p className="nota-busqueda">{respuesta.search_note}</p>
            {respuesta.alternatives.length === 0 ? (
              <div className="note warn" role="status">
                <strong>Ninguna geometría sobrevive</strong>
                <ul className="doble-lista">
                  {Object.entries(respuesta.discard_summary).sort((x, y) => y[1] - x[1]).slice(0, 8).map(([motivo, n]) => (
                    <li key={motivo}>{n} · {motivo}</li>
                  ))}
                </ul>
              </div>
            ) : (
              <div className="doble-tabla">
                <table aria-label="Alternativas">
                  <thead>
                    <tr>
                      <th>Alternativa</th><th>B {peticion?.line_a.label} / {peticion?.line_b.label} (m)</th>
                      <th>h {peticion?.line_a.label} / {peticion?.line_b.label} (m)</th>
                      <th>Concreto (m³)</th><th>Acero, para ordenar (kg)</th><th>Estado</th><th></th>
                    </tr>
                  </thead>
                  <tbody>
                    {respuesta.alternatives.map((x, i) => (
                      <tr key={x.id} className={i === elegida ? "sel" : ""}>
                        <td><button className="enlace" onClick={() => setElegida(i)} aria-pressed={i === elegida}>{x.id}</button></td>
                        <td>{n2(x.width_a_m)} / {n2(x.width_b_m)}</td><td>{n2(x.h_a_m)} / {n2(x.h_b_m)}</td>
                        <td>{n2(x.concrete_volume_m3)}</td><td>{x.steel_mass_kg.toFixed(0)}</td>
                        <td><span className={`distintivo ${claseEstado(x.status)}`}>{x.status_label}</span></td>
                        <td><button className="enlace" onClick={() => void memoria(x.id)}>Memoria</button></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            {a && <Alternativa a={a} />}
          </>
        )}
      </section>
    </>
  );
}
