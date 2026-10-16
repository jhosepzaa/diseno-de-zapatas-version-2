import { useEffect, useState } from "react";
import { obtenerDocumentacion, urlDocumento, type CatalogoDocumentacion } from "../lib/productividad";

/**
 * Manuales servidos por la API (`GET /api/documentation`, C2-UI2, cierra la parte UI de
 * UI-D5). Cada documento se abre en pestaña nueva con la URL del catálogo; uno con
 * `available = false` se muestra inactivo y se dice por qué. Si el servidor no ofrece la
 * ruta (404, ramas anteriores a `aa1c39d`), se conserva el aviso anterior: los manuales se
 * abren desde la carpeta del proyecto. La nota del catálogo (registros históricos) se
 * muestra siempre que llega.
 */
type Estado =
  | { fase: "cargando" }
  | { fase: "sin-ruta" }
  | { fase: "error"; mensaje: string }
  | { fase: "ok"; catalogo: CatalogoDocumentacion };

const RUTAS_LOCALES = [
  { titulo: "Manual de usuario", rutas: "docs/manual_usuario.html · docs/Manual de uso - Zapatas E060.pdf" },
  { titulo: "Guía de uso", rutas: "docs/guia_de_uso.html · docs/Guia de uso - Zapatas E060.pdf" },
];

export default function DocumentacionEnlaces() {
  const [estado, setEstado] = useState<Estado>({ fase: "cargando" });

  useEffect(() => {
    let vivo = true;
    obtenerDocumentacion()
      .then((c) => vivo && setEstado(c ? { fase: "ok", catalogo: c } : { fase: "sin-ruta" }))
      .catch((e) => vivo && setEstado({ fase: "error", mensaje: e instanceof Error ? e.message : String(e) }));
    return () => { vivo = false; };
  }, []);

  if (estado.fase !== "ok") {
    return (
      <>
        {RUTAS_LOCALES.map((d) => (
          <div className="doc" key={d.titulo}>
            <b>{d.titulo}</b>
            <span className="mono apagado">{d.rutas}</span>
          </div>
        ))}
        <div className="doc">
          <span className="hint" role="status">
            {estado.fase === "cargando" && "Consultando si el servidor publica los manuales…"}
            {estado.fase === "sin-ruta" && <>El servidor no publica la carpeta <code>docs/</code>: los manuales se abren desde la carpeta del proyecto.</>}
            {estado.fase === "error" && `No se pudo consultar el catálogo de documentación: ${estado.mensaje}. Los manuales se abren desde la carpeta del proyecto.`}
          </span>
        </div>
      </>
    );
  }

  const { catalogo } = estado;
  return (
    <>
      {catalogo.documents.map((d) => {
        const url = urlDocumento(d);
        const tipo = d.media_type === "application/pdf" ? "PDF" : "HTML";
        return (
          <div className="doc" key={d.id}>
            <b>{d.title}</b>
            {d.available && url ? (
              <a href={url} target="_blank" rel="noopener noreferrer">Abrir ({tipo}) en pestaña nueva</a>
            ) : (
              <span className="apagado" aria-disabled="true">
                {d.available ? "Enlace no válido en el catálogo" : `No disponible: el archivo no está en el servidor (${tipo}).`}
              </span>
            )}
          </div>
        );
      })}
      {catalogo.note && <div className="doc"><span className="hint">{catalogo.note}</span></div>}
    </>
  );
}
