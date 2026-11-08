import { errorDeRespuesta } from '../lib/errores';

export async function peticionPlanta<T>(ruta: string, cuerpo?: unknown): Promise<T> {
  const r = await fetch(`/api/planta/${ruta}`, cuerpo === undefined ? undefined : {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(cuerpo),
  });
  if (!r.ok) throw await errorDeRespuesta(r);
  return r.json() as Promise<T>;
}
