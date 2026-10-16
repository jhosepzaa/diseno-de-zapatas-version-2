# Capturas reales C3/C4 · ciclo 2

Contrato propio de Codex: [DTO, semántica y rutas](../../contratos_c3_c4_codex_ciclo2.md).
[OpenAPI exacto](openapi.json). Generadas mediante FastAPI TestClient y el motor
real por `docs/analisis/c3_c4_ciclo2/reproducir.py`.

| Caso | Entrada | Contexto/resultado | Memoria |
|---|---|---|---|
| Aislada | [fuente](aislada_contexto_entrada.json), [asociada](aislada_asociada_entrada.json) | [contexto](aislada_contexto_salida.json), [resultado](aislada_asociada_salida.json) | [HTML](aislada_memoria.html) |
| Combinada | [fuente](combinada_contexto_entrada.json), [asociada](combinada_asociada_entrada.json) | [contexto](combinada_contexto_salida.json), [resultado](combinada_asociada_salida.json) | [HTML](combinada_memoria.html) |
| Conectada | [fuente](conectada_contexto_entrada.json), [asociada](conectada_asociada_entrada.json) | [contexto](conectada_contexto_salida.json), [resultado](conectada_asociada_salida.json) | [HTML](conectada_memoria.html) |
| Apoyo inexistente | [entrada](rechazo_apoyo_entrada.json) | [rechazo](rechazo_apoyo_salida.json) | verification=null |
| Etiquetas ambiguas | misma fuente combinada, ambas etiquetas C1 | [422](ambiguo_422.json) | no se sustituye elemento |
| Gancho bilateral | [entrada](gancho_bilateral_entrada.json) | [resultado](gancho_bilateral_salida.json) | [HTML](gancho_bilateral_memoria.html) |
| Viga con compresión | [entrada](viga_compresion_entrada.json) | [resultado](viga_compresion_salida.json) | [HTML](viga_compresion_memoria.html) |

Las asociaciones de los ejemplos son correctas. El estado local puede ser NO
VERIFICADO por momentos o FAIL por anclaje; eso se conserva y no implica error de
identidad. El caso bilateral sintético pasa su alcance local. La viga mantiene
pendientes de detalle. No son datos de una obra ni una certificación global.
