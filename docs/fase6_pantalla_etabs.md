# Fase 6 · Pantalla de ETABS en la pestaña 02 · 2026-10-31

Plan: `docs/plan_integracion_interfaz_cima.md` §5, fase 6. El lector es de la sesión de planta
(C1, `docs/c1_lector_etabs.md`); esta fase es su pantalla. Decisiones que aplica: DI-3 (las
placas se dibujan y no se diseñan), DI-9 (la correspondencia la declara el proyectista), DI-10
(signos) y DI-12 (nada se escribe sin la aceptación del proyectista).

Tipo de tarea: **implementación de interfaz**. No cambia el motor, ni la conversión de signos,
ni la asignación: todo eso es de `etabs/` y de `api/planta_etabs.py`.

## 1. Qué hace

Botón **«Extraer de ETABS 22»** en el panel de la pestaña 02. Abre, en el mismo panel:

1. **Modelo de ETABS 22.** La ruta del `.EDB` en esta máquina y «Leer modelo»
   (`POST /api/planta/etabs/leer`). Se lee una copia y tarda de 1 a 4 minutos. Al terminar dice
   cuántos apoyos y casos leyó. La ruta se recuerda en el navegador.
2. **Columnas y placas del modelo** (`/elementos/propuesta`). La lista de lo que propone la
   planta:
   - con una casilla por elemento;
   - los que **se superponen** vienen sin marcar, con el aviso «se superpone con…»;
   - los que ya existen en el proyecto, deshabilitados;
   - los **no importados** (columnas en L, piers de forma no soportada), con su motivo.

   «Importar N elementos» llama a `/elementos/aplicar`.
3. **Casos de ETABS de cada carga.** CM, CV, SX y SY parten de la propuesta del programa, con su
   motivo. El proyectista quita o añade casos; la lista no ofrece los modales.
4. **Vista previa** (`/vista-previa`): por elemento, «nuevo», «actualiza», «sin apoyo» o «no
   asignable» con su motivo, y la P de cada caso en la unidad del proyecto. Una casilla por
   elemento.
5. **«Aplicar cargas a N elementos»** (`/aplicar`). Las cargas quedan con `origen: "etabs"` y
   la procedencia (versión, archivo, casos y apoyos).

**Una carga de ETABS que se edita a mano pasa a ser manual** (`conCarga`): ya no es la que
leyó ETABS.

## 2. El archivo v2 y los materiales

Las rutas de la planta reciben el proyecto v2, que exige lote, suelo y **materiales**:
- el borrador tiene ahora `materiales` (f'c y fy), **sin valor por defecto**, editables en la
  pestaña 01 › Suelo › «Materiales del proyecto»;
- `proyectoV2(borrador)` arma el archivo solo si están todos los datos; si no,
  `faltantesProyecto` dice qué falta y los botones lo muestran. La pantalla no completa datos.

## 3. Tabla de pendientes en la API

Pedido de la sesión de planta (la herramienta `leer_pendientes` del agente). La tabla «qué dato
resuelve cada NO VERIFICADO» pasó de `ui/src/lib/pendientes.ts` a **`api/pendientes.py`**, con
la ruta `POST /api/pendientes`:
- la usan la pantalla (`PendientesNoVerificado`) y el agente;
- mismos textos y mismas reglas;
- sus pruebas pasaron a `tests/test_api_pendientes.py`, con una más que compara la función y la
  ruta.

## 4. Pruebas

| Suite | Qué cubre |
|---|---|
| `ui/e2e/etabs.e2e.ts` | El flujo completo con la lectura real del modelo PLACA 1a. Solo la lectura se sustituye, porque abrir ETABS en una prueba no es posible; el resto son rutas reales. Comprueba: 29 elementos propuestos, C3 sin marcar por superponerse con P1C, 3 no importados, la correspondencia de C1, la vista previa y la aplicación |
| `ui/src/lib/proyectoPlanta.test.ts` | Sin datos no se arma el v2; con ellos sale tal cual; la carga editada pasa a manual |
| `tests/test_api_pendientes.py` | La tabla de pendientes, la función y la ruta |
| Vitest | 159/159; tipos, linter y build sin errores |

## 5. Pendiente

- Probarlo con ETABS abierto de verdad, con el modelo del proyectista: la lectura real la probó
  la sesión de planta (`tests/etabs/test_lector_api22_real.py`, con `ETABS22_MODELO`).
- La columna embebida en el extremo de un muro: cómo cimentarla está por decidir (C1 §8).
