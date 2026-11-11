/** Explica el alcance sin abrir una sesión ni solicitar credenciales en el navegador. */
export default function InicioAgente(){
  return <div className="agente-bienvenida">
    <span className="ux-eyebrow">Asistencia para tu proyecto</span>
    <h3>Entiende cada alternativa antes de decidir</h3>
    <p>Consulta los datos, compara opciones y revisa por qué una cimentación necesita atención.</p>
    <div className="agente-capacidades">
      <article><span aria-hidden="true">01</span><h4>Explora tu planta</h4><p>Elementos, cargas y pendientes, con su procedencia.</p></article>
      <article><span aria-hidden="true">02</span><h4>Compara con evidencia</h4><p>Las herramientas ejecutan el motor y comprueban la geometría.</p></article>
      <article><span aria-hidden="true">03</span><h4>Tú tienes el control</h4><p>Cada cambio propuesto requiere Aceptar o Rechazar.</p></article>
    </div>
  </div>;
}
