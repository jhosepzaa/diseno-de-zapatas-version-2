# C3 — lectura dimensional de E.060 §11.7.5(b)

2026-10-15. OPCIÓN A APROBADA por el usuario; decisión registrada al final.
Fuente designada: propuesta E.060 2019,
`docs/normativa/fuentes/e.060-concreto-armado-sencico.pdf`, página 87 completa,
contrastada visualmente.

El literal b para concreto normal monolítico/rugoso imprime `(3,3 + 0,08 f’c Ac)`
y declara 3,3 en MPa: suma una tensión y una fuerza. Los literales a y c son
`0,2 f’c Ac` y `11 Ac`. Para otras juntas el límite inequívoco es
`min(0,2 f’c Ac, 5,5 Ac)`.

- A (recomendada): autorizar la lectura dimensional
  `Vn_max = min(0,2 f’c, 3,3 + 0,08 f’c, 11) Ac`.
  Se documentará como interpretación aprobada, nunca como cita literal.
- B: mantener esa rama NO VERIFICADA hasta aclaración documental; continuar
  los otros mecanismos y las juntas cuyo límite es inequívoco.

Caso sintético f’c=42 MPa, Ac=160000 mm²: A da límites nominales de
1344, 1065,6 y 1760 kN; gobierna 1065,6 kN. Transcribir mecánicamente el
impreso daría 537,6033 con unidades incompatibles, que no es una fuerza válida.

Solo afecta al nuevo verificador aditivo C3. No modifica solvers anteriores,
aceptación, C1/H2, tolerancias ni baselines. La propuesta permaneció sin
aplicar hasta recibir la autorización expresa. Acero adicional para tracción, preparación de junta, desarrollo
a ambos lados y tope de fy se verifican por separado. No se acredita compresión
permanente sin un modelo explícito.

## Decisión recibida

El usuario aprobó expresamente la opción A en esta conversación el 2026-10-15:
`A: autorizar la lectura dimensional documentada`. Se implementa exclusivamente
para el módulo aditivo C3. La expresión utilizada es `(3,3 + 0,08 f’c) Ac`;
la traza conserva la identificación de esta interpretación autorizada.
