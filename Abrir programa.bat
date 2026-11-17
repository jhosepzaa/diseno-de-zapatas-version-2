@echo off
rem Abre el programa de diseno de cimentaciones.
rem Arranca el servidor (API + interfaz compilada) y abre el navegador.
rem Si el codigo de la interfaz (ui\src) es mas nuevo que la compilacion, la recompila antes (unos segundos).
rem Para cerrarlo: cierre esta ventana o pulse Ctrl+C en ella.
chcp 65001 >nul
cd /d "%~dp0"
set "RECOMPILAR=0"
if not exist "ui\dist\index.html" (
  set "RECOMPILAR=1"
) else (
  powershell -NoProfile -Command "$d=(Get-Item 'ui\dist\index.html').LastWriteTime; if (Get-ChildItem 'ui\src','ui\index.html' -Recurse -File | Where-Object { $_.LastWriteTime -gt $d } | Select-Object -First 1) { exit 1 } else { exit 0 }"
  if errorlevel 1 set "RECOMPILAR=1"
)
if "%RECOMPILAR%"=="1" (
  echo La interfaz cambio desde la ultima compilacion: compilando...
  pushd ui
  set "NODE_OPTIONS=--max-old-space-size=4096"
  call npm run build
  popd
  if not exist "ui\dist\index.html" (
    echo No se pudo compilar la interfaz. Revise que Node.js este instalado y ejecute en ui: npm install
    pause
    exit /b 1
  )
)
echo Iniciando el servidor en http://localhost:8000 ...
start "" /b cmd /c "timeout /t 3 >nul & start http://localhost:8000"
py -3 -m uvicorn api.server:app --port 8000
pause
