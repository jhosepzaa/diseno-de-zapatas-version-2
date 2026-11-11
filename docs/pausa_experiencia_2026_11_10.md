# Pausa solicitada por el proyectista · 2026-11-10

El proyectista apagará la laptop. Trabajo **pausado**, no terminado. Rama `claude/agente`.

**Historial:** reanudado por el proyectista el 2026-11-11. Cierre y resultados posteriores
en `docs/mejoras_experiencia_2026_11_11.md`; los apartados siguientes conservan el punto
de pausa original, no describen el estado posterior de validación.

## Corte y cambios guardados

- Recibido main **1adeb75** por avance local; sin escribir main ni hacer push.
- Guía contextual del proyecto; navegación por flechas/Home/End; bienvenida del agente;
  reconsulta de disponibilidad sin sesión/mensaje; sugerencias que solo rellenan el texto.
- Paleta azul coherente, estados resistentes conservados, temas claro/oscuro, foco visible
  y adaptación de cabecera a pantallas estrechas. Visor individual diferido hasta abrirlo.
- Instrucciones/conocimiento distinguen V1/V2 disponibles en motor de la adaptación
  pendiente de planta. Se aclara el texto de la plantilla anterior del doble lindero.
- No se modifica ingeniería, API existente, baselines ni datos del edificio.
- Se conservan las ediciones previas de la sesión principal en coordinación y datos comunes.

## Validación real al pausar

- Panel: **10 pruebas aprobadas**, incluidas dos nuevas de privacidad/acciones explícitas.
- Lint, tipos y compilación aprobados antes de los últimos cambios de textos/instrucciones.
- **Navegador pendiente.** Las primeras ejecuciones no superaron la espera de salud del
  motor; las capturas tampoco terminaron su espera de fuentes. El endpoint local sí respondió
  200 y el diagnóstico del navegador recibió su JSON. No se atribuye aún una causa definitiva.
- El equipo estuvo casi sin memoria mientras la otra sesión ejecutaba pytest con procesos
  hijos. No se ampliaron tiempos de pruebas ni se detuvieron procesos de la otra sesión.
- Se interrumpieron las pruebas propias y se detuvo la instancia temporal propia 8024.
- Sin llamadas reales a Anthropic. Sin afirmar que la nueva interfaz pasó E2E.

## Reanudar

1. Leer el registro común y datos compartidos; comprobar nuevas entregas de Claude.
   La rama `fase13-v3-cuatro` se observó hasta 56680c0; no se integró código parcial.
2. Revisar la memoria disponible y evitar baterías pesadas simultáneas.
3. Compilar el estado final y ejecutar `ui/e2e/experiencia_proyecto.e2e.ts` con API real;
   diagnosticar la espera de salud/fuentes sin ampliar los límites. Revisar capturas.
4. Ejecutar Vitest completo y regresiones de los recorridos afectados. Comprobar los textos
   del agente y que no haya solicitudes automáticas al proveedor.
5. Cerrar informe/evidencia y coordinación. La actualización de ingeniería de la plantilla
   y el derivador V1/V2/V3 sigue siendo otra integración, no se da por hecha en esta fase.

Los scripts/logs de diagnóstico están en `.pytest_cache/ux*` (no versionados); el código y
este punto de reanudación quedan guardados localmente. No es necesario tener la clave
de Anthropic para continuar estas tareas.
