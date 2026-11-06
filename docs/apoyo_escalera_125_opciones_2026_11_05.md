# Apoyo 125 de la escalera · opciones pendientes de decisión

Fecha: 2026-11-05. Análisis solicitado por el proyectista; **no se implementa ninguna
solución estructural en esta entrega**.

**Actualización posterior:** la sesión del motor registró la aprobación **D13-6 A**:
una combinada para 125, el muro D y columnas 115/116. Ya no está pendiente elegir la
opción; falta su contrato e implementación en el motor. Ver
`docs/fase13_analisis_cimentacion_corrida.md` §9. Se conserva abajo el análisis histórico.

## Identificación y datos conservados

El proyectista aclara que el punto 125 corresponde al **apoyo de la escalera**. Su
comentario previo de que allí no había sección se interpreta con esta aclaración: no
es una columna que pueda importarse suponiendo su sección. No se elimina el apoyo.

Coordenadas del F2K: X=3,45 m, Y=5,65 m respecto de A–1. Acciones verticales del F2K:
CM_ABOVE = 32,2803 kN y CV_ABOVE = 6,722768 kN. En la tabla final corregida del Excel,
la reacción FZ de SXDISEÑO es +20,7805 tonf = +203,787090325 kN, y la de SYDISEÑO
es −2,915 tonf = −28,58638475 kN. Son componentes por caso, **no combinaciones ya sumadas**.

No son cargas nulas ni ruido numérico. La condición anterior de omitir si eran cero o
muy pequeñas no se satisface; tampoco se inventa un umbral de «pequeña». Las seis
componentes y fuentes permanecen en `docs/datos/decisiones_4niveles_2026_11_05.json`.
Las reacciones del Excel y las acciones del F2K conservan sus convenciones distintas;
esta nota no realiza una nueva conversión de momentos al contrato del motor.

## Alternativas para estudiar

| Alternativa | Condición física necesaria | Qué debe verificarse | Relación con el programa |
|---|---|---|---|
| Zapata propia con dado, pedestal o murete real bajo el arranque | La escalera descarga directamente a una base independiente | Superficie real de transmisión, presiones, levantamiento, estabilidad, flexión, cortante, punzonamiento cuando corresponda, anclaje y separación respecto de otras bases | La aislada puede servir para una huella de apoyo rectangular compatible y declarada; no cubre por sí sola el diseño de la escalera, dado o unión. Si el apoyo es lineal, no se representa como una columna ficticia |
| Cimentación común con los apoyos próximos | Es viable construir un cuerpo común que reciba los apoyos reales y el arranque | Geometría, posición real y área de cada apoyo, distribución de presiones, transmisión de momentos y fuerzas, detalle y ausencia de doble conteo | La combinada admite varios apoyos, pero primero hay que definir cómo representa el arranque. Una carga puntual sin área no tiene sección crítica de punzonamiento definida. No se añade 125 como columna de 25×25 cm por defecto |
| Viga de cimentación bajo el arranque, apoyada en otras cimentaciones | Existe o se proyecta una viga que realmente recoge la escalera | Todas las acciones transmitidas, cortante, flexión, torsión si corresponde, anclajes y reacciones en las cimentaciones receptoras | Carga intermedia adicional sobre una viga: **fuera del alcance de la conectada actual**. No equivale a la viga de conexión del motor y requiere análisis/contrato propio |
| Revisar el modelo si la escalera ya apoya sobre una viga de la estructura | El detalle constructivo ya establece una trayectoria hacia otros elementos | Conectividad, malla, restricción del punto, niveles y transmisión de acciones coherentes con la obra | Se corrige el modelo y se vuelve a analizar/exportar. No se borran las reacciones de 125 del Excel para simular esa transferencia |

Los puntos F2K 105=(2,30;5,65) y 115=(4,60;5,65) están a **1,15 m a cada lado**
del 125. Es una vecindad geométrica útil para comparar; no demuestra por sí sola
que una viga los conecte o que deban compartir cimentación. C3=25×25 cm está declarada
para sus seis apoyos identificados; esa declaración **no** se extiende al 125.

## Recomendación de trabajo

Primero contrastar el **corte y detalle del arranque de la escalera**: si descansa sobre
una viga existente, resolver la coherencia de ese modelo y su trayectoria de cargas. Si
descarga directamente a cimentación, comparar una base propia y una cimentación común
con el área de apoyo real. Para un arranque extendido en una dirección se debe estudiar
el apoyo lineal y la corrida cuando su motor esté definido; no concentrarlo en una
sección inventada para usar una herramienta disponible.

La elección depende también de niveles, espacio, EMS y detalles de construcción. No se
declara una opción «mejor» por cercanía o por disponer ya del endpoint. Se conserva el
125 como apoyo identificado con cimentación pendiente, sin omitirlo ni reasignarlo.

No se reparte su carga en mitades entre 105 y 115 ni se suma de forma independiente
a cada uno: hay que analizar la transferencia y evitar duplicarla con reacciones que
ya la incluyan. Tampoco se cambian los signos sísmicos declarados por el proyectista.

## Fuentes técnicas consultadas y límites

- [CSI, Restraints — ETABS](https://docs.csiamerica.com/help-files/etabs/Menus/Assign/Joint/Restraints_Joints.htm):
  las restricciones actúan por grados de libertad y necesitan conectividad con elementos
  estructurales. Sirve para justificar la revisión del apoyo analítico; no prescribe su cimentación.
- [CSI, SAFE Features](https://www.csiamerica.com/products/safe/features): describe modelos
  de cimentación con pedestales, muros, columnas y vigas, y tamaños de aplicación de cargas
  puntuales para punzonamiento. Respalda distinguir reacción puntual de superficie física.
- [CSI, Point Loads on Lines](https://docs.csiamerica.com/help-files/safe/Menus/Assign/Load_Data/Load_Data_Point_Loads_on_Lines.htm):
  documenta la aplicación de cargas puntuales sobre elementos lineales; la opción de viga
  requiere un modelo que las admita, no asumir la capacidad del motor local.

Son documentación de modelación, no fuentes normativas del RNE. Las alternativas y la
recomendación son análisis del caso, no una prescripción de CSI ni un diseño aprobado.
