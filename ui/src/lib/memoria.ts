import type { Tipologia } from "./api";
import { errorDeRespuesta } from "./errores";

/**
 * Memoria de cálculo de UNA alternativa, abierta en una pestaña nueva.
 *
 * Usa los endpoints de informe que ya existen —el HTML lo redacta el motor— con el
 * `alternative_id` que los tres admiten. Se diferencia de los clientes de `api.ts` en
 * dos cosas de presentación, no de contrato:
 *
 *   - La pestaña se abre EN EL MISMO CLIC, antes de esperar al servidor. El informe repite
 *     la búsqueda y puede tardar varios segundos (la conectada, más); abrirla después de
 *     esperar hace que el navegador la bloquee, y en combinada y conectada el bloqueo
 *     pasaba en silencio.
 *   - El error se muestra en esa pestaña y además se lanza, normalizado (`errores.ts`), para
 *     que la pantalla que lo pidió también lo diga.
 *
 * `api.ts` no se toca: está reservado por Codex mientras integra su cambio.
 */

const RUTA: Partial<Record<Tipologia, string>> = {
  aislada: "/api/report",
  combinada: "/api/report-combined",
  conectada: "/api/report-connected",
  viga: "/api/report-beam",
};

const esc = (t: string) => t.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]!);

function pagina(titulo: string, cuerpo: string): string {
  return `<!doctype html><html lang="es"><head><meta charset="utf-8"><title>${esc(titulo)}</title>
<style>body{font:14px/1.5 system-ui,sans-serif;margin:48px auto;max-width:640px;padding:0 16px;color:#1b1f24}
h1{font-size:18px} .e{border-left:3px solid #a4262c;background:#fbeced;padding:10px 14px}</style></head>
<body>${cuerpo}</body></html>`;
}

export async function abrirMemoria(tipologia: Tipologia, peticion: object, alternativeId?: string): Promise<void> {
  // Fase 13: la corrida comparte pantalla con la combinada, pero no su memoria.
  const ruta = tipologia === "combinada" && (peticion as { strip?: unknown }).strip ? "/api/report-strip" : RUTA[tipologia];
  if (!ruta) throw new Error(`No hay memoria para la tipología «${tipologia}».`);

  // Síncrono, dentro del gesto del usuario.
  const win = window.open("", "_blank");
  if (!win) {
    throw new Error("El navegador bloqueó la pestaña nueva. Permita las ventanas emergentes de esta página para ver la memoria.");
  }
  const rotulo = alternativeId ? `la alternativa ${alternativeId}` : "la alternativa recomendada";
  win.document.write(pagina("Generando memoria…", `<h1>Generando la memoria de ${esc(rotulo)}…</h1>
<p>El motor repite la búsqueda con la petición calculada y redacta la memoria. Puede tardar unos segundos.</p>`));
  win.document.close();

  try {
    const res = await fetch(ruta, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(tipologia === "viga" ? peticion : { ...peticion, alternative_id: alternativeId ?? null }),
    });
    if (!res.ok) throw await errorDeRespuesta(res);
    const html = await res.text();
    win.document.open();
    win.document.write(html);
    win.document.close();
  } catch (e) {
    const msg = e instanceof Error ? e.message : String(e);
    if (!win.closed) {
      win.document.open();
      win.document.write(pagina("Memoria no generada", `<h1>No se pudo generar la memoria de ${esc(rotulo)}</h1>
<div class="e">${esc(msg)}</div><p>Puede cerrar esta pestaña.</p>`));
      win.document.close();
    }
    throw e;
  }
}

/**
 * Memoria del PROYECTO EN PLANTA (fase 10): todas las cimentaciones aprobadas en un documento,
 * en las unidades del proyecto. La redacta la API (`api/memoria_proyecto.py`), que diseña la
 * planta antes de escribirla. Mismo mecanismo que la de una alternativa: la pestaña se abre en
 * el clic.
 */
export async function abrirMemoriaProyecto(proyecto: object, nombre: string): Promise<void> {
  const win = window.open("", "_blank");
  if (!win) {
    throw new Error("El navegador bloqueó la pestaña nueva. Permita las ventanas emergentes de esta página para ver la memoria.");
  }
  win.document.write(pagina("Generando memoria…", `<h1>Generando la memoria del proyecto «${esc(nombre)}»…</h1>
<p>El motor diseña las cimentaciones aprobadas y redacta la memoria. Puede tardar unos segundos por cimentación.</p>`));
  win.document.close();
  try {
    const res = await fetch("/api/proyecto-planta/memoria", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ proyecto }),
    });
    if (!res.ok) throw await errorDeRespuesta(res);
    const html = await res.text();
    win.document.open();
    win.document.write(html);
    win.document.close();
  } catch (e) {
    const msg = e instanceof Error ? e.message : String(e);
    if (!win.closed) {
      win.document.open();
      win.document.write(pagina("Memoria no generada", `<h1>No se pudo generar la memoria del proyecto</h1>
<div class="e">${esc(msg)}</div><p>Puede cerrar esta pestaña.</p>`));
      win.document.close();
    }
    throw e;
  }
}
