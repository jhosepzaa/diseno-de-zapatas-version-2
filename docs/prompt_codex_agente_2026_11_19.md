# Encargo para la sesión de planta · agente de proyecto · 2026-11-19

Trabajas en la rama `claude/agente`, copia de trabajo `D:/zapata-codex`. Reglas de siempre: `CLAUDE.md` y
`AGENTS.md`. No modificas `engine/`, los contratos existentes de `api/` ni `tests/freeze/`; si necesitas algo ahí, lo
pides en `docs/coordinacion_claude_codex_agente.md`. Sin la clave de Anthropic: todas las pruebas son sin conexión, sin
leer, imprimir ni guardar `ANTHROPIC_API_KEY`. Cada tarea termina en un commit local. No subas nada a GitHub salvo que el
proyectista lo pida.

## 0. Antes de empezar: recibir `main`

`main` lleva commits que tu rama no tiene: la regla T5, el núcleo con una sola zapata, TBD-C18 cerrado, el material de
ETABS, la grilla con coordenadas negativas y la limpieza de la copia temporal de ETABS. Están en el repositorio local
aunque todavía no estén en GitHub: haz merge de `main` local en `claude/agente`.

Tu rama tiene 4 commits que `main` no tiene: la identidad visual «Foundix» y tu auditoría del 15-11. Habrá conflictos
en `ui/src/App.tsx`, `ui/src/styles.css` y `ui/src/components/Cima.tsx`: resuélvelos sin perder lo de ninguno de los dos
lados. Corre las pruebas de planta, ETABS y agente después del merge.

Lee primero:
- `docs/revision_general_2026_11_19.md` §1 (errores E1 a E4) y §2 (decisiones pendientes);
- `docs/criterios_diseno_para_agente.md` §5 y §6 (lo aprendido el 15 y el 17 de noviembre);
- `docs/fase14_cimentacion_como_sesion17.md` §9 a §11.

## 1. E1 · Proteger las declaraciones del proyectista

Problema: `planta/herramientas.py::RUTAS_PROHIBIDAS_AL_AGENTE` no cubre las declaraciones del sistema de zapatas. Una
tarjeta `cambiar_dato` del agente puede marcar la rigidez de §15.2.6, el punzonamiento con columna en tracción (L9), el
despegue en resistencia (E10) y los supuestos confirmados. Son decisiones del proyectista (DI-12).

Hacer:
- Prohibir `plantillas.grupo_zapatas*` y, en los grupos guardados, `grupos.*.peticion.plantilla*`,
  `grupos.*.peticion.sistema*`, `grupos.*.peticion.uplift_rejection` y `grupos.*.peticion.despegue_en_resistencia`.
- Revisar si `elementos.*.tipo` debe quedar prohibido: desde el 17-11 el tipo placa o muro sale del material de ETABS, y
  cambiarlo cambia la sección crítica (MURO_ALBANILERIA). Si una tarjeta del agente puede cambiarlo, que exija la
  petición explícita del usuario, como la barra vertical.
- Pruebas de trampa: una tarjeta por cada ruta, con `valor=true` y sin declaración del usuario, debe ser rechazada.
  Comprobar también que el proyectista sí puede marcarlas desde el panel.

## 2. E2 · Que el agente lea la traza del sistema de zapatas

Problema: `agente/sesion.py::_traza_motor` busca `accepted[0].id` para todo lo que no sea aislada, combinada, corrida
o doble lindero. La respuesta de `grupo_zapatas` (`FootingGroupDesignResponse`) no tiene `accepted`: trae `trace` en
la raíz y la alternativa local se llama `SISTEMA-1`. El agente recibe una traza vacía y no puede explicar por qué algo
quedó NO VERIFICADO o RECHAZADO. `planta/pendientes_total.py::extraer`, que usa el panel, sí la lee bien.

Hacer:
- Una sola extracción para el agente y el panel (reutilizar `extraer` o una función común), por tipología.
- Para `grupo_zapatas`, devolver la traza de la raíz con su `(scope, id)`, estado, `open_tbd` y acción de resolución.
- Pruebas por tipología, con estos casos: rigidez sin declarar (NO VERIFICADO), columna en tracción (L9), despegue en
  resistencia (E10), un rechazo por FAIL y las entradas nuevas `inner_flexure_bottom_x`, `inner_flexure_top_x`,
  `inner_shear_x` e `inner_punching` de la zapata del núcleo (TBD-C18, cerrado el 18-11). No reconstruir estados con
  prosa del modelo.

## 3. E3 · Poner al día lo que sabe el agente

Problema: `agente/conocimiento.py` e `agente/instrucciones.py` van atrasados respecto del motor:
- `D13-5` dice que el simple o ciclópeo no está disponible; existe `/api/design-plain-strip` (E5, C1 a C3). Lo que
  falta es que el botón lo use para los muros sin columnas en sus extremos.
- La ficha `fase14_planta_total` dice que «el motor aún no entrega esas tipologías nuevas». Ya existen el eje de
  zapatas (E1, E2, E4), el contrapeso (E6), el grupo con vigas en X y en Y (E7 a E9) y la regla T5.
- Faltan E10 a E13, el núcleo con una sola zapata (decisión A), TBD-C18 cerrado, el material de ETABS, el apoyo sin
  elemento con el aviso del balance sísmico, la grilla con coordenadas negativas y la limpieza de la copia temporal.

Hacer:
- Cargar como fichas `docs/criterios_diseno_para_agente.md` §5, §6, §7 (fila exterior con el lote ampliado, 19-11)
  y §8 (diseño de acero del sistema, 20-11), con fecha, fuente y estado. El proyectista pidió
  que esas decisiones las aprenda el agente para todos los proyectos, no solo para el 16-11.
- Separar lo DECIDIDO de lo PENDIENTE. Pendientes de `docs/revision_general_2026_11_19.md` §2:
  - D1, acero superior del núcleo (ancho total o línea de la viga);
  - D2, placa esbelta entre columnas (sobre viga o zapata propia);
  - D3, muro sin columnas en los extremos;
  - D4, torsión (TBD-C17).
  El agente las explica y las propone; no las resuelve.
- Retirar o corregir las frases desactualizadas, sin borrar el historial: la ficha vieja queda como «reemplazada por».
- Que el agente sepa revisar la entrada antes de proponer:
  - cargas del sismo que suman casi cero;
  - ningún apoyo de ETABS sin elemento;
  - cada muro con su tipo;
  - las declaraciones del panel marcadas;
  - μ y FS del suelo.
  Debe explicarlo en lenguaje llano en vez de esperar un rechazo.
- Actualizar `tests/agente/test_conocimiento.py`: ninguna ficha puede afirmar que falta algo que ya existe, y una
  ficha pendiente no se presenta como regla.

## 4. E4 · Alcance de las casillas de declaración: consultar antes de implementar

Problema, a confirmar: `ui/src/agente/ProponerTodo.tsx` cambia `plantillas.grupo_zapatas`, pero un grupo ya guardado
deriva de la copia de la plantilla que lleva su petición. Si el proyectista desmarca una declaración después de guardar
el sistema, el grupo guardado conserva la anterior y su aprobación sigue en pie. Hoy el panel vuelve a calcular la
propuesta, pero no toca un grupo ya aprobado.

Primero reproducirlo. Si se confirma, NO elegir la solución: presentar al proyectista estas opciones y esperar su
respuesta.
- (a) Las casillas valen también para el sistema guardado: actualizarlo con una acción explícita, registrarla e
  invalidar su aprobación y su resultado anterior.
- (b) Las casillas valen solo para propuestas nuevas: decirlo en pantalla y mostrar aparte las declaraciones del grupo
  guardado.

En los dos casos, registrar cada declaración en `agente/memoria.py` con su origen (el proyectista), su fecha y su
alcance.

## 5. Opcional, solo si sobra tiempo

- Un tope de rondas o de presupuesto por conversación en la ruta normal (`conversar`), sin fijar una cifra de coste sin
  medirla.

## Al terminar

- Pruebas: `py -3 -m pytest tests/agente tests/planta tests/etabs -q`, `npx vitest run` y `npx tsc --noEmit -p .`
  en `ui/`. Si corres la batería completa, avísalo antes en el documento de coordinación.
- Registrar la entrega en `docs/coordinacion_claude_codex_agente.md`: commits, pruebas, lo resuelto y lo que quedó
  pendiente o a la espera de decisión (E4).
- Avisar para integrar en `main`.
