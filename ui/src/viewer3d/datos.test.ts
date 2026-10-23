import { describe, expect, it } from "vitest";
import type { CombinedDesignResponse, CombinedSceneOut } from "../lib/api";
import { crearFormateador } from "../lib/units";
import { combinada, referencia } from "../test/fixtures";
import { alternativaCombinada, alternativasCombinada, modeloCombinada, propiedadesCombinada } from "./datos";
import type { ConnectedBarOut, ConnectedDesignResponse, ConnectedSceneOut } from "../lib/api";
import { conectada } from "../test/fixtures";
import { alternativaConectada, alternativasConectada, modeloConectada, propiedadesConectada } from "./datos";

/**
 * Visor principal de la combinada con cualquier alternativa del Top-N (2026-10-22).
 *
 * Cada alternativa trae SU escena del motor. Lo que se protege: el visor y el panel de
 * propiedades muestran la alternativa elegida —nunca la geometría de una con el rótulo de
 * otra— y el aviso de «no conforme» de la escena llega al panel.
 */
const fmt = crearFormateador(combinada.peticion.units, referencia.respuesta);
const base = combinada.respuesta.scene as CombinedSceneOut;

/** La respuesta capturada, con una escena propia —y distinguible— para cada alternativa. */
function conEscenas(): CombinedDesignResponse {
  const res = structuredClone(combinada.respuesta);
  res.top = res.top.map((a, i) => ({
    ...a,
    scene: {
      ...base, alternative_id: a.id, status_label: a.status_label ?? "", B_m: base.B_m + i, L_m: base.L_m + i,
      footing: { ...base.footing, size: { ...base.footing.size, x: base.footing.size.x + i, y: base.footing.size.y + i } },
      status_note: i === 2 ? "Esta alternativa NO puede presentarse como conforme." : "",
    },
  }));
  res.scene = res.top[0].scene!;
  return res;
}

describe("alternativaCombinada", () => {
  it("elige la alternativa del índice y su propia escena", () => {
    const res = conEscenas();
    const { alt, escena, indice } = alternativaCombinada(res, 3);
    expect(alt?.id).toBe(res.top[3].id);
    expect(escena?.alternative_id).toBe(res.top[3].id);
    expect(indice).toBe(3);
  });

  it("un índice fuera del Top-N vuelve a la recomendada", () => {
    const res = conEscenas();
    expect(alternativaCombinada(res, 99).alt?.id).toBe(res.top[0].id);
    expect(alternativaCombinada(res, 99).indice).toBe(0);
  });

  it("respuesta sin escenas por alternativa: `scene` solo sirve para la recomendada", () => {
    const res = structuredClone(combinada.respuesta);
    expect(alternativaCombinada(res, 0).escena?.alternative_id).toBe(res.top[0].id);
    // Para otra no se presta la escena de la recomendada: se dibujaría otra zapata.
    expect(alternativaCombinada(res, 1).escena).toBeNull();
  });

  it("sin resultado no hay alternativa", () => {
    expect(alternativaCombinada(null, 0)).toEqual({ alt: null, escena: null, indice: -1 });
  });
});

describe("modelo y propiedades siguen a la alternativa elegida", () => {
  it("el modelo es el de la escena de la alternativa elegida", () => {
    const res = conEscenas();
    const huella0 = modeloCombinada(combinada.peticion, res, 0, fmt).foot1;
    for (const i of [0, 1, 4]) {
      const m = modeloCombinada(combinada.peticion, res, i, fmt);
      expect(m.esquema).toBe(false);
      expect(m.id).toBe(res.top[i].id);
      // La huella crece con la alternativa: es la caja de SU escena.
      expect(m.foot1.sx).toBeCloseTo(huella0.sx + i, 12);
      expect(m.foot1.sz).toBeCloseTo(huella0.sz + i, 12);
    }
  });

  it("si la alternativa no trae escena, se dibuja el esquema y no la zapata de otra", () => {
    const res = structuredClone(combinada.respuesta);
    const m = modeloCombinada(combinada.peticion, res, 1, fmt);
    expect(m.esquema).toBe(true);
    expect(m.id).toBeNull();
  });

  it("propiedades: id, estado, posición en el Top-N y aviso de la escena", () => {
    const res = conEscenas();
    const p0 = propiedadesCombinada(combinada.peticion, res, 0, fmt);
    expect(p0.alternativa).toBe(res.top[0].id);
    expect(p0.aviso).toContain(`Alternativa 1 de ${res.top.length}`);
    expect(p0.aviso).toContain("(la recomendada)");

    const p2 = propiedadesCombinada(combinada.peticion, res, 2, fmt);
    expect(p2.alternativa).toBe(res.top[2].id);
    expect(p2.estado).toBe(res.top[2].status_label);
    expect(p2.aviso).toContain(`Alternativa 3 de ${res.top.length}`);
    expect(p2.aviso).not.toContain("recomendada");
    expect(p2.aviso).toContain("NO puede presentarse como conforme");
    const geo = p2.secciones.find((s) => s.titulo.startsWith("Geometría"))!;
    expect(geo.filas.find((f) => f.sym === "h")!.valor).toBe(fmt.con(res.top[2].h_m, "length", 2));
  });
});

describe("alternativasCombinada: lo que ofrece el selector del visor", () => {
  it("todas las del Top-N, en el orden del motor, con su geometría y su rótulo", () => {
    const res = conEscenas();
    const opciones = alternativasCombinada(res, fmt);
    expect(opciones.map((o) => o.id)).toEqual(res.top.map((a) => a.id));
    const a = res.top[1];
    expect(opciones[1].texto).toBe(
      `${a.id} · ${fmt.texto(a.length_m, "length", 2)} × ${fmt.texto(a.width_m, "length", 2)} × ` +
      `${fmt.texto(a.h_m, "length", 2)} m · ${a.status_label}`,
    );
    expect(opciones[0].texto.endsWith(" · recomendada")).toBe(true);
    expect(opciones.slice(1).some((o) => o.texto.includes("recomendada"))).toBe(false);
  });
});

// ---------------------------------------------------------------------------
// Conectada (fase 5, 2026-10-23): cualquier terna del Top-N en el visor principal
// ---------------------------------------------------------------------------

const fmtC = crearFormateador(conectada.peticion.units, referencia.respuesta);
const escenaC = conectada.respuesta.scene as ConnectedSceneOut;

function conEscenasC(): ConnectedDesignResponse {
  const res = structuredClone(conectada.respuesta);
  res.accepted = res.accepted.map((a, i) => ({
    ...a,
    scene: {
      ...escenaC, alternative_id: a.id,
      exterior_footing: { ...escenaC.exterior_footing, size: { ...escenaC.exterior_footing.size, y: escenaC.exterior_footing.size.y + i } },
      open_tbds: i === 1 ? ["TBD-C11"] : [],
    },
  }));
  res.scene = res.accepted[0].scene!;
  return res;
}

describe("conectada: el visor y las propiedades siguen a la terna elegida", () => {
  it("cada terna dibuja SU escena; fuera del Top-N vuelve a la recomendada", () => {
    const res = conEscenasC();
    expect(res.accepted.length).toBeGreaterThan(1);
    const base = modeloConectada(conectada.peticion, res, 0, fmtC).foot1;
    const m1 = modeloConectada(conectada.peticion, res, 1, fmtC);
    expect(m1.id).toBe(res.accepted[1].id);
    expect(m1.foot1.sz).toBeCloseTo(base.sz + 1, 12);
    expect(alternativaConectada(res, 99).alt?.id).toBe(res.accepted[0].id);
  });

  it("sin escena por terna, la de la respuesta solo sirve para la recomendada", () => {
    const res = structuredClone(conectada.respuesta);
    expect(alternativaConectada(res, 0).escena?.alternative_id).toBe(res.accepted[0].id);
    if (res.accepted.length > 1) expect(modeloConectada(conectada.peticion, res, 1, fmtC).esquema).toBe(true);
  });

  it("las propiedades dicen la posición en el Top-N y los pendientes abiertos de la terna", () => {
    const res = conEscenasC();
    const p1 = propiedadesConectada(conectada.peticion, res, 1, fmtC);
    expect(p1.alternativa).toBe(res.accepted[1].id);
    expect(p1.aviso).toContain(`Terna 2 de ${res.accepted.length}`);
    expect(p1.aviso).toContain("Pendientes abiertos: TBD-C11");
    expect(propiedadesConectada(conectada.peticion, res, 0, fmtC).aviso).toContain("(la recomendada)");
  });

  it("el selector ofrece todas las ternas del Top-N, en el orden del motor", () => {
    const res = conEscenasC();
    const op = alternativasConectada(res, fmtC);
    expect(op.map((o) => o.id)).toEqual(res.accepted.map((a) => a.id));
    expect(op[0].texto.endsWith(" · recomendada")).toBe(true);
  });

  it("las barras de la escena llegan al modelo con la misma conversión que las cajas", () => {
    const barra = (element: ConnectedBarOut["element"], x: number): ConnectedBarOut => ({
      index: 0, direction: "X", layer: "inferior", diameter_m: 0.0159, length_m: 1,
      start: { x, y: 0.2, z: 0.1 }, end: { x: x + 1, y: 0.2, z: 0.1 },
      has_hook: false, hook_type: "ninguno", element, orientative: element === "viga",
    });
    const res = conEscenasC();
    res.accepted[0].scene = { ...res.accepted[0].scene!, bars: [barra("exterior", 0.5), barra("viga", 2)], bars_note: "Armado de la viga orientativo: prueba" };
    const m = modeloConectada(conectada.peticion, res, 0, fmtC);
    expect(m.barras.map((b) => b.nombre)).toEqual(["Z1_inf_B_1", "VC1_inf_1"]);
    expect(m.barras[0].a).toEqual([0.5, 0.1 - m.Df, -0.2]);
    expect(m.avisoArmado).toBe("Armado de la viga orientativo: prueba");
    expect(m.notaArmado).toBeNull();
  });
});
