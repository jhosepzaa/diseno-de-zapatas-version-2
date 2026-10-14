# C1 — Conciliación del cortante longitudinal de la combinada

2026-10-13. Estado: **opción A aprobada y freeze dirigido aplicado**.
El análisis inicial dejó intactos motor y referencias; el cierre aprobado se registra
al final. No cambia la regla de aceptación ni la resistencia de concreto solo.

## Problema y expediente disponible

El checkout inicial `b39b320` ya diseña con `critical_one_way_shear`: cortante en
secciones a d de la cara, con retorno al máximo del diagrama si su presión lineal
es negativa. `combined_solver.py` y su traza atribuyen la interpretación al
proyectista con fecha 2026-09-29.

La resolución explícita que sí está en `docs/auditoria_cv_cortante_longitudinal_combinada.md`
es de 2026-09-17: conservar concreto solo y no tocar la sección crítica. La práctica
H3 de 2026-09-29 aún describe el máximo del diagrama. No se encontró el acta o mensaje
de aprobación de la transición a d en los documentos y el historial Git disponibles
(solo hay un commit inicial). Un comentario del código no prueba autorización.

La auditoría previa ejecutó la suite: 2156 pasan, 12 fallan, 2 se omiten.
Los 12 fallos se concentran en cuatro casos congelados y expectativas de cortante,
aceptación y selección de la combinada. Este dossier prepara una resolución revisable.

## Norma, interpretación y criterio del programa

Fuente adoptada: `docs/normativa/fuentes/e.060-concreto-armado-sencico.pdf`
(propuesta 2019, designada por el usuario). Extracto auxiliar en
`docs/normativa/texto/e.060-concreto-armado-sencico.txt`.
Se confirmó visualmente el PDF, páginas impresas/PDF 74, 75 y 126, con sus figuras.

| Nivel | Evidencia y alcance |
|---|---|
| Requisito normativo | §15.5.1 remite a §11.12; §15.5.2 mide la sección crítica desde las secciones de §15.4.2 (caras para columnas de concreto). §11.1.3.1 permite diseñar con el Vu a d cuando se cumplen las tres condiciones de §11.1.3 |
| Condiciones normativas | Compresión en el apoyo, posición de la carga y ausencia de cargas concentradas entre cara y sección crítica. Figuras 11.1.3.1.a/b muestran cuándo puede y cuándo no puede reducirse Vu |
| Interpretación que debe aprobarse | Tratar columna/suelo como apoyo/carga de una viga invertida para aplicar esas condiciones a la combinada. La norma no contiene el algoritmo de varias columnas del código |
| Hipótesis mecánica | Cargas de columnas puntuales en sus ejes y campo longitudinal lineal de reacción, neto de peso propio, resuelto por equilibrio. Con w≥0, V es monótono entre columnas |
| Criterio del programa conservado | Vu ≤ φVc, sin aporte de estribos. La transición de sección no incorpora Vs ni modifica capacidades |
| Implementación ya existente | Revisar ambos lados de cada columna; si otra columna interfiere, tomar ese lado en la cara; si el voladizo no alcanza d, omitir esa sección; con campo negativo, conservar el máximo anterior |

La lectura de la norma sustenta una propuesta; no cierra por sí sola la interpretación
ni autoriza actualizar los casos congelados.

## Reconstrucción independiente

Script: `docs/analisis/c1_cortante_longitudinal.py`. `reconstruir` usa solamente
la biblioteca estándar; no llama al diagrama ni al ayudante de cortante del motor.
El adaptador de comparación lee las cargas, geometría y d existentes. El peralte
efectivo y la capacidad se mantienen: no se reabren en C1.

Se plantea `w(x)=a+b·x` y se resuelve el sistema:

```text
∫w dx = ΣPi
∫x·w dx = Σ(Pi·xi + Mi)
V(x) = ∫[0,x] w ds − Σ[izquierda del corte] Pi
```

Los pares cambian el campo de reacción mediante equilibrio; no saltan V.
Se comprueban fuerza, momento y M del extremo libre. Las diferencias de demanda
frente al motor se comprueban con tolerancia diagnóstica de 10⁻⁶ kN absoluta,
sin cambiar ninguna tolerancia de freeze.

En K1, P=2520 kN, L=8 m, reacción uniforme 315 kN/m, d=0,717 m.
Cara derecha C1=1,25 m; corte x=1,967 m. El cuerpo libre izquierdo da
`V=315·1,967−1260=−640,395 kN`. El criterio anterior da 945 kN junto al eje.
La diferencia es de ubicación de sección, no de resistencia del concreto.

Se reconstruyeron K1–K4, cinco combinaciones Aragón y 540 geometrías completas
de los barridos A/B/C. Coincide la demanda actual con la reconstrucción en todas
esas geometrías. Los barridos completos no paran al hallar el primer h; por eso
sus tamaños 120/260/160 difieren de los recuentos del generador, que sí se detiene.

Resultados reproducibles: `docs/analisis/c1_resultados.json` y
`docs/analisis/c1_barridos.csv`. Son diagnósticos, no nuevos baselines ni una memoria
de diseño certificada. El CSV conserva ambas demandas y aceptaciones por geometría.

## Diff exacto de referencia congelada

| Caso | Vu anterior / actual (kN) | Ratio anterior / actual |
|---|---:|---:|
| K1 | 945 / 640,395 | 0,552882263 / 0,374669880 |
| K2 | 1636,886 / 1185,024743 | 0,907273417 / 0,656821215 |
| K3 | 927,5 / 592,766103 | 0,570677936 / 0,364720794 |
| K4 | 630 / 325,395 | 0,368588175 / 0,190375793 |

Son **12 claves numéricas**: en cada caso `shear_longitudinal.Vu_kN`,
`shear_longitudinal.ratio` y `traza[shear_longitudinal].result_value`.
No hay diferencias de estados, referencias, motivos ni número de descartes en
esos cuatro snapshots. Todos siguen PASS. El JSON contiene el diff clave por clave.
`baseline_connected.json` y `reference_pre_5a_non_beam.json` no se ven afectados.
El hash de los tres archivos sigue siendo el registrado en la auditoría inicial.

## Impacto fuera del freeze

| Barrido | Cortante FAIL anterior / actual | Primer peralte de planta aceptada anterior / actual |
|---|---:|---|
| A | 94 / 57 | 7,2×4,2: 0,70 / 0,70 m |
| B | 214 / 145 | 7,2×4,2: 0,70 / 0,65 m |
| C | 140 / 108 | Ninguna aceptada en ambos escenarios |

Solo una de las 540 geometrías cambia su aceptación al sustituir la demanda anterior:
7,2×4,2×0,65 m en B. Vu baja de 1634,391660 a 1277,554823 kN con
φVc=1576,920662 kN; el ratio pasa de 1,036445 a 0,810158. La capacidad no cambia.
La aceptación histórica reconstruida conserva todas las otras verificaciones actuales.

Aragón 7,2×4,2×0,75: el máximo anterior lo gobierna U1 con 1730,216985 kN;
las secciones críticas las gobierna U3 con 1378,378176 kN, en x=4,333 m a la
izquierda de C2. φVc=1837,016075 kN; la geometría sigue PASS. La selección del
barrido se desplaza a otros peraltes/plantas; no debe fijarse el top histórico para
forzar el nuevo criterio. La prueba de envolvente debe reconstruir U1–U5 a mano.

La comparación distingue el máximo físico con ambos límites de cada salto del
máximo muestreado que usaba el diagrama histórico. En algunas combinaciones no
coinciden; ese hecho no se usa para ampliar C1 ni para reescribir los diagramas.

## Alternativas y recomendación

**A — conservar y formalizar el cálculo a d que ya existe (recomendada).** Aprobar
la interpretación y condiciones descritas; mantener concreto solo; adaptar las
expectativas de las pruebas al criterio aprobado con reconstrucción independiente;
aprobar un freeze dirigido únicamente de las 12 claves K1–K4 indicadas. Mantener
intactas las otras dos referencias y todos los números/estados ajenos. Antes de
escribir el baseline, revisar el diff obtenido después de esas adaptaciones.

**B — restituir el criterio anterior del máximo del diagrama.** Mantener los
baselines; revertir únicamente la selección de demanda y su descripción. Es un
cambio de cálculo respecto del checkout y también necesita decisión. Conserva la
desviación conservadora histórica y sus peraltes/rechazos.

**C — aportar la aprobación histórica para delimitarla.** Si existe fuera del
repositorio, comprobar qué autorizó (método, condiciones, casos y freeze). No
extender su alcance por inferencia.

Recomiendo A porque la demanda en las secciones definidas coincide con equilibrio
independiente y la norma permite esa reducción bajo condiciones. Eso no demuestra
un permiso universal: la lectura de viga invertida y las ramas se someten a
aprobación del proyectista. Ninguna opción introduce estribos ni resuelve H2 de
punzonamiento.

## Validación y siguiente acción

- Script independiente ejecutado correctamente; comparación en 540 geometrías,
  K1–K4 y cinco combinaciones de Aragón.
- `tests/test_c1_cortante_reconstruccion.py`: **6 pasan**. Valores calculados a mano,
  condición de otra columna interpuesta y retorno al criterio anterior con campo negativo.
- La suite completa y el freeze anteriores siguen como evidencia de la discrepancia;
  no se anuncian verdes mientras falte la decisión.

## Cierre aprobado y aplicado

El usuario aprobó expresamente en esta conversación la opción A: conservar cálculo
a d y autorizar el freeze dirigido indicado. Se adaptaron las expectativas de cuatro
archivos de pruebas y se añadió evidencia independiente, incluida una combinación
que gobierna flexión distinta de la que gobierna cortante. La demanda que ya estaba
en HEAD se conserva; solo se actualiza su referencia de decisión en la hipótesis
de traza y el comentario del solver.

`docs/analisis/freeze_c1_dirigido.py` revisó el snapshot completo antes de escribir.
Exigió que todas las diferencias fueran exactamente las 12 claves autorizadas;
comprobó estados, referencias, descartes y conjunto de casos. La escritura hizo
sustituciones localizadas para preservar todos los bytes ajenos.

- Pruebas dirigidas C1/combinada/Aragón: **85 pasan**.
- Freeze después de la escritura: **220 pasan, 2 omisiones** (regeneración desactivada).
- Diff de `baseline.json`: **12 líneas sustituidas, cero claves ajenas**.
- SHA-256 nuevo de `baseline.json`:
  `ae9825bdc5ec578ed4c4f3a37886dbb56ecbb4920bc82555966d4aed63aeb9b2`.
- `baseline_connected.json` y `reference_pre_5a_non_beam.json` conservan sus hashes iniciales.

La evidencia de JSON/CSV del análisis conserva el estado previo al freeze y sus
diferencias. No es una segunda referencia normativa ni un baseline de resultados.
Suite completa del candidato: **2187 pasan, 2 omisiones, 0 fallan**, en 256,42 s.
Mutación en memoria que sustituye el cortante crítico por el máximo del diagrama:
las tres reconstrucciones de d la detectan (3/3); ningún fuente se altera.
