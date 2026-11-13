import { useEffect, useMemo, useRef, useState, type PointerEvent as PE, type ReactElement, type ReactNode, type WheelEvent as WE } from "react";
import { limites, type Vertice } from "../lib/lote";

/**
 * Planta en SVG común a las pestañas Terreno y Columnas y Placas: X a la derecha, Y hacia
 * arriba (norte), en la unidad de longitud del proyecto.
 *
 * Pone la vista (zoom con la rueda, desplazamiento arrastrando el fondo, F para ajustar), la
 * rejilla de 1 m, el norte y la escala gráfica. Lo que se dibuja encima y cómo se edita lo
 * decide cada pestaña con `children`.
 */

export interface PlanoCtx {
  /** Tamaños de texto y de manija proporcionales a la vista, en unidades del dibujo. */
  fuente: number;
  radio: number;
}

export default function Plano({
  encuadre, aMetro, unidad, titulo, subtitulo, ariaLabel, vacio,
  onMover, onSoltar, onSalir, onFondo, children,
}: {
  /** Puntos que la vista ajustada tiene que mostrar. */
  encuadre: Vertice[];
  aMetro: number;
  unidad: string;
  titulo: string;
  subtitulo: string;
  ariaLabel: string;
  /** Mensaje centrado cuando no hay nada que dibujar. */
  vacio?: string | null;
  /** `ctx` da los tamaños de la vista actual: sirve para tolerancias proporcionales al zoom. */
  onMover?: (p: { x: number; y: number }, e: PE<SVGSVGElement>, ctx: PlanoCtx) => void;
  onSoltar?: () => void;
  onSalir?: () => void;
  /** Pulsación sobre el fondo. Si devuelve true, la usó la pestaña y no se desplaza la vista. */
  onFondo?: (p: { x: number; y: number }, e: PE<SVGSVGElement>) => boolean;
  children: (ctx: PlanoCtx) => ReactNode;
}) {
  const svgRef = useRef<SVGSVGElement>(null);
  const [vista, setVista] = useState<{ x: number; y: number; w: number; h: number } | null>(null);
  const [paneo, setPaneo] = useState<{ cx: number; cy: number; vx: number; vy: number } | null>(null);

  const ajustada = useMemo(() => {
    const b = limites(encuadre.length ? encuadre : [{ x_m: 0, y_m: 0 }, { x_m: 20 / aMetro, y_m: 15 / aMetro }]);
    const w = Math.max(b.x1 - b.x0, 1 / aMetro), h = Math.max(b.y1 - b.y0, 1 / aMetro);
    const m = Math.max(w, h) * 0.18;
    return { x: b.x0 - m, y: -(b.y1 + m), w: w + 2 * m, h: h + 2 * m };
  }, [encuadre, aMetro]);
  const v = vista ?? ajustada;
  const esc = Math.max(v.w, v.h);
  const ctx: PlanoCtx = { fuente: esc / 55, radio: esc / 110 };

  // F: ajustar la vista. No actúa mientras se escribe en un campo.
  useEffect(() => {
    const tecla = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement | null;
      if (el && (el.tagName === "INPUT" || el.tagName === "SELECT" || el.tagName === "TEXTAREA")) return;
      if (!e.ctrlKey && !e.metaKey && e.key.toLowerCase() === "f") setVista(null);
    };
    window.addEventListener("keydown", tecla);
    return () => window.removeEventListener("keydown", tecla);
  }, []);

  const mundo = (e: { clientX: number; clientY: number }) => {
    const m = svgRef.current?.getScreenCTM();
    if (!m) return { x: 0, y: 0 };
    const p = new DOMPoint(e.clientX, e.clientY).matrixTransform(m.inverse());
    return { x: p.x, y: -p.y };
  };

  const rejilla = 1 / aMetro; // 1 m
  const lineas: ReactElement[] = [];
  if (esc / rejilla < 400) {
    for (let x = Math.floor(v.x / rejilla) * rejilla; x <= v.x + v.w; x += rejilla)
      lineas.push(<line key={`x${x}`} x1={x} y1={v.y} x2={x} y2={v.y + v.h} className="rej" />);
    for (let y = Math.floor(v.y / rejilla) * rejilla; y <= v.y + v.h; y += rejilla)
      lineas.push(<line key={`y${y}`} x1={v.x} y1={y} x2={v.x + v.w} y2={y} className="rej" />);
  }
  const barra = Math.pow(10, Math.floor(Math.log10(esc / 4)));
  const soltar = () => { onSoltar?.(); setPaneo(null); };

  return (
    <div className="terreno-plano">
      <div className="plano-cab">
        <b>{titulo}</b><span>{subtitulo}</span>
        <button className="cima-btn ghost" onClick={() => setVista(null)} title="Ajustar la vista (F)">Ajustar</button>
      </div>
      <svg ref={svgRef} viewBox={`${v.x} ${v.y} ${v.w} ${v.h}`} preserveAspectRatio="xMidYMid meet"
        role="img" aria-label={ariaLabel}
        onPointerMove={(e) => {
          onMover?.(mundo(e), e, ctx);
          if (paneo) {
            const k = v.w / svgRef.current!.clientWidth;
            setVista({ ...v, x: paneo.vx - (e.clientX - paneo.cx) * k, y: paneo.vy - (e.clientY - paneo.cy) * k });
          }
        }}
        onPointerUp={soltar}
        onPointerLeave={() => { onSalir?.(); soltar(); }}
        onPointerDown={(e) => {
          const fondo = e.target === svgRef.current || (e.target as Element).classList.contains("rej")
            || (e.target as Element).classList.contains("fondo");
          if (!fondo) return;
          if (onFondo?.(mundo(e), e)) return;
          setPaneo({ cx: e.clientX, cy: e.clientY, vx: v.x, vy: v.y });
        }}
        onWheel={(e: WE<SVGSVGElement>) => {
          const p = mundo(e);
          const f = e.deltaY > 0 ? 1.15 : 1 / 1.15;
          const px = p.x, py = -p.y;
          setVista({ x: px - (px - v.x) * f, y: py - (py - v.y) * f, w: v.w * f, h: v.h * f });
        }}>
        {lineas}
        {children(ctx)}
        <g className="norte" pointerEvents="none">
          <path d={`M ${v.x + esc * 0.04} ${v.y + v.h - esc * 0.06} l ${esc * 0.012} ${-esc * 0.05} l ${esc * 0.012} ${esc * 0.05} z`} />
          <text x={v.x + esc * 0.052} y={v.y + v.h - esc * 0.015} fontSize={ctx.fuente * 0.9} textAnchor="middle">N</text>
          <line x1={v.x + esc * 0.09} y1={v.y + v.h - esc * 0.03} x2={v.x + esc * 0.09 + barra} y2={v.y + v.h - esc * 0.03} />
          <text x={v.x + esc * 0.09 + barra / 2} y={v.y + v.h - esc * 0.012} fontSize={ctx.fuente * 0.8} textAnchor="middle">
            {barra} {unidad}
          </text>
        </g>
      </svg>
      {vacio && <div className="plano-vacio">{vacio}</div>}
    </div>
  );
}

/** Ctrl+Z deshace y Ctrl+Y (o Ctrl+Mayús+Z) rehace. No actúan mientras se escribe en un campo. */
/** Captura el puntero en el plano para arrastrar y dice si hay arrastre. Un puntero que ya no
 * está activo (un toque que terminó antes, o un evento sintético) hace que el navegador lance
 * una excepción: entonces no hay nada que arrastrar, porque no llegará el `pointerup` que lo
 * suelta. Sin captura en el entorno (jsdom), se arrastra igual. */
export function capturarPuntero(svg: SVGSVGElement | null, id: number): boolean {
  try {
    svg?.setPointerCapture?.(id);
    return true;
  } catch {
    return false;
  }
}

export function useAtajosHistorial(onDeshacer: () => void, onRehacer: () => void): void {
  useEffect(() => {
    const tecla = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement | null;
      if (el && (el.tagName === "INPUT" || el.tagName === "SELECT" || el.tagName === "TEXTAREA")) return;
      const k = e.key.toLowerCase();
      if ((e.ctrlKey || e.metaKey) && k === "z" && !e.shiftKey) { e.preventDefault(); onDeshacer(); }
      else if ((e.ctrlKey || e.metaKey) && (k === "y" || (k === "z" && e.shiftKey))) { e.preventDefault(); onRehacer(); }
    };
    window.addEventListener("keydown", tecla);
    return () => window.removeEventListener("keydown", tecla);
  }, [onDeshacer, onRehacer]);
}
