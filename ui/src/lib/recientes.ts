import type {
  BeamDesignResponse,
  CombinedDesignResponse,
  ConnectedDesignResponse,
  DesignResponse,
  Tipologia,
} from "./api";

/**
 * PROYECTOS RECIENTES de este navegador.
 *
 * QUÉ ES. Un registro local —`localStorage`— de las peticiones con las que se ha
 * trabajado, para poder volver a ellas desde el inicio. No hay un almacén de proyectos
 * en el servidor: la API no tiene endpoint para listarlos ni guardarlos, y este registro
 * no finge uno. Lo dice la pantalla.
 *
 * QUÉ GUARDA DEL CÁLCULO. Solo un RESUMEN del último resultado, copiado literalmente de
 * campos de la respuesta del motor (recuentos, estado global, rótulo). Nunca el
 * resultado entero y nunca un estado derivado aquí. Además se guarda la huella de la
 * petición con la que se calculó: si los datos cambian después, el resumen se presenta
 * como DESACTUALIZADO, porque ya no corresponde a lo que hay en pantalla.
 *
 * Al abrir un reciente se vuelve a calcular cuando el usuario lo pida, como con un
 * archivo (`project.ts`): lo que se ve corresponde siempre al motor de hoy.
 */

const CLAVE = "zapata:recientes:v1";
const MAXIMO = 12;

export interface ResumenCalculo {
  /** ISO 8601. */
  calculado_en: string;
  /** Huella de la petición calculada (ver `huella`). */
  huella: string;
  /**
   * Estado crudo (CheckStatus) que el motor da al conjunto, cuando lo da: el
   * `overall_status` de la conectada y el `status` de la viga. En aislada y combinada
   * el motor no entrega un estado global, y aquí tampoco se inventa.
   */
  estado: string | null;
  /** Rótulo del vocabulario único, SOLO si el motor lo entregó en la respuesta. */
  rotulo: string | null;
  /** Frases ya compuestas a partir de recuentos del motor, sin aritmética. */
  cifras: { etiqueta: string; valor: string }[];
  /** Avisos que el motor marcó: búsqueda truncada, pegada al borde… */
  avisos: string[];
  /** true si el motor dice que puede afirmar conformidad (`can_claim_compliance`). */
  puede_afirmar_conformidad: boolean | null;
}

export interface ProyectoReciente {
  id: string;
  tipologia: Tipologia;
  nombre: string;
  actualizado_en: string;
  peticion: unknown;
  ultimo_calculo: ResumenCalculo | null;
}

/** Huella de contenido: basta para saber si la petición cambió. No es criptográfica. */
export function huella(peticion: unknown): string {
  const s = JSON.stringify(peticion) ?? "";
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return (h >>> 0).toString(16) + ":" + s.length;
}

const idDe = (tipologia: Tipologia, nombre: string) => `${tipologia}::${nombre.trim() || "(sin nombre)"}`;

export function leerRecientes(): ProyectoReciente[] {
  try {
    const crudo = localStorage.getItem(CLAVE);
    const lista = crudo ? (JSON.parse(crudo) as ProyectoReciente[]) : [];
    return Array.isArray(lista) ? lista.filter((p) => p && p.id && p.tipologia) : [];
  } catch {
    return [];
  }
}

function escribir(lista: ProyectoReciente[]) {
  try {
    localStorage.setItem(CLAVE, JSON.stringify(lista.slice(0, MAXIMO)));
  } catch {
    /* modo privado o cuota llena: el registro es una comodidad, no un dato del proyecto */
  }
}

/**
 * Anota la petición vigente de una tipología. El proyecto se identifica por tipología y
 * nombre: renombrarlo crea otra entrada, que es lo que el usuario espera de «guardar como».
 */
export function anotarPeticion(tipologia: Tipologia, peticion: { project_name?: string }): ProyectoReciente[] {
  const nombre = peticion.project_name ?? "";
  const id = idDe(tipologia, nombre);
  const lista = leerRecientes();
  const previo = lista.find((p) => p.id === id);
  const siguiente: ProyectoReciente = {
    id,
    tipologia,
    nombre,
    actualizado_en: new Date().toISOString(),
    peticion,
    ultimo_calculo: previo?.ultimo_calculo ?? null,
  };
  // Sin cambios de contenido no se reordena: abrir un proyecto no es modificarlo.
  if (previo && JSON.stringify(previo.peticion) === JSON.stringify(peticion)) return lista;
  const nueva = [siguiente, ...lista.filter((p) => p.id !== id)];
  escribir(nueva);
  return nueva;
}

export function anotarCalculo(
  tipologia: Tipologia,
  peticion: { project_name?: string },
  resumen: Omit<ResumenCalculo, "calculado_en" | "huella">,
): ProyectoReciente[] {
  const id = idDe(tipologia, peticion.project_name ?? "");
  const lista = leerRecientes();
  const previo = lista.find((p) => p.id === id);
  const entrada: ProyectoReciente = {
    id,
    tipologia,
    nombre: peticion.project_name ?? "",
    actualizado_en: new Date().toISOString(),
    peticion,
    ultimo_calculo: { ...resumen, calculado_en: new Date().toISOString(), huella: huella(peticion) },
  };
  const nueva = [entrada, ...lista.filter((p) => p.id !== (previo?.id ?? id))];
  escribir(nueva);
  return nueva;
}

export function quitarReciente(id: string): ProyectoReciente[] {
  const nueva = leerRecientes().filter((p) => p.id !== id);
  escribir(nueva);
  return nueva;
}

/** ¿El resumen guardado corresponde todavía a la petición guardada? */
export function resumenVigente(p: ProyectoReciente): boolean {
  return !!p.ultimo_calculo && p.ultimo_calculo.huella === huella(p.peticion);
}

// --- Resúmenes: SOLO campos de la respuesta del motor ---------------------------------

const n = (v: number | undefined | null) => (v === undefined || v === null ? "—" : String(v));

export function resumenAislada(r: DesignResponse): Omit<ResumenCalculo, "calculado_en" | "huella"> {
  const s = r.summary;
  const hist = Object.entries(s.status_histogram ?? {})
    .filter(([, v]) => v > 0)
    .map(([k, v]) => `${k} ${v}`)
    .join(" · ");
  return {
    estado: null,
    rotulo: null,
    cifras: [
      { etiqueta: "Geometrías evaluadas", valor: n(s.n_evaluated) },
      { etiqueta: "Alternativas aceptadas", valor: n(s.n_valid) },
      { etiqueta: "Descartadas", valor: n(s.n_discarded) },
      ...(hist ? [{ etiqueta: "Estados (motor)", valor: hist }] : []),
      ...(r.top[0] ? [{ etiqueta: `Mejor (${r.top[0].id})`, valor: r.top[0].status }] : []),
    ],
    avisos: [s.search_boundary_note, s.pruned_note].filter((x): x is string => !!x),
    puede_afirmar_conformidad: null,
  };
}

export function resumenCombinada(r: CombinedDesignResponse): Omit<ResumenCalculo, "calculado_en" | "huella"> {
  return {
    estado: null,
    rotulo: null,
    cifras: [
      { etiqueta: "Geometrías evaluadas", valor: n(r.evaluated_count) },
      { etiqueta: "Aceptadas", valor: n(r.accepted_count ?? r.top.length) },
      { etiqueta: "Conformes", valor: n(r.accepted_and_compliant_count) },
      { etiqueta: "No verificadas", valor: n(r.not_verified_count) },
      { etiqueta: "Con observaciones", valor: n(r.accepted_with_findings_count) },
    ],
    avisos: [r.truncated ? "Búsqueda truncada" : "", r.search_boundary_note ?? ""].filter(Boolean),
    puede_afirmar_conformidad: r.can_claim_compliance ?? null,
  };
}

export function resumenConectada(r: ConnectedDesignResponse): Omit<ResumenCalculo, "calculado_en" | "huella"> {
  return {
    estado: r.overall_status,
    rotulo: r.accepted[0]?.status_label ?? null,
    cifras: [
      { etiqueta: "Ternas evaluadas", valor: n(r.evaluated_count) },
      { etiqueta: "Aceptadas", valor: n(r.accepted_count) },
      { etiqueta: "Conformes", valor: n(r.accepted_and_compliant_count) },
      { etiqueta: "No verificadas", valor: n(r.not_verified_count) },
      { etiqueta: "Rechazadas", valor: n(r.rejected_count) },
    ],
    avisos: [r.headline, r.truncated ? "Búsqueda truncada" : "", r.search_boundary_note ?? ""].filter(Boolean),
    puede_afirmar_conformidad: r.can_claim_compliance,
  };
}

export function resumenViga(r: BeamDesignResponse): Omit<ResumenCalculo, "calculado_en" | "huella"> {
  return {
    estado: r.status,
    rotulo: null,
    cifras: [{ etiqueta: "Entradas de traza", valor: n(r.trace.length) }],
    avisos: r.messages.slice(0, 2),
    puede_afirmar_conformidad: null,
  };
}
