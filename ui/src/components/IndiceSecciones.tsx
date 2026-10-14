import { useEffect, useState, type RefObject } from "react";

/**
 * Índice de las secciones del formulario abierto en el cajón de datos.
 *
 * NO define las secciones: las LEE de los paneles ya renderizados (`.panel > h2`). Así
 * cada tipología muestra las suyas —la conectada, «Declaraciones obligatorias» y «Viga de
 * conexión»; la combinada, «Recubrimiento de la cara superior»…— sin una segunda lista
 * que mantener, y sin tocar los formularios.
 *
 * Tampoco inventa reglas de validación: marca una sección cuando el propio panel ya
 * muestra en ella un aviso (`.note.warn`) o un error (`.note.fail`). El estado global
 * «listo / faltan datos» es el que cada panel comunica con `onListo`.
 */

interface Seccion {
  id: string;
  titulo: string;
  aviso: "fail" | "warn" | null;
  el: HTMLElement;
}

function leer(raiz: HTMLElement): Seccion[] {
  return [...raiz.querySelectorAll<HTMLElement>(".panel")]
    .map((el, i) => {
      const h = el.querySelector(":scope > h2");
      if (!h) return null;
      const aviso = el.querySelector(".note.fail") ? "fail" : el.querySelector(".note.warn") ? "warn" : null;
      return { id: `sec-${i}`, titulo: h.textContent?.trim() ?? `Sección ${i + 1}`, aviso, el } as Seccion;
    })
    .filter((s): s is Seccion => s !== null);
}

export default function IndiceSecciones({
  raiz,
  listo,
  onAvisos,
}: {
  raiz: RefObject<HTMLElement>;
  /** Lo que el panel activo comunicó con `onListo`. */
  listo: boolean;
  /** Cuántas secciones tienen aviso o error, para la insignia del riel. */
  onAvisos?: (n: number) => void;
}) {
  const [secciones, setSecciones] = useState<Seccion[]>([]);
  const [activa, setActiva] = useState<string | null>(null);

  // Relee cuando el formulario cambia (otra tipología, una sección que aparece, un aviso).
  useEffect(() => {
    const r = raiz.current;
    if (!r) return;
    // Temporizador y no requestAnimationFrame: rAF se detiene con la pestaña oculta.
    let pendiente: ReturnType<typeof setTimeout> | undefined;
    const actualizar = () => {
      clearTimeout(pendiente);
      pendiente = setTimeout(() => {
        const nuevas = leer(r);
        setSecciones((prev) =>
          prev.length === nuevas.length && prev.every((p, i) => p.titulo === nuevas[i].titulo && p.aviso === nuevas[i].aviso && p.el === nuevas[i].el)
            ? prev
            : nuevas,
        );
      }, 60);
    };
    actualizar();
    const mo = new MutationObserver(actualizar);
    mo.observe(r, { childList: true, subtree: true, attributes: true, attributeFilter: ["class"] });
    return () => { mo.disconnect(); clearTimeout(pendiente); };
  }, [raiz]);

  useEffect(() => {
    onAvisos?.(secciones.filter((s) => s.aviso).length);
  }, [secciones, onAvisos]);

  // Sección visible: la primera cuyo encabezado está en la parte alta del cajón.
  useEffect(() => {
    const r = raiz.current;
    if (!r || secciones.length === 0) return;
    const io = new IntersectionObserver(
      (entradas) => {
        const vis = entradas.filter((e) => e.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top)[0];
        if (vis) setActiva(secciones.find((s) => s.el === vis.target)?.id ?? null);
      },
      { root: r, rootMargin: "0px 0px -70% 0px" },
    );
    secciones.forEach((s) => io.observe(s.el));
    return () => io.disconnect();
  }, [raiz, secciones]);

  if (secciones.length === 0) return null;

  const ir = (s: Seccion) => {
    s.el.scrollIntoView({ behavior: "smooth", block: "start" });
    s.el.classList.add("resaltada");
    setTimeout(() => s.el.classList.remove("resaltada"), 1200);
    setActiva(s.id);
  };
  const conAviso = secciones.filter((s) => s.aviso);

  return (
    <nav className="indice" aria-label="Secciones del formulario">
      <div className={`indice-estado ${listo ? "ok" : "falta"}`} role="status">
        {listo ? "Datos suficientes para calcular" : "Faltan datos obligatorios para calcular"}
        {!listo && conAviso.length > 0 && <> · revise {conAviso.map((s) => `«${s.titulo}»`).join(", ")}</>}
      </div>
      <ul>
        {secciones.map((s) => (
          <li key={s.id}>
            <button
              className={`${activa === s.id ? "on" : ""} ${s.aviso ?? ""}`}
              onClick={() => ir(s)}
              title={s.aviso === "fail" ? "Esta sección muestra un error" : s.aviso === "warn" ? "Esta sección muestra un aviso" : undefined}
            >
              {s.aviso && <span className="indice-marca" aria-hidden="true" />}
              {s.titulo}
            </button>
          </li>
        ))}
      </ul>
    </nav>
  );
}
