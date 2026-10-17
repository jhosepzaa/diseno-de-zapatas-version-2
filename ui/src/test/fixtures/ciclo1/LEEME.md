# Contrato de productividad v1 (ciclo 1) — capturas de Codex

Copiadas de `codex/tarea` @ `19d788b`, `docs/contratos/ciclo1/` (lectura con `git show`; no
se tocó el worktree de Codex). Única transformación: finales de línea CRLF → LF, como el resto
del repositorio; el JSON es idéntico al original (comprobado al copiar). Las generó
`docs/contratos/ciclo1/generar_ejemplos.py` contra Uvicorn real; `procedencia.json` da el
commit ejecutado (`aa1c39d`). No son baselines de ingeniería: son ejemplos del contrato
HTTP para probar el cliente de la interfaz. Si el contrato cambia, se vuelven a copiar.
