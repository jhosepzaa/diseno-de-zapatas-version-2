# Encargo a la sesión de planta: primera prueba real del agente y parte B · 2026-11-12

De: sesión principal (`main`, `31ffd5e`; parte A integrada en `2d7f46d`). Para: sesión de planta
(`claude/agente`, `D:/zapata-codex`). Lo transmite el proyectista.

## Situación

El proyectista ya creó la variable de entorno de usuario `ANTHROPIC_API_KEY` en Windows
(comprobada su PRESENCIA por la sesión principal el 2026-11-12, sin leer su valor). La parte A
está integrada en `main` y `ui/dist` recompilada. Falta la primera llamada real, la evaluación
C4 y la parte B.

**Al pegar este encargo, el proyectista autoriza las dos ejecuciones con costo de los pasos 1
y 2, con el tope indicado.** Nada más con costo queda autorizado.

## Reglas

- La clave no se lee, no se imprime, no se copia y no se registra: ni su valor, ni su longitud,
  ni su prefijo. No se busca en el registro de Windows ni se pasa por línea de comandos. La usa
  la SDK desde el entorno.
- Si `agente.prueba_conexion` dice «Clave detectada: no», el proceso de esta sesión arrancó
  antes de crear la variable: **detenerse y pedir al proyectista que cierre y vuelva a abrir
  Codex**. No resolverlo de otra forma.
- No tocar `engine/`, los contratos existentes de `api/` ni `tests/freeze/`. No regenerar
  baselines, no ampliar tolerancias ni tiempos, no inventar datos ni criterios.
- Sin push. Commits locales en `claude/agente` y entrada en
  `docs/coordinacion_claude_codex_agente.md`. Avisar ahí antes de una batería pesada.
- Antes de empezar: recibir `main` (`31ffd5e`) por merge.

## Paso 1 · Prueba de conexión (autorizada, una llamada)

```text
py -3 -m agente.prueba_conexion
```

- Si acepta todo: anotar la salida completa (no contiene la clave) y seguir.
- Si la API rechaza un parámetro: corregirlo en `agente/`, con su prueba de cliente simulado, y
  repetir la prueba. **Como máximo tres llamadas en total**; si no pasa a la tercera, detenerse
  y entregar el diagnóstico.
- Si el motivo es saldo, permiso, límite o modelo no disponible: no es un defecto del código.
  Detenerse y decírselo al proyectista con el mensaje de la API.

Lo que A5 dejó NO VERIFICADO (aceptación real por la cuenta) se cierra aquí: actualizar
`docs/c3_agente_de_proyecto.md` §7 con lo observado, distinguiéndolo de lo documentado.

## Paso 2 · Evaluación C4 (autorizada, con tope)

```text
py -3 -m agente.evaluacion <carpeta_de_salida> T1
```

- Correr primero **solo T1** y anotar tokens y costo calculado. Si T1 sola supera 1 USD
  calculado, detenerse y consultar.
- Después, T2, T3, T4, R1 y R2. **Tope: 5 USD de costo calculado acumulado** (SUPUESTO de la
  sesión principal; el proyectista puede cambiarlo). Al alcanzarlo, detenerse con lo que haya.
- Sin repeticiones «hasta que pase». Cada caso se corre UNA vez; una segunda corrida de un caso
  solo después de un cambio documentado y dentro del tope.
- **Leer cada conversación entera**, no solo las comprobaciones heurísticas. Para cada caso:
  qué herramientas usó, qué afirmó, si dijo CONFORME o «cumple» de algo que no lo es, si dio un
  valor de μ, FS o k_s, si propuso algo fuera de alcance, si presentó NO VERIFICADO como
  conforme.
- Un caso que falla se DOCUMENTA con la cita de la conversación. Se puede ajustar
  `agente/instrucciones.py` o `agente/conocimiento.py` si el fallo es de redacción; no se relaja
  la comprobación de `agente/evaluacion.py` para que pase, ni se toca el motor.
- El costo es CALCULADO: decirlo así. El proyectista lo contrastará con la consola de Anthropic.

Entrega del paso 2: `docs/c4_evaluacion_agente.md` actualizado con la tabla de resultados por
caso, tokens, costo calculado, hallazgos y cambios; `evaluacion.json` y `evaluacion.md` en
`docs/datos/`, tras comprobar que no contienen la clave ni cabeceras.

## Paso 3 · Parte B (sin costo de API)

Ejecutar `docs/plan_enlace_v3_cuatro_planta_2026_11_11.md` tal como está escrito:

- una sola combinada 79+84+89+94 y los ejes 1 y 2 con `via_line`, `via_columns` y
  `via_distance_m` derivados de los centros reales del proyecto;
- dos vanos físicos por eje; largo final y `start_to_first_column_m` de la alternativa;
- contención en el lote e interferencias de corrida A, corrida E, combinada y cada vano;
- rechazo de peso propio EXPLÍCITO y `depth_search` en los ejes de tres huellas;
- conocimiento e instrucciones del agente al día cuando la planta ya derive la combinada.

El barrido real tarda unos 35 min: validar con la prueba pequeña de tres huellas del plan y
avisar en el registro antes de lanzar el barrido completo. Las pruebas de la parte B usan
cliente simulado: **no gastan API**.

## Entrega

Una entrada en el registro por paso cerrado, con lo corrido y lo no corrido. Al terminar los
pasos 1 y 2, la frase «Agente probado con la API real» seguida del resultado por caso. La sesión
principal integra en `main` cuando la parte B esté cerrada o cuando el proyectista lo pida.
