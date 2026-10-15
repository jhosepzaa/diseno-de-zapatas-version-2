# Conciliación técnica C1/H2 y desarrollo independiente — 2026-10-15

Rama `codex/tarea`, inicio limpio en `19d788b10509f92d1f6baca30a2bdb53a35a837e`.
Se revisaron los documentos concretos solicitados, las actas de integración y
las diferencias Git. No se hizo una nueva auditoría general ni un merge.
Evidencia ejecutable en [`analisis/conciliacion_2026_10_15/README.md`](analisis/conciliacion_2026_10_15/README.md).
Implementación local: rendimiento `956767e83f7a6d11daf1b7d07e506489568be00d`;
memoria/pruebas C1 `8d13e5fc11fc2bf5d33b0264added54684b10c4d`.

## 1. Procedencia: la discrepancia de estado depende de la versión

| Estado | Qué contiene realmente |
|---|---|
| `b39b320` / `main` | Ya contiene `critical_one_way_shear`, su uso en la combinada y tests a d. Los cuatro snapshots y ocho expectativas conservaban el máximo anterior. H2 solo consideraba el momento declarado en el eje de columna. |
| `4ffb651` / candidato Codex | Formaliza C1 con la aprobación A, adapta pruebas con reconstrucción, aplica sus 12 claves; implementa H2 con aprobación separada y luego su freeze de 29 casos/338 claves y 49 dispensas históricas exactas. Añade D9 y contratos. |
| `69c37e5` / merge autorizado | Integra los commits de UI `f28d478` y `5c7cf75`; no incorpora otro cálculo de C1/H2. |
| `22b3dea` y `7eb72f5` | Concilian consumidores y registran la validación integrada. No cambian esos baselines. |
| `aa1c39d` y `19d788b` | Plantillas/manuales HTTP y coordinación. No cambian C1/H2 ni referencias. |
| Este ciclo | Reconstrucción de ambos estados; nueva prueba de fallo exclusivo C1; corrección descriptiva de memoria; rendimiento del generador conectado. Sin cambios en las ecuaciones investigadas ni referencias protegidas. |

Durante el cierre, Claude avanzó externamente de `5c7cf75` a
`75d57864e24e3467d7ee8402ce5f2931cbea0a04`, registrando diez archivos de
documentación/análisis. La lista Git no cambia archivos de UI/motor. Se
recomprobaron los hashes de los cuatro documentos usados abajo: son idénticos.
Se leyó su hoja de ruta para coordinar pendientes; mantiene el diagnóstico de
`b39b320`, mientras que este acta distingue el candidato integrado posterior.
No se integra ese commit ni se atribuye su avance a Codex.

El archivo `engine/analysis/beam_diagram.py` tiene el **mismo blob Git** en
`b39b320` y en el inicio actual: `a0ea4ed9ac628157ceac8eb32fd2253a1496a68f`.
No se introdujo el cálculo a d durante la integración. El cambio es anterior al
primer commit disponible; el comentario fechado 29-09 no permite inventar un
commit anterior que el historial no contiene. El informe de Claude aporta el
registro de la instrucción de ese día; se trata como evidencia documental suya.

En esta conversación hay, además, autorizaciones **directas y expresas** del usuario:

1. C1 A: conservar el cálculo a d bajo las condiciones del dossier, concreto solo,
   adaptar pruebas mediante reconstrucción independiente y freeze de 12 claves K1–K4.
2. H2 A: implementar y validar el cuerpo libre local; el freeze quedó pendiente
   en esa primera autorización.
3. H2 freeze A: aprobar el expediente de SHA-256
   `4b1cc58ac626703b201b58060b907be6381f8cb82ccd148ed707c33b29a81bd6`,
   15 casos de `baseline.json`, 14 de `baseline_connected.json` y las 49 dispensas
   históricas exactas, conservando el archivo histórico.

Las actas del 13/14-10 registran esas aprobaciones y el merge autorizado. La nota
de Claude está fechada 14-10, pero su tabla describe Codex todavía en `b39b320`
con cambios sin registrar. Su afirmación de que no hubo aprobación no sustituye
los mensajes directos de esta conversación. La decisión de conservar el criterio
del 29-09 es anterior a estas autorizaciones posteriores. La orden de este ciclo
es investigar sin nuevas escrituras protegidas: se cumple, sin revertir tampoco
las modificaciones previas. No se deduce autorización para otro freeze o merge.

Documentos de Claude leídos en su worktree, sin editarlos:

| Documento | SHA-256 |
|---|---|
| `coordinacion_claude_codex_cortante_h1_h2.md` | `a8ca1c56f261265b905771e007453607a251c78b9347922c87b797d1cc0f8805` |
| `informe_cortante_longitudinal_combinada.md` | `01b377b04053d2e69de6dc1318f5376954e1c115e4de733f1959cc76cae67bee` |
| `nota_h2_punzonamiento_borde.md` | `13ed3d623df4329bada6e9c11a150cf244aa73f69804e8a25ad4278d29d3b63f` |
| `analisis_claude/h2_punzonamiento_casos.py` | `5ff2f7db15780e3a02e08635f3ebe48a63eeec447205cd8ddaebccb7e4c62780` |

## 2. C1: ocho pruebas y cuatro casos reproducidos

Se exportó `b39b320` a una carpeta temporal, sin checkout ni modificación de
`main`. Las ocho pruebas señaladas y cuatro pruebas numéricas congeladas dieron
**12 fallos en 61,834 s**. Sus pruebas correspondientes actuales dieron **12
correctas en 86,785 s**. XML, nombres completos, comandos y salidas quedan en
`pruebas_resumen.json`, `pruebas_b39b320.*` y `pruebas_actual.*`.

| N.º de Claude | Qué protegía | Tratamiento encontrado y comprobación actual |
|---|---|---|
| 1 | Vu procedente del diagrama longitudinal | En `4ffb651` se cambia la expectativa del máximo por reconstrucción a d; se conserva el propósito. |
| 2 | φVc a mano, concreto solo | Capacidad intacta; Vu se reconstruye por equilibrio en las secciones aprobadas. |
| 3–5 | Recuentos A/B/C bajo el criterio anterior | C1 explica 94→57, 214→145 y 140→108 fallos de cortante. H2 cambia además la aceptación B: el primer h vuelve a 0,70 y el recuento actual a 256/255. No confundir el escenario intermedio C1 con el conjunto C1+H2. |
| 6 | Fallo exclusivo por cortante, sin rescate por Vs | El caso antiguo 7,2×4,2×0,65 ahora pasa C1 y falla H2. Esa regresión se conserva; este ciclo añade un caso que sí falla exclusivamente por C1. |
| 7 | Geometría recomendada histórica Aragón | El 7,2×4,2×0,75 era recomendación del programa, no del libro. H2 lo rechaza por punzonamiento; el barrido busca otra geometría. La geometría bibliográfica 7,2×3,8×0,8 y sus comparaciones independientes se conservan. |
| 8 | Envolvente por efecto | En Aragón superior y cortante gobiernan ahora U3; el antiguo U1 de cortante correspondía al máximo. Un caso sintético ya añadido en `4ffb651` separaba U2 de flexión y U1 de cortante; este ciclo lo completa con el cálculo numérico independiente del momento. |

El equilibrio independiente usa `w=a+bx`, `∫w=ΣP`, `∫xw=Σ(Px+M)` y
`V(x)=∫[0,x]w−ΣP_izquierda`. Conserva d y capacidades existentes.

| Caso | Máximo anterior kN | Vu a d kN | φVc kN | Estado de C1 |
|---|---:|---:|---:|---|
| K1 | 945,000 | 640,395 | 1709,224663 | PASS |
| K2 | 1636,886 | 1185,024743 | 1804,181589 | PASS |
| K3 | 927,500 | 592,766103 | 1625,259962 | PASS |
| K4 | 630,000 | 325,395 | 1709,224663 | PASS |

Valores completos, cargas, cortes y residuos en `c1_y_referencias.json`.
Se verifican K1–K4, Wight 36/40 pulgadas y Aragón §3.5; siete memorias generadas
conservan literalmente la ecuación de traza y los aprovechamientos de punzonamiento
del motor. Son memorias **diagnósticas**, también de geometrías rechazadas, no
nuevas alternativas aceptadas. Su SHA queda registrado; se regeneran en tmp.

En Aragón 7,2×4,2×0,75 el cortante reconstruido gobernante es U3,
**1378,378176 kN** frente a φVc=1837,016075 kN. Sigue pasando C1; falla H2.
En Wight 40 in, C1 da aproximadamente 1363,75 kN frente a 1495,11 kN; la
diferencia frente al ejemplo manual con otro d no se fuerza a cero.
El contraste publicado de geometría, Vu y momento local se verificó en
[StructurePoint, ejemplo Wight 15-5](https://structurepoint.org/pdfs/Reinforced-Concrete-Column-Combined-Footing-Analysis-Design.pdf).
Sus coeficientes ACI no se trasladan al cálculo E.060.

### Casos para los dos propósitos que necesitaban sustituto

- **Fallo exclusivo por cortante:** largo longitudinal=8,00, ancho transversal=3,60,
  h=0,50 m (DTO con eje X: B_m=8, L_m=3,6); columnas de
  0,90×0,90 m a x=1 y 7 m; cada una P_serv=1400 y P_u=1960 kN, sin M.
  Datos sintéticos explícitos del fixture: fc=21 MPa, fy=420 MPa, qadm=400 kPa,
  gamma=18 kN/m³, Df=1,50 m; no representan un EMS de obra. d=0,417 m,
  w=490 kN/m, cara derecha C1=1,45 y corte=1,867 m.
  `Vu=1960−490·1,867=1045,17 kN`; `φVc=0,85·0,17√21·3600·417/1000`
  `=994,067900507 kN`. Solo `shear_longitudinal` es FAIL; no se calculan estribos.
- **Efectos gobernados por combinaciones distintas:** largo=8,00, ancho=3,60, h=0,80 m,
  columnas 0,50 m a x=1 y 7. U1: 1260 kN por columna; U2: 900 kN por columna y
  pares −1000/+1000 kN·m. U1 da Vu=640,395 kN. Para U2, w=225 kN/m y
  `M(4)=225·4²/2−900(4−1)−1000=−1900 kN·m`; U1 da −1260.
  Se comprueban U2 en flexión superior y U1 en cortante, sin forzar Aragón.

### Norma, interpretación y descripción de memoria

Se inspeccionaron visualmente las páginas 74–75 y 126 de la E.060 designada
(propuesta 2019). §15.5 remite a §11.12; §11.1.3 exige sus tres condiciones
para reducir demanda a d. La inversión columna/suelo y el algoritmo multicolumna
son la interpretación/implementación aprobadas, no texto literal de la norma.
Se conservan las ramas de otra columna interpuesta, corte fuera de huella y
campo lineal negativo: en este último se usa el máximo **publicado por el
diagrama existente**. No se cambia su muestreo ni se afirma un permiso universal.
El criterio de concreto solo no implementa toda la alternativa normativa Vc+Vs.

Se encontró y corrigió una discrepancia descriptiva real: la memoria decía
`en la cara de la columna`. Ahora indica secciones críticas C1 y explica sus
excepciones. La ecuación, combinación, demanda y estado siguen viniendo del motor.
No se modificó ningún número por esta corrección de presentación.

## 3. H2: 55 entradas iguales, cuerpo libre y signos

Se ejecutó el script de Claude sin modificarlo en la exportación de `b39b320`:
55 llamadas, 28 sin cambio a su umbral y tres casos rechazados antes de punzonar
(Z4, Z9 y Z10). Una instrumentación nueva capturó también 55 llamadas por versión,
**con entradas exactamente iguales**, incluyendo las secciones y resistencias.
27 ratios cambian al menos 5e-4; hay dos transiciones locales PASS/FAIL.
La diferencia máxima motor actual/reconstrucción es **2,220446049250313e-16**.
Datos completos en `h2_b39b320.json`, `h2_actual.json`, `h2_comparacion.csv` y
`h2_resumen.json`: fuerzas de columna/campo, geometría, caras, g, Jc, descarga,
momentos, resistencia, ecuaciones, aprovechamientos y estados globales/locales.

| Caso / componente | Ratio `b39b320` | Ratio actual reconstruido | Cambio local |
|---|---:|---:|---|
| Aislada 16, borde sin M de columna | 0,314936 | 0,543194 | PASS→PASS |
| Aislada 17, esquina sin M de columna | 0,012366 | 0,023172 | PASS→PASS |
| Aislada 18, borde con M | 0,431072 | 0,554435 | PASS→PASS |
| Combinada K2, columna de borde | 0,583749 | 0,794952 | PASS→PASS |
| Conectada Z1, exterior | 0,930140 | 0,651881 | PASS→PASS |
| Conectada Z11, exterior | 1,443099 | 0,973212 | **FAIL→PASS** |
| Interior aislada 02 | 0,362752 | 0,361106 | PASS→PASS |
| Wight 36 pulgadas, exterior | 0,549866 | 1,023845 | **PASS→FAIL** |
| Wight 40 pulgadas, exterior | 0,447984 | 0,839853 | PASS→PASS |

Los estados de esta tabla son solo de punzonamiento. Z11 sigue **FAIL global**
por presión de contacto y conserva la reserva C11; las aisladas de borde pueden
fallar contacto/estabilidad aunque punzonamiento pase. Wight 36 también falla C1.
Las zapatas interiores conectadas con sección/campo simétricos mantienen su ratio.

Se confirmó visualmente la página 96 y el contexto de 95: §11.12.7 refiere
la transferencia al centroide de la sección; la figura 11.12.7(b) muestra el
término **Mu−Vu·g** para borde de losa. El programa aplica el cuerpo libre de la
porción de zapata con presión interior: es su decisión de modelado aprobada.

```text
F=∫A q; J=∫A xq; g=S−C
M_C=M_col−(J−CF)
M_S=M_col+P(C−S)−(J−SF)=M_C−(P−F)g
```

No basta sumar `P·g`, ni sustituir siempre Mu por `M_col−Vu·g`: falta el momento
de la descarga del suelo respecto de C. Primero se equilibran los momentos con
signo; después se evalúa la envolvente de esfuerzos existente. Z11 reduce M de
525,1 a 227,919728 kN·m por oposición. En K2 el momento puede **invertir su signo**
y aumentar su magnitud: la clasificación verbal por el sentido de M_col no basta.
En interiores g=0, pero el campo asimétrico aún aporta el momento de su descarga.

La resistencia E.060, γv, sección/Jc y envolvente conservadora por ejes se conservan.
El caso Wight publicado usa d=32,5 in; las pruebas independientes existentes
reconstruyen Vu≈405,077 kip, M_S≈6950,005 kip·in y Jc≈620710,029 in⁴.
El motor usa su d geométrico real al evaluar 36/40 in: no se mezclan peraltes ni
factores ACI/E.060 para obtener una coincidencia aparente.
La analogía losa–zapata y el campo real son hipótesis explicitadas; las pruebas
no convierten todas las condiciones de borde/esquina en conformidad universal.

**Recomendación:** conservar la implementación H2 aprobada. La evidencia de
Claude confirma sus números, incluido el efecto de ambos signos; no revela una
nueva discrepancia numérica del motor actual. Conservar el criterio de `b39b320`
implicaría reintroducir el falso PASS local de Wight 36. Una reversión sería
otra decisión expresa, con sus efectos por caso; no se hace en esta investigación.

## 4. Referencias: revisión completa, ninguna escritura nueva

Reconstruyendo en memoria el paso C1 desde Git y comparándolo con el expediente
H2, el diff completo actual contiene **solo 12 claves C1 y 338 claves H2**.
Los casos ajenos coinciden y la referencia histórica sigue intacta. Las 49
dispensas históricas H2 permanecen enumeradas y se prueban contra su expediente.
No se modifican criterios, tolerancias, golden cases ni referencias bibliográficas.

| Referencia actual | SHA-256 preservado |
|---|---|
| `baseline.json` | `3e5b4c38b09d513ca47dabc8124bd85c921cc980c8a766879ff7e62346ecd270` |
| `baseline_connected.json` | `9ac23c21466772ac8f3988084493afd010f69f7beae518bc4d5a01d9baff9a8e` |
| `reference_pre_5a_non_beam.json` | `89f4f228d1c8fe6a0687e1292143b6d93a2613967c6e0c55f5c30b28d63fbbe7` |

## 5. Desarrollo funcional independiente: presupuesto real de búsqueda

Se revisó §15.8 y §10.14 en las páginas 127 y 72: aplastamiento en ambas
superficies, compresión excedente, tracción, momentos, cortante por fricción y
armadura mínima requieren verificaciones distintas. No hay verificación §15.8
implementada en los módulos consultados. El contrato actual no declara armado
longitudinal de columna/dowels, desarrollo a ambos lados ni fc separado del
elemento soportado: no se inventan esos datos ni se declara §15.8 conforme.
Su formulación/contrato es la siguiente prioridad, detallada en el paquete paralelo.
El armado comercial de viga también requiere geometría declarada adicional.

La tarea completa elegida para este ciclo es la tercera: **optimizar búsqueda
conectada preservando exactamente resultados**. El generador calculaba hasta la
primera aceptación de la última planta, aunque el acumulador luego ignorara
candidatos que excedían `max_systems`. Se limita el prefijo de peraltes por planta
al presupuesto global y, en secuencial, al presupuesto restante. Se conservan
total teórico, aviso de truncamiento, orden, primer aceptado, ids, rechazos y ranking.
El reparto paralelo conserva su ventana; puede ejecutar trabajo especulativo
entre procesos, sin cambiar el prefijo publicado. No se promete eliminarlo todo.

`benchmark_busqueda.py` ejecuta el generador previo de `19d788b` y el actual en
seis escenarios, tres repeticiones alternadas, comparando **todos los campos y el
ranking**. Son idénticos en los seis. En malla densa y tope 1 se pasa de **66
llamadas al solver a 1**, mediana **2,310960 s a 0,025441 s** (90,84× en ese
escenario). ZB3 con tope 1 pasa de 3 llamadas a 1. En búsquedas completas sin
trabajo sobrante, no se espera una aceleración sustancial; tiempos son indicativos
de esta máquina/ejecución, sin umbrales de velocidad frágiles en tests.
Cuatro pruebas nuevas comprueban trabajo real frente al contador, terminación
antes del tope y el endpoint de diseño conectado con petición completa.

## 6. Validación y decisiones

- 7 pruebas nuevas: cuatro de presupuesto real/API y tres de C1/memoria.
- Nuevas pruebas y H2: **17 correctas**, 15,42 s.
- Freeze, controles históricos 5A y nuevas pruebas: **285 correctas, 2 omisiones**,
  15,02 s; omisiones de regeneración desactivada.
- Suite Python completa final: **2338 correctas, 2 omisiones, 0 fallos**,
  717,83 s; XML íntegro en la carpeta de evidencia. Son 2331 existentes + 7 nuevas.
  Se ejecutó junto a controles UI; esa duración no es un benchmark del solver.
- UI: **47 correctas** en 9 archivos, 53,83 s; Node **5 correctas**.
- Tipos y lint: salida 0; build: salida 0, 672 módulos, 18,05 s; aviso habitual
  de tamaño del chunk three, sin cambio de dependencias.
- Los fallos iniciales de los tests nuevos de presupuesto detectaron trabajo
  sobrante real; se corrigieron también dos errores del propio montaje de prueba
  (rango ya agotado antes de 37 y rango unitario sin truncamiento). No se cambió
  el significado de `truncated` ni se exigió agotar un tope si ya hay solución.
- Una comparación inicial del script diagnóstico C1 usó tolerancia absoluta
  inadecuada para números ya serializados a 9 cifras: se sustituyó por igualdad
  exacta usando el serializador vigente. Ningún archivo/tolerancia de freeze cambió.

No se necesita una nueva decisión para el refactor de rendimiento, el caso de
prueba o la corrección descriptiva. No se solicita de nuevo la autorización C1/H2
ya registrada. H1 conserva la comparación literal de fy convertido; cambiarla,
revertir H2, admitir Vs en combinada o introducir otro modelo físico sí requiere
su decisión concreta y, si afecta congelados, aprobación dirigida de sus claves.
No se implementa ninguna de esas ampliaciones en este ciclo.

La UI y las ventanas de memoria ya existen; se asignan a Claude nuevas pruebas
reales de navegación/impresión y los consumidores de plantillas/manuales aún
pendientes, sin pedirle recrearlas. Contratos, archivos y dos ciclos siguientes
en [`paquete_paralelo_claude_codex_2026_10_15.md`](paquete_paralelo_claude_codex_2026_10_15.md).
Codex conserva `main`, el worktree de Claude y los archivos protegidos sin
modificaciones propias. El avance externo de la rama de Claude queda registrado arriba.
