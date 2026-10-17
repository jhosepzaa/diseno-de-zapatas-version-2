# CIMA — candidato integrado local, 16/17 de octubre de 2026

Esta fase reúne ingeniería/API de Codex e interfaz de Claude en `codex/tarea`. Es un candidato integrado para revisión; conserva verificaciones pendientes de C3/C4 y no declara una versión definitiva. No se modificó `main`, no hubo push ni publicación.

## Procedencia y autorización

- Codex al comenzar: `ac19f2cbc395cc80d3e4fb3f15cc6b25f5449f78`.
- Codex inmediatamente antes del merge: `e1458aa918d106b603a07ad5d9a462a81b06ad9e`.
- Claude incorporado por merge: `31b06ff956873f94f1c782e34b324d216eef018d`; commits `75d5786`, `52f9dca`, `22ef0f6`, `31b06ff`, desde el ancestro `5c7cf75`.
- **Merge local:** `8db284c0bd2f5ae244f98af34b2d6f7cfa3f85c3`.
- `main` conservado: `b39b320483903fe64b97ed0fee5ed6818dd97df3`.
- Código final objeto de validación: `ea2016e0b73e8420089446bc5ba635baf6482725`; los commits posteriores de cierre añaden documentación/evidencia.

Se revisaron `acta_codex_primer_entregable.md`, `integracion_codex_claude_c6.md`, ambas ramas y sus hashes. Codex estaba limpio antes del merge. Ante los archivos pendientes de Claude, el usuario autorizó expresamente incorporar una copia revisada y preservar su checkout. La captura incluye seis archivos consultados y tres archivos de pruebas de impresión necesarios para validarlos. `origen_claude.json`, `claude_pendiente.diff` y `copia_claude_integrada.json` conservan procedencia y hashes. No se registró, descartó ni editó trabajo en `D:\zapata-claude`.

Durante la pausa Claude registró esos cambios y una mejora adicional de impresión en `646d331`, más dos notas de comparación (`be69b6f`, `58da8b8`). Se revisaron sin realizar otro merge. Se adoptaron por parche tres archivos de presentación/pruebas de `646d331`, dentro de la incorporación autorizada: CSS común, prueba Python y prueba de impresión real. Los hashes están en `parche_impresion_claude_final.json`. Se conserva la solución de Codex para los textos C1/H2 y los resultados de detalle. No se adoptó el aumento de timeout de Vitest de Claude: se limita a un worker con el timeout original.

## Resultado funcional

1. Las tres cimentaciones conservan diseño, alternativas, estados crudos/rótulos, traza, escenas, memoria por alternativa y petición calculada separada del formulario editado. Viga sigue como capacidad auxiliar de sección.
2. Se integran metrados recibidos del motor, enlaces HTTP a documentación, propuestas de combinaciones con vinculación/revisión/confirmación explícitas y ventanas de memoria dentro del gesto de clic.
3. Nuevo dock **C3 / C4**: C3 local, C3 asociado a un diseño calculado y C4 comercial. Formularios exportados del dominio, sin ecuaciones de ingeniería en UI. Datos desconocidos conservan null; ausencia declarada conserva lista vacía.
4. C3 asociado selecciona explícitamente alternativa/elemento/apoyo por las cuatro claves del contexto reconstruido en servidor. No usa índice, orden ni rótulo visible como identidad. Cambiar el proyecto calculado invalida el contexto. Se conserva procedencia por combinación/mecanismo/resultado.
5. Resultado y memoria de detalle conservan su petición calculada aunque se edite el formulario. La sesión sobrevive al cambio de pestaña/cierre del dock; guardar detalle usa un archivo propio `CIMA-detalle-1`. Al abrirlo se debe reconstruir la asociación: no se restaura silenciosamente.
6. Las cuatro memorias declaran A4 y permiten leer todas las columnas. Se comprueban desbordes y palabras partidas en cabeceras/estados, además de presencia de entradas en el PDF. La inspección visual complementa esa medición.
7. Los rechazos de dominio de aislada llegan como HTTP 422 con su mensaje. La interfaz abre Resultados y presenta el error como alerta aun si el dock estaba cerrado.

Contrato propio: [consumidor de detalle](contrato_consumidor_detalle_codex_2026_10_16.md). Uso: [guía del candidato](guia_candidato_integrado_2026_10_16.md).

## Conflictos y ajustes explícitos

El merge tuvo conflictos solo en cuatro bloques de `ui/src/App.tsx`: estado/navegación, lista de pestañas, rótulos y contenido. Se conservaron tanto `detailSession`/`DetailChecks` de Codex como `metrados`/`MetradosView` de Claude. No se resolvió tomando una rama completa. No hubo conflictos en ecuaciones, contratos API, pruebas de ingeniería ni baselines.

Las vistas combinada/conectada fusionadas automáticamente conservan el ratio gobernante H2 de Codex y el transporte de memorias de Claude. Al aplicar la copia pendiente no se reemplazaron completos los informes: se preservan texto C1, H2, atributos de traza y explicación de §15.2.6/estados. Las nuevas respuestas Codex viven en documentos propios; el contrato compartido conserva las aportaciones de Claude.

La validación encontró y corrigió:

- **Copia de apoyo C3:** el cliente enviaba el id visible en `transfer.alternative_id`; ahora copia `alternative.key`, coherente con la selección del servidor. La prueba unitaria exige diferencia entre ambos. Las tres asociaciones reales pasan; los resultados globales sintéticos permanecen FAIL/FAIL/NO VERIFICADO. Asociación demostrada no equivale a conformidad.
- **R1 aislada:** el motor ya rechazaba cargas verticales no positivas con ValueError, pero el transporte devolvía 500. El wrapper traduce únicamente el error de dominio existente a 422. RuntimeError sigue como error interno. Trece pruebas cubren tres tipologías, dos modos y diseño/memoria, además del error inesperado.
- **Error oculto:** una prueba real recibió el 422 correcto pero no veía el mensaje porque el dock estaba cerrado. Se abre Resultados ante un error y se añade `role=alert`, sin alterar cálculos ni estados de ingeniería.
- **Impresión:** el primer CSS eliminaba recortes pero partía algunas palabras. Codex probó anchos fijos de traza; la revisión posterior de Claude detectó otras tablas afectadas. La solución final usa su CSS de anchura automática, con corte libre solo para sustituciones/código, y su prueba que examina todas las cabeceras/estados. Las clases de traza se conservan como identificación de contenido, sin imponer anchos.
- **Herramientas:** Vite 7.3.7, Vitest 4.1.11, plugin React 5.2.0, Playwright 1.64.1 y source-map-js corregido. Auditoría npm: cero avisos conocidos. Fuentes primarias revisadas: [aviso Vitest](https://github.com/vitest-dev/vitest/security/advisories/GHSA-82fw-gwwq-j7x9), [aviso Vite Windows](https://github.com/vitejs/vite/security/advisories/GHSA-fx2h-pf6j-xcff) y metadatos npm. No se usó `audit fix --force`.

**Contraste R1 de combinada.** Se reprodujo la petición original de Claude con todas las acciones nulas. HTTP 200, 1764 evaluadas, cero aceptadas/cero descartes, **1764 no resueltas**, con el motivo de carga no positiva en `unresolved_groups`; `can_claim_compliance=false`. La UI ya presenta ese grupo. No se justifica introducir un nuevo 422 ni alterar el motor basándose solo en `discarded_count`. Evidencia propia: `r1_combinada_fixture_claude.json`. Los ejemplos dirigidos con otra configuración ya responden 422: no se exige uniformidad HTTP artificial entre respuestas de dominio distintas.

## Validación posterior sobre el código final

| Comprobación | Resultado real |
|---|---|
| Suite completa Python final | **2521 aprobadas, 2 omitidas**, 0 fallos; 712,62 s |
| Freeze + regresiones C1/H2/estática/punzonamiento | **309 aprobadas, 2 omitidas**, 0 fallos |
| API y contratos, selección posterior al merge/R1 | **176 aprobadas**, 0 fallos; incluidas también en la suite completa final |
| UI unitaria | **86 aprobadas**, 14 archivos; 50,54 s, un worker |
| Node, normalización de errores | **5 aprobadas**, 0 fallos |
| Navegador real final | **21 aprobadas**, 0 fallos, 0 omitidas, 0 reintentos inestables; 538,972 s |
| TypeScript, build y lint | Aprobados; aviso de tamaño de three conservado |
| Auditoría npm | 0 vulnerabilidades conocidas en el informe conservado |
| Auditoría exacta C1/H2/historial | Aprobada; 12/338/49 claves conforme a autorizaciones |

Las dos omisiones corresponden a regeneraciones deliberadamente deshabilitadas de freeze. No se omitieron pruebas de ingeniería para conseguir la aprobación. La suite final añade una prueba Python de impresión respecto a la pasada intermedia de 2520. Revisión PDF: A4, 32/5/4/25 páginas; presentes 22 títulos de aislada y 15/12/81 ids de combinada/viga/conectada. Las capturas finales y la comprobación de presencia complementan las pruebas de navegador, sin certificar cálculos.

La evidencia final, los comandos y los intentos anteriores se conservan en [el directorio de análisis](analisis/integracion_2026_10_16/README.md). No se sustituyen estos resultados por cifras históricas de los agentes. Los intentos fallidos/interrumpidos permanecen identificados; no se suman como aprobados. Los timeouts de UI se resolvieron ejecutando un solo worker; no se ampliaron tiempos ni se retiraron aserciones.

## C1/H2, freeze y aceptación

Ningún baseline cambió en esta integración. La auditoría reconstruye el delta respecto a `b39b320`: exactamente 12 claves C1 (K1–K4), 338 claves H2 (15 casos aislada/combinada y 14 conectada) y las 49 dispensas históricas aprobadas. El SHA del expediente H2 coincide con la autorización del usuario. Todo lo ajeno a ese delta permanece igual.

| Archivo | SHA-256 conservado |
|---|---|
| `baseline.json` | `3e5b4c38b09d513ca47dabc8124bd85c921cc980c8a766879ff7e62346ecd270` |
| `baseline_connected.json` | `9ac23c21466772ac8f3988084493afd010f69f7beae518bc4d5a01d9baff9a8e` |
| `reference_pre_5a_non_beam.json` | `89f4f228d1c8fe6a0687e1292143b6d93a2613967c6e0c55f5c30b28d63fbbe7` |

Sin cambios a NO_FAIL, vocabulario, tolerancias ni criterios de aceptación. Los módulos de cálculo, dominio y optimización no cambian respecto al origen de esta integración; los ajustes de `engine/reports` son presentación. No se regeneraron referencias para hacer pasar pruebas.

## Dependencias de interfaz

| Dependencia | Estado del candidato integrado |
|---|---|
| UI-D1 | Rótulo aislada publicado/consumido; estado crudo conservado |
| UI-D2 | Traza combinada por alternativa Top-N, selector e identidad |
| UI-D3 | Catálogo coherente; C1 por declaración, C4 por rechazo, C11 pendiente |
| UI-D4 | Titular/explicación conectada coherentes con el motor |
| UI-D5 | Manuales servidos por HTTP e integrados; proyectos/recientes locales. Sin servicio nuevo de persistencia de proyectos |
| UI-D6 | Viga auxiliar separada de las tres tipologías de cimentación |
| UI-D7 | Tipos TS alineados y comprobados |
| UI-D8 | C1/H2 aprobados y congelados; ratio gobernante H2 conservado |
| UI-D9 | Cinco datos suelo/materiales y bloques explícitos; incompletos devuelven 422 por campo |
| UI-D10/11 | Localización de errores y normalización conservadas; alerta global ahora visible |
| UI-D12 | Resuelta en este candidato: cuatro memorias sin desborde ni palabras partidas en cabeceras/estados |
| UI-D13 | Metrados visibles, definición contractual detallada de inclusiones/exclusiones todavía pendiente |

## Límites y siguiente ciclo

- C3/C4 siguen siendo verificaciones parciales. TBD-C14/C15 y datos insuficientes no pasan a PASS; C3 local no demuestra conformidad global y C4 no declara completa la viga.
- El modelo de origen representa columnas. Muros, pedestales y reparto físico entre múltiples apoyos requieren representación propia; ambigüedad/ausencia no generan asociación conforme.
- Anclajes/continuidad/confinamiento y geometrías no demostrables conservan los límites del motor. No se dibuja armado como si estuviera completo.
- La corrección del helper legado Mn sin phi no se aplica: impactaría 18 casos/36 claves congeladas y requiere decisión/freeze dirigido. La propagación histórica de otros límites normativos tampoco se hace en esta integración.
- Datos de detalle usan archivo separado del proyecto actual. Las claves de contenido son reproducibles para el contexto calculado; no son identidades persistentes BIM.
- Las listas grandes del comparador tienen coste apreciable. La suite UI pasa con ejecución serial; optimizar su presentación permanece como tarea de rendimiento, sin cambiar ranking ni fixtures.
- Build mantiene el aviso de tamaño de three (683,57 kB); no se elevó el umbral para ocultarlo. La auditoría sin avisos conocidos no garantiza ausencia de vulnerabilidades futuras.

El [próximo ciclo por agente](siguiente_ciclo_integrado_2026_10_16.md) asigna tareas, dependencias y aceptación para anclaje físico/viga, UI especializada, rendimiento, persistencia y definición de metrados. Se propone acordar la base siguiente antes de otro merge. La rama de Claude y sus notas pendientes se preservan.
