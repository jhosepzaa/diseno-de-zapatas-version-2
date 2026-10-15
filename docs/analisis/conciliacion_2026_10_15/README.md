# Evidencia reproducible C1/H2 y búsqueda conectada — 2026-10-15

Trabaja desde `D:\zapata-codex`. Estos scripts escriben únicamente sus resultados
en esta carpeta y temporales en `tmp/conciliacion_2026_10_15`; **no escriben freeze**.
No establecer `FREEZE_REGEN`. El código de cálculo investigado no se cambia.
Los TXT/XML conservan los espacios emitidos por pytest y el script de Claude;
el atributo local de whitespace se limita a esas capturas, sin tocar fuentes,
pruebas, números ni la política de freeze.

1. `py -3 -B docs/analisis/conciliacion_2026_10_15/reproducir_pruebas.py`
   exporta el commit `b39b320` si hace falta, sin checkout/worktree ni merge, y
   ejecuta las ocho pruebas señaladas y los cuatro casos numéricos K1–K4. Deja
   dos XML, logs y resumen: 12 fallos históricos frente a 12 correctas actuales.
   Los nombres anteriores/actuales quedan completos en el JSON; no se elimina
   ninguna prueba histórica para producir el resultado.
2. `py -3 -X utf8 -B docs/analisis/conciliacion_2026_10_15/capturar_h2.py --root tmp/conciliacion_2026_10_15/b39b320 --label b39b320`
   y el mismo comando sin `--root`, con `--label actual`, registran 55 llamadas
   en cada versión: todas sus entradas, sección crítica/caras/centroides/Jc,
   campo de contacto, fuerza y primeros momentos, capacidad, ecuación, ratios
   y estados locales/globales. El contacto y las capacidades se comparten con
   el motor; la identidad del traslado de momentos se reconstruye por separado.
3. `py -3 -X utf8 -B docs/analisis/conciliacion_2026_10_15/resumir_h2.py`
   exige las mismas 55 entradas y genera CSV y resumen. No convierte el cambio
   local de punzonamiento en aceptación global. El umbral 5e-4 solo clasifica
   el tamaño del cambio en este análisis, igual que la nota de Claude; no altera
   tolerancias de diseño ni del freeze.
4. `py -3 -X utf8 -B docs/analisis/conciliacion_2026_10_15/reconstruir_c1_y_referencias.py`
   contrasta K1–K4, Wight 36/40 in y Aragón §3.5 con el equilibrio stdlib de C1,
   genera siete memorias diagnósticas en tmp y verifica su ecuación y ratios.
   Comprueba el diff completo de ambos baselines contra Git: solo las 12 claves
   C1 y las 338 H2 enumeradas en el expediente aprobado. Emplea las 9 cifras
   significativas del serializador vigente; no cambia su política ni sus archivos.
5. `py -3 -X utf8 -B docs/analisis/conciliacion_2026_10_15/benchmark_busqueda.py`
   ejecuta por lectura de Git el generador previo de `19d788b` y el actual;
   compara todos los campos y el ranking, con tres repeticiones alternadas por
   escenario. Guarda tiempos, llamadas reales al solver y SHA del resultado.
   El alcance es el ahorro de trabajo sobrante al llegar al tope, no una
   aceleración general de los cálculos de ingeniería.

También se reprodujo **sin modificar** el script de Claude. Se copió únicamente
`D:\zapata-claude\docs\analisis_claude\h2_punzonamiento_casos.py` al directorio
homólogo del archivo exportado `b39b320`; se ejecutó allí con `py -3 -X utf8 -B`.
Sus resultados y salida están en `claude_h2_historico.json/.txt`: 55 llamadas,
28 sin cambio a su umbral, 3 casos rechazados antes de punzonar. La opción UTF-8
solo evita el error de consola cp1252 al imprimir la flecha PASS→FAIL; no altera
el script ni el cálculo. Su hash se registra en el acta técnica.
Claude lo registró después en `75d5786`; para reproducir sin depender de su
worktree se puede extraer ese mismo archivo con `git show
75d5786:docs/analisis_claude/h2_punzonamiento_casos.py` hacia la carpeta temporal
indicada, comprobando el SHA-256 documentado antes de ejecutarlo.

El expediente original `docs/analisis/h2_diff_freeze.json` conserva su nota de
**prototipo anterior a la aprobación**, y su hash autorizado permanece intacto.
El cierre posterior está en `docs/decision_h2_punzonamiento_centroides.md`.
No interpretar una nota histórica del expediente como el estado actual de la rama.

La prueba completa final se conserva en `suite_completa.xml`. El estado de la
investigación, las autorizaciones y sus límites se explican en
[`../../conciliacion_c1_h2_2026_10_15.md`](../../conciliacion_c1_h2_2026_10_15.md).
