# Integración conjunta 2026-10-16 — evidencia en preparación

Las ejecuciones `*_premerge.*` pertenecen al candidato Codex previo a incorporar Claude; **no son validación del conjunto posterior al merge**.

- Python previo: 2502 correctas, 2 omisiones, 0 fallos, 317,80 s. Las omisiones son las regeneraciones deliberadamente deshabilitadas de freeze.
- UI previa: 54 correctas, 11 archivos, 14,97 s.
- El primer intento E2E se interrumpió después de encontrar un 404 de favicon en consola. La reproducción de ese caso confirmó que las verificaciones, memoria, desfase y anchura móvil se ejecutaban; se añadió un favicon embebido. No se informa esa pasada como correcta ni completa.
- Tipos, build y lint se ejecutaron durante preparación; la evidencia final se capturará de nuevo sobre el conjunto integrado.

`origen_claude.json` identifica commits y copia revisada de los nueve archivos pendientes (seis de presentación/documentación consultados al usuario, más tres pruebas necesarias para su validación). El usuario autorizó incorporar copia revisada y conservar intacto el worktree de Claude. `claude_pendiente.diff` conserva los cambios de archivos registrados al capturar; los dos archivos nuevos se incorporan por bytes desde la copia verificada y su hash consta en el manifiesto. La captura no descarta ni registra cambios en la rama de Claude.

El contrato propio del nuevo consumidor está en `docs/contrato_consumidor_detalle_codex_2026_10_16.md`. La aceptación y las referencias de ingeniería no se modifican.
