# H1 — Valor de fy y cuantía mínima: comportamiento conservado

2026-10-13. No se modifica cálculo, conversión, vocabulario ni baseline.

Se confirmó visualmente §9.7.2 en la página 61 de la E.060 local adoptada:
la tabla distingue fy menor que 420 MPa y fy mayor o igual que 420 MPa, con
cuantías 0,0020 y 0,0018 respectivamente para los aceros indicados.
El motor compara literalmente el valor físico convertido a MPa.

`4200 kgf/cm²` es 411,8793 MPa con el registro actual del motor; el dato numérico
no es 420 MPa. Cambiar de unidades conserva ese valor físico y no declara un
grado distinto de acero. La comparación literal activa 0,0020. El incremento
relativo respecto de 0,0018 es 11,11 % cuando el acero mínimo gobierna.

Para este entregable se conserva ese comportamiento existente y se documenta
para el flujo de entrada/materiales. La UI debe mostrar la unidad y el valor
declarado, y la memoria/traza su conversión; no introducir aproximaciones de
unidades ni corregir fy en silencio.

H1 sigue abierto como interpretación de grado frente a valor numérico. Si se pide
otra lectura, preparar contrato de grado declarado o una equivalencia justificada
con fuentes admitidas; aprobación de interpretación, diff de casos y aprobación
de freeze antes de implementarla. Mantener la comparación actual no cierra H1
ni requiere elegir automáticamente una de esas alternativas.
