import { useState } from "react";
import { aplicarTema, temaGuardado, type Tema } from "../lib/tema";

/** Cambia entre tema claro (el predeterminado) y oscuro. */
export default function BotonTema() {
  const [tema, setTema] = useState<Tema>(temaGuardado);
  const otro: Tema = tema === "claro" ? "oscuro" : "claro";
  return (
    <button className="boton-tema" onClick={() => { aplicarTema(otro); setTema(otro); }}
      aria-label={`Cambiar a tema ${otro}`} title={`Cambiar a tema ${otro}`}>
      <span className="bt-largo">{tema === "claro" ? "Tema oscuro" : "Tema claro"}</span>
      <span className="bt-corto" aria-hidden="true">◐</span>
    </button>
  );
}
