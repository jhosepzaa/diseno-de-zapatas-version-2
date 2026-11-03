import { useRef, useState } from "react";
import { archivoDesdeBorrador, borradorDesdeArchivo, type BorradorPlanta } from "../lib/proyectoPlanta";
import type { ReferenceData, UnitsInput } from "../lib/api";
import { UnitsPanel } from "../components/SharedInputs";
import { descargarArchivo, postPlanta, regenerarArchivo, type Archivo, type GrupoPlanta, type TipologiaPlanta,
  type DisenoPlanta, type Comparacion, type LecturaServidor, type PropuestaElementos,
  type Correspondencia, type VistaCargas, type ResultadoGrupo, type Candidatas } from "./plantaManualApi";
import "./plantaManual.css";
import DatosGrupo from "./DatosGrupo";
import PanelAgente from "./PanelAgente";

const TIPOS = ["aislada", "combinada", "conectada"] as const;
const CARGAS = ["CM", "CV", "SX", "SY"] as const;
const SIN_CORRESPONDENCIA: Correspondencia = { CM: [], CV: [], SX: [], SY: [] };
const formatoSI = new Intl.NumberFormat('es-PE', { maximumSignificantDigits: 6 });
const numeroSI = (v: number | null) => v == null ? '—' : formatoSI.format(v);

function DetalleResultado({ grupo }: { grupo: ResultadoGrupo }) {
  return <article className="manual-grupo"><strong>{grupo.miembros.join(', ')} · {grupo.status_label ?? 'Sin diseñar'}</strong>
    {[...grupo.motivos, ...grupo.datos_faltantes, ...(grupo.open_tbds ?? [])].map((m, i) => <p key={i}>{m}</p>)}
    {grupo.fuera_de_alcance && <p>{grupo.fuera_de_alcance}</p>}
    {grupo.error_motor != null && <p role="alert">El motor informa: {JSON.stringify(grupo.error_motor)}</p>}
    {grupo.truncado && <p className="note warning">Búsqueda truncada: no se exploraron todas las alternativas.</p>}
    <details><summary>Ver traza de planta</summary><pre>{JSON.stringify(grupo.traza, null, 2)}</pre></details>
  </article>;
}

export default function PlantaManual({ borrador, onCambio, reference }: {
  borrador: BorradorPlanta; onCambio: (b: BorradorPlanta) => void; reference: ReferenceData | null;
}) {
  const [ocupado, setOcupado] = useState("");
  const [error, setError] = useState("");
  const [aviso, setAviso] = useState("");
  const [ruta, setRuta] = useState("");
  const [lectura, setLectura] = useState<LecturaServidor | null>(null);
  const [propuesta, setPropuesta] = useState<PropuestaElementos | null>(null);
  const [elegidos, setElegidos] = useState<string[]>([]);
  const [corr, setCorr] = useState<Correspondencia>(SIN_CORRESPONDENCIA);
  const [confirmada, setConfirmada] = useState(false);
  const [vista, setVista] = useState<{ datos: VistaCargas; firma: string } | null>(null);
  const [cargasElegidas, setCargasElegidas] = useState<string[]>([]);
  const [tipo, setTipo] = useState<TipologiaPlanta>("aislada");
  const [miembros, setMiembros] = useState<string[]>([]);
  const [id, setId] = useState("");
  const [origenCandidata, setOrigenCandidata] = useState<{ regla: string; motivo: string } | null>(null);
  const [plantilla, setPlantilla] = useState("{}");
  const [opciones, setOpciones] = useState<{ tipologia: TipologiaPlanta; miembros: string[] }[][]>([]);
  const [resultado, setResultado] = useState<{ datos: DisenoPlanta | Comparacion; firma: string } | null>(null);
  const [candidatas, setCandidatas] = useState<{ datos: Candidatas; firma: string } | null>(null);
  const [validado, setValidado] = useState<Archivo | null>(null);
  const actual = useRef(borrador); actual.current = borrador;
  const grupos = (borrador.contenido?.grupos ?? []) as GrupoPlanta[];
  const materiales = (borrador.contenido?.materiales ?? {}) as Record<string, string | number | null>;
  const firma = JSON.stringify(archivoDesdeBorrador(borrador));
  const refAccion = useRef(false);
  const inicioOperacion = useRef<string | null>(null);

  const recibir = (p: Archivo) => {
    if (inicioOperacion.current !== null && inicioOperacion.current !== JSON.stringify(actual.current)) {
      throw new Error('El proyecto cambió durante la operación. No se aplicó la respuesta; repita la acción con los datos actuales.');
    }
    onCambio(borradorDesdeArchivo(p)); setValidado(p);
  };
  const tarea = async (nombre: string, f: () => Promise<void>) => {
    if (refAccion.current) return;
    refAccion.current = true; inicioOperacion.current = JSON.stringify(actual.current); setOcupado(nombre); setError(""); setAviso("");
    try { await f(); } catch (e) { setError(e instanceof Error ? e.message : String(e)); }
    finally { refAccion.current = false; inicioOperacion.current = null; setOcupado(""); }
  };
  const validar = () => regenerarArchivo(archivoDesdeBorrador(actual.current));
  const material = (campo: string, valor: string) => onCambio({ ...borrador, contenido: {
    ...borrador.contenido, materiales: { ...materiales, [campo]: valor === "" ? null : Number(valor) },
  } });
  const operarGrupo = (accion: string, g: string, extra: Archivo = {}) => tarea("Actualizando grupo", async () => {
    const p = await validar();
    recibir(await postPlanta<Archivo>("grupos/manual", { proyecto: p, accion, id: g, ...extra }));
  });
  const leer = () => tarea("Leyendo ETABS 22; puede tardar varios minutos", async () => {
    setLectura(null); setPropuesta(null); setVista(null); setConfirmada(false); setElegidos([]);
    const l = await postPlanta<LecturaServidor>("etabs/leer", { ruta_edb: ruta });
    setLectura(l); setCorr(l.propuesta.propuesta);
    setPropuesta(await postPlanta<PropuestaElementos>("etabs/elementos/propuesta", { lectura: l.lectura }));
  });
  const previsualizar = () => tarea("Preparando vista previa", async () => {
    const captura = JSON.stringify(archivoDesdeBorrador(actual.current));
    const p = await validar();
    const v = await postPlanta<VistaCargas>("etabs/vista-previa", { proyecto: p, lectura: lectura!.lectura, correspondencia: corr });
    setVista({ datos: v, firma: captura });
    setCargasElegidas(v.elementos.filter(e => ["nuevo", "actualiza"].includes(e.estado)).map(e => e.elemento));
  });
  const datosETABS = () => ({ lectura: lectura!.lectura, correspondencia: corr });
  const cambiarSeleccion = (lista: string[], x: string) => lista.includes(x) ? lista.filter(i => i !== x) : [...lista, x];
  const actualizarCorr = (k: keyof Correspondencia, valores: string[]) => {
    setCorr({ ...corr, [k]: valores }); setConfirmada(false); setVista(null);
  };
  const resultadoVigente = resultado?.firma === firma;

  return <>
    <div className="cima-cinta" role="toolbar" aria-label="Herramientas de la planta completa">
      <button onClick={() => tarea("Validando archivo", async () => { const p = await validar(); recibir(p); descargarArchivo(p); })} disabled={!!ocupado}>Guardar proyecto v2</button>
      <label className="boton-archivo">Abrir proyecto
        <input type="file" accept=".json" disabled={!!ocupado} onChange={e => {
          const f = e.target.files?.[0]; e.target.value = "";
          if (f) void tarea("Abriendo proyecto", async () => { recibir(await postPlanta<Archivo>("proyecto/abrir", JSON.parse(await f.text()))); setResultado(null); setVista(null); });
        }} />
      </label>
      <button disabled={!!ocupado} onClick={() => tarea("Validando proyecto", async () => { recibir(await validar()); setAviso("Proyecto validado. Esto no es una verificación de conformidad de las cimentaciones."); })}>Validar datos</button>
      <span role="status">{ocupado || aviso}</span>
    </div>
    <main className="planta-manual" aria-label="Proyecto completo de cimentaciones">
      {error && <p className="note fail" role="alert">{error}</p>}
      <p>Complete el terreno en 01 y edite los elementos en 02. Aquí importa ETABS, organiza grupos y diseña con el motor. Las placas siguen fuera del alcance de diseño.</p>
      <fieldset disabled={!!ocupado}>
        <legend>Datos del proyecto</legend>
        <label>Nombre del proyecto<input value={borrador.nombre} onChange={e => onCambio({ ...borrador, nombre: e.target.value })} /></label>
        <div className="manual-grid">
          {([['fc_MPa', "f'c", borrador.unidades.strength], ['fy_MPa', 'fy', borrador.unidades.strength],
            ['concrete_unit_weight_kNm3', 'Peso unitario del concreto', borrador.unidades.unit_weight]]).map(([k, l, u]) =>
            <label key={k}>{l} ({u})<input type="number" value={materiales[k] ?? ""} onChange={e => material(k, e.target.value)} /></label>)}
        </div>
        <UnitsPanel units={borrador.unidades} reference={reference} converting={!!ocupado} onChange={(u: UnitsInput) => {
          void tarea("Convirtiendo unidades", async () => { const p = await validar(); recibir(await postPlanta<Archivo>("proyecto/unidades", { proyecto: p, unidades: u })); });
        }} />
        <p className="hint">Declare los materiales. Para convertir unidades primero deben estar completos los datos del proyecto.</p>
        <details><summary>Criterios de agrupación del proyectista</summary>
          {([['holgura_minima_m', 'Holgura mínima'], ['distancia_busqueda_vecino_m', 'Distancia máxima de búsqueda']]).map(([k, l]) => {
            const criterios = (borrador.contenido?.criterios ?? {}) as Record<string, number | null>;
            return <label key={k}>{l} ({borrador.unidades.length})<input type="number" min="0" value={criterios[k] ?? ""}
              onChange={e => onCambio({ ...borrador, contenido: { ...borrador.contenido, criterios: { ...criterios, [k]: e.target.value === "" ? null : Number(e.target.value) } } })} /></label>;
          })}
          <p>Sin valores supuestos. El metro de holgura investigado sigue pendiente de decisión.</p>
        </details>
      </fieldset>

      <fieldset disabled={!!ocupado}>
        <legend>1 · Importar desde ETABS 22</legend>
        <label>Ruta del modelo .EDB<input value={ruta} onChange={e => setRuta(e.target.value)} placeholder="D:\carpeta\modelo.EDB" /></label>
        <button disabled={!ruta.trim()} onClick={leer}>Leer una copia en ETABS</button>
        {lectura && <>
          <p>ETABS {lectura.resumen.version_etabs} · {lectura.resumen.apoyos} apoyos · {lectura.resumen.archivo}</p>
          {lectura.resumen.avisos.map((a, i) => <p className="note warning" key={i}>{a}</p>)}
        </>}
        {propuesta && <>
          <p>Geometría propuesta en metros. Seleccione los elementos a importar; no se reemplazan identificadores existentes.</p>
          <div className="manual-lista">{propuesta.elementos.map(({ elemento: e }) => <label key={e.id}>
            <input type="checkbox" checked={elegidos.includes(e.id)} onChange={() => setElegidos(cambiarSeleccion(elegidos, e.id))} />
            {e.id} · {e.tipo} · ({e.x_m.toFixed(3)}; {e.y_m.toFixed(3)}) m
          </label>)}</div>
          {propuesta.superposiciones.length > 0 && <p className="note warning">Superposiciones: {propuesta.superposiciones.map(p => p.join(' / ')).join('; ')}. Revise las placas con columnas de borde; su cimentación conjunta está pendiente.</p>}
          {propuesta.no_importados.map(n => <p key={n.etabs}>{n.etabs}: {n.motivo}</p>)}
          <button disabled={!elegidos.length} onClick={() => tarea("Importando elementos elegidos", async () => {
            const p = await validar(); recibir(await postPlanta<Archivo>("etabs/elementos/aplicar", { proyecto: p, lectura: lectura!.lectura, elementos: elegidos })); setVista(null);
          })}>Aceptar elementos seleccionados</button>
          <div className="manual-grid">{CARGAS.map(k => <label key={k}>{k}: casos o combinaciones
            <select multiple value={corr[k]} onChange={e => actualizarCorr(k, Array.from(e.target.selectedOptions, o => o.value))}>
              {lectura!.resumen.casos.map(([n, t]) => <option value={n} key={n}>{n} · {t}</option>)}
            </select><span className="hint">{corr[k].join(' + ') || 'Sin asignar'} · {lectura!.propuesta.motivos[k]}</span>
          </label>)}</div>
          <button onClick={() => { setConfirmada(true); setVista(null); }}>Confirmar correspondencia de casos</button>
          <span>{confirmada ? ' Correspondencia confirmada por el proyectista.' : ' Revise la propuesta antes de confirmar.'}</span>
          <button disabled={!confirmada} onClick={previsualizar}>Ver cargas antes de aplicar</button>
        </>}
        {vista && <>
          {vista.firma !== firma && <p role="alert">Cambió el proyecto: vuelva a preparar la vista previa.</p>}
          <table><thead><tr><th>Aplicar</th><th>Elemento</th><th>Cambio</th><th>Antes / después</th></tr></thead><tbody>
            {vista.datos.elementos.map(e => <tr key={e.elemento}><td><input aria-label={`Aplicar cargas a ${e.elemento}`} type="checkbox"
              disabled={!["nuevo", "actualiza"].includes(e.estado)} checked={cargasElegidas.includes(e.elemento)}
              onChange={() => setCargasElegidas(cambiarSeleccion(cargasElegidas, e.elemento))} /></td><td>{e.elemento}</td><td>{e.estado}<p>{e.motivo || e.nota}</p></td>
              <td><details><summary>Ver P, Mx, My, Hx y Hy</summary><pre>{JSON.stringify({ antes: e.cargas_actuales, despues: e.cargas_nuevas }, null, 2)}</pre></details></td></tr>)}
          </tbody></table>
          <p>Apoyos sin elemento: {vista.datos.apoyos_sin_elemento.join(', ') || 'ninguno'}. Elementos sin apoyo: {vista.datos.elementos_sin_apoyo.join(', ') || 'ninguno'}.</p>
          {Object.keys(vista.datos.ambiguos).length > 0 && <p className="note warning">Apoyos ambiguos: {JSON.stringify(vista.datos.ambiguos)}</p>}
          {vista.datos.hipotesis.map(h => <p className="hint" key={h}>{h}</p>)}
          <button disabled={!confirmada || !cargasElegidas.length || vista.firma !== firma} onClick={() => tarea("Aplicando cargas aceptadas", async () => {
            const p = await validar(); recibir(await postPlanta<Archivo>("etabs/aplicar", { proyecto: p, ...datosETABS(), elementos: cargasElegidas })); setVista(null);
          })}>Aceptar y aplicar cargas seleccionadas</button>
        </>}
      </fieldset>

      <fieldset disabled={!!ocupado}>
        <legend>2 · Grupos y alternativas de prueba</legend>
        <div className="manual-grid">
          <label>Identificador del grupo<input value={id} onChange={e => setId(e.target.value)} /></label>
          <label>Tipología<select value={tipo} onChange={e => { setTipo(e.target.value as TipologiaPlanta); setOrigenCandidata(null); }}>{TIPOS.map(t => <option key={t}>{t}</option>)}</select></label>
        </div>
        <p>Seleccione las columnas en el orden del grupo; en la conectada, exterior primero e interior después.</p>
        <div className="manual-lista">{borrador.elementos.map(e => <label key={e.id}><input type="checkbox" disabled={e.tipo !== 'columna'} checked={miembros.includes(e.id)}
          onChange={() => { setMiembros(cambiarSeleccion(miembros, e.id)); setOrigenCandidata(null); }} />{e.id} · {e.tipo}{e.tipo !== 'columna' && ' · fuera de alcance'}</label>)}</div>
        <p>Orden elegido: {miembros.join(' → ') || 'ninguno'}</p>
        <DatosGrupo tipo={tipo} texto={plantilla} unidad={borrador.unidades.length} onCambio={setPlantilla} />
        <details><summary>Datos avanzados del grupo</summary>
          <p className="hint">Introduzca la parte de la petición propia del grupo en JSON. El servidor deriva secciones, posiciones, cargas, suelo y materiales. Puede usar rangos manuales para acotar el tiempo. Las declaraciones faltantes se informan.</p>
          <textarea aria-label="Datos propios del grupo" rows={8} value={plantilla} onChange={e => setPlantilla(e.target.value)} spellCheck={false} />
        </details>
        <button disabled={!id.trim() || !miembros.length} onClick={() => tarea('Creando grupo pendiente', async () => {
          const peticion = JSON.parse(plantilla); const p = await validar(); recibir(await postPlanta<Archivo>('grupos/manual', { proyecto: p, accion: 'crear', id, tipologia: tipo, miembros, peticion, ...origenCandidata }));
        })}>Crear grupo pendiente</button>
        <button disabled={!grupos.some(g => g.id === id)} onClick={() => tarea('Actualizando datos y retirando aprobación', async () => {
          const peticion = JSON.parse(plantilla); const p = await validar(); recibir(await postPlanta<Archivo>('grupos/manual', { proyecto: p, accion: 'editar', id, peticion }));
        })}>Guardar datos del grupo y dejarlo pendiente</button>
        <button disabled={!miembros.length} onClick={() => tarea("Guardando datos de tipología", async () => {
          const p = await validar();
          const plantillas = { ...(p.plantillas as Archivo ?? {}), [tipo]: JSON.parse(plantilla) };
          recibir(await postPlanta<Archivo>("proyecto/regenerar", { ...p, plantillas }));
        })}>Guardar datos para probar esta tipología</button>
        <button disabled={!miembros.length} onClick={() => setOpciones([...opciones, [{ tipologia: tipo, miembros: [...miembros] }]])}>Añadir opción de un grupo</button>
        <button disabled={miembros.length < 2} onClick={() => setOpciones([...opciones, miembros.map(m => ({ tipologia: 'aislada', miembros: [m] }))])}>Añadir opción de aisladas separadas</button>
        {grupos.map(g => <article className="manual-grupo" key={g.id}><strong>{g.id} · {g.tipologia} · {g.miembros.join(', ')}</strong><p>Aprobación del proyectista: {g.aprobacion.estado}. Aprobar no significa CONFORME.</p>
          <button disabled={g.aprobacion.estado === 'aprobado'} onClick={() => operarGrupo('aprobar', g.id)}>Aprobar {g.id}</button>
          <button onClick={() => operarGrupo('retirar', g.id)}>Retirar aprobación</button>
          <button onClick={() => operarGrupo('eliminar', g.id)}>Eliminar grupo</button>
          <button onClick={() => { setId(g.id); setTipo(g.tipologia); setMiembros(g.miembros); setOrigenCandidata(null); setPlantilla(JSON.stringify(g.peticion, null, 2)); }}>Revisar datos</button>
        </article>)}
        <p>Opciones de prueba: {opciones.map((o, i) => `${i + 1}: ${o.map(g => `${g.tipologia}(${g.miembros.join(',')})`).join(' + ')}`).join(' | ') || 'ninguna'}</p>
        <button onClick={() => setOpciones([])}>Vaciar opciones</button>
        <button disabled={!opciones.length} onClick={() => tarea("Comparando con el motor; espere", async () => { const p = await validar(); setResultado({ datos: await postPlanta<Comparacion>('comparar', { proyecto: p, opciones }), firma }); })}>Comparar sin guardar alternativas</button>
        <button disabled={!grupos.some(g => g.aprobacion.estado === 'aprobado')} onClick={() => tarea("Diseñando grupos aprobados; espere", async () => { const p = await validar(); setResultado({ datos: await postPlanta<DisenoPlanta>('disenar', { proyecto: p }), firma }); })}>Diseñar planta aprobada</button>
        <button onClick={() => tarea("Buscando candidatas con el motor", async () => { const p = await validar(); setCandidatas({ datos: await postPlanta<Candidatas>('candidatas', p), firma }); })}>Buscar candidatas de agrupación</button>
        {candidatas && <section aria-label="Candidatas propuestas por las herramientas">
          {candidatas.firma !== firma && <p className="note warning">El proyecto cambió: vuelva a buscar candidatas.</p>}
          {[...candidatas.datos.umbrales_faltantes, ...candidatas.datos.notas].map((n, i) => <p key={i}>{n}</p>)}
          {candidatas.datos.candidatas.length === 0 && <p>No hay candidatas con los datos y umbrales actuales.</p>}
          {candidatas.datos.candidatas.map(c => <article key={c.id} className="manual-grupo"><strong>{c.regla} · {c.tipologia} · {c.miembros.join(', ')}</strong>
            <p>{c.motivo}</p>{c.fuera_de_alcance && <p>{c.fuera_de_alcance}</p>}
            <button disabled={!!c.fuera_de_alcance || candidatas.firma !== firma} onClick={() => {
              setTipo(c.tipologia); setMiembros(c.miembros); setId(c.id);
              setOrigenCandidata({ regla: c.regla, motivo: c.motivo });
              const bases = (borrador.contenido?.plantillas ?? {}) as Record<string, Archivo>;
              setPlantilla(JSON.stringify(bases[c.tipologia] ?? {}, null, 2));
            }}>Preparar para revisión</button>
          </article>)}
        </section>}
      </fieldset>

      {resultado && <section aria-label="Resultados del motor de planta">
        <h2>Resultados · unidades SI</h2>
        {!resultadoVigente && <p className="note warning" role="alert">Los datos cambiaron después del cálculo. Estos resultados corresponden al proyecto anterior; vuelva a calcular.</p>}
        {'opciones' in resultado.datos ? <>
          <p>{resultado.datos.criterio_de_orden} Orden: {resultado.datos.orden_del_motor.join(', ')}</p>
          <table><thead><tr><th>Opción</th><th>Estado</th><th>Concreto (m³)</th><th>Acero (kg)</th></tr></thead><tbody>{resultado.datos.opciones.map(o => <tr key={o.opcion}><td>{o.opcion}</td><td>{o.status_label ?? 'Sin diseñar'}</td><td>{numeroSI(o.volumen_concreto_m3)}</td><td>{numeroSI(o.masa_acero_kg)}</td></tr>)}</tbody></table>
        </> : <><p>Estado del proyecto: <strong>{resultado.datos.status_label ?? 'Sin diseño'}</strong></p>{resultado.datos.pendientes.map(p => <p key={p}>{p}</p>)}<p>{resultado.datos.aviso_e030_65_1.motivo} {resultado.datos.aviso_e030_65_1.efecto}</p>
          <table><thead><tr><th>Grupo</th><th>Alternativa</th><th>Estado</th><th>Concreto (m³)</th><th>Acero (kg)</th></tr></thead><tbody>{Object.entries(resultado.datos.grupos).map(([k, g]) => <tr key={k}><td>{k}</td><td>{g.alternativa ?? '—'}</td><td>{g.status_label ?? 'Sin diseñar'}</td><td>{numeroSI(g.volumen_concreto_m3)}</td><td>{numeroSI(g.masa_acero_kg)}</td></tr>)}</tbody></table>
        </>}
        {'opciones' in resultado.datos ? resultado.datos.opciones.map(o => <details key={o.opcion}>
          <summary>Explicación de la opción {o.opcion}</summary>{o.grupos.map((g, i) => <DetalleResultado key={i} grupo={g} />)}
        </details>) : Object.entries(resultado.datos.grupos).map(([k, g]) => <DetalleResultado key={k} grupo={g} />)}
        <details><summary>Motivos, pendientes, huellas e interferencias de cada alternativa</summary><pre>{JSON.stringify(resultado.datos, null, 2)}</pre></details>
      </section>}
      <details><summary>Registro de decisiones del proyecto</summary><pre>{JSON.stringify(borrador.contenido?.registro ?? [], null, 2)}</pre></details>
      {validado && <p className="hint">Última validación disponible. Los cambios posteriores se validan antes de enviarlos al agente.</p>}
      <section aria-label="Asistente del proyecto completo">
        <h2>Asistente de proyecto</h2>
        <PanelAgente proyecto={archivoDesdeBorrador(borrador)} prepararProyecto={validar} bloqueado={!!ocupado}
          onProyecto={p => {
            if (refAccion.current) throw new Error('Hay una operación manual en curso; no se sustituyó el proyecto.');
            const archivo = p as Archivo;
            onCambio(borradorDesdeArchivo(archivo)); setValidado(archivo); setVista(null);
          }} />
      </section>
    </main>
    <footer className="cima-estado"><span>Modo manual · {borrador.elementos.length} elementos · {grupos.length} grupos</span><span>Guardar valida el proyecto completo.</span></footer>
  </>;
}
