# Memoria y aprendizaje progresivo del agente

2026-10-31. Requisito del proyectista: que el agente incorpore lo tratado y mejore con el uso.
Se mantiene la instrucción de no ejecutar pruebas contra Anthropic hasta disponer de la clave.

## Disponible ahora

- El proyecto conserva un registro de propuestas aceptadas y rechazadas.
- `leer_proyecto` devuelve ahora tres fichas de investigación curadas, con estado pendiente,
  fecha y procedencia (`agente/conocimiento.py`). Cubren placa–columna, holgura y vecinos.
- Las instrucciones obligan a consultar el proyecto y su registro. Distinguen una aceptación
  de proyecto de un criterio de ingeniería general y advierten que el chat de desarrollo no
  se transmite automáticamente al agente del programa.
- Este mecanismo es contexto recuperable. No cambia pesos del modelo ni entrena un algoritmo.

## Desarrollo progresivo propuesto

1. **Memoria del proyecto.** Decisiones explícitas, preferencias y sus motivos, con identificador,
   fecha, fuente, alcance, versión y estado (propuesta/confirmada/reemplazada/revocada). El
   registro actual es un punto de partida; aún no existe un esquema de memorias completo.
2. **Preferencias entre proyectos.** Proponer recordar, por ejemplo, que el usuario prefiere
   peraltes iguales. Confirmar su alcance; no inferirlo de un clic ni copiar cargas, suelo,
   materiales o declaraciones obligatorias. Debe poder verse, corregirse, exportarse y olvidarse.
3. **Recuperación de información.** Seleccionar documentos y memorias relevantes, mostrando su
   procedencia y vigencia. El motor y sus trazas continúan siendo la fuente de resultados.
4. **Aprendizaje de recomendaciones.** Cuando existan suficientes ejemplos revisados, evaluar
   un clasificador o un ordenamiento de preferencias sobre alternativas ya evaluadas por el
   motor. Comparar contra el criterio actual con proyectos separados para entrenamiento y
   evaluación; nunca premiar menor volumen a costa de ocultar NO VERIFICADO.
5. **Ajuste del modelo, si se justifica.** Estudiar por separado viabilidad, soporte del proveedor,
   privacidad, costo, conjunto de datos y resultados de evaluación. No se presupone disponible
   ni necesario; tampoco se envía historial como conjunto de entrenamiento automáticamente.

## Fronteras que se conservan

- Frecuencia de uso, aceptación y rechazo no prueban validez estructural ni geotécnica.
- Una memoria no sustituye una norma ni aprueba una investigación pendiente.
- Los datos obligatorios de ingeniería siguen declarados por el proyectista en cada proyecto.
- Las memorias no pueden ejecutar instrucciones ni cambiar permisos.
- Antes de permitir que un sistema aprendido cambie recomendaciones, se revisarán sus efectos
  y se aplicará el proceso de decisiones de CLAUDE.md §3.

## Estado real

Incorporación del conocimiento investigado: implementada y probada localmente sin API.
Registro de decisiones: ya existía, no equivale a memoria automática entre proyectos.
Extracción automática de memorias, interfaz de revisión y olvido, recuperación semántica,
entrenamiento y evaluación de un modelo aprendido: pendientes. No se afirma que estas piezas
estén implementadas ni que el agente mejore por el mero hecho de conversar.
