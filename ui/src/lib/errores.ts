/**
 * Normalizador de los errores de la API, SOLO para presentarlos.
 *
 * El servidor responde hoy con tres formas de `detail` (documentadas por Codex en
 * `docs/auditoria_arquitectura_contratos_2026_10_13.md`, rama `codex/tarea`):
 *
 *   1. texto:                    {"detail": "La alternativa X no está entre las válidas."}
 *   2. objeto:                   {"detail": {"error": "Datos de entrada inválidos", "detail": "…"}}
 *   3. validación de Pydantic:   {"detail": [{"loc": ["body", "soil", "qadm_kPa"], "msg": "…"}]}
 *
 * Los clientes que solo leen `detail.detail` pierden las formas 1 y 3. Aquí no se
 * reinterpreta nada: se conserva el mensaje del servidor y, cuando lo hay, el campo.
 * No cambia códigos HTTP ni validaciones.
 */

export interface CampoConError {
  /** Ruta del campo sin el prefijo `body`, p. ej. "soil.qadm_kPa" o "columns.1.bx_m". */
  ruta: string;
  mensaje: string;
}

export interface ErrorApiInfo {
  estado: number | null;
  /** Rótulo corto, cuando el servidor lo da (`error`). */
  titulo: string | null;
  mensaje: string;
  campos: CampoConError[];
}

export class ErrorDeApi extends Error {
  info: ErrorApiInfo;
  constructor(info: ErrorApiInfo) {
    super(info.titulo ? `${info.titulo}: ${info.mensaje}` : info.mensaje);
    this.name = "ErrorDeApi";
    this.info = info;
  }
}

function rutaDe(loc: unknown): string {
  if (!Array.isArray(loc)) return "";
  const partes = loc.map(String);
  return (partes[0] === "body" ? partes.slice(1) : partes).join(".");
}

/** Convierte el cuerpo de una respuesta de error en una estructura presentable. */
export function normalizarError(estado: number | null, cuerpo: unknown): ErrorApiInfo {
  const vacio = { estado, titulo: null, campos: [] as CampoConError[] };
  const detalle = (cuerpo as { detail?: unknown } | null)?.detail;

  if (typeof detalle === "string") return { ...vacio, mensaje: detalle };

  if (Array.isArray(detalle)) {
    const campos = detalle.map((d) => {
      const e = d as { loc?: unknown; msg?: unknown };
      return { ruta: rutaDe(e.loc), mensaje: String(e.msg ?? JSON.stringify(d)) };
    });
    return {
      ...vacio,
      titulo: "La petición no es válida",
      mensaje: campos.map((c) => (c.ruta ? `${c.ruta}: ${c.mensaje}` : c.mensaje)).join(" · ") || "Error de validación.",
      campos,
    };
  }

  if (detalle && typeof detalle === "object") {
    const o = detalle as { error?: unknown; detail?: unknown; message?: unknown };
    const interior = o.detail ?? o.message;
    return {
      ...vacio,
      titulo: typeof o.error === "string" ? o.error : null,
      mensaje: typeof interior === "string" ? interior : JSON.stringify(interior ?? detalle),
    };
  }

  if (typeof cuerpo === "string" && cuerpo.trim()) return { ...vacio, mensaje: cuerpo.trim().slice(0, 600) };
  return { ...vacio, mensaje: estado ? `El servidor respondió ${estado} sin explicación.` : "Sin respuesta del servidor." };
}

/** Lee una respuesta no satisfactoria y devuelve el error ya normalizado. */
export async function errorDeRespuesta(res: Response): Promise<ErrorDeApi> {
  const texto = await res.text().catch(() => "");
  let cuerpo: unknown = texto;
  try {
    cuerpo = JSON.parse(texto);
  } catch {
    /* no era JSON: se conserva el texto */
  }
  return new ErrorDeApi(normalizarError(res.status, cuerpo));
}
