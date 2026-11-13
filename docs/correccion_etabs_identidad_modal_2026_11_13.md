# ETABS: conservar la identidad de cada modo

Trabajo iniciado el 12 de noviembre y cerrado el 13 de noviembre de 2026.
El proyectista informa que al seleccionar MODOX para SX y MODOY para SY, la vista previa
responde que Modal se contaría dos veces. Pide explicar y corregir el defecto.

## Causa contrastada

Se abrió y analizó exclusivamente una copia de
`D:/Usuarios/Documents/etabs/Modelado final/Etabs/Proyecto final.EDB`.
La API instalada de ETABS 22 devuelve las siguientes definiciones:

| Combinación | Tipo | Caso | Modo | Factor |
|---|---|---|---|---|
| MODOX | Suma lineal | Modal | 1 | 1 |
| MODOY | Suma lineal | Modal | 3 | 1 |

`GetCaseList` solo devuelve tipo de componente, nombre y factor. El lector anterior
descartaba el selector modal. `validar` encontraba Modal en ambas direcciones y las
consideraba la misma fuente. La duplicidad se comprobaba con el nombre del caso.

Se inspeccionó la firma de `ETABSv1.cCombo` instalada. `GetCaseList_1` devuelve además
ModeNumber, un entero por componente, antes de los factores SF.
La [ayuda oficial de CSI sobre combinaciones](https://docs.csiamerica.com/help-files/etabs/Menus/Define/Load_Combinations/Load_Combination_Data_Form.htm)
describe el número de modo como parte del componente de un caso modal.

## Corrección

- El lector usa `GetCaseList_1` y conserva `modos_componentes` en `CasoEtabs`.
- La serialización JSON conserva esos selectores, incluidos los de combinaciones anidadas.
- La identidad para detectar duplicados es `(caso, modo)`. Alias del mismo modo siguen
  rechazándose. Modos diferentes del mismo caso son fuentes diferentes.
- Una lectura antigua sin el selector modal pide volver a leer el EDB. No deduce el modo
  del nombre MODOX, MODOY ni de la dirección asignada.
- Se mantienen los rechazos de espectros directos, envolventes, resultados Max/Min
  y combinaciones factorizadas. Se usan las reacciones firmadas que ETABS entrega para
  la combinación seleccionada, sin sumar todos los modos.
- La vista previa y el origen de la carga conservan las referencias modales. El campo
  aditivo `OrigenEtabs.referencias_modales` contiene textos documentales, sin magnitudes
  que deban convertirse. La asignación por coordenadas y las conversiones permanecen iguales.
- El resumen de lectura avisa cuando una combinación contiene modos individuales.
  El agente dispone de una ficha que explica la identidad modal y el alcance de sus valores.

## Límite de ingeniería y decisión pendiente

El defecto de identificación está corregido. Esta corrección no acredita que los modos
1 y 3, con factor 1, sean las magnitudes finales de diseño del sismo.
El archivo también contiene SDx y SDy, de tipo Response Spectrum. No se sustituyeron
por MODOX/MODOY ni se implementó otra corrección de signos o escalamiento.

La selección explícita del proyectista puede previsualizarse con sus valores y procedencia.
Debe revisarse si MODOX/MODOY se usarán como referencia de signos para los espectros finales,
como en el flujo F2K/Excel anterior, o si hay otra definición de acciones finales que el
proyectista quiera declarar. Ningún factor se adoptó ni se modificó un proyecto real.
El agente debe explicar esa diferencia antes de interpretar una fuente modal como sismo final.

## Validación

- Regresión ETABS, agente, modelo y unidades del proyecto: **216 aprobadas, 1 omitida**.
- Pruebas finales de identidad modal y unidades, incluido el recorrido API con seis columnas
  del modelo real: **17 aprobadas**. Las focales se solapan con la regresión anterior.
- Modelo real leído con el lector corregido: **71 apoyos, 24 columnas**.
  Se contrastaron **142 vectores** contra una extracción cruda independiente de JointReact,
  con P=F3, Mx=-M2, My=M1, Hx=-F1 y Hy=-F2 escritos en la reconstrucción de prueba.
- Vista previa y aplicación por la API con seis columnas, cuatro tipos de carga por columna,
  guardado y reapertura conservando los modos 1 y 3.
- Tres mutaciones en memoria detectadas: perder el modo en la identidad, usar la firma
  antigua de la API y perder ModeNumber en la lectura JSON. No se alteraron los archivos
  del programa para esas mutaciones.
- El SHA-256 del original coincidió con el respaldo de la copia previo al análisis y se
  conservó al terminar. La lectura reproducible está en
  `tests/etabs/datos/proyecto_final_modos.json`.
- Cero llamadas a Anthropic. Las pruebas del agente se ejecutaron con clientes simulados y
  las credenciales retiradas del proceso. Sin cambios en engine ni tests/freeze.

## Para usar la entrega

Integrar el commit de la sesión de planta en la instalación principal, conservando los
cambios de muros entre caras de la sesión del motor. Reiniciar el servidor local y pulsar
Leer modelo de nuevo. Las lecturas anteriores carecen del número de modo y no se completan
en silencio. Revisar después CM/CV/SX/SY y las magnitudes finales antes de aplicar cargas.
