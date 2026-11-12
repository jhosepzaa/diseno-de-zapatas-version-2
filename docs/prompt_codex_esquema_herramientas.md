# Encargo a la sesión de planta: esquema de herramientas admitido por la API · 2026-11-12

De: sesión principal (`main`, `cf85e59`). Para: sesión de planta (`claude/agente`, `125cbce`).
Lo transmite el proyectista. Responde a «Conexión real: tres rechazos de esquema» (`7d1b67f`).

## Lectura del diagnóstico

Los tres rechazos son del compilador de `strict: true`, no de la clave, la cuenta, el modelo, el
esfuerzo ni la beta de respaldo. Medido por la sesión principal sobre `agente.bucle.definiciones()`
en `125cbce`: 8 herramientas, 25 `anyOf` en total; `proponer` sola tiene 13, `leer_etabs` 5 y
`leer_proyecto` 4, con 10 `$defs`. El límite observado es de 16 uniones.

La propuesta del registro (envolver las variantes de `proponer` en una propiedad interna) sigue
dentro de `strict` y vuelve a depender de un compilador que solo se puede probar con una llamada
real. No se recomienda seguir por ahí.

## Criterio

`strict: true` es una comodidad del transporte: hace que el modelo no pueda emitir una entrada
fuera del esquema. **No es la barrera de seguridad.** La barrera es la que ya existe y no cambia:

- `Sesion.ejecutar` valida TODA entrada con su modelo Pydantic y devuelve el error al modelo;
- `ruta_prohibida_al_agente` se comprueba al proponer y al aplicar;
- ninguna herramienta escribe en el proyecto: lo hace el proyectista al aceptar la tarjeta.

Por tanto, una herramienta sin `strict` no cambia ningún resultado de ingeniería ni ningún
permiso: como mucho, el modelo recibe un `tool_result` de error y corrige su entrada.

## Qué hacer

**E1. Estrictez por herramienta, configurable.** `AGENTE_ESTRICTO` = `todas` | `simples` |
`ninguna`.
- `simples`: `strict` solo en las herramientas cuyo esquema cabe con holgura en los límites
  documentados (hoy: `listar_candidatas`, `comparar_alternativas`, `disenar_planta`,
  `leer_pendientes`, `explicar_rechazo`). El resto va sin `strict`.
- Una herramienta sin `strict` envía el esquema ORIGINAL de `planta/herramientas.py`, con sus
  mínimos, máximos y longitudes: al modelo le informa más y Pydantic lo valida igual.
- Comprobar ANTES de cualquier llamada real, con una prueba local, los límites documentados
  sobre el conjunto estricto: uniones, parámetros opcionales, y ningún `anyOf`/`oneOf`/`allOf`
  en la raíz. Citar la página oficial y la fecha.

**E2. La prueba de conexión baja sola de escalón.** En UNA ejecución de
`py -3 -m agente.prueba_conexion`: probar el nivel configurado; si la API rechaza por esquema,
bajar al siguiente (`todas` → `simples` → `ninguna`) y repetir. Como máximo tres llamadas, una
por nivel. Informa qué nivel aceptó la API y qué mensaje dio en los rechazados. Un rechazo que
no sea de esquema (saldo, permiso, modelo, otro parámetro) detiene la escalera y se informa.

**E3. Valor por defecto.** El nivel más alto que la API haya aceptado en E2 queda como valor por
defecto de `AGENTE_ESTRICTO`, anotado en `docs/c3_agente_de_proyecto.md` §7 como OBSERVADO, con
la fecha. No se deja un valor por defecto que no se haya visto funcionar.

**E4. Pruebas con cliente simulado, antes de la llamada real:**
- las tres configuraciones construyen peticiones válidas y el bucle funciona igual;
- una entrada fuera de esquema en una herramienta sin `strict` produce `tool_result` de error y
  no ejecuta nada;
- una ruta prohibida sigue rechazada al proponer y al aplicar, en los tres niveles;
- mutación deliberada: quitar la validación Pydantic debe romper una prueba.

**E5. Documento.** Corregir en `docs/c3_agente_de_proyecto.md` la afirmación de que todas las
herramientas van con `strict`, y dejar escrito el criterio de arriba. El parche
`strict_intento3_no_aceptado_2026_11_12.patch` sigue sin integrarse.

## Autorización y topes

Al transmitir este encargo, el proyectista autoriza **una ejecución de la prueba de conexión con
la escalera de E2: como máximo tres llamadas más**. Si las tres fallan, parada y diagnóstico.

Si la conexión pasa, siguen vigentes sin cambios los pasos 2 (C4, primero T1 sola, tope de 5 USD
de costo calculado) y 3 (parte B) de `docs/prompt_codex_primera_prueba_real_y_parte_b.md`, con
todas sus reglas: la clave no se lee ni se imprime, sin tocar `engine/`, contratos existentes de
`api/` ni `tests/freeze/`, sin push, y aviso en el registro antes de una batería pesada.
