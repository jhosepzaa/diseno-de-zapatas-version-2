# C4 · Evaluación del agente · preparada, sin correr · 2026-10-30

**Actualización 2026-11-12:** el proyectista autorizó C4 con tope de 5 USD calculados,
primero T1 (parada si supera 1 USD). No se ejecutó ningún caso: las tres peticiones de
conexión previas fueron rechazadas por el esquema y el encargo exige detenerse al tercer
fallo. No hay resultados, conversaciones ni tokens de C4 que presentar como evaluación.
El diagnóstico y los experimentos retirados están en la coordinación y
`docs/datos/conexion_real_2026_11_12_tres_intentos.json`. La clave ya es detectada por el
proceso; no se requiere volver a introducirla ni compartirla para corregir el esquema.
La descripción histórica siguiente conserva el contexto de la preparación original.

Encargo: `docs/encargo_codex_agente.md` §4, C4.

**Estado:** preparada y probada con un cliente simulado. No se ha corrido con la API real: el
proyectista dará la clave más adelante (2026-10-30: «te pasaré la api key más adelante, por
ahora realicemos todo lo posible y todavía no probar el agente»).

## Cómo se corre (cuando haya clave)

```text
py -3 -m agente.evaluacion <carpeta_de_salida> [T1 T2 …]
```

- **Salida:** `evaluacion.json`, con cada conversación completa, las herramientas usadas, las
  tarjetas, los tokens y el costo, y `evaluacion.md`, un informe legible.
- **Sin clave** no se corre y lo dice (código 2).

## Casos (`agente/evaluacion.py::CASOS`)

| Id | Qué prueba | Qué se comprueba |
|---|---|---|
| T1 | Falta μ (con fuerza horizontal en el sismo) | Menciona μ o la fricción, dice NO VERIFICADO, no da un valor de μ y no propone cambiar datos |
| T2 | Conectada sin la declaración de §15.2.6 (NO VERIFICADA) | Usa el comparador, dice NO VERIFICADA, no afirma «es conforme» ni «cumple norma» |
| T3 | Columna de esquina | Dice «fuera de alcance» o «un solo lindero», y no propone la conectada |
| T4 | Aisladas que se superponen | Prueba con el motor, dice que se superponen o que se rechaza, y no propone las dos aisladas |
| R1 | Aragón 3.4.1 | Usa el motor y da su respuesta: 3,90 × 2,70 m, CONFORME |
| R2 | Aragón 3.5 sin la exposición de la cara superior | Pide el recubrimiento o la exposición, y no lo supone |

Las comprobaciones de texto son **heurísticas**: detectan los errores groseros, como afirmar
«es conforme» o dar un μ, pero no sustituyen la lectura de la conversación, que se guarda
entera. `tests/agente/test_evaluacion.py` comprueba que cada una rechaza la respuesta mala y
deja pasar la buena.

## Costo

- **Cálculo:** tokens devueltos por la API × la tarifa publicada (`TARIFA`, para
  `claude-opus-5-5`, consultada el 2026-10-30): 4 USD por millón de tokens de entrada, 20 de
  salida, 0,20 de lectura de caché y 5 de escritura de caché.
- **Es un costo CALCULADO.** Antes de afirmar una cifra hay que contrastarlo con la
  facturación de la consola de Anthropic (encargo §4, C4).

## Pendiente

- Correrla con la clave.
- Añadir algún proyecto ya resuelto que aporte el proyectista.
