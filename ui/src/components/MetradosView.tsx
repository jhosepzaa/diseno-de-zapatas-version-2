import type { CombinedDesignResponse, ConnectedDesignResponse, DesignResponse, Tipologia } from "../lib/api";
import {
  SIN_METRADOS_VIGA,
  metradosAislada,
  metradosCombinada,
  metradosConectada,
  type Columna,
  type Metrados,
} from "../lib/metrados";
import type { Formateador } from "../lib/units";

/**
 * Metrados por alternativa — SOLO LECTURA. Muestra los valores tipados que entrega el motor,
 * fila a fila y en su orden; no suma, no recalcula y no despieza (`lib/metrados.ts`).
 */
interface Props {
  tipologia: Tipologia;
  aislada: DesignResponse | null;
  combinada: CombinedDesignResponse | null;
  conectada: ConnectedDesignResponse | null;
  fmt: Formateador;
}

function celda(c: Columna, v: number | null, fmt: Formateador): string {
  if (v === null) return "—";
  if (c.unidad === "longitud") return fmt.texto(v, "length", 2);
  return v.toFixed(c.unidad === "kg" ? 0 : 2);
}

function cabecera(c: Columna, fmt: Formateador): string {
  return `${c.titulo} (${c.unidad === "longitud" ? fmt.unidad("length") : c.unidad})`;
}

export default function MetradosView({ tipologia, aislada, combinada, conectada, fmt }: Props) {
  if (tipologia === "viga") {
    return <div className="vacio"><p className="apagado">{SIN_METRADOS_VIGA}</p></div>;
  }
  const m: Metrados | null =
    tipologia === "aislada" ? (aislada ? metradosAislada(aislada) : null)
      : tipologia === "combinada" ? (combinada ? metradosCombinada(combinada) : null)
        : conectada ? metradosConectada(conectada) : null;

  if (!m) {
    return <div className="vacio"><p className="apagado">Calcule para ver los metrados de cada alternativa.</p></div>;
  }

  return (
    <section className="metrados" aria-label="Metrados por alternativa">
      <div className="note info">
        <strong>Metrados que entrega el motor</strong>
        Valores por alternativa, tal como los entrega el motor ({m.fuente}), en su orden. La
        interfaz no suma, no recalcula ni convierte volumen, masa o área; las longitudes se
        escriben en la unidad elegida. No hay despiece: el motor todavía no entrega un contrato
        de barras. Qué incluye cada métrica lo define el motor y su contrato aún no lo publica.
      </div>

      {m.noEntregados.length > 0 && (
        <ul className="metrados-ausentes">
          {m.noEntregados.map((x) => (
            <li key={x.titulo}><b>{x.titulo}:</b> {x.motivo}.</li>
          ))}
        </ul>
      )}

      {m.filas.length === 0 ? (
        <p className="apagado">El motor no entregó alternativas aceptadas: no hay metrados que mostrar.</p>
      ) : (
        <div style={{ overflowX: "auto" }}>
          <table className="mini metrados-tabla">
            <thead>
              <tr>
                <th>Alternativa</th>
                <th>Estado</th>
                {m.columnas.map((c) => (
                  <th key={c.campo} className="num" title={`Campo del motor: ${c.origen}${c.nota ? ` — ${c.nota}` : ""}`}>
                    {cabecera(c, fmt)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {m.filas.map((f) => (
                <tr key={f.id}>
                  <td className="mono">{f.id}</td>
                  <td>{f.rotulo ? `${f.rotulo} (${f.estado})` : f.estado}</td>
                  {m.columnas.map((c) => (
                    <td key={c.campo} className="num" title={f.valores[c.campo] === null ? c.nota ?? "no lo entrega el motor" : undefined}>
                      {celda(c, f.valores[c.campo], fmt)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {m.columnas.some((c) => c.nota) && (
        <p className="hint">
          {m.columnas.filter((c) => c.nota).map((c) => `${c.titulo}: ${c.nota}.`).join(" ")}
        </p>
      )}
    </section>
  );
}
