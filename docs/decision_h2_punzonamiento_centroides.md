# H2 — Momento de punzonamiento referido al centroide resistente

2026-10-13. **Implementación A y freeze dirigido aprobados y aplicados.**
El usuario autorizó primero implementar y validar H2; después aprobó el expediente
exacto de 29 casos y las 49 dispensas históricas. El análisis inicial se conserva
abajo como evidencia previa; implementación, freeze y cierre se registran al final.

## Evidencia inicial y corrección del diagnóstico anterior

`punching_shear.py` activa la transferencia de momento solo cuando Mux o Muy de
entrada no son cero. Para una sección recortada, el centroide de sus caras
resistentes puede estar desplazado del eje de la columna aunque ésta no declare
momento. La resultante local tiene entonces momento respecto de ese centroide.

Se confirmó visualmente la E.060 adoptada del proyecto,
`docs/normativa/fuentes/e.060-concreto-armado-sencico.pdf`, páginas 95–96.
**La figura 11.12.7(b), columna de borde, sí incluye `Mu − Vu·g` en la distribución
de esfuerzo**, y define g geométricamente. El extracto de texto omitía las
ecuaciones de la figura. El diagnóstico de `docs/practica/README.md` era incompleto
al afirmar que la norma no explicitaba el aporte axial excéntrico: se conserva como
historia y se corrige con esta evidencia. No es necesario adoptar ACI como norma.

§11.12.7.1/2 sitúa la transferencia respecto del centroide de la sección crítica;
la figura ilustra su efecto en borde. Llevarlo al algoritmo de las tres tipologías,
con el campo real de presión y las convenciones del programa, requiere una decisión
de implementación/alcance y revisar sus referencias congeladas.

## Cuerpo libre propuesto para revisar

En coordenadas del motor, S es el centroide de las caras resistentes y C el eje
de la columna. La presión q es el campo de diseño ya implementado; A es el área
encerrada por la sección crítica, intersectada con el contacto comprimido.

```text
F_suelo = ∫[A] q dA
J_suelo_x = ∫[A] x·q dA        J_suelo_y = ∫[A] y·q dA

M_Sx = M_col_x + P_col·(C_x − S_x) − (J_suelo_x − S_x·F_suelo)
M_Sy = M_col_y + P_col·(C_y − S_y) − (J_suelo_y − S_y·F_suelo)
```

Es equilibrio de fuerzas y momentos, no una nueva ecuación numerada de la norma.
La carga de la columna que punzona y la que produce el campo se mantienen distintas
en la combinada. Los momentos del suelo se obtienen del mismo campo unilateral que
ya proporciona `resultants_over_rectangle`; no se inventa un campo paralelo.

Sobre el eje de la columna, el momento del cuerpo libre local es
`M_C = M_col − (J_suelo − C·F_suelo)`; trasladarlo al centroide da
`M_S = M_C − (P_col − F_suelo)·g`, con `g=S−C`.
Esta identidad explica el término de la figura y evita sumar solo `Vu·g` omitiendo
el momento de la descarga del suelo. En general, `P_col·g` tampoco basta.

Propuesta A: usar este cuerpo libre para definir el momento local que entra en la
transferencia, con los signos de E.050 ya adoptados. Mantener las expresiones
existentes de capacidad y reparto γf/γv, y el alcance sin estribos. La sección
simétrica con cargas/campo simétricos conserva momento geométrico cero; las secciones
con campo asimétrico pueden cambiar incluso sin recorte. Las cancelaciones de
momentos se revisan con signos antes de obtener la envolvente de esfuerzos.

Quedan a verificar en el prototipo: esquina y biaxialidad, selección de la combinación
gobernante, campos con contacto parcial, geometrías sin campo admisible y tratamiento
de una resultante local ascendente. No se declara conforme ninguno de esos casos
por mera analogía con el ejemplo uniforme.

## Comprobación independiente y benchmark

`docs/analisis/h2_punzonamiento_centroides.py` reconstruye con biblioteca estándar
un borde con campo uniforme y compara el Vu actual. No modifica el motor.
Resultados en `h2_resultados.json`.

El [ejemplo Wight 15-5 publicado por StructurePoint](https://structurepoint.org/pdfs/Reinforced-Concrete-Column-Combined-Footing-Analysis-Design.pdf)
usa d=32,5 in. El cuerpo libre independiente devuelve Vu=405,077 kip,
momento en el centroide=6950,005 kip·in y Jc=620710,029 in⁴. Coincide con los
valores publicados redondeados 405,1, 6950 y 620710. Es un benchmark mecánico;
sus factores ACI no se adoptan para diseñar según E.060.

| Caso por el motor E.060, cargas del benchmark | Ratio previo a H2 | Ratio con cuerpo libre local |
|---|---:|---:|
| h=36 in, d del motor=0,8314 m | 0,549866 (PASS previo) | 1,023845 |
| h=40 in, d del motor=0,9330 m | 0,447984 (PASS previo) | 0,839853 |

La primera geometría pasaría a FAIL en punzonamiento con la propuesta; la segunda
mantendría PASS en esa verificación. Se conservan las capacidades E.060 actuales.
El estado global puede depender de otras verificaciones; estos diagnósticos no lo
sustituyen ni certifican las dos geometrías.

## Alcance de referencias que debe revisarse

El inventario de geometrías recortadas resueltas del freeze contiene 16 componentes:
aisladas 16–18, C1 de K2 y zapatas exteriores de Z1, Z1b, Z2, Z3, Z5, Z6, Z8,
Z15, Z13, Z14, Z11 y Z12. Los dos últimos ya fallan punzonamiento; los otros
14 componentes pasan esa verificación actualmente. No se infiere que sus estados
globales sean PASS ni que todos vayan a cambiar con H2.

Este inventario **no es un diff final**: no incluye microbarridos ni secciones cerradas
con campo asimétrico. Después de un prototipo aprobado hay que calcular el diff de
todos los casos, identificar aceptaciones/descartes y comprobar invariantes. Toda
actualización de `baseline.json` y `baseline_connected.json` se somete entonces a
aprobación por caso. La autorización de C1 no autoriza H2 ni su freeze.

## Opciones de decisión

- **A — autorizar implementar y validar el cuerpo libre local propuesto (recomendada).**
  Aplicación en el ayudante común, propagación por las tres tipologías, traza de
  momentos/centroides y reconstrucciones independientes. Primero producir tests y
  diff completo; **sin autorización de actualizar baselines en esta opción**.
- **B — limitar el primer entregable por alcance.** Aprobar una restricción efectiva
  de resultados potencialmente afectados mientras se resuelve el método. Hace falta
  definir el conjunto geométrico y el estado/validación que lo hace cumplir. Una
  advertencia de interfaz sola no neutraliza el posible falso PASS.
- **C — mantener H2 pendiente para revisión del proyectista.** Los contratos y ejemplos
  pueden continuar; la versión no se declara lista para uso de diseño en ese alcance.

La recomendación inicial fue A: hay evidencia normativa en la figura y equilibrio independiente que
reproduce el ejemplo, y los tres solvers ya comparten el ayudante de punzonamiento
y el campo de presión.

## Implementación autorizada y validación del candidato

- `punching_equilibrium.py` obtiene fuerza y primeros momentos del mismo campo de
  contacto y calcula M_S con signos. No modifica las capacidades ni los factores.
- Aislada y combinada comprueban todas las factorizadas y eligen el estado y
  aprovechamiento más desfavorables. La conectada hereda el ayudante por sus zapatas;
  se conserva la estática del sistema y la viga.
- Sin campo en equilibrio o con resultante local ascendente, el alcance no se
  convierte en PASS: queda NO VERIFICADO si no hay un FAIL ya demostrado.
- `ratio`/`punching_ratio` conservan el cortante directo por contrato. La propiedad
  `governing_ratio`, los campos aditivos de API y la traza entregan el aprovechamiento
  incluyendo momento. Memoria y dos vistas consumen ese dato resuelto por el motor.
- Se conservan las expresiones de esfuerzo existentes, incluida su envolvente
  conservadora por ejes; no se introduce otro algoritmo de tensiones en esquina.

10 pruebas independientes H2 pasan: Wight, simetría, reflexión, contacto parcial,
dos momentos en esquina, campo inadmisible, resultante ascendente y envolvente de
combinaciones en aislada/combinada. Tres mutaciones en memoria fueron detectadas:
omitir momento, omitir la descarga y confundir P_col con P_campo. Fuentes intactos.
Pruebas dirigidas de contratos, cortante, Aragón y benchmark: 46 pasan. La UI compila.

La primera ejecución funcional amplia, separando freeze y cinco controles históricos
pendientes, dio 1970 pasan y dos fallos descriptivos; ambos se corrigieron y se
comprobaron con 12 pruebas dirigidas correctas. No se declara aún la suite completa
verde en esa etapa: los baselines y las 49 claves aún esperaban aprobación.

Aragón 3.4.1 sigue comparando el máximo cortante DIRECTO con el dato publicado,
separado de la combinación que gobierna el esfuerzo combinado. Sus entradas,
valores de referencia y tolerancias no se cambian. El ejemplo de contrato de la
combinada se regeneró con una planta que pasa H2; el anterior peralte 0,65 ya falla
por punzonamiento y sigue pasando el cortante C1. Aragón 3.5 de 7,2×4,2×0,75 también
falla ahora en punzonamiento: el barrido busca otra geometría.

## Expediente exacto para aprobar el freeze

`docs/analisis/h2_diff_freeze.json` contiene **cada clave anterior y nueva** de los
casos indicados. SHA-256 del expediente:
`4b1cc58ac626703b201b58060b907be6381f8cb82ccd148ed707c33b29a81bd6`.

| Archivo | Casos exactos | Diff por sección |
|---|---|---|
| `baseline.json` | 02, 03, 04, 09, 10, 11, 13, 14, 15, 16, 17, 18, K2, K3 y S2 (nombres completos en JSON) | 214 claves numéricas; 5 estados añadidos; 5 referencias de transferencia añadidas |
| `baseline_connected.json` | Z1, Z1b, Z2, Z3, Z5, Z6, Z8, Z15, Z13, Z14, Z11, Z12, ZB1 y ZB2 (nombres completos en JSON) | 105 claves numéricas; 3 estados modificados; n_descartes y trazas en fallo de Z11; 4 claves de microbarrido |

Total: 29 casos, 338 claves. Las claves numéricas pertenecen al momento/transferencia
de punzonamiento, sus marcadores y el aprovechamiento de traza. No se modifican
capacidades, geometrías de casos fijos, presión, flexión, cortante, estabilidad,
reparto, peso propio ni diseño de viga.

En Z11 el ratio combinado baja de 1,443099 a 0,973212 porque el par de la viga y la
carga axial se equilibran respecto del centroide local. Lo confirma un cuerpo libre
independiente con reacción uniforme. Punzonamiento pasa de FAIL a PASS y retira
solo su motivo: **el sistema continúa FAIL por presión de contacto**. Se conserva C11.
ZB1 evalúa 24→20 sistemas y ZB2 48→36; sus aceptadas siguen siendo 8, al encontrar
antes peraltes que pasan. Los rechazos NO_CUMPLE bajan 16→12 y 40→28.

La referencia pre-5A no se regenera. Para sus cuatro casos D3, H2 mueve exactamente
49 claves numéricas de punzonamiento/transferencia/traza: Z3 (14), Z12 (14), Z14 (14)
y Z13 (7). Se propone una **dispensa enumerada por caso y clave**, contrastada con
el nuevo baseline de H2. Todo otro campo histórico sigue exigido literalmente.
El JSON contiene esas 49 diferencias. Aprobarla no elimina los controles de estática
ni las comprobaciones independientes de H2.

`freeze_h2_dirigido.py` revisó el diff completo contra ese expediente sin escribir.
Solo sustituye los bloques de esos 29 casos y comprueba que todos los bytes de
casos ajenos se conserven. Hashes propuestos tras aplicar:

- `baseline.json`: `3e5b4c38b09d513ca47dabc8124bd85c921cc980c8a766879ff7e62346ecd270`.
- `baseline_connected.json`: `9ac23c21466772ac8f3988084493afd010f69f7beae518bc4d5a01d9baff9a8e`.
- Referencia histórica sin cambios: `89f4f228d1c8fe6a0687e1292143b6d93a2613967c6e0c55f5c30b28d63fbbe7`.

## Aprobación y cierre

El usuario aprobó expresamente la opción A del freeze: los 15 casos y 14 casos
enumerados, 338 claves, y las 49 dispensas históricas por caso y clave. Se ejecutó
`py -3 -B docs/analisis/freeze_h2_dirigido.py --aplicar`: hashes resultantes iguales
a los propuestos arriba. La referencia pre-5A mantiene su hash original.

Las dispensas no dejan de comprobar valores: `test_D3_no_mueve_zapatas_ni_reparto`
los contrasta con el baseline H2 aprobado. Una prueba adicional exige coincidencia
con las 49 diferencias exactas y sus valores anteriores/nuevos del expediente.
No se amplió ninguna tolerancia ni se dispensaron estados o claves por prefijo.

Freeze y controles históricos: 300 pasan, 2 omisiones de regeneración. Regresión
completa posterior a H2 y D9: **2292 pasan, 2 omisiones, 0 fallos**, 457,07 s.
Comandos y límites de entrega en `acta_codex_primer_entregable.md`.
