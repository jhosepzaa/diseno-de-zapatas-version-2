import { useState } from "react";
import type { Tipologia } from "./api";
import { abrirMemoria } from "./memoria";

/**
 * Botón «Memoria» de las vistas de resultados: el mismo transporte que el comparador.
 *
 * Antes cada vista llamaba a su `open*Report` de `api.ts`, que espera al servidor y abre la
 * pestaña DESPUÉS. Fuera del gesto del usuario el navegador la bloquea: en la aislada se
 * avisaba; en la combinada, la conectada y la viga no pasaba nada y no se decía nada
 * (comprobado en Edge con el bloqueador activo, `e2e/tipologias.e2e.ts`). `abrirMemoria`
 * abre la pestaña en el mismo clic y, si falla, lo escribe en ella y lo devuelve aquí.
 *
 * `peticion` debe ser la petición CALCULADA, no la del formulario vigente: la memoria tiene
 * que describir el cálculo que se ve en pantalla.
 */
export function useMemoria(tipologia: Tipologia, peticion: object) {
  const [generando, setGenerando] = useState<string | null>(null);
  const [error, setError] = useState<{ id: string; msg: string } | null>(null);

  const pedir = async (alternativeId?: string) => {
    const clave = alternativeId ?? "";
    setGenerando(clave);
    setError(null);
    try {
      await abrirMemoria(tipologia, peticion, alternativeId);
    } catch (e) {
      setError({ id: clave, msg: e instanceof Error ? e.message : String(e) });
    } finally {
      setGenerando(null);
    }
  };

  return { pedir, generando, error };
}
