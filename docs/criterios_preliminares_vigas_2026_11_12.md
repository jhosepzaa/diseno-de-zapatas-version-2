# Criterios preliminares de vigas y recubrimiento · 2026-11-12

El proyectista pidió propuestas o investigación de valores y autorizó adoptar defaults,
informar al usuario y publicar el trabajo en GitHub. La autorización aplica al catálogo
determinista de planta. El agente propone su activación y explica los supuestos.

## Valores adoptados para el doble lindero

| Entrada | Punto de partida | Procedencia y alcance |
|---|---|---|
| Recubrimiento superior de la cimentación | 50 mm | Valor nominal seleccionado para una cara enterrada bajo relleno. E.060 §7.7.1 b exige 40 mm para barras hasta 5/8 y 50 mm desde 3/4. Revisar agresividad y exposición |
| Recubrimiento de la viga para estimar d | 75 mm | Hipótesis de recubrimiento contra terreno, según E.060 §7.7.1 a. El detalle real puede requerir otro caso |
| Estribo inicial | 3/8 | Selección del catálogo existente del programa. El diámetro es 9,5 mm en ese catálogo |
| Barra inicial usada para estimar d fijo | 5/8 | Selección inicial, diámetro 15,9 mm. El motor y el detalle definitivo determinan el armado necesario |
| Ancho y altura iniciales | V1 y L entre ejes/7 | Funciones existentes del motor y decisiones ya aprobadas. Se conserva toda dimensión explícita |
| Apoyo | SIN_APOYO, como hipótesis | El modelo exige una solución constructiva que permita ignorar la reacción bajo la viga. Conserva NO VERIFICADO hasta confirmación |
| Peso propio en ejes ordinarios | EXPLICITO | Se incluye su peso mediante el motor. Se propone el fondo a nivel de la base común como geometría preliminar editable |
| Peso propio en ejes vía | Pendiente | El motor rechaza EXPLICITO en estos ejes. Se pide implementar ese alcance a la sesión principal |
| Gancho inferior de C4 | 90° longitudinal y transversal | Hipótesis constructiva. El motor verifica desarrollo, longitudes y compatibilidad geométrica |
| Rigidez | Sin evaluación declarada | E.060 §15.2.6 exige evaluar el comportamiento con las rigideces de la viga y del conjunto suelo-cimentación |

La fuente normativa del programa es el PDF designado por el proyectista
[E.060](normativa/fuentes/e.060-concreto-armado-sencico.pdf), páginas PDF 42 y 125.
Se confirmaron visualmente los artículos en ese archivo. El apartado §21.12.3.2
conserva la regla V1 implementada. Los requisitos por exposición justifican el
recubrimiento. El estribo y la barra inicial son propuestas de predimensionamiento.

## Contraste externo

La consulta oficial de ACI relaciona el recubrimiento del concreto vaciado contra terreno
con la protección del refuerzo y las condiciones de ejecución. Identifica zapatas y
vigas de cimentación entre los elementos donde suele aplicar ese requisito. Se consultó
como contexto técnico. [Consulta de ACI](https://www.concrete.org/frequentlyaskedquestions.aspx?faqid=903)

Se localizaron ejemplos de planos en el repositorio de la UNI y una tesis con detalles
de cimentación en UNSCH. Su disponibilidad de lectura fue parcial. Los valores de este
perfil proceden de la norma local y del catálogo del motor. La búsqueda realizada
carece de una muestra que permita estimar cuál sección o diámetro es el más usado.

## Uso, procedencia y estados

El archivo Edificio-4-niveles activa el perfil por la autorización actual. En otros
proyectos se puede activar desde Doble lindero o mediante una tarjeta del agente.
La tarjeta modifica un booleano de política. Los números salen de planta.

Cada campo completado conserva una firma de procedencia y una entrada de traza.
Las firmas se actualizan al convertir unidades con el registro central. Una declaración
explícita prevalece. La interfaz permite confirmar un dato revisado como propio de la
plantilla, conservando sus valores y retirando su origen supuesto.

El d fijo se estima con la función existente effective_depth_m y los diámetros del
catálogo. Su confirmación sigue pendiente hasta revisar el armado real. En los ejes
con V2, el motor recalcula d con el armado durante la búsqueda. El apoyo y la cota
constructiva supuestos conservan una entrada NO VERIFICADO. La selección del catálogo
conserva las verificaciones del motor, los cruces, la contención y las interferencias.

El perfil conserva las declaraciones de peso existentes. La falta de una declaración en
un eje vía queda pendiente. Adoptar EN_CARGAS_DE_COLUMNA necesita evidencia de que esas
cargas ya incluyen las vigas de cimentación. La evaluación de rigidez, L5, L9, los datos
geotécnicos y los factores de seguridad permanecen a cargo del proyectista.

Los cambios se prueban con herramientas locales y clientes simulados.

## Validación de la entrega

- Batería Python completa con congelamientos. 3345 aprobadas y 4 omitidas, en 1161,91 s.
- Pruebas focales finales de perfil, registro y conocimiento. 10 aprobadas, además de las cuatro del perfil tras añadir la comprobación de unidades en la traza.
- Vitest. 201 pruebas aprobadas en 35 archivos.
- Lint y build aprobados. Vite conserva su aviso sobre tamaño de algunos chunks.
- Navegador contra API local. Defaults visibles, confirmación individual de un dato,
  prueba de la copia efímera, creación y aprobación manual, memoria, guardado y reapertura.
  El recorrido pasó en 56,1 s. Cero peticiones POST al agente.
- Tres mutaciones en memoria detectadas. d sin descontar recubrimiento, sobrescritura de
  declaraciones y promoción de pendientes a INFO.

Las pruebas de esta entrega se ejecutaron localmente y con clientes simulados.
