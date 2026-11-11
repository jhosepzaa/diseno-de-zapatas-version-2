# Encargo a la sesión de planta: dejar el agente listo para la clave de Anthropic · 2026-11-11

De: sesión principal (`main`, `037f143`). Para: sesión de planta (`claude/agente`, `47dff36`,
`D:/zapata-codex`). Lo transmite el proyectista.

## Contexto

El proyectista quiere activar el agente con su clave de Anthropic. La sesión principal revisó
`claude/agente` el 2026-11-11 (solo lectura, más `tests/agente`: 72 aprobadas). El agente está
cableado —`agente/config.py` lee `ANTHROPIC_API_KEY` del entorno del servidor local, la SDK
`anthropic` 2.3.0 acepta `output_config`, `betas` y `fallbacks`, y C4 está preparada—, pero
**nunca se ha llamado a la API real** y hay cuatro huecos que conviene cerrar antes de la primera
llamada. La clave la coloca el proyectista cuando termine la parte A; la parte B puede seguir
después.

## Reglas que no cambian

- No pedir, escribir, registrar ni leer la clave: ni en el chat, ni en el proyecto, ni en git,
  ni en un `.env`, ni en el navegador. Se trabaja SIN clave; todo se prueba con cliente simulado.
- No tocar `engine/`, los contratos existentes de `api/` ni `tests/freeze/`. Si hace falta algo
  de ahí, se pide en `docs/coordinacion_claude_codex_agente.md`.
- No regenerar baselines, no ampliar tolerancias ni tiempos, no inventar datos ni criterios.
- Sin push. Commit local en `claude/agente` y entrada en el registro de coordinación.
- Baterías pesadas (pytest completo, Playwright): avisar en el registro antes de lanzarlas; la
  sesión principal hará lo mismo.

## Parte A · necesaria antes de colocar la clave

**A1. Recibir `main`.** `claude/agente` está 7 commits detrás de `main` (`037f143`: V3-d a V3-g,
`engine/analysis/rigid_axis.py`, `engine/foundation/via_axis.py`, `via_line`/`via_columns`/
`via_distance_m`) y 3 por delante. Incorporar `main` por merge, sin copiar archivos sueltos.
Resolver los conflictos de los archivos compartidos conservando las dos partes y anotarlos.

**A2. Errores de la API que hoy no se manejan.** `agente/bucle.py::conversar` solo captura
`AuthenticationError` y `APIConnectionError`. Cualquier otro error de la API —sin crédito,
límite de uso, permiso denegado, un parámetro rechazado (400), sobrecarga, 5xx— sale como 500
sin explicación. Capturar los errores de estado de la SDK y devolver una salida con `motivo_fin`
propio y un mensaje que diga qué pasó y qué puede hacer el proyectista, sin exponer la clave ni
cabeceras. La ruta `/api/planta/agente/{sid}/mensaje` y `PanelAgente.tsx` deben mostrarlo.

**A3. Historial coherente ante un fallo.** `Sesion.ejecutar` llama a
`getattr(self, "_" + nombre)(datos)` y `conversar` solo captura `ErrorHerramienta`. Una
excepción no prevista de una herramienta deja en `sesion.mensajes` un bloque `tool_use` sin su
`tool_result`, y la sesión queda inservible para el siguiente mensaje. Garantizar que TODO
`tool_use` recibe su `tool_result` (con `is_error` y un texto útil para el modelo) y que un
fallo de la API a mitad de un turno deja el historial en un estado desde el que se puede seguir
o reintentar. Pruebas con cliente simulado y mutación deliberada de cada caso.

**A4. Prueba de conexión mínima.** Añadir `py -3 -m agente.prueba_conexion`: UNA llamada corta
con exactamente los mismos parámetros que el bucle (modelo, `output_config.effort`,
herramientas `strict`, beta de respaldo) y sin datos del proyecto. Debe decir, en una línea por
punto: clave detectada sí/no (nunca su valor), modelo respondido, si la API aceptó cada
parámetro y, si rechaza alguno, cuál y el mensaje de la API. Sin clave: lo dice y sale con
código 2, como `agente.evaluacion`. Es lo primero que correrá el proyectista al colocar la clave,
antes de C4, para no gastar en una evaluación que falla en la primera llamada.

**A5. Contrastar con la documentación oficial vigente** (no de memoria; citar la página y la
fecha de consulta en `docs/c3_agente_de_proyecto.md`):
- que `claude-opus-5-5` tiene el pensamiento adaptativo activo sin enviar `thinking`, como
  afirma el comentario de `bucle.py`; si no es así, enviarlo explícitamente;
- el nombre y la vigencia de la beta `server-side-fallback-2026-07-01` y de `fallbacks`;
- las restricciones de esquema de `strict: true` frente a `_NO_ADMITIDAS_EN_ESTRICTO`;
- la tarifa de `agente/evaluacion.py::TARIFA` (hoy 4 / 20 / 0,20 / 5 USD por millón), en
  especial la lectura de caché.
Lo que no pueda confirmarse queda rotulado NO VERIFICADO en el documento, no corregido a ojo.

**A6. Instrucción al proyectista en pantalla.** El panel sin clave dice «Configura
ANTHROPIC_API_KEY en el servidor local y reinícialo». Precisar los pasos de Windows: variable de
entorno de usuario `ANTHROPIC_API_KEY` (Configuración → «Editar las variables de entorno de esta
cuenta»), cerrar y volver a abrir `Abrir programa.bat`, y «Comprobar disponibilidad». Mantener
que la clave no se pega en la pantalla.

**A7. Conocimiento del agente al día con `main`.** `agente/instrucciones.py` y
`agente/conocimiento.py` dicen que la combinada de cuatro columnas «sigue pendiente». Tras A1,
decir lo que es cierto: el motor la resuelve (V3-d a V3-g, `docs/fase13_v3_combinada_lejana.md`
§9) y la planta todavía no la deriva hasta cerrar la parte B. El agente no presenta las 12
aceptadas del ensayo de la sesión principal como resultado del archivo importado.

**Entrega de la parte A:** commit, entrada en el registro con las pruebas corridas y el estado
de A5, y la frase «Parte A cerrada: se puede colocar la clave». La sesión principal integra en
`main`, recompila `ui/dist` y avisa al proyectista.

## Parte B · enlace del edificio (puede seguir con la clave ya puesta)

Ejecutar `docs/plan_enlace_v3_cuatro_planta_2026_11_11.md` tal como está escrito: una sola
combinada 79+84+89+94, ejes 1 y 2 con `via_line`/`via_columns`/`via_distance_m` derivados de
los centros reales, dos vanos físicos por eje, largo final y `start_to_first_column_m` de la
alternativa, contención e interferencias, y el rechazo de peso EXPLÍCITO y `depth_search` en
los ejes de tres huellas. El barrido real tarda 35 min: validar con la prueba pequeña de tres
huellas del plan y avisar en el registro antes de un barrido completo.

## Lo que queda para el proyectista, después de la parte A

1. Crear la variable de entorno de usuario `ANTHROPIC_API_KEY` en Windows con su clave.
2. Abrir de nuevo el programa y pulsar «Comprobar disponibilidad» en la pestaña 04 Agente.
3. Autorizar `py -3 -m agente.prueba_conexion` y luego C4 (`py -3 -m agente.evaluacion`), que
   tienen costo. Contrastar el costo calculado con la consola de Anthropic.
