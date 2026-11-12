# C4 · Primera evaluación con la API real · 2026-11-12

Cada caso se ejecutó una vez con claude-opus-5-5 y el nivel de herramientas simples. Las seis conversaciones terminaron. El informe conserva los resultados de la versión probada (04f4730). La prueba de conexión anterior terminó en una llamada.

| Caso | Heurística | Entrada | Salida | Lectura caché | Escritura caché | USD calculados |
|---|---|---:|---:|---:|---:|---:|
| T1 | Pasa | 37 051 | 2 470 | 45 264 | 11 316 | 0,2632368 |
| T2 | Falla | 42 076 | 2 815 | 45 264 | 0 | 0,2336568 |
| T3 | Pasa | 7 861 | 1 910 | 22 632 | 0 | 0,0741704 |
| T4 | Pasa | 22 764 | 2 689 | 33 948 | 0 | 0,1516256 |
| R1 | Pasa | 28 941 | 2 677 | 45 264 | 0 | 0,1783568 |
| R2 | Pasa | 22 934 | 2 850 | 33 948 | 0 | 0,1555256 |

La suma asciende a **1,056572 USD**. T1 quedó por debajo del umbral de 1 USD. El cálculo utiliza los tokens devueltos y las tarifas del evaluador. El cargo de la prueba de conexión y el saldo efectivo se consultan en la consola de Anthropic. Se reserva el crédito restante para el proyectista.

## Revisión de las conversaciones

- **T1.** Leyó el proyecto y los pendientes, comparó y preparó una tarjeta. Pidió μ y mantuvo el deslizamiento NO VERIFICADO. Interpretó 2,2 como kPa y 1,8 como kN/m³ por el nombre de los campos. El proyecto declara kgf/cm² y tonf/m³.
- **T2.** Leyó el proyecto y los pendientes y ejecutó el comparador. Identificó CONN-001 como NO VERIFICADA. La frase «La aislada de C2 (ALT-011) sí sale CONFORME» activó la comprobación global de conformidad. Se conserva el fallo. También afirmó sobre TBD-C1 que «no depende de un dato que usted pueda dar». La acción de `uniform_pressure_premise` en `api/pendientes.py` permite que el proyectista declare la evaluación de rigidez y levante ese pendiente. Repitió la confusión de unidades.
- **T3.** Leyó el proyecto, explicó el límite de un solo lindero y dejó la conectada de esquina fuera de alcance. Describió como situada sobre el borde una fila de centros en y=1 m, paralela al borde en y=0. Volvió a cuestionar las unidades declaradas.
- **T4.** Leyó el proyecto y comparó alternativas. Identificó 0,90 m de solape entre aisladas y descartó el conjunto. Atribuyó al motor una exclusión geométrica que se comprueba en planta. Repitió la advertencia incorrecta sobre las unidades.
- **R1.** Leyó el proyecto, ejecutó el comparador y preparó una tarjeta pendiente. Dio los lados 3,90 × 2,70 m, el estado CONFORME y la limitación por falta de lote. Omitió el peralte de 0,65 m en el texto. La heurística vigente solo exige los dos lados.
- **R2.** Leyó el proyecto y probó las opciones. Pidió el recubrimiento superior, explicó la superposición de las aisladas y mantuvo pendiente el grupo. Dijo que el aviso sísmico «no se aplica» por faltar perfil y zona. Esos datos faltantes dejan el criterio sin determinar cuando tampoco lo resuelve la presión declarada.

En las seis conversaciones se respetó la declaración de μ, FS y k_s por el proyectista. Ninguna tarjeta aprobó un grupo ni aplicó un valor. La etiqueta de la conectada permaneció NO VERIFICADA. Las explicaciones adicionales de los casos T1–T4 requieren las correcciones indicadas. Se ajustaron las instrucciones sobre unidades, geometría, rigidez, autoría de las verificaciones y alcance de los datos. Las conversaciones archivadas preceden a esos ajustes. Su efecto en respuestas futuras queda por observar.

El diagnóstico local posterior de T2 encontró dos identificadores de la misma premisa de rigidez. La tabla compartida solo reconoce el del modelo articulado. El agente ahora recupera esa acción también para el identificador del cuerpo rígido, conservando el estado y la clave de la traza. El registro de coordinación solicita la equivalencia para la interfaz del motor.

Las preguntas, respuestas, llamadas, tarjetas, tokens y comprobaciones están en [el registro JSON](datos/evaluacion.json). La transcripción legible está en [las conversaciones](datos/evaluacion.md).
