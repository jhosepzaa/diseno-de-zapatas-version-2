# Integración de `claude/agente` en `main` y holgura mínima · 2026-11-03

Sesión principal, a pedido del proyectista. Respaldo antes del merge: etiqueta
`respaldo-antes-integracion-agente-2026-11-03`.

## 1. Qué traía la rama

Siete commits (2026-11-01 a 2026-11-03), sobre una base del 2026-10-30
(`03e6211`, C4 preparada), anterior a las fases 6 a 11 de la pantalla en `main`:

| Bloque | Se integra |
|---|---|
| Panel del agente sincronizado con el proyecto: revisión por propuesta, 409 ante una tarjeta antigua, candado por sesión, respuesta tardía que no pisa ediciones (`agente/sesion.py`, `api/planta_agente.py`, `ui/src/agente/PanelAgente.tsx`, `ui/src/agente/api.ts`) | **sí**. `PanelAgente` es compatible: `prepararProyecto` y `bloqueado` son opcionales, y la pestaña 04 «Agente» de `main` lo monta igual |
| Conocimiento contextual del agente (`agente/conocimiento.py`) e instrucciones | **sí** |
| `planta/manual.py` y la ruta `/api/planta/grupos/manual` | **sí** (rutas aditivas de la sesión de planta) |
| Corrección del lector de ETABS 22 (`etabs/lector_api22.py`, base sin paso) | **sí** |
| Lindero de Juliaca: DWG, alineación con ETABS, superposición de prueba (`docs/`) | **sí** |
| Pantalla «04 Proyecto completo» (`ui/src/agente/PlantaManual.tsx`, `plantaManualApi.ts`, `DatosGrupo.tsx`, su CSS y su prueba, `ui/e2e/planta_manual.e2e.ts`) y los cambios de `App.tsx`, `Cima.tsx`, `ColumnasPlacas.tsx`, `lib/elementos.ts` y `lib/proyectoPlanta.ts` que la montaban | **no** |

### Por qué no se monta «04 Proyecto completo»

Se construyó cuando `main` aún no tenía esas pantallas, y hoy repite lo que `main` ya hace,
con otro modelo del borrador (`contenido` en lugar de `materiales` y `resto`):

| «04 Proyecto completo» | Ya en `main` |
|---|---|
| Importación de ETABS con vista previa | Pestaña 02 (fase 6) |
| Grupos, aprobación, candidatas, comparador y diseño por lotes | Pestaña 03 «Cimentaciones» (fase 8), con motivos de rechazo (F11-4) |
| Plantilla de grupo como texto JSON | Datos de grupo con campos (fase 8) |
| Guardar y abrir el v2 | Archivo del proyecto (fase 8b), con defectos en unidades (F11-2) |
| Panel del agente | Pestaña 04 «Agente» |

Montar las dos daba dos flujos para lo mismo, con dos «Guardar» distintos y un borrador
incompatible. Los archivos siguen en la historia de `claude/agente`. Si la sesión de planta
necesita algo de esa pantalla que `main` no tenga, se pide y se añade a las pestañas
existentes.

En los conflictos se conservó la versión de `main`. `lib/elementos.ts` ya tenía el origen
«etabs» y la regla «una edición manual deja de atribuir el valor a ETABS».

### Pruebas de la rama que cambian

- `ui/e2e/agente_integrado.e2e.ts` recorría «04 Proyecto completo». Se reescribe sobre la
  pestaña 04 «Agente» y la cabecera de `main`. Sigue omitida salvo con
  `E2E_AGENTE_SIMULADO=1` y el servidor simulado `tests/agente/servidor_integracion.py`,
  y nunca llama a Anthropic.
- `ui/src/agente/PlantaManual.test.tsx` se retira con su pantalla.

## 2. Holgura mínima entre cimentaciones: 0,10 m

Decisión del proyectista (2026-11-03): «La holgura mínima será de 10 cm […] para que haya
mayor libertad al momento de diseñar». Se ajustará con el uso.

- **Antes:** sin valor. Sin declararla, la interferencia entre grupos quedaba NO VERIFICADA
  (solo se verificaba la superposición) y la regla R1 solo miraba la superposición. El agente
  tenía anotada una propuesta de «aproximadamente 1,00 m», pendiente.
- **Ahora:** `planta.verificaciones.HOLGURA_MINIMA_PROGRAMA_M = 0.10` (SI). Es la única
  fuente, `holgura_minima_m(proyecto)`, y la usan la verificación de interferencias
  (`comparador`) y la regla R1 (`candidatas`). Un valor declarado en el proyecto la sustituye
  siempre, en las unidades del proyecto. Sin declarar, la traza de cada interferencia lo dice
  (`HIPOTESIS_HOLGURA_PROGRAMA`), y R1 lo anota en sus notas.
- Es **criterio del programa**, no exigencia normativa, y no demuestra la independencia
  geotécnica entre zapatas vecinas: esa limitación sigue declarada (`LIMITACION_NIVEL`).
- El archivo v2 no cambia: `criterios.holgura_minima_m = null` sigue significando «no
  declarada». La diferencia es que ahora se usa 0,10 m en lugar de dejarla NO VERIFICADA.
- La ficha `holgura_preliminar` del conocimiento del agente pasa a «decidido», con 0,10 m.
- Datos de grupo dice que, vacía, se usa 0,10 m.
- **Congelamiento:** los dos proyectos de `baseline_proyecto.json` declaran 0,1 m, así que
  no cambian.
- Los archivos de la sesión de planta que se tocaron por esta decisión (`planta/verificaciones.py`,
  `comparador.py`, `candidatas.py`, `modelo.py` y `agente/conocimiento.py`) quedan anotados
  en `docs/coordinacion_claude_codex_agente.md`.
