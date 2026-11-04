# Alineación de trabajo de Juliaca · 2026-11-03

El proyectista aprueba continuar con la superposición mostrada y aplaza la revisión de
sus discrepancias. Se conserva su respuesta literal en los archivos de evidencia. La
aprobación establece una referencia de trabajo; no certifica la coincidencia de todas
las columnas ni aprueba una cimentación.

## Transformación adoptada

Se conservan los ejes y elementos de ETABS. El contorno CAD se transforma a esos ejes:

```text
X_ETABS = X_CAD − 11,712525122759544 m
Y_ETABS = Y_CAD − 332,5974154039332 m
Giro = 0°; escala = 1
```

La referencia de prueba hace coincidir C18 con el centro de la entidad candidata D4D5F.
No se corrigen posiciones, dimensiones, orientaciones, cargas ni distancias para reducir
los residuos. Continúan incluidas las zonas propias izquierda y posterior y excluidos
el vecino B y la calle. Se mantiene el tramo recto I2–P3 confirmado previamente.

El lote de once vértices, listo como componente `lote` del contrato existente, está en
[lote_juliaca_etabs_2026_11_03.json](datos/lote_juliaca_etabs_2026_11_03.json).
Es evidencia de preparación, **no un archivo de proyecto v2 completo**. Incluye fuente,
transformación, aprobación, elementos de revisión y trazas de contención de secciones.
No se rellenan suelo o materiales del edificio con valores de un ejemplo.

![Alineación aprobada](imagenes/alineacion_aprobada_juliaca_2026_11_03.png)

## Contraste y resultados

La consulta nativa de ETABS 22 se realiza sobre copia, sin análisis ni guardado del
original. La ruta actual es
`D:/Practicas ING AYALA/juliaca/MOD 01 1908 V1 PLACA 1a.EDB`.
SHA-256: `05c418c25d6486e08b8f7650cefd2b52ce3374146d1c8433b8d3e386c7356fe0`.
El original conserva ese hash. El DWG conserva el hash documentado en la revisión CAD.

Las diecinueve columnas consultadas conservan sus coordenadas y secciones respecto de
la lectura del 01-11. `GetInsertionPoint` devuelve punto cardinal 10 y desplazamientos
nulos en ambos extremos; esos desplazamientos no explican las diferencias observadas.
La grilla G1 mantiene origen (0,0), giro 0°, ejes A–F y 1–10. Esta comprobación de
geometría no actualiza ni certifica resultados de análisis estructural.

Las referencias candidatas de C16 y C15 quedan separadas de sus centros CAD aproximadamente
0,206 m y 0,523 m. La distancia candidata C15–C16 es 3,278933 m en CAD frente a 3,600000 m
en ETABS. **Son correspondencias inferidas**, no demostración de que los archivos sean
revisiones incompatibles. Quedan pendientes por instrucción del proyectista.
La figura de prueba original se conserva con su aviso histórico:
[superposición de prueba](imagenes/superposicion_prueba_juliaca_2026_11_03.png).

Se utiliza el lector y los predicados geométricos existentes:

- Las **29 secciones representables** quedan dentro del contorno de trabajo: 17 columnas
  rectangulares y 12 placas. Esto no verifica las huellas de futuras cimentaciones.
- Hay **13 pares de secciones superpuestas**: C3/P1C, C4/P1E, C5/P1D, C18/P8,
  C19/P6A, C20/P6A, C21/P4, C22/P4, P1A/P1B, P1A/P1C, P1A/P1D, P1A/P1E y P6A/P6B.
  Son encuentros del modelo estructural; no se convierten en grupos de cimentación.
- C2 y C6 tienen sección en L; P3 no cumple la forma de placa soportada por el lector.
  Se informan sin inventar un rectángulo sustituto. No se diseña su cimentación.

Cada contención de sección deja `CalculationTraceEntry`, ámbito `proyecto`, ecuación,
sustitución, resultado, unidad, estado, hipótesis y referencia a la decisión. Un PASS de
esta comprobación solo afirma contención geométrica de esa sección bajo la alineación
aprobada. No representa conformidad de una cimentación.

La transformación inversa se reconstruye para los once vértices. La suma independiente de
triángulos y las longitudes conservan el área gráfica 1194,946719454257 m² y el perímetro
170,973958349771 m, contrastados antes con AutoCAD 2027. No son magnitudes registrales.
Las 24 pruebas existentes de geometría y verificación de elementos pasan. Se validan
las 29 entradas de traza, con claves únicas e hipótesis, y el hash del EDB original.

## Pendientes que se conservan

La revisión de discrepancias CAD–ETABS se aplaza. La cimentación conjunta de placas y
columnas de borde continúa pendiente. El proyecto v2 rechaza elementos superpuestos:
no se elimina ese control ni se importan silenciosamente todos los elementos. Antes del
diseño real hacen falta datos declarados de suelo, materiales y decisiones del proyectista.
La lectura CAD general y la incorporación de esta evidencia a una vista de importación
del programa siguen pendientes; este trabajo no amplía las herramientas del agente.
