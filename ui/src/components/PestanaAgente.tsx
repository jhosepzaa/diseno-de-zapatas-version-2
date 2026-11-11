import PanelAgente from "../agente/PanelAgente";
import InicioAgente from '../agente/InicioAgente';
import { desdeProyectoV2, faltantesProyecto, proyectoV2, type BorradorPlanta } from "../lib/proyectoPlanta";

/**
 * Pestaña 04 · Agente (C3 de la sesión de planta, montado por la sesión principal).
 *
 * Monta `PanelAgente` con su contrato: recibe el archivo v2 del borrador y, cuando el
 * proyectista acepta una tarjeta, devuelve el proyecto cambiado, que vuelve al borrador como
 * un paso del historial (se puede deshacer). El agente solo propone (DI-12): esta pestaña no
 * aplica nada por su cuenta.
 *
 * El v2 exige lote, suelo y materiales. Si faltan, lo dice y no abre la sesión: el agente no
 * completa datos del proyecto.
 */
export default function PestanaAgente({ borrador, onCambio }: {
  borrador: BorradorPlanta;
  onCambio: (b: BorradorPlanta) => void;
}) {
  const proyecto = proyectoV2(borrador);
  const faltan = faltantesProyecto(borrador);

  return (
    <>
      <div className="cima-cinta" role="toolbar" aria-label="Herramientas del Agente">
        <div className="cinta-grupo">
          <div className="cinta-fila">
            <span className="hint">Propone en tarjetas; usted acepta o rechaza. Sin clave de API, el programa sigue en modo manual.</span>
          </div>
          <span className="cinta-rotulo">Agente de proyecto</span>
        </div>
      </div>

      <section className="terreno pestana-agente" aria-label="Agente">
        <aside className="terreno-lateral" aria-label="Proyecto que ve el agente">
          <span className="cinta-rotulo">Proyecto</span>
          <div className="panel">
            <h2>{borrador.nombre}</h2>
            <div className="panel-body">
              <div className="dato"><span>Elementos</span><b>{borrador.elementos.length}</b></div>
              <div className="dato"><span>Lote</span><b>{borrador.terreno.lote.length >= 3 ? `${borrador.terreno.lote.length} vértices` : "sin dibujar"}</b></div>
              {faltan.length > 0
                ? <div className="note warn" role="status">Para abrir el agente falta: {faltan.join(", ")} (pestaña Terreno).</div>
                : <p className="hint">El agente lee este proyecto. Lo que usted acepte vuelve aquí y se puede deshacer.</p>}
            </div>
          </div>
        </aside>
        <div className="agente-cuerpo">
          {proyecto
            ? <PanelAgente proyecto={proyecto} onProyecto={(p) => onCambio(desdeProyectoV2(borrador, p as Record<string, unknown>))} />
            : <section className="agente" aria-label="Preparar el agente"><InicioAgente/><div className="agente-preparacion"><h4>Primero, prepara los datos del proyecto</h4><p>Falta: {faltan.join(', ')}. Puedes completarlos en 01 Terreno o abrir un proyecto guardado.</p><p>La clave se configura después en el servidor local. No se introduce en esta pantalla.</p></div></section>}
        </div>
      </section>

      <footer className="cima-estado" aria-label="Barra de estado">
        <span className="acento">AGENTE</span>
        <span>{borrador.elementos.length} elementos</span>
        <span className={faltan.length ? "aviso" : "acento"}>{faltan.length ? `Faltan: ${faltan.join(", ")}` : "Datos mínimos disponibles · diseño por verificar"}</span>
        <span className="derecha">El agente propone; el proyectista decide</span>
      </footer>
    </>
  );
}
