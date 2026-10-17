# Nota H1 — cuantía mínima de E.060 §9.7.2 con fy = 4200 kgf/cm²

Fecha: 2026-10-14. Autor: Claude Code, rama `claude/tarea`. **Nota técnica, sin cambios en
el motor.** El criterio vigente se conserva: el usuario decidió el 2026-09-29 «Tomalo como
la conversion exacta».

## 1. El hecho

| Entrada | Conversión exacta (G = 9,80665 m/s²) | ¿< 420 MPa? | ρ mínima que aplica el motor |
|---|---|---|---|
| 420 MPa | 420,0000 MPa | no | 0,0018 |
| 4200 kgf/cm² | 4200 × 0,0980665 = **411,8793 MPa** | **sí** | **0,0020** |
| 60 ksi (ASTM A615 Gr 60) | 60 000 × 0,00689476 = **413,6854 MPa** | **sí** | **0,0020** |

1 kgf/cm² = 9,80665 N / 100 mm² = 0,0980665 MPa. El factor sale de la tabla única
`engine/units/unit_registry.py` (`G = 9.80665`, `"kgf/cm²": G * 10.0` kPa), como exige
CLAUDE.md §9 bis: el valor físico del dato no cambia con la unidad.

## 2. Fundamento normativo (literal)

E.060 §9.7.2 (extracto `docs/normativa/texto/e.060-concreto-armado-sencico.txt`, línea 3132):
la armadura debe dar relaciones mínimas «a área de la sección total de concreto»:

- «Barras corrugadas con fy < 420 MPa» → 0,0020;
- barras corrugadas o malla con fy de 420 MPa o más → 0,0018.

**Sobre el signo de la segunda línea:** el extracto de texto lo pierde («con fy  420 MPa»).
En el PDF (`docs/normativa/fuentes/e.060-concreto-armado-sencico.pdf`, página 61) el
carácter es U+F0B3, que es «≥» en la fuente Symbol. Codex lo confirmó visualmente en la
misma página (`D:/zapata-codex/docs/h1_unidades_y_cuantia_minima.md`). Ambas
comprobaciones coinciden.

Ruta con que el motor llega a §9.7.2 en zapatas: `E060ConcreteCode.rho_min_temperature`
(`engine/codes/peru/e060_concrete.py`), comentario del propio método: «E.060 §10.5.1
excluye zapatas del As_min por Mcr; §10.6 remite a §9.7». Lo usan la aislada
(`depth_solver.py:689`), la combinada (`combined_solver.py:681`) y la flexión
(`flexure.py:289`). El umbral es `fy_MPa >= 420.0`, sin tolerancia.

## 3. Unidades del resultado

`As_min = ρ · b · h`, con `h` el espesor total (sección total de concreto), en cm² por la
regla de CLAUDE.md §9 bis (el área de acero no se convierte).

## 4. Efecto medido

Ejercicio E1 (Wight 15-2, `docs/practica/e1_aislada_wight_15_2.py`): 49,80 cm² con
fy = 420 MPa frente a **55,33 cm² con 4200 kgf/cm²**: +11,1 %, exactamente el cociente
0,0020 / 0,0018. El efecto solo aparece donde el acero mínimo gobierna sobre el de flexión.

Va del lado **seguro**: más acero, nunca menos.

## 5. Por qué se señaló y qué queda abierto

El acero peruano corriente se designa por su grado: «4200 kg/cm²» y «420 MPa» nombran en la
práctica el mismo material (el grado 60 de las barras corrugadas). Con la conversión
exacta, el proyectista que escribe la designación habitual recibe la cuantía del grado
inferior. La pregunta de fondo es si el umbral de §9.7.2 se refiere a un **número** o a un
**grado**. La norma da el número; la relación con el grado es interpretación.

**Decisión vigente:** conversión exacta, umbral numérico. No se cambia.

Alternativas que quedan documentadas por si el usuario quiere revisarla (ninguna se
implementa):

| Opción | Qué haría | Efecto |
|---|---|---|
| A — vigente | umbral numérico sobre la conversión exacta | 4200 kgf/cm² → 0,0020 |
| B | aviso INFO en la traza cuando fy cae entre 410 y 420 MPa, explicando la consecuencia | sin cambio numérico; solo trazabilidad (aditivo) |
| C | declarar el **grado** del acero como dato y derivar de él el umbral | cambio de contrato y de resultados |

La opción B no cambia ningún número ni estado; aun así, añadir una entrada de traza toca la
estructura congelada (`OPTIONAL_WHEN_NONE_FIELDS`) y se trataría como cambio de contrato
con su diff.

## 6. Qué se hizo y qué no

- No se modificó el motor, la UI ni ningún baseline.
- No se tocó `docs/practica/README.md` (lo tiene modificado Codex). Esta nota sustituye a su
  sección H1 como documento de referencia desde mi rama.
