# E.060 §15.7 — Peralte mínimo de zapatas

## Cita textual exacta (verificada en el PDF)

> **15.7 PERALTE MÍNIMO DE LAS ZAPATAS**
> "La altura de las zapatas, medida sobre el refuerzo inferior no debe ser menor de
> 300 mm para zapatas apoyadas sobre el suelo, ni menor de 400 mm en el caso de
> zapatas apoyadas sobre pilotes."

Fuente: `Norma E.060 Concreto armado.pdf`, capítulo 15, artículo 15.7. No hay
figura, nota al pie ni remisión en el entorno del texto que aclare explícitamente
la magnitud geométrica referida.

## Interpretación adoptada

**La disposición se aplica al PERALTE EFECTIVO `d`: se exige `d >= 300 mm`.**

Estado: **interpretación de ingeniería, razonada y documentada — NO es una
certeza normativa.** Adoptada por decisión explícita del usuario tras la
presentación del análisis. Configurable (ver más abajo).

### Fundamento de la interpretación

1. **Lectura literal del texto en español.** La frase "medida **sobre** el
   refuerzo inferior" delimita el origen de la medición: desde el refuerzo
   inferior hacia arriba. Eso excluye el recubrimiento que queda por *debajo* de
   las barras. La magnitud desde el refuerzo inferior hasta la cara superior del
   concreto es precisamente el peralte efectivo `d`.

   Argumento de refuerzo: si la disposición se refiriera a `h_total`, la cláusula
   "medida sobre el refuerzo inferior" sería redundante y no aportaría nada. Una
   norma no incluye cláusulas delimitadoras vacías de contenido.

2. **Consistencia con la práctica constructiva peruana.** Combinada con el
   recubrimiento de 75 mm que la E.060 designada exige en §7.7.1 a) para concreto
   colocado contra el suelo (corregido el 2026-10-27: este documento decía 70 mm, el
   valor de la E.060 anterior), esta interpretación implica un peralte total mínimo
   práctico de h ≈ 0,39–0,40 m. Esto es coherente con que en la práctica local no se
   construyen zapatas aisladas de menos de 0,40–0,50 m. La interpretación
   alternativa (`h_total >= 300 mm`) admitiría zapatas de 0,30 m, un espesor que
   la práctica no emplea.

3. **Criterio conservador ante ambigüedad.** Frente a una ambigüedad genuina en
   una disposición de seguridad estructural, la lectura más exigente es la
   defendible.

### Matiz técnico reconocido

`d` se mide hasta el **centroide** del refuerzo inferior, mientras que "sobre el
refuerzo" podría leerse como hasta la **cara superior** de las barras. La
diferencia es db/2 (≈ 8 mm para una barra de 5/8"), despreciable en la práctica,
y usar `d` queda del lado seguro.

## Implementación

Hasta el 2026-10-27 la interpretación era configurable (`EFFECTIVE_DEPTH` por defecto y
`TOTAL_DEPTH` como alternativa). **Desde esa fecha, por decisión del proyectista, §15.7 se
aplica siempre al peralte efectivo `d`:**
- la opción de peralte total se retiró del motor, de la API y de la pantalla;
- `MinDepthInterpretation` conserva un solo valor, `EFFECTIVE_DEPTH`, para que el resumen y
  la traza sigan diciendo qué se aplicó;
- una petición que declare `TOTAL_DEPTH` recibe un 422 en vez de un recálculo silencioso;
- la regla vale igual en las tres tipologías.

El `CalculationTrace` deja constancia de la interpretación usada, de modo que queda
registrada en el reporte de cálculo.

Zapatas sobre pilotes (400 mm) siguen fuera del alcance del MVP.

## Qué cerraría definitivamente este punto

Confirmación contra un comentario oficial de SENCICO, la versión comentada del
RNE, o bibliografía peruana de referencia (p. ej. Blanco Blasco, Ottazzi) que
cite este artículo con su interpretación aceptada en la práctica local.
