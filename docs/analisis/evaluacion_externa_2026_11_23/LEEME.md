# Datos de la evaluación con documentos externos (2026-11-23)

Apoyo de `docs/evaluacion_documentos_externos_2026_11_23.md`. Nada de esto forma parte del programa.

- `tablazo_*.txt`: texto extraído (pdftotext -raw) de las págs. 138-181 del expediente de Tablazo Norte.
- `parse_tablazo.py` → `tablazo.json`: datos y resultados del expediente por eje.
- `run_tablazo.py`, `run_tablazo_combinada.py`, `resumen_tablazo.py` → `tablazo_resumen.json`,
  `tablazo_combinada_resultados.json`: el motor por la API.
- `run_aisladas.py` → `aisladas_resultados.json`: Pachitea Z-1 a Z-3 y Aguilar P1.

Los scripts usan rutas del directorio temporal de la sesión en que se corrieron; para repetirlos, ajústenlas.
Valores del motor en SI (kN, kN·m, kPa); los del expediente, en t, t·m y kg/cm².
