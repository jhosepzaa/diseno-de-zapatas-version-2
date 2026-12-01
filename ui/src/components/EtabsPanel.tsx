import { useEffect, useState } from "react";
import {
  etabsAplicar, etabsAplicarElementos, etabsLeer, etabsPropuestaElementos, etabsPropuestaLote, etabsVistaPrevia,
  type Correspondencia, type FilaVistaEtabs, type LecturaEtabs, type PropuestaCorrespondencia,
  type PropuestaElementos, type PropuestaLote, type ResumenEtabs,
} from "../lib/api";
import type { ElementoPlanta, TipoCarga } from "../lib/elementos";
import { faltantesProyecto, proyectoV2, type BorradorPlanta } from "../lib/proyectoPlanta";

/**
 * Lectura de ETABS 22 en la pestaña 02 (fase 6 de docs/plan_integracion_interfaz_cima.md).
 *
 * Todo lo hace la planta (`etabs/`, `api/planta_etabs.py`): leer el modelo, proponer la
 * correspondencia de casos, convertir signos, asignar apoyos a elementos y sumar las placas.
 * Aquí el proyectista ELIGE: qué casos son CM, CV, SX y SY (DI-9), qué columnas y placas
 * importa y a qué elementos aplica las cargas. Nada se escribe en el proyecto sin su clic.
 */

const TIPOS: TipoCarga[] = ["CM", "CV", "SX", "SY"];
const NOMBRE: Record<TipoCarga, string> = { CM: "Carga muerta", CV: "Carga viva", SX: "Sismo X", SY: "Sismo Y" };
const CLAVE_RUTA = "zapata:planta:etabs:ruta";

function recordarRuta(r: string) { try { localStorage.setItem(CLAVE_RUTA, r); } catch { /* sin almacenamiento */ } }
function rutaRecordada(): string { try { return localStorage.getItem(CLAVE_RUTA) ?? ""; } catch { return ""; } }
const mensaje = (e: unknown) => (e instanceof Error ? e.message : String(e));

export default function EtabsPanel({ borrador, onCambio, onCerrar }: {
  borrador: BorradorPlanta;
  onCambio: (b: BorradorPlanta) => void;
  onCerrar: () => void;
}) {
  const u = borrador.unidades;
  const enlace = new URLSearchParams(location.search); // deep link from PIRQA (?edb=…&auto=1)
  const [ruta, setRuta] = useState(() => enlace.get("edb") || rutaRecordada());
  const [ocupado, setOcupado] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [lectura, setLectura] = useState<LecturaEtabs | null>(null);
  const [resumen, setResumen] = useState<ResumenEtabs | null>(null);
  const [propCorr, setPropCorr] = useState<PropuestaCorrespondencia | null>(null);
  const [corr, setCorr] = useState<Correspondencia>({ CM: [], CV: [], SX: [], SY: [] });
  const [propEls, setPropEls] = useState<PropuestaElementos | null>(null);
  const [elegidosEls, setElegidosEls] = useState<Set<string>>(new Set());
  const [vista, setVista] = useState<FilaVistaEtabs[] | null>(null);
  const [elegidasCargas, setElegidasCargas] = useState<Set<string>>(new Set());
  const [hecho, setHecho] = useState<string | null>(null);
  const [propLote, setPropLote] = useState<PropuestaLote | null>(null);

  const faltan = faltantesProyecto(borrador);
  const existentes = new Set(borrador.elementos.map((e) => e.id));

  async function ejecutar(que: string, f: () => Promise<void>) {
    setOcupado(que); setError(null); setHecho(null);
    try { await f(); } catch (e) { setError(mensaje(e)); } finally { setOcupado(null); }
  }

  const leer = () => ejecutar("Leyendo el modelo en ETABS 22…", async () => {
    recordarRuta(ruta);
    const r = await etabsLeer(ruta.trim());
    setLectura(r.lectura); setResumen(r.resumen); setPropCorr(r.propuesta);
    setCorr({ ...r.propuesta.propuesta });
    setVista(null);
    // El lindero que sugiere el modelo: el contorno de los ejes de sus columnas y muros exteriores. Si el proyecto
    // aún no tiene lote, se toma ese (el proyectista lo corrige en Terreno); si ya lo tiene, se ofrece.
    let lote = borrador.terreno.lote;
    try {
      const pl = await etabsPropuestaLote(r.lectura, u.length);
      setPropLote(pl);
      if (lote.length < 3) {
        lote = pl.lote;
        onCambio({ ...borrador, terreno: { ...borrador.terreno, lote } });
        setHecho("Lote tomado del contorno del modelo de ETABS. Revíselo en la pestaña Terreno: es una propuesta de dibujo.");
      }
    } catch { setPropLote(null); }
    const p = await etabsPropuestaElementos(r.lectura, lote, u.length);
    setPropEls(p);
  });

  const mismoLote = (a: { x_m: number; y_m: number }[], b: { x_m: number; y_m: number }[]) =>
    a.length === b.length && a.every((v, i) => Math.abs(v.x_m - b[i].x_m) < 1e-6 && Math.abs(v.y_m - b[i].y_m) < 1e-6);

  const usarLoteDelModelo = () => ejecutar("Tomando el lindero del contorno del modelo…", async () => {
    if (!propLote || !lectura) return;
    if (borrador.elementos.length > 0 &&
      !window.confirm("El lote cambiará al contorno del modelo de ETABS. Los elementos ya importados no se mueven: " +
        "si quedaron fuera o lejos del nuevo lindero, bórrelos e impórtelos otra vez. ¿Continuar?")) return;
    onCambio({ ...borrador, terreno: { ...borrador.terreno, lote: propLote.lote } });
    setPropEls(await etabsPropuestaElementos(lectura, propLote.lote, u.length));
    setHecho("Lote tomado del contorno del modelo. Las columnas y muros de los cuatro lados se proponen al ras del lindero.");
  });

  // with ?auto=1 the model is read once on open, without pressing "Leer modelo".
  useEffect(() => {
    if (enlace.get("auto") === "1" && ruta.trim()) leer();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Por defecto se eligen los que no se superponen y no existen ya: el resto lo decide el proyectista.
  useEffect(() => {
    if (!propEls) return;
    const enConflicto = new Set(propEls.superposiciones.flat());
    setElegidosEls(new Set(propEls.elementos.map((f) => f.elemento.id)
      .filter((id) => !enConflicto.has(id) && !existentes.has(id))));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [propEls]);

  const importar = () => ejecutar("Importando columnas y placas…", async () => {
    const p = proyectoV2(borrador);
    if (!p || !lectura) return;
    const ids = [...elegidosEls];
    const nuevo = await etabsAplicarElementos(p, lectura, ids);
    onCambio({ ...borrador, elementos: (nuevo.elementos as ElementoPlanta[]) ?? borrador.elementos });
    setVista(null);
    setHecho(`Importados ${ids.length} elementos. Ahora puede leer sus cargas.`);
  });

  const previsualizar = () => ejecutar("Asignando apoyos a los elementos…", async () => {
    const p = proyectoV2(borrador);
    if (!p || !lectura) return;
    const r = await etabsVistaPrevia(p, lectura, corr);
    setVista(r.elementos);
    setElegidasCargas(new Set(r.elementos.filter((f) => f.cargas_nuevas?.length).map((f) => f.elemento)));
  });

  const aplicar = () => ejecutar("Escribiendo las cargas…", async () => {
    const p = proyectoV2(borrador);
    if (!p || !lectura) return;
    const ids = [...elegidasCargas];
    const nuevo = await etabsAplicar(p, lectura, corr, ids);
    onCambio({ ...borrador, elementos: (nuevo.elementos as ElementoPlanta[]) ?? borrador.elementos });
    setVista(null);
    setHecho(`Cargas de ETABS aplicadas a ${ids.length} elementos.`);
  });

  const casos = (resumen?.casos ?? []).filter(([, tipo]) => !/^Modal/i.test(tipo)).map(([n]) => n);
  const conflictos = (id: string) => (propEls?.superposiciones ?? [])
    .filter(([a, b]) => a === id || b === id).map(([a, b]) => (a === id ? b : a));
  const pCarga = (cargas: Record<string, unknown>[], tipo: TipoCarga) => {
    const c = cargas.find((x) => x.tipo === tipo);
    return c ? Number(c.P_kN).toFixed(1) : "—";
  };

  return (
    <div className="etabs" aria-label="Lectura de ETABS 22">
      <div className="panel">
        <h2>Modelo de ETABS 22</h2>
        <div className="panel-body">
          <label className="campo-ancho">
            <span>Archivo .EDB en esta máquina</span>
            <input value={ruta} onChange={(e) => setRuta(e.target.value)} placeholder="D:\\Proyecto\\modelo.EDB"
              aria-label="Ruta del modelo de ETABS" />
          </label>
          <div className="fila-botones">
            <button className="primary" disabled={!ruta.trim() || ocupado != null} onClick={leer}>Leer modelo</button>
            <button onClick={onCerrar} disabled={ocupado != null}>Volver a la lista</button>
          </div>
          <p className="hint">
            Se abre una copia en ETABS 22 (su archivo no se toca), se analiza si hace falta y se leen las
            reacciones en la base. Tarda de 1 a 4 minutos. Las cargas se convierten con los signos
            confirmados en ETABS 22: P = F3, Mx = −M2, My = +M1, Hx = −F1, Hy = −F2.
          </p>
          {resumen && (
            <div className="note info" role="status">
              {resumen.apoyos} apoyos ({resumen.empotrados} empotrados) · {casos.length} casos y combinaciones ·
              ETABS {resumen.version_etabs}
              {resumen.avisos.map((a) => <div key={a}>{a}</div>)}
            </div>
          )}
          {propLote && !mismoLote(propLote.lote, borrador.terreno.lote) && (
            <div className="note warn" role="status">
              El contorno del modelo ({propLote.forma}, {propLote.area_m2.toFixed(2)} m²) no es el lote dibujado en Terreno.
              Con el lote del modelo, lo que ETABS dibuja con el eje sobre el lindero queda al ras en todos los lados.
              <div className="fila-botones">
                <button onClick={usarLoteDelModelo} disabled={ocupado != null}>Usar el contorno del modelo como lote</button>
              </div>
            </div>
          )}
          {propLote && mismoLote(propLote.lote, borrador.terreno.lote) && (
            <p className="hint">El lote del proyecto es el contorno del modelo ({propLote.forma}). {propLote.hipotesis[3]}</p>
          )}
        </div>
      </div>

      {ocupado && <div className="note info" role="status" aria-live="polite">{ocupado}</div>}
      {error && <div className="note fail" role="alert">{error}</div>}
      {hecho && <div className="note pass" role="status">{hecho}</div>}

      {propEls && (
        <div className="panel">
          <h2>Columnas y placas del modelo</h2>
          <div className="panel-body">
            <p className="hint">{propEls.orientacion} {propEls.hipotesis.join(" ")}</p>
            <ul className="lista-etabs" aria-label="Elementos propuestos desde ETABS">
              {propEls.elementos.map(({ elemento, origen }) => {
                const id = elemento.id;
                const choca = conflictos(id);
                const caras = [origen.caras?.inicio, origen.caras?.fin].filter((c): c is string => !!c);
                const ya = existentes.has(id);
                return (
                  <li key={id}>
                    <label>
                      <input type="checkbox" disabled={ya} checked={elegidosEls.has(id)}
                        onChange={(e) => {
                          const s = new Set(elegidosEls);
                          if (e.target.checked) s.add(id); else s.delete(id);
                          setElegidosEls(s);
                        }} />
                      <b>{id}</b> {elemento.tipo === "columna" ? "columna" : "placa"}
                    </label>
                    {origen.tramo && <small> · tramo {origen.tramo} de {origen.pier}</small>}
                    {caras.length > 0 && <small> · entre caras: {caras.join(' y ')}</small>}
                    {origen.al_ras && <small> · al ras del lindero ({Math.hypot(origen.al_ras.dx_m, origen.al_ras.dy_m).toFixed(3)} m hacia adentro)</small>}
                    {ya && <small> · ya está en el proyecto</small>}
                    {choca.length > 0 && <small className="aviso"> · se superpone con {choca.join(", ")}</small>}
                  </li>
                );
              })}
            </ul>
            {propEls.no_importados.length > 0 && (
              <details>
                <summary>{propEls.no_importados.length} no se importan</summary>
                <ul>{propEls.no_importados.map((n) => <li key={n.etabs}><b>{n.etabs}</b>: {n.motivo}</li>)}</ul>
              </details>
            )}
            <p className="hint">
              Lo que ETABS modela con el eje sobre el lindero se lleva al ras, hacia adentro, y su carga se
              traslada desde el nudo de ETABS conservando la resultante.
              En ETABS un muro llega al eje de la columna o del muro que lo recibe; aquí empieza en su cara.
              En una esquina en L la conserva el muro más largo, y una columna en medio parte el muro en dos
              tramos. Los que aún se superponen —una placa en L, o dos muros que se cruzan— vienen sin marcar:
              el proyecto no admite elementos superpuestos.
            </p>
            {faltan.length > 0 && <div className="note warn">Para importar falta: {faltan.join(", ")} (pestaña Terreno).</div>}
            <button className="primary" disabled={elegidosEls.size === 0 || faltan.length > 0 || ocupado != null}
              onClick={importar}>Importar {elegidosEls.size} elementos</button>
          </div>
        </div>
      )}

      {propCorr && (
        <div className="panel">
          <h2>Casos de ETABS de cada carga</h2>
          <div className="panel-body">
            <p className="hint">{propCorr.nota} SX y SY van a nivel de RESISTENCIA. No se admiten combinaciones
              factorizadas, espectros ni envolventes.</p>
            {TIPOS.map((t) => (
              <div key={t} className="corr-fila">
                <span className="corr-tipo"><b>{t}</b> {NOMBRE[t]}</span>
                <div className="corr-casos">
                  {corr[t].map((n) => (
                    <button key={n} className="chip" aria-label={`Quitar ${n} de ${t}`}
                      onClick={() => { setCorr({ ...corr, [t]: corr[t].filter((x) => x !== n) }); setVista(null); }}>
                      {n} ×
                    </button>
                  ))}
                  <select aria-label={`Añadir un caso a ${t}`} value=""
                    onChange={(e) => { if (e.target.value) { setCorr({ ...corr, [t]: [...corr[t], e.target.value] }); setVista(null); } }}>
                    <option value="">Añadir…</option>
                    {casos.filter((n) => !corr[t].includes(n)).map((n) => <option key={n} value={n}>{n}</option>)}
                  </select>
                </div>
                {propCorr.motivos[t] && <small className="hint">{propCorr.motivos[t]}</small>}
              </div>
            ))}
            <button disabled={corr.CM.length === 0 || faltan.length > 0 || borrador.elementos.length === 0 || ocupado != null}
              onClick={previsualizar}>Vista previa de las cargas</button>
            {borrador.elementos.length === 0 && <p className="hint">Primero importe o dibuje los elementos.</p>}
          </div>
        </div>
      )}

      {vista && (
        <div className="panel">
          <h2>Vista previa: P por caso ({u.force})</h2>
          <div className="panel-body">
            <div className="tabla-scroll">
              <table className="tabla-etabs">
                <thead><tr><th aria-label="Aplicar" /><th>Elemento</th><th>Estado</th>
                  {TIPOS.map((t) => <th key={t}>{t}</th>)}</tr></thead>
                <tbody>
                  {vista.map((f) => {
                    const aplicable = (f.cargas_nuevas?.length ?? 0) > 0;
                    return (
                      <tr key={f.elemento}>
                        <td><input type="checkbox" disabled={!aplicable} checked={elegidasCargas.has(f.elemento)}
                          aria-label={`Aplicar a ${f.elemento}`}
                          onChange={(e) => {
                            const s = new Set(elegidasCargas);
                            if (e.target.checked) s.add(f.elemento); else s.delete(f.elemento);
                            setElegidasCargas(s);
                          }} /></td>
                        <td>{f.elemento}</td>
                        <td>{f.estado}{f.motivo ? <small className="hint"> · {f.motivo}</small> : null}</td>
                        {TIPOS.map((t) => <td key={t} className="num">{aplicable ? pCarga(f.cargas_nuevas, t) : "—"}</td>)}
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
            <p className="hint">«Actualiza» reemplaza las cargas que el elemento ya tenía. Las cargas quedan
              guardadas con su origen ETABS; si después edita una a mano, pasa a ser manual.</p>
            <button className="primary" disabled={elegidasCargas.size === 0 || ocupado != null} onClick={aplicar}>
              Aplicar cargas a {elegidasCargas.size} elementos
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
