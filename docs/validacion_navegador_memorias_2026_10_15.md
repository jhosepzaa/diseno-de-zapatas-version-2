# Validación en navegador de las cuatro capacidades y de las memorias de cálculo

Fecha: 2026-10-15. Autor: Claude Code, rama `claude/tarea` (worktree `D:/zapata-claude`).
Corresponde al paquete **C3-UI1** del plan de Codex
(`D:/zapata-codex/docs/coordinacion_desarrollo_continuo.md`). El acta de integración de Codex
dejó explícitamente sin validar la ventana de la memoria de COMB-008 y su impresión.

**Alcance.** Solo `ui/` y documentación. No se tocó el motor, la API, las pruebas de Python
ni los baselines. Los defectos de presentación que nacen en `engine/reports/` se documentan
aquí para Codex y no se corrigen.

## 1. Entorno

| | |
|---|---|
| Código | `claude/tarea` @ `75d5786` más los cambios de esta entrega; motor de `b39b320`. **No** es el candidato de Codex con C1 y H2: los números de la combinada y la conectada pueden diferir en `codex/tarea` |
| Servidores | API (`uvicorn api.server:app`, puerto 8000) y Vite (5173), levantados desde el worktree |
| Navegador | Microsoft Edge instalado, sin interfaz, mediante Playwright 1.49.1 (`channel: "msedge"`). No se descargó ningún navegador |
| Ventanas emergentes | **bloqueador ACTIVO**. Playwright lo desactiva por omisión; aquí se quita ese argumento, para probar lo que vería un usuario |
| Navegador del panel de Claude | no sirvió: el panel estaba oculto y no dibujaba, de modo que no admitía clics ni capturas. Por eso se automatizó con Playwright |

Cómo repetirlo, desde `ui/`:

```bash
npm run test:e2e
```

Las capturas, los PDF y los HTML van a `ui/e2e/salida/`, que no se versiona. La evidencia
seleccionada está en `docs/validacion_navegador_2026_10_15/`.

## 2. Pruebas de navegador añadidas

| Archivo | Qué hace |
|---|---|
| `ui/playwright.config.ts` | Edge, bloqueador activo, un solo trabajador; reutiliza los servidores si ya están levantados |
| `ui/e2e/apoyo.ts` | Entrar con el ejemplo o abrir un `.zapata.json`, declarar lo obligatorio, calcular, abrir la memoria y registrarla (pantalla, impresión, PDF, HTML y desbordes en A4); vigilancia de consola y de HTTP ≥ 400 |
| `ui/e2e/tipologias.e2e.ts` | Una prueba por tipología: cálculo, resumen, consola limpia y memoria por los **dos** caminos (comparador y vista de resultados) |
| `ui/e2e/impresion.e2e.ts` | Pide cada memoria a la API con las peticiones de las fixtures, entre ellas COMB-008, y mide la impresión. Es diagnóstico: no falla por desbordes del motor |

Lo que el ejemplo no declara a propósito, la prueba lo declara como haría el proyectista:

- **Combinada:** el recubrimiento superior (la primera condición de E.060 §7.7.1).
- **Conectada:** el ejemplo no sirve. Con ARTICULADO, EQUILIBRIO_EN_CIMENTACION, SIN_APOYO y
  EN_CARGAS_DE_COLUMNA se rechazaron las **3000 ternas** y el cálculo tardó unos **90
  minutos** (medido; sin diagnóstico de la causa).
  - La prueba abre `proyectos/Aragon-CR2-problema-2-conectada.zapata.json`, el mismo
    proyecto de la fixture de Vitest.
  - Con él, la API resuelve 5098 ternas y acepta 215, todas NO VERIFICADAS por TBD-C1, en
    375 s.
  - La API guarda en caché las peticiones de la conectada que repiten datos (cuatro
    entradas, `api/server.py:1044`). Por eso las repeticiones posteriores tardan segundos.

### Resultado

Ejecución final, 8 de 8 en 1,5 min con la API ya en caché
(`docs/validacion_navegador_2026_10_15/suite_e2e_edge_2026_10_15.txt`):

| Tipología | Cálculo | Memoria desde el comparador | Memoria desde la vista | Consola |
|---|---|---|---|---|
| Aislada | 804 geometrías, 559 alternativas, todas NO VERIFICADO | ALT-001 ✓ | «Generar memoria de ALT-118» ✓ | limpia |
| Combinada | 711 evaluadas, 89 aceptadas, 89 conformes | **COMB-008** ✓ | tarjeta de **COMB-008** ✓ | limpia |
| Conectada (Aragón P2) | 5098 ternas, 215 aceptadas, 0 conformes, NO VERIFICADO | CONN-021 ✓, con «NO VERIFICAD…» en la memoria | fila de CONN-021 ✓ | limpia |
| Viga | PASS | (no tiene comparador) | «Abrir memoria de cálculo imprimible» ✓ | limpia |

«Consola limpia» significa sin errores, avisos, excepciones ni respuestas HTTP ≥ 400. La
única excepción admitida es el 404 del favicon, que el servidor de desarrollo no publica.

## 3. Defecto encontrado y corregido: la memoria desde las vistas de resultados no se abría

**Evidencia, antes de corregir** (`suite_e2e_antes_de_corregir.txt`): con el bloqueador
activo, ni «Generar memoria de ALT-…» de la aislada ni el botón «Memoria» de la tarjeta de
COMB-008 abrieron pestaña alguna en 15 s.

**Causa.** El comparador ya usaba `lib/memoria.ts`, que abre la pestaña en el mismo clic.
Los botones de las cuatro vistas de resultados seguían llamando a `open*Report` de
`api.ts`, que esperan la respuesta del servidor y abren la pestaña **después**. Chromium
admite una ventana emergente unos 5 s después del clic; el informe repite la búsqueda y
tarda más:

| Tipología | Qué veía el usuario |
|---|---|
| Aislada | un aviso de bloqueo |
| Combinada y conectada | nada, ni aviso |
| Viga | funcionaba, porque su informe responde en menos de 5 s |

**Corrección (solo UI).**

- `ui/src/lib/useMemoria.ts` (nuevo): hook común sobre `abrirMemoria`, con estado
  «Generando…» y error visible (`role="alert"`).
- `ResultsView.tsx`, `CombinedResultsView.tsx`, `ConnectedResultsView.tsx` y
  `BeamResultsView.tsx` lo usan. En la combinada y la conectada el error se muestra junto a
  la tarjeta o la fila que lo pidió.
- `api.ts` **no se tocó**. Las funciones `open*Report` quedan sin uso y conviene retirarlas al
  integrar (§6).
- Sigue enviándose la petición **calculada** (`calculada.x ?? x` en `App.tsx`) y el
  `alternative_id` de esa tarjeta. Ninguna alternativa se sustituye por otra.

**Pruebas.**

- `ui/src/lib/useMemoria.test.tsx`, 6 pruebas:
  - orden «abrir pestaña → servidor» en las cuatro vistas;
  - `alternative_id` de la tarjeta o fila;
  - la viga sin `alternative_id`;
  - bloqueo avisado sin llamar al servidor.
- **Mutación:** con la tarjeta de la combinada devuelta a `openCombinedReport`, fallan 2
  pruebas; revertida, pasan las 6.
- Después de corregir, la prueba de navegador pasa en las cuatro tipologías.

## 4. Revisión visual de COMB-008: ventana e impresión

| Comprobación | Resultado |
|---|---|
| Se abre en pestaña nueva con el bloqueador activo | sí, desde el comparador y desde la tarjeta |
| Es la alternativa pedida | título «Zapata combinada sin nombre — alternativa COMB-008»; 9,60 × 2,90 × 0,70 m, PASS, CONFORME |
| Los dos caminos dan la misma memoria | sí: texto idéntico |
| PDF A4 | 5 páginas (`COMB-008_A4.pdf`) |
| Desbordes a 718 px (márgenes predeterminados de Ctrl+P, unos 10 mm) | solo el rótulo SVG del diagrama de momento, 16 px; ninguna tabla |

Capturas en `COMB-008_pantalla.png` y `COMB-008_impresion.png`.

Observaciones, todas en el texto que redacta el motor (`engine/reports/combined_report.py`):

1. **Texto del cortante longitudinal que contradice al motor (evidencia nueva para C1).**
   - El motor de `b39b320` toma el cortante a d de la cara (`critical_one_way_shear`).
   - La memoria dice «en la cara de la columna» en la tabla de la sección 6.
   - En los criterios del programa dice que E.060 §11.1.3.1 permite tomarlo a d de la cara
     y que el programa usa la cara.
   - En `codex/tarea` la fila de la tabla ya está corregida («Secciones críticas … (ver
     traza)»), pero **el criterio sigue diciendo que el programa usa la cara**
     (`combined_report.py:395-396` de `codex/tarea`).
   - Registrado en `docs/coordinacion_claude_codex_cortante_h1_h2.md` §9.
2. **Sin reglas de impresión.** Ninguna regla `@media print`, `@page` ni de salto de página. El
   recuadro de «Envolvente» se parte entre las páginas 1 y 2. No se corta texto, pero la
   aislada sí tiene esas reglas: es una diferencia de paridad de presentación.
3. **Rótulo del diagrama de momento.** Dice «positivo abajo, negativo arriba», pero el M
   positivo de 2427 kN·m se dibuja **hacia arriba** y el M⁻ = 117 kN·m hacia abajo. Si el
   rótulo se refiere a la cara traccionada, debería decirlo; si se refiere al dibujo, está
   invertido. Además, la etiqueta «M⁻ = 117 kN·m» se monta sobre el eje.
4. **Nombre del proyecto.** «sin nombre» no es un defecto del informe: el ejemplo de la
   combinada se llama así en `App.tsx`, mientras que la aislada se llama «Zapata aislada —
   ejemplo». Es un detalle de la UI que no corrijo aquí porque Codex también modificó
   `App.tsx`.

## 5. Impresión de las cuatro memorias

Medición con medios de impresión: elementos que se salen de la página o de su propia caja.
`desbordes_718px.json` sale de la prueba `e2e/impresion.e2e.ts`; la columna de 794 px, de
un script aparte (`desbordes_718_794px.txt`), que a 718 px no detectó el rótulo SVG de la
combinada.

| Memoria | Reglas de impresión | 718 px (Ctrl+P, márgenes predeterminados) | 794 px (A4 sin márgenes) |
|---|---|---|---|
| Aislada ALT-001 | sí (`html_renderer.py`) | ninguno | ninguno |
| Combinada COMB-008 | **no** | 1: el rótulo SVG «Momento M(x) — positivo abajo…», 16 px | ninguno |
| Viga | solo `@media print` | 13 elementos, hasta 55 px | ninguno |
| **Conectada** | **no** | **288 elementos, hasta 238 px; la página mide 956 px** | 165 elementos, hasta 162 px |

**Conectada, severidad alta para el papel.** La tabla de la traza mide 940 px, porque la
columna Sustitución no se parte. Al imprimir se pierden **Referencia, Estado y Pendiente**
(`conectada_traza_A4_cortada.png`): en papel desaparecen el «NO VERIFICADA» y el «TBD-C1»
de cada entrada. CLAUDE.md §5 pide que un NO VERIFICADO nunca se presente como conforme; una
memoria impresa sin la columna de estado no lo dice. Corresponde a
`engine/reports/connected_report.py`.

**Viga.** Las últimas columnas (Referencia y Estado) se cortan hasta 55 px con los márgenes
predeterminados.

## 6. Otros hallazgos (para Codex, sin cambios aquí)

| Hallazgo | Dónde | Severidad |
|---|---|---|
| Prefijo de norma duplicado: «E.050 E.050 art. 23.1», «E.060 E.060 §21.12.3.2» | trazas en las memorias de combinada, conectada y viga | baja |
| La UI dice «Motor conectado · v0.5.0» (versión de la API) y la memoria «Motor: v0.7.0» (`ENGINE_VERSION`): dos versiones con el mismo nombre | `api/server.py:51`, `engine/reports/report_builder.py:33`, `Inicio.tsx` | baja |
| «Desarrollo suficiente … déficit -240 mm» en la aislada: un déficit negativo es una holgura (la hipótesis de al lado dice «Holgura 240 mm») | memoria de la aislada, desarrollo | baja |
| Ejemplo de la conectada con declaraciones válidas: 3000 ternas rechazadas y unos 90 min | datos de ejemplo de la UI y búsqueda | media para la experiencia de uso |
| `open*Report` de `api.ts` quedan sin uso tras la corrección | `ui/src/lib/api.ts` | retirarlas al integrar |
| En `codex/tarea` la fila del cortante longitudinal dice literalmente «Secciones críticas C1 (ver traza)». En una memoria cuyas columnas se llaman C1 y C2, «C1» se lee como la columna, no como la decisión C1 | `combined_report.py` de `codex/tarea`, línea 355 | baja, pero confunde |

## 7. Verificación ejecutada

| Comando (desde `ui/`) | Resultado |
|---|---|
| `npx vitest run` | 9 archivos, **50 pruebas, todas pasan** (44 anteriores más 6 nuevas) |
| `npx tsc --noEmit -p .` | sin errores |
| `npx eslint .` | sin errores (incluye `e2e/` y `playwright.config.ts`) |
| `npx playwright test` | **8 de 8** en Edge (`suite_e2e_edge_2026_10_15.txt`) y en Chrome con servidores en frío (§9) |

## 8. Límites

- Edge sin interfaz no reproduce el diálogo de impresión del usuario ni su impresora. El PDF
  sale de `page.pdf`; los márgenes de Ctrl+P se aproximan a 10 mm.
- Las memorias de combinada y conectada dependen del motor de `b39b320`. Tras integrar con
  `codex/tarea` (C1 y H2) hay que repetir `npm run test:e2e`.
- No se probó la vista móvil en esta entrega; Codex la validó el 2026-10-14.

## 9. Reproducción para el commit, y Edge que dejó de arrancar

Verificación previa al commit de esta entrega, con los servidores **apagados**, para que
Playwright los levantara con su `webServer`:

- la API con `py -3 -m uvicorn api.server:app --port 8000 --app-dir ..`;
- Vite con `npm run dev`.

Así se comprueba la configuración tal como la encontraría otra persona.

**Edge no arrancó.**
- El ejecutable salía al instante con código 0, antes de abrir ninguna página, en las dos
  ejecuciones y en una prueba mínima fuera de la suite.
- Fallaron todas las variantes: `--headless`, `--headless=new` y el ejecutable de cada
  versión.
- En `C:\Program Files (x86)\Microsoft\Edge\Application` conviven la 154.0.4258.62 y la
  155.0.4283.45: una actualización de Edge a medio instalar.
- No se reinició el Edge del usuario.
- Horas antes, con la 154 sola, las mismas pruebas pasaron (§2).

**Solución en la configuración.** El canal es configurable (`E2E_CHANNEL`, por omisión
`msedge`).

```bash
E2E_CHANNEL=chrome npm run test:e2e
```

Con Google Chrome 155.0.8059.41, ya instalado, **8 de 8 en 5,0 min**, servidores en frío
(`suite_e2e_chrome_servidores_en_frio.txt`). Las medidas de impresión coinciden con las de
Edge.

Si Edge vuelve a arrancar cuando termine su actualización, `npm run test:e2e` sin variable
debería pasar igual. No se ha comprobado.
