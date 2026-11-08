# Alcance y datos de entrada · columnas, muros rectos y zapatas corridas · 2026-11-05

## Decisión del proyectista

Se cambia el caso de trabajo: se aportarán un plano y un ETABS nuevos, de una edificación
con un sector de concreto armado y otro de albañilería. Se limita esta etapa a columnas y
muros regulares, rectos, en una dirección por tramo. Se excluye el desarrollo de placas
irregulares; P12-10 a P12-13 salen del plan activo de esta etapa. No se borra su historial,
ni se reinterpretan las secciones irregulares como rectángulos para diseñarlas.

Tipologías objetivo: **aislada, combinada, conectada y corrida**. Las tres primeras ya
tienen motor. La corrida es desarrollo nuevo, todavía no disponible. El nuevo alcance
no aprueba implícitamente sus ecuaciones, modelo resistente, datos predeterminados o
criterios de aceptación. Esas decisiones se preparan y consultan con evidencia antes de
implementarse, conforme a CLAUDE.md §3.

Se conservan contención exacta de todas las huellas en el lote, interferencias,
trazabilidad, unidades, estados y aceptación explícita del proyectista. Siguen vigentes
las verificaciones comunes de P12, incluido el anclaje y la limitación de acero superior
por levantamiento. Excluir placas irregulares no elimina esas comprobaciones ni aprueba
la regeneración del congelamiento pendiente del motor.

## Qué se necesita del proyectista

| Bloque | Entrega o aclaración | Para qué |
|---|---|---|
| Archivos nuevos | Rutas del DWG y del EDB definitivo, versión ETABS y unidades reales del dibujo | Abrir el caso correcto, identificar fuentes y trabajar sobre copia. AutoCAD 2027 se mantiene como preferencia del proyectista. |
| Plano del terreno | Polígono real de propiedad, cotas, calles, vecinos, retiros que deban respetarse, ejes y niveles | Separar propiedad de arquitectura y fijar las restricciones de cimentación. El lindero y la transformación de Juliaca no se transfieren al proyecto nuevo. |
| Plano estructural/arquitectónico | Columnas, muros portantes, tabiques, longitudes, espesores, vanos, extremos de tramo, vigas/columnas de confinamiento y juntas | Distinguir elementos que transmiten carga de simples divisiones; reconocer tramos y encuentros. |
| Unión entre sectores | Si concreto y albañilería están unidos o separados por junta; continuidad estructural y de cimentaciones | El nombre «dual» no determina por sí solo la relación entre ambos sectores ni sus grupos de cimentación. La clasificación estructural la declara el proyectista. |
| Tipos de muro | Concreto armado o albañilería; en esta última, condición portante y sistema declarado (por ejemplo, confinada o armada) | Definir datos y transferencia a la cimentación; no sustituir albañilería por una placa de concreto. |
| Modelo ETABS | Geometría, apoyos y cotas de base, materiales/secciones, etiquetas de muros/pier y casos de análisis que deben leerse | Vincular elementos, evitar duplicar las reacciones de muro y columnas compartidas y revisar qué representa cada apoyo. |
| Acciones | Confirmar los casos que corresponden a CM/CV/SX/SY y su nivel; si el peso de muro, columnas, cimentaciones o rellenos ya está incluido; fuente de cualquier carga manual faltante | No reutilizar silenciosamente la correspondencia del EDB anterior ni contar cargas dos veces. Se conservan componentes completas, signo, caso, paso y posición por apoyo. |
| Suelo | EMS disponible: qa y su base bruta/neta, profundidad de referencia y condiciones de aplicación, peso unitario, estratigrafía, agua y limitaciones de asentamiento | Usar los parámetros que corresponden al sitio y a la cimentación, sin inventarlos. μ, cohesión o FS aplicables se declaran cuando se utilicen. Si falta una comprobación, se informa. |
| Materiales y detalle | f'c, fy, peso específico declarado, recubrimientos y barras/anclajes del elemento soportado; detalle de sobrecimiento o conexión muro-cimiento si existe | Alimentar verificaciones y separar lo que calcula el motor de lo que aporta el proyectista. Barra y gancho no los propone el agente. |
| Geometría constructiva | Niveles de cimentación y terreno, límites de ancho/peralte o excavación, restricciones junto a vecinos, y detalles existentes | Evitar adoptar una cota única o un espacio constructivo supuesto. Diferentes niveles no quedan habilitados por esta ampliación. |
| Holguras y búsqueda | Valor aplicable al proyecto o confirmación de usar el criterio de programa vigente; restricciones de agrupación y distancia de búsqueda si se emplean esas reglas | No confundir holgura constructiva con independencia geotécnica. El criterio de programa vigente es 0,10 m salvo declaración distinta; no se inventa un radio de vecinos. |
| Normativa | Fuente E.070 designada por el proyectista si se necesitan criterios de albañilería | No consta en `docs/normativa/README.md` ni entre las fuentes registradas. No se extraen requisitos normativos de memoria o de ejemplos. Su ausencia no impide inventariar el plano. |
| Casos de control | Algún tramo de muro y su cimentación ya resueltos, o memoria/planos revisables, con datos completos | Preparar verificaciones independientes y casos conocidos; los ejemplos no sustituyen a la normativa. |

Los archivos pueden contener parte de estos datos. Primero se inventarían y se entregaría
una lista precisa de faltantes; no se pide transcribir información que ya esté en ellos.
No se necesita la clave de Anthropic para esta preparación ni para el modo manual.

## Decisiones a preparar con la sesión del motor

Antes de implementar corrida debe quedar definido y aprobado:

1. **Qué se construye:** zapata corrida de concreto armado bajo muro recto, o también
   cimiento/sobrecimiento de otra naturaleza. El nombre «corrida» no define el material
   ni el modelo de cálculo.
2. **Qué recibe:** solo muro, o también columnas de confinamiento/pórtico y cargas puntuales.
   Identificar conexiones reales; no deducirlas de una superposición en el dibujo.
3. **Geometría y extremos:** longitud finita, ancho constante o variable, posición del muro,
   tramos junto a lindero, juntas, extremos y encuentros entre muros rectos.
4. **Modelo resistente y del suelo:** método para distribuir acciones y presiones,
   verificaciones transversales y longitudinales, tratamiento de excentricidad, sismo y
   posible despegue. Si una alternativa requiere rigidez del suelo, se necesita su dato
   declarado y procedencia; no se adopta k_s por defecto.
5. **Contrato de cargas:** conservar reacciones y posiciones por apoyo y caso antes de
   derivar acciones de cálculo. Una reducción a resultante no se presenta como sustituto
   de una distribución que el modelo resistente necesite.
6. **Encuentros e interferencias:** dos muros rectos pueden tener cimentaciones que se
   cruzan. Esto no habilita automáticamente un sistema irregular ni una excepción a la
   superposición. Hay que resolver o limitar explícitamente esos encuentros y los de
   corridas con aisladas/combinadas/conectadas.
7. **Aceptación y límites:** qué verifica la primera versión de corrida y qué queda fuera;
   traza, memoria, orden de alternativas y geometría inequívoca entregada por el motor.

No se elige una opción de ingeniería en este documento. Primero se contrasta el caso nuevo
y se presentan las alternativas que correspondan con referencias verificadas.

## Reparto y orden de trabajo

| Motor e interfaz principal | Planta, ETABS y agente |
|---|---|
| Proponer el modelo de corrida y su alcance; fundamentar las decisiones | Inventariar archivos, elementos y datos; alinear terreno y modelo |
| Implementar análisis, verificaciones, API de diseño y geometría de resultados de corrida | Extender proyecto/grupos y derivación con el contrato aprobado, conservando reacciones de muros |
| Resolver interfaz y detalle de datos manuales | Adaptar contención/interferencias a las huellas que entrega el motor |
| Verificar con reconstrucción independiente, pruebas y proceso de freeze | Extender comparación, lotes, herramientas estrictas y conocimiento del agente a cuatro tipologías |
| Integración final con batería aprobada | Propuestas y explicación; sin elegir barra, suelo, FS ni datos obligatorios |

Secuencia: archivos y aclaraciones → inventario y alineación → contrato de corrida y
decisiones → motor → planta/interfaz → pruebas de las cuatro tipologías → evaluación
del agente real cuando se autorice y exista la clave local.

Esta entrega es **reformulación documental**, no implementación de corrida ni diseño del
nuevo edificio. No se cambian ecuaciones, DTOs, baselines ni datos del proyecto anterior.
No se repite la batería de cálculo por modificar únicamente planificación y coordinación.
