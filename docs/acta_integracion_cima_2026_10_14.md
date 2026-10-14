# Integración local de CIMA — 2026-10-14

Estado: verificación previa completada; merge y validación posterior en curso.
Autorización del usuario: integrar `claude/tarea` en `codex/tarea`, validar las
cuatro capacidades, conservar `main` y las ramas, sin publicación ni otro merge.

## Verificación previa

Se revisaron `acta_codex_primer_entregable.md`, `integracion_codex_claude_c6.md`,
`CLAUDE.md` y el estado vivo. Los resultados del 13-10 son históricos y no se
usarán como sustituto de las pruebas posteriores a este merge.

| Referencia | Hash antes de registrar el candidato |
|---|---|
| `codex/tarea` HEAD, candidato aún en archivos locales | `b39b320483903fe64b97ed0fee5ed6818dd97df3` |
| `main` | `b39b320483903fe64b97ed0fee5ed6818dd97df3` |
| `claude/tarea` HEAD | `5c7cf75a4e32656abc0cb1f9256dbc714ef07879` |
| Primer commit de UI de Claude | `f28d478c3f9a867a514d0f26b1d1c3695a4dfea4` |

Claude tiene comprometidos sus 44 archivos de interfaz/documentación; no hay
cambios locales en archivos de producto. Se encontraron dos archivos de análisis
sin registrar. El usuario autorizó expresamente conservarlos en Claude, fuera
del merge. No se modifican, eliminan, mueven ni registran desde Codex:

| Archivo en `D:\zapata-claude\docs\analisis_claude` | SHA-256 previo |
|---|---|
| `cortante_d_reconstruccion.py` | `169f1d93958290f7b26de34b023def6ac8830de029d0603bd0749fab5bb3d553` |
| `cortante_d_resultados.json` | `bcb553240005c4e90cc371f0fb3bf4398fe469ca0e511deefe06a5016ddcdebf` |

Su reconstrucción coincide con C1 en K1–K4 (640,395; 1185,024743; 592,766103;
325,395 kN). Es material auxiliar, no una nueva decisión ni cambio del motor.

## Referencias conservadas

| Archivo | SHA-256 previo al merge |
|---|---|
| `baseline.json` | `3e5b4c38b09d513ca47dabc8124bd85c921cc980c8a766879ff7e62346ecd270` |
| `baseline_connected.json` | `9ac23c21466772ac8f3988084493afd010f69f7beae518bc4d5a01d9baff9a8e` |
| `reference_pre_5a_non_beam.json` | `89f4f228d1c8fe6a0687e1292143b6d93a2613967c6e0c55f5c30b28d63fbbe7` |

C1 autoriza solo las 12 claves K1–K4. H2 tiene otra aprobación expresa de esta
conversación para 29 casos/338 claves y 49 dispensas históricas exactas. La
integración no autoriza ninguna actualización adicional. Los criterios de
aceptación, vocabulario y tolerancias no tienen diff local pendiente; la rama de
Claude no modifica `engine/`, `api/` ni `tests/` de Python.

El candidato de Codex se registró antes del merge como
`4ffb6519b6b1f8a61ff92544bb829c582801831d`, con el worktree limpio. Se ejecutó
`git merge --no-ff --no-commit claude/tarea`, contra el HEAD de Claude indicado.

No hubo conflictos textuales. Se revisaron explícitamente las combinaciones
automáticas de `estado_proyecto.md`, `AlternativeDetailView.tsx` y
`CombinedResultsView.tsx`: se conservan las filas de ambos agentes, el ratio H2
gobernante y lazy/Suspense de Claude. `project.ts`, las ayudas de `InputPanel.tsx`
y el cliente/tipos de `api.ts` conservan los cambios de Codex. El normalizador
idéntico de ambas ramas no se duplicó.

El diff de merge no toca `api/`, `engine/` ni `tests/` de Python. Los tres hashes
de referencias permanecen iguales después de combinar archivos. Se completa
este único merge local y luego se validará y adaptará el consumo de los campos
ya aprobados, sin introducir nueva ingeniería.
