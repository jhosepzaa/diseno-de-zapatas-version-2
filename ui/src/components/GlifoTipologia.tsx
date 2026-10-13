import type { Tipologia } from "../lib/api";

/**
 * Glifo en PLANTA de cada tipología: huella (gris), columnas (tinta) y viga (acento).
 * Es un icono, no un dibujo a escala: no lee ningún dato.
 */
export default function GlifoTipologia({ tipo, size = 44 }: { tipo: Tipologia; size?: number }) {
  const h = Math.round((size * 26) / 44);
  return (
    <svg className={`glifo glifo-${tipo}`} width={size} height={h} viewBox="0 0 44 26" aria-hidden="true">
      {tipo === "aislada" && (
        <>
          <rect className="g-zap" x="12" y="3" width="20" height="20" rx="1" />
          <rect className="g-col" x="19" y="10" width="6" height="6" />
        </>
      )}
      {tipo === "combinada" && (
        <>
          <rect className="g-zap" x="2" y="5" width="40" height="16" rx="1" />
          <rect className="g-col" x="8" y="10" width="6" height="6" />
          <rect className="g-col" x="30" y="10" width="6" height="6" />
        </>
      )}
      {tipo === "conectada" && (
        <>
          <line className="g-lind" x1="1" y1="1" x2="1" y2="25" />
          <rect className="g-zap" x="2" y="6" width="12" height="14" rx="1" />
          <rect className="g-zap" x="27" y="4" width="16" height="18" rx="1" />
          <rect className="g-viga" x="5" y="11" width="31" height="4" />
          <rect className="g-col" x="3" y="10" width="6" height="6" />
          <rect className="g-col" x="32" y="10" width="6" height="6" />
        </>
      )}
      {tipo === "viga" && (
        <>
          <rect className="g-viga" x="4" y="10" width="36" height="6" />
          <rect className="g-col" x="2" y="9" width="7" height="8" />
          <rect className="g-col" x="35" y="9" width="7" height="8" />
        </>
      )}
    </svg>
  );
}
