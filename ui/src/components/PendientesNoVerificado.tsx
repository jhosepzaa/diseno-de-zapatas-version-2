import type { TraceEntry } from "../lib/api";
import { pendientesNoVerificado, type ContextoPendientes } from "../lib/pendientes";

const AMBITO: Record<string, string> = {
  sistema: "sistema",
  zap_ext: "zapata de lindero",
  zap_int: "zapata interior",
  viga: "viga",
};

/**
 * Panel «Por qué dice NO VERIFICADO y cómo se resuelve». Lee la traza del motor y no cambia
 * ningún estado: el NO VERIFICADO desaparece solo cuando el motor recalcula con el dato.
 */
export default function PendientesNoVerificado({
  traza, ctx, titulo,
}: {
  traza: TraceEntry[] | undefined;
  ctx: ContextoPendientes;
  titulo?: string;
}) {
  const pendientes = pendientesNoVerificado(traza, ctx);
  if (pendientes.length === 0) return null;
  const datos = pendientes.filter((p) => p.tipo === "dato").length;
  return (
    <div className="note nv" role="region" aria-label="Pendientes NO VERIFICADO">
      <strong>{titulo ?? "Por qué dice NO VERIFICADO y cómo se resuelve"}</strong>
      <p className="hint">
        {datos > 0
          ? `${datos} de ${pendientes.length} se resuelve(n) dando un dato; el estado cambia cuando vuelva a calcular.`
          : "Ninguno depende de un dato: son verificaciones que el programa todavía no tiene implementadas."}
      </p>
      <ul className="pendientes-nv">
        {pendientes.map((p) => (
          <li key={p.clave}>
            <div>
              <span className={`badge ${p.tipo === "dato" ? "WARNING" : "NO VERIFICADO"}`}>
                {p.tipo === "dato" ? "Falta un dato" : "No implementado"}
              </span>{" "}
              <strong>{p.que}</strong>
              {p.ambito && <> · {AMBITO[p.ambito] ?? p.ambito}</>}
            </div>
            <div><em>Cómo se resuelve:</em> {p.comoResolver}</div>
            {p.porque && (
              <details>
                <summary>Explicación del motor</summary>
                <p>{p.porque}</p>
              </details>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}
