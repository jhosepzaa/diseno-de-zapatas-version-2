import { errorDeRespuesta } from '../lib/errores';

export type Archivo = Record<string, unknown>;

export async function postRevision<T>(ruta: 'vista-previa' | 'aplicar' | 'estimar-alineacion', cuerpo: unknown): Promise<T> {
  const r = await fetch(`/api/planta/lindero/${ruta}`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(cuerpo),
  });
  if (!r.ok) throw await errorDeRespuesta(r);
  return r.json() as Promise<T>;
}
