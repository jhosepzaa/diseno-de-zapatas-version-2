import { useMemo } from "react";
import { Canvas } from "@react-three/fiber";
import { Grid, Html, Line, OrbitControls } from "@react-three/drei";
import * as THREE from "three";
import type { Pieza3D, TrayectoriaAcero } from "../lib/api";
import { claseEstado } from "../lib/gruposPlanta";

/**
 * Todas las cimentaciones del proyecto en una sola escena (fase 8).
 *
 * Solo dibujo: cada pieza es la huella que entrega la planta, en SI, extruida entre las cotas
 * que da `api/proyecto_planta.py` (fondo en −Df y cara superior con el peralte de la
 * alternativa del motor). La escena usa x = X del proyecto, y = cota (hacia arriba) y
 * z = −Y, de modo que la planta se ve con el norte hacia el fondo.
 */

export interface PiezaEnEscena extends Pieza3D {
  grupo: string;
  estado: string | null;
}

/** Color por diámetro, solo para distinguirlos en la escena. */
const COLOR_BARRA: Record<string, string> = {
  '3/8"': "#7a8a99", '1/2"': "#2a5f9c", '5/8"': "#167a68", '3/4"': "#b54827", '1"': "#865799",
};

/** Todas las barras de un diámetro en una sola geometría de segmentos (miles de barras sin mil objetos). */
function Barras({ acero }: { acero: TrayectoriaAcero[] }) {
  const porDiametro = useMemo(() => {
    const grupos = new Map<string, number[]>();
    for (const t of acero) {
      const lista = grupos.get(t.designation) ?? [];
      for (let i = 1; i < t.points.length; i++) {
        const [ax, ay, az] = t.points[i - 1], [bx, by, bz] = t.points[i];
        // Escena: x = X, y = cota, z = −Y.
        lista.push(ax, az, -ay, bx, bz, -by);
      }
      grupos.set(t.designation, lista);
    }
    return [...grupos.entries()].map(([d, pos]) => {
      const g = new THREE.BufferGeometry();
      g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
      return { d, g };
    });
  }, [acero]);
  return <>{porDiametro.map(({ d, g }) => (
    <lineSegments key={d} geometry={g}>
      <lineBasicMaterial color={COLOR_BARRA[d] ?? "#333"} />
    </lineSegments>
  ))}</>;
}

const COLOR: Record<string, string> = {
  ok: "#2f8a5c", obs: "#b07a10", nv: "#67509a", fail: "#b0343a", sin: "#8a939c",
};

function Prisma({ p, elegido, onElegir, translucido }: { p: PiezaEnEscena; elegido: boolean; onElegir: (g: string) => void;
  translucido?: boolean }) {
  const geometria = useMemo(() => {
    const forma = new THREE.Shape(p.vertices_m.map(([x, y]) => new THREE.Vector2(x, y)));
    return new THREE.ExtrudeGeometry(forma, { depth: Math.max(p.z_sup_m - p.z_inf_m, 1e-3), bevelEnabled: false });
  }, [p]);
  const color = p.pieza === "columna" ? "#6b6f75" : p.pieza === "viga" ? "#9aa3ad" : COLOR[claseEstado(p.estado)];
  return (
    // Rotar −90° en X lleva el plano XY de la forma al suelo y la extrusión hacia arriba.
    <mesh geometry={geometria} rotation={[-Math.PI / 2, 0, 0]} position={[0, p.z_inf_m, 0]}
      onClick={(e) => { e.stopPropagation(); onElegir(p.grupo); }}>
      <meshStandardMaterial color={color} transparent depthWrite={!translucido}
        opacity={translucido ? (p.pieza === "columna" ? 0.35 : 0.18) : p.pieza === "columna" ? 0.95 : 0.82}
        emissive={elegido ? "#2b6cb0" : "#000000"} emissiveIntensity={elegido ? 0.35 : 0} />
    </mesh>
  );
}

export default function Escena3DProyecto({ piezas, lote_m, elegido, onElegir, acero }: {
  piezas: PiezaEnEscena[];
  /** Con acero, el concreto se ve translúcido para que se lean las barras. */
  acero?: TrayectoriaAcero[];
  lote_m: [number, number][];
  elegido: string | null;
  onElegir: (grupo: string) => void;
}) {
  const centro = useMemo(() => {
    const xs = lote_m.map((v) => v[0]), ys = lote_m.map((v) => v[1]);
    if (!xs.length) return { x: 0, y: 0, r: 10 };
    const x = (Math.min(...xs) + Math.max(...xs)) / 2, y = (Math.min(...ys) + Math.max(...ys)) / 2;
    return { x, y, r: Math.max(Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys), 4) };
  }, [lote_m]);
  const contorno = lote_m.length >= 3
    ? [...lote_m, lote_m[0]].map(([x, y]) => new THREE.Vector3(x, 0.002, -y))
    : null;
  return (
    <Canvas camera={{ position: [centro.x + centro.r * 0.7, centro.r * 0.8, -centro.y + centro.r * 0.9], fov: 40 }}
      onPointerMissed={() => undefined}>
      <ambientLight intensity={0.7} />
      <directionalLight position={[10, 20, 8]} intensity={0.8} />
      {piezas.map((p, i) => (
        <Prisma key={`${p.grupo}-${p.pieza}-${i}`} p={p} elegido={elegido === p.grupo} onElegir={onElegir}
          translucido={!!acero?.length} />
      ))}
      {!!acero?.length && <Barras acero={acero} />}
      {contorno && <Line points={contorno} color="#2b6cb0" lineWidth={1.5} />}
      <Grid position={[centro.x, 0, -centro.y]} args={[centro.r * 2, centro.r * 2]} cellSize={1} sectionSize={5}
        cellColor="#c9ced4" sectionColor="#9aa3ad" fadeDistance={centro.r * 4} infiniteGrid={false} />
      <Html position={[centro.x - centro.r / 2, 0.05, -centro.y + centro.r / 2]} style={{ pointerEvents: "none" }}>
        <span className="escena-nota">NTN ±0,00 · cotas en m</span>
      </Html>
      <OrbitControls target={[centro.x, -1, -centro.y]} makeDefault />
    </Canvas>
  );
}
