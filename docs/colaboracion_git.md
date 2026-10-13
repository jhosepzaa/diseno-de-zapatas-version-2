# Colaboracion local con Git

El repositorio principal es `D:\Programa diseño de zapata`. Antes de trabajar,
leer `CLAUDE.md`, `AGENTS.md` y `docs/estado_proyecto.md`.

Cada agente usa su propia rama y directorio. Ejecutar estos comandos solo cuando
se decida iniciar el trabajo paralelo, desde PowerShell:

```powershell
Set-Location -LiteralPath 'D:\Programa diseño de zapata'
git status --short
git worktree add -b codex/tarea 'D:\zapata-codex' main
git worktree add -b claude/tarea 'D:\zapata-claude' main
git worktree list
```

Abrir Codex en `D:\zapata-codex` y Claude Code en `D:\zapata-claude`.
Cambiar `tarea` por el nombre de una tarea concreta y usar rutas que no existan.
No compartir una rama entre worktrees ni editar la carpeta del otro agente.
Repartir archivos y alcance antes de comenzar; las decisiones de ingenieria y
los baselines siguen sujetos a las reglas del proyecto.

En cada worktree, las dependencias instaladas no se comparten:

```powershell
Set-Location -LiteralPath 'D:\zapata-codex'
npm --prefix ui ci
py -3 -m pytest -q
$env:NODE_OPTIONS = '--max-old-space-size=4096'
npm --prefix ui run build
git status --short
```

Repetir en `D:\zapata-claude`. Python debe disponer de las dependencias indicadas
en README.md. Revisar y registrar cada cambio en la rama de su agente.

Para integrar, con el repositorio principal limpio y despues de revisar los cambios:

```powershell
Set-Location -LiteralPath 'D:\Programa diseño de zapata'
git diff main...codex/tarea
git merge --no-ff codex/tarea
# Ejecutar las verificaciones correspondientes antes de integrar la otra rama.
git diff main...claude/tarea
git merge --no-ff claude/tarea
```

Si hay conflictos, resolverlos revisando el contenido, sin aceptar automaticamente
una version. Ningun comando anterior configura remotos ni publica codigo.
