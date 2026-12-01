# Manual de instalación

Este manual explica cómo instalar y poner en marcha el programa en un equipo con Windows.
Todos los comandos son para **PowerShell** y se pueden copiar y pegar tal cual. Cada requisito
y cada comando proviene de los archivos del repositorio (`README.md`, `requirements.txt`,
`pyproject.toml`, `Abrir programa.bat`, `ui/package.json`, `api/`, `etabs/`, `agente/`).

## 1. Qué es

Programa para diseñar, verificar y optimizar **zapatas aisladas, zapatas combinadas y
cimentaciones conectadas con viga**, además de la **viga de conexión** por separado, según el
Reglamento Nacional de Edificaciones del Perú (E.050, E.060, E.030, E.020). Se compone de un
motor de cálculo en Python (`engine/`), una API (`api/`, FastAPI) y una interfaz web
(`ui/`, React + TypeScript). Corre por completo en su propio equipo: un servidor local hace
los cálculos y entrega la interfaz al navegador.

## 2. Requisitos previos

| Componente | Versión | Para qué se usa |
|---|---|---|
| Windows | El repositorio se desarrolla y valida en Windows (el lanzador `.bat` y la documentación son de Windows). No se declara una versión mínima | Sistema operativo |
| Python | **3.11 o superior** (`requires-python = ">=3.11"`); validado con **3.14.6** | Motor, API y pruebas. Debe estar disponible el lanzador `py` (`py -3`), que es el que usan el `.bat` y la documentación |
| Node.js y npm | Node **20.19 o superior** (o 22.12 o superior). Ver nota abajo | Instalar y compilar la interfaz. El gestor de paquetes es **npm** (hay `ui/package-lock.json`) |
| Git | Cualquier versión reciente | Clonar el repositorio |
| Navegador | Edge o Chrome | Abrir la interfaz. Las pruebas de navegador usan Edge por omisión, o Chrome con `E2E_CHANNEL=chrome` |
| ETABS 22 | **Opcional** | Leer modelos de ETABS directamente por su API (ver más abajo) |
| Clave de la API de Anthropic | **Opcional** | Solo para la pestaña «04 Agente» |

Nota sobre Node.js: el repositorio no fija una versión de Node (no hay `engines` en
`ui/package.json` ni `.nvmrc`). El mínimo indicado arriba es el que exigen las dependencias
instaladas (`vite 7.3.7` declara `node: ^20.19.0 || >=22.12.0`). El `README.md` solo pide
«Node.js con npm».

### Qué habilita ETABS 22 (opcional)

Con ETABS 22 instalado, la pestaña «02 Columnas y Placas» puede **leer un modelo `.EDB`
directamente por la API de ETABS** (apoyos, casos, combinaciones y reacciones). El programa
abre una **copia** del modelo, no el original, y tarda de 1 a 4 minutos (documentado en
`api/planta_etabs.py`). Para esto se necesita:

- ETABS 22 o 23 instalado. `etabs/api22.py` busca `ETABSv1.dll` en este orden: la variable
  de entorno `ETABS_DIR`, `C:\Program Files\Computers and Structures\ETABS 22`,
  `C:\Program Files\Computers and Structures\ETABS 23` y `D:\etabs`. La carpeta debe contener
  `ETABS.exe` y `ETABSv1.dll`. Si ETABS está en otra ruta, defínala antes de arrancar:

  ```powershell
  $env:ETABS_DIR = "E:\Programas\ETABS 22"
  ```
- El paquete `pythonnet` (ya incluido en `requirements.txt`).

**Sin ETABS el programa funciona completo**: puede ingresar las columnas y las cargas a mano,
y la pestaña «01 Terreno» lee archivos F2K (SAFE 12) y Excel sin abrir ETABS
(`etabs/intercambio.py`).

### Qué habilita la clave de Anthropic (opcional)

La pestaña «04 Agente» usa un modelo de Claude a través de la API de Anthropic. Sin clave o
sin conexión el programa sigue completo en modo manual (`agente/config.py`). Si activa el
agente, salen de su equipo hacia la API de Anthropic la geometría del proyecto, las cargas,
los datos de suelo y materiales y los resultados del motor que el agente consulta; la clave se
queda en el servidor local.

### Verificar los requisitos

```powershell
py -3 --version
node --version
npm --version
git --version
```

`py -3 --version` debe mostrar 3.11 o superior. Si alguno de los comandos no se reconoce,
instale la herramienta y **abra una terminal nueva** para que se actualice el `PATH`.

## 3. Clonar el repositorio

```powershell
git clone https://github.com/jhosepzaa/diseno-de-zapatas-version-2.git
cd diseno-de-zapatas-version-2
```

La rama de trabajo es `main`. Todos los comandos siguientes se ejecutan desde la **raíz del
proyecto** (la carpeta que contiene `Abrir programa.bat`), salvo que se indique `cd ui`.

## 4. Instalación paso a paso

### 4.1. Dependencias de Python

El repositorio no exige un entorno virtual: el `README.md` y el lanzador `Abrir programa.bat`
usan el Python del sistema a través de `py -3`. Instalación estándar:

```powershell
py -3 -m pip install -r requirements.txt
```

`requirements.txt` fija las versiones con las que se validó el programa:
`pydantic==2.13.4`, `fastapi==0.141.1`, `uvicorn[standard]==0.52.3`, `pytest==9.1.1`,
`httpx2==2.10.0` (cliente HTTP de las pruebas), `pythonnet==3.2.1` (lectura de ETABS 22) y
`anthropic==2.3.0` (agente de proyecto).

**Alternativa con entorno virtual** (opcional; `.venv/` ya está en `.gitignore`):

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Si usa un entorno virtual, tenga en cuenta que `Abrir programa.bat` invoca `py -3`, no el
Python del entorno. Para usar el `.bat` instale las dependencias en el Python que resuelve
`py -3`, o ejecute el servidor a mano con `.\.venv\Scripts\python.exe -m uvicorn ...`
(sección 5.2).

### 4.2. Dependencias de la interfaz

```powershell
cd ui
npm ci
cd ..
```

`npm ci` instala exactamente lo que fija `ui/package-lock.json`.

### 4.3. Compilar la interfaz

`ui/dist/` no se versiona (está en `.gitignore`), por lo que hay que compilar la interfaz una
vez después de clonar. El `README.md` indica que la compilación necesita ampliar la memoria de
Node en esta clase de equipos: sin esa variable, Node puede abortar por memoria durante la
fase `transforming`. No es un error del código.

```powershell
cd ui
$env:NODE_OPTIONS = "--max-old-space-size=4096"
npm run build
cd ..
```

Al terminar debe existir `ui\dist\index.html`.

> `Abrir programa.bat` compila la interfaz automáticamente (con esa misma variable) si
> `ui\dist\index.html` no existe o si algo de `ui\src` es más nuevo que la compilación. Es
> decir, después de `npm ci` este paso se puede omitir y dejar que lo haga el lanzador la
> primera vez, que tardará más.

### 4.4. No hay compilación de motor

El motor es Python puro (`engine/`); no requiere compilar nada. No hay otros componentes
nativos que construir.

## 5. Cómo ejecutar el programa

El servidor local entrega la API y la interfaz ya compilada en el puerto **8000**.

### 5.1. Con el lanzador (uso normal)

Doble clic en `Abrir programa.bat`, o desde PowerShell:

```powershell
& ".\Abrir programa.bat"
```

El lanzador:

1. Recompila la interfaz si hace falta (ver 4.3).
2. Abre el navegador en <http://localhost:8000> a los 3 segundos.
3. Arranca `py -3 -m uvicorn api.server:app --port 8000`.

**No cierre la ventana negra:** esa ventana es el servidor. Para terminar, ciérrela o pulse
`Ctrl+C` dentro de ella.

### 5.2. A mano (API + interfaz compilada)

```powershell
py -3 -m uvicorn api.server:app --port 8000
```

Luego abra <http://localhost:8000>. (Con entorno virtual:
`.\.venv\Scripts\python.exe -m uvicorn api.server:app --port 8000`.)

### 5.3. Modo desarrollo (recarga automática)

Solo si va a modificar el código. Use dos terminales, ambas en la raíz del proyecto.

Terminal 1, motor y API (puerto 8000):

```powershell
py -3 -m uvicorn api.server:app --reload --port 8000
```

Terminal 2, interfaz con Vite (puerto 5173):

```powershell
cd ui
npm run dev
```

Abra <http://localhost:5173>. Vite redirige las llamadas `/api` hacia `127.0.0.1:8000`
(`ui/vite.config.ts`) y la API acepta peticiones desde `localhost:5173` y `127.0.0.1:5173`
(CORS en `api/server.py`).

### Resumen de puertos

| Puerto | Qué sirve | Cuándo |
|---|---|---|
| 8000 | API y, si existe `ui/dist`, la interfaz compilada | Siempre |
| 5173 | Interfaz en modo desarrollo (Vite) | Solo modo desarrollo |

### 5.4. Activar el agente (opcional)

La clave debe estar en el entorno del proceso del servidor. Defínala en la misma terminal
desde la que arranca el servidor (no se guarda en el proyecto ni en git):

```powershell
$env:ANTHROPIC_API_KEY = "su-clave"
py -3 -m uvicorn api.server:app --port 8000
```

Con doble clic en el `.bat` la terminal no hereda variables definidas en otra sesión; en ese
caso lance el `.bat` desde la terminal donde definió la variable, o defina la variable de
entorno de usuario de Windows y abra una ventana nueva. Variables opcionales de
`agente/config.py`: `AGENTE_MODELO` (por omisión `claude-opus-5-5`), `AGENTE_ESFUERZO`
(`low`, `medium`, `high`, `xhigh` o `max`; por omisión `high`), `AGENTE_RESPALDO` (`1` o `0`) y
`AGENTE_MAX_RONDAS` (por omisión 25).

## 6. Cómo verificar la instalación

Todas las pruebas se ejecutan desde la raíz del proyecto.

**Motor y API** (el `README.md` reporta 2555 pruebas aprobadas y 2 saltadas por diseño; la
duración no está documentada):

```powershell
py -3 -m pytest -q
```

Solo los contratos congelados (`CLAUDE.md`):

```powershell
py -3 -m pytest tests/freeze -q
```

**Interfaz** (pruebas, tipos y estilo; 91 pruebas de Vitest según el `README.md`):

```powershell
cd ui
npx vitest run
npx tsc --noEmit -p .
npx eslint .
cd ..
```

**Navegador, de extremo a extremo** (opcional; 25 pruebas según el `README.md`). Playwright
levanta la API y la interfaz si no están en marcha y usa un navegador ya instalado: Edge por
omisión, o Chrome con `E2E_CHANNEL=chrome`. No descarga navegadores propios.

```powershell
cd ui
$env:E2E_CHANNEL = "chrome"
npm run test:e2e
cd ..
```

Verificación rápida sin pruebas: con el servidor en marcha, abra <http://localhost:8000>; si
carga la interfaz, la API y la compilación están bien. La API también responde en
<http://localhost:8000/api/reference> (la usa Playwright para comprobar que el servidor
arrancó).

## 7. Primer uso

1. Arranque el programa (sección 5) y abra <http://localhost:8000>.
2. La interfaz tiene cuatro pestañas: **01 Terreno**, **02 Columnas y Placas**,
   **03 Cimentaciones** y **04 Agente**. El diseño individual de cada tipología (aislada,
   combinada, conectada, viga de conexión) está en la pestaña 03; el tipo se elige en la
   cabecera.
3. Para probar sin escribir datos, abra un proyecto de ejemplo del repositorio con la opción
   de abrir proyecto de la interfaz. Los ejemplos están en la carpeta `proyectos/`, por
   ejemplo `proyectos/Aragon-CR2-3.4.1-aislada.zapata.json`
   (zapata aislada), `proyectos/Aragon-CR2-3.5-combinada.zapata.json` (combinada) y
   `proyectos/Aragon-CR2-problema-1-conectada.zapata.json` (conectada). Los proyectos se
   guardan y se abren como archivos `.zapata.json`.
4. Los resultados traen su estado, su ecuación, su sustitución numérica y su referencia
   normativa; la **memoria de cálculo** se abre en una pestaña nueva del navegador.

Documentación para continuar: [Guía de uso](docs/guia_de_uso.html) (pantalla por pantalla) y
[Manual de usuario](docs/manual_usuario.html) (campo por campo). También hay versiones en PDF
en `docs/`.

## 8. Solución de problemas

### La página no carga o dice «no se puede acceder a este sitio»

El servidor no está encendido. Abra `Abrir programa.bat` y espere el mensaje
`Uvicorn running on http://127.0.0.1:8000`. Si cerró la ventana negra, la página puede seguir
visible pero cualquier cálculo responde con error de conexión: vuelva a abrir el programa.

### El puerto 8000 está ocupado («Address already in use»)

Ya hay otro servidor en ese puerto, normalmente una ventana anterior del programa. Cierre esa
ventana o identifique y termine el proceso:

```powershell
netstat -ano | findstr :8000
Stop-Process -Id <PID>
```

Sustituya `<PID>` por el número de la última columna. Si prefiere otro puerto, arranque a
mano con `--port 8001` y abra `http://localhost:8001`; tenga en cuenta que el modo desarrollo
y las pruebas de navegador asumen el 8000. El puerto 5173 (Vite) se libera igual:
`netstat -ano | findstr :5173`.

### `py`, `node` o `npm` no se reconocen (PATH)

La herramienta no está instalada o la terminal se abrió antes de instalarla. Instálela, cierre
y abra una terminal nueva, y compruebe con los comandos de la sección 2. `Abrir programa.bat`
depende de `py -3` y, para compilar, de `npm`; si falta Node, el propio lanzador avisa:
«No se pudo compilar la interfaz. Revise que Node.js este instalado y ejecute en ui: npm
install».

### Node se interrumpe por memoria al compilar

Síntoma: la compilación aborta durante `transforming`. Defina la variable antes de compilar:

```powershell
$env:NODE_OPTIONS = "--max-old-space-size=4096"
```

Luego repita `npm run build` dentro de `ui`.

### Se abre el servidor pero la página principal no aparece

El servidor solo entrega la interfaz si existe la carpeta `ui\dist` (`api/server.py`). Si
falta, compile la interfaz (sección 4.3). La API sigue respondiendo aunque no haya interfaz
compilada.

### La memoria de cálculo no se abre

El navegador bloqueó la ventana emergente. Permítala para `localhost:8000`.

### Las dependencias de Python no se instalan o faltan módulos

Compruebe que instaló con el mismo Python que usa para ejecutar (`py -3`). Para ver cuál es:

```powershell
py -3 -c "import sys; print(sys.executable)"
```

Reinstale con `py -3 -m pip install -r requirements.txt`. Si usa un entorno virtual, recuerde
que el `.bat` no lo usa (sección 4.1).

### ETABS: la lectura directa falla

La lectura por API (`etabs/api22.py`, `etabs/lector_api22.py`) **inicia su propia instancia
oculta de ETABS 22** y abre una copia temporal del modelo; no se conecta a una ventana de
ETABS que usted ya tenga abierta ni lo necesita. Causas posibles según el código:

- **`No existe el modelo «…»`**: la ruta del `.EDB` es incorrecta o el archivo no está en este
  equipo. Se pide una ruta local.
- **Error al cargar `ETABSv1.dll` o al iniciar ETABS**: no se encontró ETABS en ninguna de
  las rutas buscadas. Defina `ETABS_DIR` con la carpeta que contiene `ETABS.exe` y
  `ETABSv1.dll` (para dejarla fija: `setx ETABS_DIR "ruta"` y abra una terminal nueva).
- **`ETABS devolvió N en …`**: la API de ETABS rechazó una operación (por ejemplo
  `ApplicationStart`, la operación que inicia ETABS). Compruebe que ETABS 22 abre con normalidad
  desde el menú Inicio.
- **`Casos sin resultados`** o error por casos inexistentes: el modelo no tiene resultados
  para los casos pedidos o los nombres no existen en el modelo.
- **HTTP 409 al leer**: el lector se habilita solo si existe una confirmación de signos para
  esa versión (`etabs/confirmaciones/etabs22.json`, incluida en el repositorio). Si ese
  archivo falta o no coincide con la estática de referencia, la lectura no se habilita.
- **Espera larga**: la lectura tarda de 1 a 4 minutos; no la interrumpa. Los restos de
  lecturas interrumpidas se limpian solos al iniciar la siguiente (carpetas `etabs22_*` en la
  carpeta temporal del sistema, con más de 6 horas).
- **Falla `pythonnet`**: reinstale con `py -3 -m pip install pythonnet==3.2.1`. El código
  carga el runtime `coreclr` (.NET), no el de .NET Framework.

Si no puede usar ETABS, ingrese las columnas y las cargas a mano, o use el lector de F2K y
Excel de la pestaña 01, que no abre ETABS.

### El agente dice que no hay clave

La pestaña «04 Agente» responde con un error de conflicto (409) si el servidor no tiene
`ANTHROPIC_API_KEY` (o `ANTHROPIC_AUTH_TOKEN` o `ANTHROPIC_PROFILE`) en su entorno. Defina la
variable en la terminal desde la que arranca el servidor (sección 5.4) y reinicie el servidor.
El resto del programa funciona sin ella.

### Todas las alternativas salen NO VERIFICADAS

No es un problema de instalación. Suele faltar un dato (μ con fuerzas horizontales, la
composición de cargas para la estabilidad o la declaración de rigidez en la conectada); la
memoria de cálculo indica cuál. Ver la sección «Problemas frecuentes» de la
[Guía de uso](docs/guia_de_uso.html).

## Uso conjunto con PlacaIA

La app de escritorio PlacaIA (https://github.com/Rainherz/placaia) puede iniciar este programa
y mostrarlo en su pestaña **Zapatas**. Clona los dos repositorios uno al lado del otro, instala
este programa como se indica arriba y sigue la sección 4.5 de su `INSTALACION.md`
("Instalación conjunta con el programa de zapatas").
