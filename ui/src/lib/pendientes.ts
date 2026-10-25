import type { TraceEntry } from "./api";

/**
 * «¿Por qué dice NO VERIFICADO y cómo se resuelve?» (2026-10-24, grupo A de
 * docs/analisis_no_verificado_2026_10_24.md).
 *
 * QUÉ HACE. Toma las entradas NO VERIFICADO de la traza que entregó el motor y, para cada una,
 * dice si se resuelve con un DATO que el proyectista puede dar —y dónde se declara— o si es una
 * verificación que el programa no tiene implementada. La explicación técnica es la del motor
 * (su primera hipótesis); aquí solo se añade la navegación.
 *
 * QUÉ NO HACE. No calcula nada, no cambia ningún estado y no supone ningún dato: el NO
 * VERIFICADO solo desaparece cuando el motor, con el dato declarado, vuelve a calcular.
 *
 * Es la ÚNICA tabla de este tipo en la interfaz; las cuatro vistas de resultados la usan.
 */

export type TipoPendiente = "dato" | "limitacion";

export interface Pendiente {
  clave: string;
  ambito: string | null;
  que: string;
  porque: string;
  comoResolver: string;
  tipo: TipoPendiente;
}

/** Lo que la vista sabe de la petición; ninguna otra cosa entra en la decisión. */
export interface ContextoPendientes {
  /** Modo de cargas «directo»: combinaciones ya formadas, sin composición CM/CV/CS. */
  modoDirecto: boolean;
  muDeclarado: boolean;
  /** Conectada: factor de CM del peso propio de la viga declarado (TBD-C13). */
  factorPesoVigaDeclarado?: boolean;
  /** Viga: sistema resistente a fuerzas laterales declarado (§21.2). */
  sistemaLateralDeclarado?: boolean;
}

const USE_MODO_POR_TIPOS =
  "Use el modo de cargas «CM, CV y sismo» (Datos › Cargas): en el modo directo el programa no " +
  "sabe qué parte de la carga es muerta, y E.020 art. 20.1 solo admite la carga muerta como " +
  "fuerza estabilizante. Con las combinaciones del programa la separa él.";

const LIMITACION =
  "No depende de un dato que usted pueda dar: es una verificación que el programa todavía no " +
  "tiene implementada. Queda registrada como pendiente; la explicación del motor dice qué falta.";

function comoResolver(e: TraceEntry, ctx: ContextoPendientes): { tipo: TipoPendiente; texto: string } {
  const id = e.id;
  if (id === "sliding") {
    if (!ctx.muDeclarado) {
      return {
        tipo: "dato",
        texto:
          "Declare el coeficiente de fricción μ suelo-concreto —y la cohesión, si su estudio de " +
          "suelos la da— en Datos › Suelo, o junto a la casilla «Verificar deslizamiento y volteo». " +
          "El programa no supone μ (E.020 art. 22.2).",
      };
    }
    if (ctx.modoDirecto) return { tipo: "dato", texto: USE_MODO_POR_TIPOS };
  }
  if ((id === "overturning_x" || id === "overturning_y") && ctx.modoDirecto) {
    return { tipo: "dato", texto: USE_MODO_POR_TIPOS };
  }
  if (id === "contact_pressure") {
    return {
      tipo: "dato",
      texto:
        "Con el área efectiva de E.050 art. 28 la presión se evalúa sobre B′×L′, y el qadm " +
        "declarado corresponde a B×L. Si su estudio de suelos da el qadm válido para el área " +
        "efectiva, marque «qadm declarado para el área efectiva» en Datos › Suelo.",
    };
  }
  if (id === "uniform_pressure_premise") {
    return {
      tipo: "dato",
      texto:
        "Declare la rigidez de la viga en Datos › Viga de conexión › «Rigidez de la viga " +
        "(§15.2.6)» si su modelo satisface E.060 §15.2.6. Es una declaración suya: el programa " +
        "no la evalúa, y declararla levanta solo este pendiente (TBD-C1).",
    };
  }
  if (id === "couple_transfer_mode") {
    return {
      tipo: "dato",
      texto:
        "Elija «Equilibrio en la cimentación» en Datos › Declaraciones obligatorias › Reparto del " +
        "par. Con el par puro, la parte que va al pórtico no se puede verificar en este programa " +
        "(TBD-C11).",
    };
  }
  if (id === "beam_self_weight_mode") {
    if (ctx.modoDirecto && !ctx.factorPesoVigaDeclarado) {
      return {
        tipo: "dato",
        texto:
          "Declare el factor de carga muerta del peso propio de la viga en Datos › Viga de " +
          "conexión, o use el modo de cargas «CM, CV y sismo», que lo toma de cada combinación " +
          "(TBD-C13).",
      };
    }
    return {
      tipo: "dato",
      texto:
        "Revise z_b en Datos › Viga de conexión: el fondo de la viga queda por encima de la cara " +
        "superior de una de las zapatas, y ese tramo no descansa sobre ella.",
    };
  }
  if (id === "beam_lateral_system" && ctx.sistemaLateralDeclarado === false) {
    return {
      tipo: "dato",
      texto:
        "Declare el sistema resistente a fuerzas laterales (muros o pórticos/dual) en Datos › " +
        "Sistema resistente: E.060 §21.2 remite a §21.4 o a §21.5 según cuál sea.",
    };
  }
  return { tipo: "limitacion", texto: LIMITACION };
}

/** Pendientes NO VERIFICADO de una traza, uno por (ámbito, id), en el orden de la traza. */
export function pendientesNoVerificado(traza: TraceEntry[] | undefined, ctx: ContextoPendientes): Pendiente[] {
  const vistos = new Set<string>();
  const salida: Pendiente[] = [];
  for (const e of traza ?? []) {
    if (e.status !== "NO VERIFICADO") continue;
    const clave = `${e.scope ?? ""}:${e.id}`;
    if (vistos.has(clave)) continue;
    vistos.add(clave);
    const r = comoResolver(e, ctx);
    salida.push({
      clave,
      ambito: e.scope ?? null,
      que: e.description,
      porque: e.hypotheses[0] ?? "",
      comoResolver: r.texto,
      tipo: r.tipo,
    });
  }
  return salida;
}
