# Experiencia de uso CIMA · cierre de la ronda sin API · 2026-11-11

Entrega local: **4491a2f**, sobre el trabajo guardado **28268d2**, en `claude/agente`.
Sin publicación ni cambios en main.

La interfaz incorpora orientación de proyecto, una paleta coherente para ambos temas,
mejor navegación por teclado y una preparación explícita del agente sin clave. Se conserva
el arranque directo en Terreno. Tener datos o aprobar un grupo no se presenta como conformidad.

## Qué cambia para quien usa el programa

- **Guía del proyecto**, junto al nombre: muestra datos pendientes, elementos y grupos,
  permite ir a cada pestaña y ofrece el siguiente paso. No crea ni aprueba cimentaciones.
- **Pestañas por teclado**: flechas, Home y End; Escape cierra la guía y devuelve el foco.
  El indicador de conexión tiene nombre accesible y el botón Guardar conserva su nombre
  cuando en móvil se abrevia el texto visible.
- **Tema claro y oscuro**: navegación azul, superficies y bordes consistentes, tipografía
  local IBM Plex y focos visibles. Los colores de verificaciones y las etiquetas del motor
  se conservan. Se distingue la disponibilidad de datos del estado del diseño.
- **Pantallas pequeñas**: cabecera en dos filas, guía dentro del ancho de la ventana,
  textos adaptables y eliminación de la fila vacía reservada al visor individual oculto.
- **Agente sin clave**: explica qué puede hacer, qué datos saldrán de la máquina y cómo
  configurar el servidor. Reconsultar disponibilidad no abre sesión ni envía mensajes.
  Las ideas de conversación solo rellenan el texto; requieren la acción Enviar.
- **Acciones del agente**: botones contenidos en su tarjeta/formulario, sin heredar el
  posicionamiento pegado al pie que corresponde al botón de cálculo del cajón.
- **Arranque**: el visor individual se instancia al abrir ese modo por primera vez y
  luego se conserva. El recorrido comprueba que su módulo no se solicita inicialmente.
- **Revisión F2K/Excel**: ocupa el área principal, tiene desplazamiento propio y campos
  organizados en columnas. La confirmación del sismo permanece manual y alcanzable.

## Defectos detectados durante la validación

1. La altura general de 30 px se heredaba en los botones de la guía: sus textos desbordaban
   y podían tapar Continuar. Se usa altura adaptable y se comprueba que cada texto quede
   contenido y que el centro de la acción no esté cubierto por otro elemento.
2. Guardar perdía su nombre accesible al ocultar el texto largo en móvil. Se declara un
   nombre estable, manteniendo el texto visible abreviado.
3. La revisión F2K/Excel dependía de la colocación automática de la rejilla. La barra
   inferior interceptaba la confirmación. Se asigna el área del cuerpo y su desplazamiento;
   la regresión existente confirma ahora la importación completa sin forzar clics.
4. La rejilla móvil conservaba 78vh para el visor oculto, dejando una gran zona vacía.
   Las pestañas de proyecto usan solo sus filas necesarias; el modo individual conserva
   el espacio de su visor.

La presión de memoria observada durante las pruebas simultáneas se registró, pero no se
utilizó como explicación definitiva de esos defectos. Los bloqueos de interacción se
localizaron con el registro de Playwright y se corrigieron en la interfaz. No se ampliaron
tiempos de pruebas ni se usaron clics forzados para ocultarlos.

## Validación y evidencia

- Vitest: **200 pruebas**, en 35 archivos, con un solo trabajador y tiempos originales.
- Python focal de conocimiento/memoria del agente: **6 aprobadas**, sin proveedor real.
- Navegador con API real: **8 recorridos aprobados**. Incluyen guía, teclado, temas,
  contraste, pantalla de 390 px, visor diferido, Terreno, elementos, corrida, doble lindero,
  importación de 38 elementos y guardado/reapertura conservando las cargas originales.
- Conversación simulada: **2 recorridos aprobados** con sesiones, revisiones, tarjetas y
  registro reales del servidor. Comprueban Aceptar/Rechazar a 1440 y 390 px y el bloqueo de
  propuestas anteriores tras editar el proyecto. Se confirmó `modelo=simulado-local`
  antes de iniciar esas conversaciones. No se llama a Anthropic.
- Mutaciones solo en CSS del navegador: altura insuficiente de las tarjetas de guía y
  desbordamiento de la acción Aceptar. Las comprobaciones detectan ambos defectos. La guía
  vuelve a pasar sin la mutación; el diseño correcto de las tarjetas pasa sus dos recorridos.
- Contraste comprobado: al menos **4,5:1** para texto principal, secundario y acción primaria
  en ambos temas; el estado resistente no depende de ese chequeo ni se reclasifica.
- Lint, tipos y build verificados. El cierre exacto y las repeticiones finales se consignan
  en `docs/datos/validacion_experiencia_2026_11_11.json`.

Capturas de revisión local (no versionadas):
`ui/e2e/salida/experiencia-agente-claro.png`, `experiencia-agente-oscuro.png`,
`experiencia-guia-movil.png` y `agente_tarjeta_f11_10_1440.png` / `_390.png`.

## Coordinación y límites

Corte recibido: **1adeb75**, con la entrega estable del motor 54b9c06/9c824b8. Se conserva
el trabajo guardado en **28268d2** y se cierra su validación. La autorización del proyectista
para mejorar la interfaz cubre las adaptaciones mecánicas compartidas de `App.tsx`,
`components/Cima.tsx`, `components/Terreno.tsx` y `components/PestanaAgente.tsx`. Los
componentes y estilos nuevos viven en `ui/src/agente/`. Todo queda en el registro común.

No se modifican `engine/`, contratos existentes de API, unidades, ecuaciones, criterios,
baselines ni datos de ingeniería. Las declaraciones pendientes siguen pendientes y el
programa no presenta el edificio como diseñado. La batería Python completa corresponde
al cierre de integración del motor; esta ronda de interfaz no la ejecuta simultáneamente
con la batería de la otra sesión ni atribuye sus resultados como propios.

El commit del motor **0fc4e2e** contiene la combinada de cuatro columnas. Durante el cierre,
Claude registró su entrega definitiva **7eb5c6b**, con ajuste **efc8f4c** y registro
**037f143**. Se revisó ese ajuste y se dejó el plan de adaptación en
`docs/plan_enlace_v3_cuatro_planta_2026_11_11.md`. Esta ronda no incorpora aún esos commits
ni copia al edificio las secciones/declaraciones del ensayo. El siguiente paso es recibir
esa entrega, adaptar el derivador, las huellas y la interfaz al contrato definitivo y
comprobar la contención/interferencias del edificio. La otra sesión informó dos fallos
por tiempo en su batería de navegador: no se presenta su batería completa como aprobada.

La clave de Anthropic sigue siendo opcional para el modo manual. Se configura en el
servidor local y la prueba real del modelo queda para cuando el proyectista la aporte y
autorice esa evaluación; la clave no se pega en el chat, el navegador o el proyecto.
