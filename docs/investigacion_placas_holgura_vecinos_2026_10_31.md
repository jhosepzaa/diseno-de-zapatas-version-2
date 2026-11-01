# Investigación: columnas con placas, holgura y búsqueda de vecinos

Fecha: 2026-10-31. Estado: **análisis y propuestas pendientes de decisión; sin implementación**.

Pedido del proyectista: investigar los tres temas antes de decidir; la solución de placa con
columna queda pendiente. El metro de holgura se expresó como aproximación, no como dato definitivo.
El desarrollo continúa con Codex; el agente del programa conserva Anthropic, y su prueba real
sigue esperando la clave. Este documento no cambia ecuaciones, estados, parámetros ni baselines.

## 1. Qué puede afirmarse y qué falta

Hay fundamento suficiente para recomendar el ENFOQUE de análisis, no para elegir ni dimensionar
la cimentación de este edificio sin revisar su modelo y su EMS. Compartir coordenadas o un nodo
no demuestra por sí solo que una columna sea elemento de borde de un muro. Se deben verificar
conectividad, asignaciones de pier, offsets, geometría, armado y ruta real de cargas.

Una reacción nodal compartida no tiene una partición única columna/muro. Los esfuerzos de
extremo de las barras y los esfuerzos de los shells sí pueden estudiarse por separado dentro
del modelo: la dificultad no significa que ETABS no pueda informar fuerzas por elemento.

## 2. Columna que forma parte de una placa

**Recomendación:** analizar el conjunto resistente muro–elementos de borde y estudiar su
cimentación común, manteniendo la geometría y las cargas de todos sus componentes.

La documentación oficial de CSI permite que un pier esté formado por frames y shells bajo
una etiqueta común [S1]. La guía de NIST describe el comportamiento de los elementos de borde
y su continuidad y anclaje en los apoyos [S2]. Son fundamentos para estudiar el conjunto,
no para asignar automáticamente cualquier columna cercana a una placa.

Alternativas a comparar en una etapa futura:

| Situación comprobada | Alternativa inicial que merece estudio |
|---|---|
| Muro aproximadamente recto con columnas de borde | Zapata común alargada bajo el conjunto, con posible engrosamiento o viga según análisis |
| Varias placas conectadas, geometría L/T o núcleo | Cimentación conjunta bidimensional o platea local/general |
| Apoyo superficial inviable por suelo, asentamiento o levantamiento | Mejoramiento o cimentación profunda, según EMS y comparación técnica |

No se decide entre ellas por el dibujo solamente. Presiones/contacto, asentamientos, volteo,
deslizamiento, flexión, cortante, punzonamiento y anclajes pueden gobernar. ACI confirma que
el punzonamiento sigue siendo una comprobación aplicable a cimentaciones de muros [S4].

**Futura extracción de cargas:** usar cada reacción nodal del conjunto una sola vez, trasladar
los momentos a un mismo origen con r × F y conservar caso y signo. Alternativamente, usar
resultantes de un corte de sección que incluya los componentes pertinentes. No sumar esfuerzos
de pier y reacciones nodales del mismo conjunto: sería doble conteo. Una resultante sirve al
equilibrio global; no sustituye la distribución de cargas necesaria para diseñar localmente
la cimentación flexible ni las zonas bajo columnas de borde. SAFE distingue resultados
nodales, de columnas y de muros [S3].

El motor actual no cubre este problema. Ni eliminar el muro, ni eliminar la columna, ni
convertir el conjunto en una columna rectangular constituye una solución validada.

## 3. Holgura: separar construcción de interacción del suelo

Se entiende por holgura la distancia libre entre bordes de las huellas de concreto, no la
distancia entre ejes ni la separación de excavaciones. El espacio de trabajo y los taludes o
entibados de excavación necesitan su propia revisión.

Hallazgos:

- USACE EM 1110-1-1905 (2025), apartado de interferencia de cimentaciones adyacentes,
  p. impresa 130: recomienda separación libre mayor que 1,5 veces el ancho de la zapata
  mayor para evitar interacciones significativas; liga el espaciamiento a estados últimos
  y de servicio [S5]. Es referencia extranjera, no regla adoptada para este programa.
- Gupta y Sitharam: ensayos y simulación de zapatas cuadradas en arenas; el resumen informa
  interferencia casi nula después de una separación libre de 2B en sus condiciones [S6].
  Se consultó el resumen editorial; no se dispuso del artículo íntegro. No extrapolar a
  arcillas, estratos, zapatas desiguales, cargas excéntricas o sismo.
- Lavasan y Ghazavi estudiaron capacidad, asiento e inclinación de zapatas próximas en
  arena: mejorar capacidad no implica mejorar simultáneamente asiento e inclinación [S7].

**Recomendación para decidir después:** conservar 1,00 m como propuesta de umbral de aviso
geométrico y de generación de candidatas, editable por proyecto. No declararlo separación
mínima universal ni condición suficiente para verificar interacción geotécnica.

Una futura revisión geotécnica debe considerar ancho, cargas, cotas, estratigrafía y
asentamientos admisibles del EMS. El criterio 1,5B de USACE puede servir como referencia de
cribado sometida a aprobación, pero pasar ese umbral no equivale automáticamente a PASS.
Ejemplo ilustrativo (no dato del edificio): para zapatas de 3 m de ancho, 1 m libre representa
S/B = 0,33; la referencia 1,5B corresponde a 4,5 m. Esto explica por qué el metro no garantiza
independencia y por qué tampoco procede imponer 4,5 m sin analizar alternativas.

## 4. Distancia máxima para buscar un vecino

No se identificó una distancia universal en metros respaldada por las fuentes consultadas.
La FHWA vincula el uso de combinadas con proximidad, espacio, cargas, suelo y economía [S8].
Un límite de búsqueda del programa no es una longitud máxima resistente de una viga o zapata.

**Recomendación de algoritmo, pendiente:**

1. R1: buscar parejas cuyas huellas diseñadas se superpongan o queden bajo la holgura propuesta.
   Para dos rectángulos alineados y centros sobre la dirección de comparación, la distancia
   entre centros que dispara el criterio es la suma de sus semidimensiones hacia el vecino
   más la holgura. En polígonos girados se usa distancia entre huellas, no esa simplificación.
2. R2/R3: ordenar los vecinos interiores geométricamente elegibles por distancia y probarlos
   con el motor y la contención. Mantener las restricciones actuales de alineación y alcance.
3. Para esta planta, no recomendar un radio fijo de 5, 6 o 10 m sin evidencia. Se puede
   recorrer la lista finita de vecinos; si se limita por rendimiento, declarar búsqueda
   truncada. Un vecino más lejano puede funcionar cuando el más próximo no lo hace.
4. Comparar alternativas aceptadas y factibles con el orden del motor; no prometer costo
   mínimo de obra sin medir excavación, encofrado y precios. La rigidez nunca se deduce de
   una distancia por sí sola.

Esto sería un cambio futuro de las reglas de búsqueda y requiere decisión, no una corrección
mecánica. `holgura_minima_m` y `distancia_busqueda_vecino_m` siguen sin modificarse.

## 5. Contraste normativo local y límites de consulta

Los extractos locales de la E.060 designada por el proyecto contienen en 15.10.1 y 15.10.3
el diseño de soportes de varias columnas/muros y la compatibilidad suelo–estructura; en
21.9.7.6(g), la continuidad del refuerzo transversal de borde dentro del apoyo.

El extracto de E.050 26.4 trata interacción de zonas de influencia en el contexto de varias
profundidades; 26.5 trata efectos sobre cimentaciones de edificaciones vecinas. No convertir
esos contextos en una supuesta regla numérica general. No se identificó en los apartados
consultados un mínimo universal de 1 m ni un radio máximo de búsqueda de columnas.

**Verificación pendiente:** se revisaron extractos locales; la reapertura del PDF E.050 con
pypdf quedó impedida por faltar la dependencia de descifrado AES. Antes de convertir esta
investigación en especificación normativa, confirmar los artículos en los PDF originales,
como exige CLAUDE.md §8. Las referencias extranjeras y estudios se conservan aquí como
investigación y no se incorporan a `docs/normativa/fuentes/` ni al cálculo.

## 6. Fuentes consultadas (2026-10-31)

- [S1] CSI, [Frame/Shell Assignments – Pier Label](https://docs.csiamerica.com/help-files/etabs/Menus/Assign/Frame_Shell_Assignments_Pier_Label_Form.htm).
- [S2] Moehle et al., NIST GCR 11-917-11REV-1, [guía de muros estructurales especiales](https://www.nist.gov/publications/nehrp-seismic-design-technical-brief-no-6-seismic-design-cast-place-concrete-special), especialmente §5.2 y figura 5-5. El PDF se consultó mediante extractos indexados; la página bibliográfica oficial sí estuvo accesible.
- [S3] CSI SAFE, [Reactions](https://docs.csiamerica.com/help-files/safe/Program_Output/Reactions.htm).
- [S4] ACI, [Punching shear check for shear wall foundations](https://www.concrete.org/frequentlyaskedquestions.aspx?faqid=876).
- [S5] USACE, EM 1110-1-1905, Geotechnical Design of Shallow Foundations on Soils, 2025, p. 130, [publicación oficial](https://publibrary.sec.usace.army.mil/api/download?filename=EM+1110-1-1905_Geotechincal+Design+of+Shallow+Foundations+on+Soils_2025+07+22+-+Final.pdf&id=54658636-77d2-48df-f26b-5295a01899a7&preview=true). Pasaje consultado en el índice del buscador del PDF oficial; apertura íntegra excedió el límite de tamaño de la herramienta.
- [S6] Gupta y Sitharam (publicación en línea 2018), [Experimental and numerical investigations on interference of closely spaced square footings on sand](https://doi.org/10.1080/19386362.2018.1454386), International Journal of Geotechnical Engineering 14(2), 142–150.
- [S7] Lavasan y Ghazavi (2012), [Behavior of closely spaced square and circular footings on reinforced sand](https://www.sciencedirect.com/science/article/pii/S0038080612000078), Soils and Foundations 52(1), 160–167. Resumen editorial y registro institucional del autor: https://orbilu.uni.lu/handle/10993/59550 .
- [S8] FHWA, GEC 6, Shallow Foundations (2002), [§2.5 y §3.1.5](https://highways.dot.gov/media/3156).

Las experiencias de foros sirven para formular preguntas, no para fijar coeficientes o
exigencias. Las recomendaciones de este documento se apoyan en las fuentes primarias
indicadas; no se adoptó ningún valor tomado de un foro.

## 7. Pendientes concretos

- P-PLACA: revisar en el modelo el conjunto muro–columnas de borde y comparar cimentación
  común frente a platea; tipología nueva, sin implementación por ahora.
- P-HOLGURA: 1,00 m propuesto como aviso geométrico, pendiente de decisión definitiva y EMS.
- P-VECINO: búsqueda adaptada a huellas y vecinos elegibles, sin radio fijo recomendado;
  pendiente de aprobar el cambio de criterio.
- P-NORMA: confirmar en los PDF locales los pasajes identificados en los extractos.
