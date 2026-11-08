# P12 · elementos, derivación y agente · 2026-11-04

Pedido del proyectista, trasladado desde la sesión del motor: admitir la placa rectangular,
propagar barra y gancho por elemento y actualizar el conocimiento del agente. Las decisiones
P12-1 a P12-9 ya están aprobadas; P12-10 a P12-13 siguen pendientes.

## Base y reparto

La rama de planta incorpora el contrato de `fase12-placas`, commit
`17caee9ebfdc47fc6510f971fd0e93009c3e5275`. **No es una integración en main.** Se crea
antes el respaldo local `codex/respaldo-antes-p12-20261104`, en `f08c28d`.
No se escriben cambios propios en `engine/`, `api/schemas.py`, `api/mapping.py` ni
`tests/freeze/`. Su diff respecto de `17caee9` queda vacío. La aprobación del diff
congelado corresponde al proyectista y su aplicación a la sesión del motor.

## Contratos implementados

- `Elemento.vertical_bar`: designación del catálogo o `None`.
- `Elemento.vertical_bar_hooked`: `True`, `False` o `None`. `False` es una declaración
  explícita de barra sin gancho; `None` significa que el proyectista no respondió.
- La validación reutiliza `SupportedElementInput`, incluida la comprobación de catálogo.
  Una designación inválida se rechaza con 422; no se introduce una lista paralela de barras.
- La placa rectangular deja de estar fuera de alcance. La placa en L sigue bloqueada,
  sin sustituirla por un rectángulo ni habilitar P12-10 a P12-13.

`columnas_en_ejes` conserva rótulo y declaraciones. `_seccion` las escribe en
`column` (aislada), cada `columns[i]` (combinada) y `exterior`/`interior` (conectada):
`element_type` es `PLACA` o `COLUMNA`, con `vertical_bar` y `vertical_bar_hooked` del
elemento. No se heredan barras de una plantilla cuando al elemento le falta el dato.
La petición guardada debe casar con sus elementos, igual que sección y cargas.

Se conservan los campos en archivo v2, migración v1 y reescritura de unidades. La
designación de una barra es un dato de catálogo, no una longitud de presentación que se
convierta. No hay factores nuevos ni campos numéricos nuevos propios.
La migración conserva la petición v1 literal para exportarla sin pérdida.

ETABS sigue leyendo y trasladando las cargas igual. Sus notas distinguen ahora placa
rectangular admitida y placa en L fuera de alcance. ETABS no completa barra ni gancho.

## Agente

Se añaden cinco fichas decididas, con procedencia, a `agente/conocimiento.py`:

| Decisión | Lo que debe explicar |
|---|---|
| P12-1 | Placa rectangular como columna alargada; L/T/Y e irregulares, núcleos y conjuntos placa-columnas de borde siguen pendientes/fuera de alcance. |
| P12-4 | FS sísmico opcional, declarado por el proyectista; el agente no propone ni escribe su valor. |
| P12-5 | Sin barra o declaración del gancho, anclaje NO VERIFICADO, sin TBD. Declarar datos no demuestra conformidad: verifica el motor. |
| P12-6 | Despegue sísmico puede dejar `uplift_top_steel` NO VERIFICADO con TBD-C16; no lo cierra la declaración de anclaje. |
| P12-9 | Resultante factorizada fuera de la huella o Pu no positiva: `design_field` FAIL; no presentar la geometría como solución. |

Las instrucciones dejan de excluir todas las placas y prohíben elegir barra/gancho.
Los permisos bloquean esas rutas tanto en elementos como en peticiones y plantillas;
también bloquean el suelo de plantillas, para no eludir la prohibición de proponer FS.
Las fichas no modifican datos ni estados. No se llama a Anthropic ni se entrena un modelo.

## Validación

Suite de planta, agente, ETABS, auditoría de unidades y pruebas de fase 12 del motor:
**312 aprobadas, 1 omitida**. Se actualizan cuatro expectativas propias de CONFORME a
NO VERIFICADA por P12-5 y la antigua exclusión de placa rectangular. Una prueba nueva
comprueba expresamente que la causa es `anchorage`, sin `open_tbd`.

Reconstrucción del contrato: C2 es placa de 0,30 × 0,60 con barra 3/4" y gancho declarado;
C1 conserva 5/8" sin gancho; C3 no declara esos datos. En cada tipología, el esperado es
esa misma declaración por miembro, sin consultar el resultado del motor para construirlo.
Se comprueban además `None` frente a `False`, catálogo inválido/422, migración de las tres
tipologías, JSON de ida y vuelta, unidades y placa en L bloqueada.

Tres mutaciones en memoria detectadas: enviar siempre COLUMNA, perder barra/gancho y
permitir que el agente proponga barra/gancho/FS. No se guardan mutantes. Comparaciones y
pruebas con `PYTHONDONTWRITEBYTECODE=1`, `python -B` y sin regeneración de baselines.

Interfaz: build con TypeScript aprobado; solo se amplía de forma aditiva
`ui/src/lib/elementos.ts` con los dos campos opcionales. No se añade edición ni se inicia
el recorrido E2E con placas. **186 pruebas Vitest aprobadas** en 31 archivos con
`npx vitest run --maxWorkers=2`. La primera ejecución agotó el tiempo de arranque de
un worker; la repetición con dos procesos pasa sin cambiar código ni pruebas.
Lint del archivo propio de interfaz aprobado. El build mantiene el aviso conocido
de paquetes superiores a 500 kB.

**Congelamiento: 112 fallos, 114 aprobadas y 3 omitidas.** Es el conjunto de 73 + 37 + 2
fallos que ya identifica el motor en `docs/fase12_implementacion_placas.md` §4. Incluye
trazas nuevas (también valores de esas entradas y su orden), referencias y estados, por
lo que fallan pruebas llamadas `test_numeros_congelados`. No se omiten ni se convierten
en xfail. El diff de ingeniería por caso está en `docs/fase12_diff_congelamiento.md`.
No se declara la batería completa en verde y no se integra en main.

## Entrega y pendientes

Commit local identificado por el asunto
`merge(fase12): propagar placas y anclaje en planta y agente`, en `claude/agente`.
Sin push. Compartidos: coordinación y estado; el único cambio propio fuera de carpetas
de planta/agente/ETABS es el tipo aditivo de elemento en `ui/src/lib/elementos.ts`.

Para la sesión de interfaz/motor (12E): selección/agrupación de placa rectangular,
edición manual de barra y gancho por elemento, avisos de alcance de 02/03 y casos
faltantes de cargas por tipo. La pantalla aún contiene filtros para solo columnas y
mensajes DI-3; no se afirma que el flujo de placas esté listo en la interfaz. El E2E con
placas viene después. P12-10 a P12-13 y el acero superior siguen pendientes de decisión.
