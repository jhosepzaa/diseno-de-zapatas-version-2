import type { ReactNode } from "react";

/**
 * Barra lateral de navegación técnica del espacio de diseño. Solo navega: abre el
 * cajón de datos, el dock en una pestaña o deja el modelo a pantalla.
 */

export type DestinoRiel = "inicio" | "datos" | "modelo" | "resultados" | "alternativas" | "traza" | "propiedades";

const ICONO: Record<DestinoRiel, ReactNode> = {
  inicio: <path d="M3 10.5 10 4l7 6.5V17h-5v-4H8v4H3z" />,
  datos: <><rect x="4" y="3" width="12" height="14" rx="1.5" /><path d="M7 7h6M7 10h6M7 13h4" /></>,
  modelo: <><path d="M10 3 17 7v6l-7 4-7-4V7z" /><path d="M3 7l7 4 7-4M10 11v6" /></>,
  resultados: <><path d="M4 16V9M8.5 16V5M13 16v-5M17 16H3" /></>,
  alternativas: <><rect x="3" y="4" width="5" height="12" rx="1" /><rect x="12" y="4" width="5" height="12" rx="1" /><path d="M9.5 10h1" /></>,
  traza: <><path d="M5 4h7l3 3v9H5z" /><path d="M8 9h4M8 12h5" /><path d="M7.5 6.2c.8-.3 1.3.2 1 1" /></>,
  propiedades: <><rect x="3" y="3" width="14" height="14" rx="1.5" /><path d="M12 3v14" /></>,
};

const NOMBRE: Record<DestinoRiel, string> = {
  inicio: "Terreno",
  datos: "Datos",
  modelo: "Modelo",
  resultados: "Resultados",
  alternativas: "Alternativas",
  traza: "Traza",
  propiedades: "Propiedades",
};

export default function RielTecnico({
  activos,
  onIr,
  insignias = {},
}: {
  activos: Partial<Record<DestinoRiel, boolean>>;
  onIr: (d: DestinoRiel) => void;
  insignias?: Partial<Record<DestinoRiel, string>>;
}) {
  const grupo = (ds: DestinoRiel[]) =>
    ds.map((d) => (
      <button
        key={d}
        className={`riel-btn ${activos[d] ? "on" : ""}`}
        onClick={() => onIr(d)}
        aria-pressed={!!activos[d]}
        title={NOMBRE[d]}
      >
        <svg viewBox="0 0 20 20" width="20" height="20" aria-hidden="true">{ICONO[d]}</svg>
        <span>{NOMBRE[d]}</span>
        {insignias[d] && <i className="riel-ins">{insignias[d]}</i>}
      </button>
    ));
  return (
    <nav className="riel" aria-label="Navegación técnica">
      {grupo(["inicio"])}
      <div className="riel-sep" />
      {grupo(["datos", "modelo", "resultados", "alternativas", "traza"])}
      <div className="riel-sp" />
      {grupo(["propiedades"])}
    </nav>
  );
}
