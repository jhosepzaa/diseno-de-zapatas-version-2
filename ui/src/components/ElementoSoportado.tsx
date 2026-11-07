import { useEffect, useId, useState } from "react";
import { fetchReference } from "../lib/api";

/**
 * Fase 12 (2026-11-04): qué es el elemento que apoya en la zapata y con qué barra ancla.
 *
 * - «Placa» solo cambia el nombre en la traza y la memoria (P12-1 A): el motor la diseña como
 *   una columna alargada.
 * - La barra vertical y su terminación alimentan la verificación de anclaje de E.060 §15.7
 *   (P12-5 A). Sin ellas queda NO VERIFICADA; el programa no las supone.
 *
 * Las designaciones salen del catálogo del motor (`/api/reference`), no de una lista propia.
 */
export interface ElementoSoportadoValor {
  element_type?: "COLUMNA" | "PLACA";
  vertical_bar?: string | null;
  vertical_bar_hooked?: boolean | null;
}

let catalogo: Promise<string[]> | null = null;
function designaciones(): Promise<string[]> {
  if (!catalogo) {
    catalogo = fetchReference()
      .then((r) => r.rebar_catalog.map((b) => b.designation))
      .catch(() => {
        catalogo = null;
        return [];
      });
  }
  return catalogo;
}

export function ElementoSoportado({
  valor, onChange,
}: {
  valor: ElementoSoportadoValor;
  onChange: (cambio: ElementoSoportadoValor) => void;
}) {
  const id = useId();
  const [barras, setBarras] = useState<string[]>([]);
  useEffect(() => {
    let vivo = true;
    designaciones().then((d) => { if (vivo) setBarras(d); });
    return () => { vivo = false; };
  }, []);
  const terminacion = valor.vertical_bar_hooked == null ? "" : valor.vertical_bar_hooked ? "gancho" : "recta";
  const faltan = !valor.vertical_bar || valor.vertical_bar_hooked == null;
  return (
    <div className="elemento-soportado">
      <div className="combo-fields">
        <div className="combo-field">
          <label htmlFor={`${id}-tipo`}>Elemento</label>
          <select id={`${id}-tipo`} value={valor.element_type ?? "COLUMNA"}
            onChange={(e) => onChange({ element_type: e.target.value as "COLUMNA" | "PLACA" })}>
            <option value="COLUMNA">Columna</option>
            <option value="PLACA">Placa (muro)</option>
          </select>
        </div>
        <div className="combo-field">
          <label htmlFor={`${id}-barra`}>Barra vertical</label>
          <select id={`${id}-barra`} value={valor.vertical_bar ?? ""}
            onChange={(e) => onChange({ vertical_bar: e.target.value === "" ? null : e.target.value })}>
            <option value="">Sin dato</option>
            {barras.map((b) => <option key={b} value={b}>{b}</option>)}
            {valor.vertical_bar && !barras.includes(valor.vertical_bar) && (
              <option value={valor.vertical_bar}>{valor.vertical_bar}</option>
            )}
          </select>
        </div>
        <div className="combo-field">
          <label htmlFor={`${id}-term`}>Terminación en la zapata</label>
          <select id={`${id}-term`} value={terminacion}
            onChange={(e) => onChange({
              vertical_bar_hooked: e.target.value === "" ? null : e.target.value === "gancho",
            })}>
            <option value="">Sin dato</option>
            <option value="gancho">Gancho de 90°</option>
            <option value="recta">Recta</option>
          </select>
        </div>
      </div>
      <p className="hint">
        {faltan
          ? "Sin la barra vertical y su terminación, el anclaje en la zapata (E.060 §15.7) queda NO VERIFICADO."
          : "Se verifica que el peralte permita anclar la barra: en tracción con sismo (§21.12.2.1) y en compresión (§12.3)."}
      </p>
    </div>
  );
}
