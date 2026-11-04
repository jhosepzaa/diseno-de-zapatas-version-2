# Fase 11 · Cierre con E2E y auditoría · 2026-11-03

Plan: `docs/plan_integracion_interfaz_cima.md` §5, fase 11: el flujo completo de punta a punta en
el navegador, con capturas, y una auditoría con hallazgos, severidad y resumen final.

Tipo de tarea: auditoría (CLAUDE.md §17) más la corrección de los defectos seguros que encontró.
No cambia el motor ni ningún congelamiento.

## 1. El E2E del flujo completo

`ui/e2e/flujo_completo.e2e.ts`. Parte de un proyecto VACÍO y lo lleva hasta la memoria y el
archivo, con la UI real contra la API real. Deja una captura por paso en
`ui/e2e/salida/flujo_NN_*.png` (no versionadas) y la memoria en PNG, PDF, HTML y texto.

| Paso | Qué hace | Captura |
|---|---|---|
| 1 Terreno | nombre, unidades tonf, kgf/cm² y tonf/m³, lote de 16 × 10 m, S2, Zona 4, qa, γ, Df, f'c y fy | `flujo_02_terreno` |
| 2 Elementos | una columna de lindero dibujada en la planta (C1, cara en x = 0) | `flujo_03_columna_a_mano` |
| 3a Cargas a mano | CM y CV de C1 | `flujo_03_columna_a_mano` |
| 3b ETABS | lectura del modelo «PLACA 1a», importar C13, C14, C16 y C19, casos propuestos, vista previa y aplicar | `flujo_04_etabs_vista_previa` |
| 3c Casos incompletos (F11-1) | C1 no tiene SX ni SY y las de ETABS sí: aviso, y «Completar con cero los casos que faltan» | `flujo_06_casos_incompletos`, `flujo_07_elementos_con_cargas` |
| 4a Sin el agente | pestaña 04 sin clave: lo dice y el programa sigue en modo manual | `flujo_06_agente_sin_clave` |
| 4 Datos de grupo | recubrimiento superior de la combinada; modelo, par, apoyo, peso y sección de la viga y ganchos de la conectada | — |
| 4b Con el agente | tarjeta «crear grupo» C14 + C19 y aceptarla | `flujo_07_agente_tarjeta` |
| 4c Reglas y planta | propuestas R1–R3; conectada C1–C16 y aislada C13 desde la planta; aprobar | `flujo_08_propuestas_r1_r3`, `flujo_09_grupos_aprobados` |
| 5 Diseño | «Diseñar planta» con el motor real; el proyecto no puede ser CONFORME | `flujo_10_diseno_planta` |
| 6 3D | escena con todas las cimentaciones | `flujo_11_escena_3d` |
| 7 Memoria y archivo | memoria del proyecto en las unidades del proyecto, sin desbordes en A4; guardar: proyecto COMPLETO, con el grupo del agente marcado como tal | `memoria_flujo_completo_*`, `flujo_12_guardado` |

**Lo único que se sustituye**, y por qué:
- la LECTURA de ETABS: necesita ETABS abierto. Es la lectura real del modelo del proyectista,
  guardada por la sesión de planta (`tests/etabs/datos/placa1a_lectura.json`); propuesta de
  elementos y casos, vista previa y aplicación son las rutas reales;
- el MODELO del agente: en esta máquina no hay clave de API, y la clave la pone el proyectista.
  Primero se prueba el camino real sin clave. Después se simula en el navegador una respuesta con
  una tarjeta «crear grupo»; aceptarla crea el grupo con la ruta real de la pantalla
  (`/api/proyecto-planta/grupos/crear`). La aplicación de tarjetas del agente real
  (`agente/sesion.py`) la prueba la sesión de planta en `tests/agente/`. La evaluación con el
  modelo real (C4, `docs/c4_evaluacion_agente.md`) sigue esperando la clave.

## 2. Hallazgos

Severidad: **Alta** impide terminar el flujo o guarda algo distinto de lo declarado; **Media**
confunde o esconde información que el proyectista necesita; **Baja** es de presentación.

| Id | Hallazgo | Evidencia | Severidad | Estado |
|---|---|---|---|---|
| F11-1 | Un grupo no admite columnas con y sin sismo: una columna con cargas a mano (CM, CV) y otra con las de ETABS (CM, CV, SX, SY) no se pueden agrupar | 422 «Todas las columnas de un grupo deben declarar los mismos tipos de carga (E060_E030)» (`planta/derivacion.py`); el contrato de la API pide lo mismo «aunque alguno valga cero» | Alta | **Hecho, opción A + B** (decisión del proyectista, 2026-11-03): ver §3 |
| F11-2 | Un proyecto en unidades no SI, una vez diseñado, se guardaba como BORRADOR | Los grupos llevan el peso del concreto convertido (2,44732 tonf/m³) y la pantalla guarda los materiales tal como se declararon; el modelo los comparaba con los 24 de su defecto (DI-1) | Alta | **Corregido**: `/archivo/preparar` y `/archivo/abrir` aplican `con_defectos_en_unidades`, como el diseño. Prueba `test_el_proyecto_disenado_se_guarda_completo_como_lo_envia_la_pantalla`; quitando la corrección, falla |
| F11-3 | Una combinada sin recubrimiento de la cara superior se creaba, se aprobaba y quedaba «Sin diseñar» con un error del motor | `/grupos/crear` no lo pedía (el DTO lo tiene opcional), aunque Datos de grupo sí avisa | Alta | **Corregido** en la ruta de la pantalla: 422 «Faltan datos de grupo de la combinada: recubrimiento de la cara superior (top_cover)». Prueba `test_la_combinada_sin_recubrimiento_superior_no_se_crea`. El agente real crea grupos por su cuenta: pedido a la sesión de planta |
| F11-4 | La conectada de lindero del flujo sale RECHAZADA y la pantalla solo dice «el motor no aceptó ninguna de las 3240 geometrías» | La API entrega el reparto (`rejections_by_reason`: 2160 NO_CUMPLE, 1080 GEOMETRIA_IMPOSIBLE) y el motivo dominante (qmax > qadm en «S2 +SY» y desarrollo en Y en C1), pero el comparador de la planta no lo pasa a la pantalla. La búsqueda automática usa paso de 1,00 m y no refinó porque la pasada gruesa no halló nada | Media | **Corregido** (2026-11-03): ver §3 |
| F11-5 | Las cargas sobre la planta de la pestaña 02 salían sin redondear («86.64874593116788 tonf») | Captura del paso 3b | Media | **Corregido** (presentación: 1 decimal, como la vista previa de ETABS) |
| F11-6 | Los campos de la cinta de la pestaña 02 cortaban el valor («0.·» por 0.40) | Las flechas del campo numérico se comían 52 px | Baja | **Corregido** (sin flechas en la cinta) |
| F11-7 | Los avisos de las reglas R1–R3 mostraban nombres internos («criterios.holgura_minima_m») | Captura del paso 4c | Baja | **Corregido**: con el rótulo de Datos de grupo |
| F11-8 | En la lista de grupos el distintivo de estado montaba sobre el borde de la fila; en el detalle, el rótulo se pegaba al valor («AlternativaALT-006») | Captura del paso 5 | Baja | **Corregido** (CSS) |
| F11-9 | Un `pointerdown` sin puntero activo (un toque que ya terminó) lanzaba una excepción en la planta de las pestañas 01 y 02 | `setPointerCapture`: «No active pointer with the given id» | Baja | **Corregido**: `Plano.capturarPuntero`; sin puntero activo no se abre el arrastre |
| F11-10 | En la tarjeta del agente, «Aceptar» ocupa todo el ancho y «Rechazar» queda descolocado sobre el borde | Captura del paso 4b | Media | Pedido a la sesión de planta (`ui/src/agente/` es suyo) |
| F11-11 | La pestaña 03 se llama «Cimentación 3D» aunque, con columnas en el proyecto, abre el proyecto en planta | Capturas de los pasos 4c a 7 | Baja | **Hecho** (2026-11-03, a pedido del proyectista): la pestaña 03 se llama «Cimentaciones», y su cinta, «Herramientas de Cimentaciones» |
| F11-13 | Un proyecto que empieza sin columnas y recibe la primera en la sesión seguía abriendo la pestaña 03 en el diseño individual del ejemplo, hasta recargar | La vista de la pestaña 03 se decidía una sola vez, al abrir el programa | Media | **Corregido** (`App.tsx`): con la primera columna, la pestaña 03 pasa al proyecto en planta. Lo comprueba el E2E del flujo completo |
| F11-14 | Lo que se escribía en la pestaña Terreno mientras la API convertía el proyecto a otras unidades se perdía: la respuesta reemplaza el borrador entero | El E2E del flujo completo, dentro de la suite (más lenta), terminó sin lote, suelo, zona ni qa | Alta | **Corregido**: mientras convierte, la cinta y el panel de Terreno quedan inertes (`aria-busy`), de modo que no se edita nada que la conversión vaya a pisar |
| F11-15 | Al cerrar el cajón de datos del diseño individual, el foco se quedaba en «Cerrar datos» dentro de un elemento con `aria-hidden`; Edge 156 lo bloquea y lo avisa en la consola | Aviso «Blocked aria-hidden on an element because its descendant retained focus» en 8 E2E | Media | **Corregido** (`Cima.tsx`): cerrado, el cajón es `inert` (fuera del foco y de la lectura), no `aria-hidden` |
| F11-12 | Con el servidor ocupado (un diseño de planta en curso) «Proponer agrupaciones» falló una vez con «Failed to fetch» | Solo con una corrida anterior todavía calculando; no se reprodujo con el servidor libre | Baja | Observación |

Sin hallazgos en: terreno y E.030, unidades de la memoria (kgf/cm² y tonf, sin desbordes en A4),
estado del proyecto (NO VERIFICADA/RECHAZADA, nunca CONFORME con un grupo sin diseñar o rechazado),
escena 3D, archivo completo con el origen «agente» del grupo, y el camino sin clave del agente.

**Resultado de ingeniería del flujo** (no es un hallazgo del programa, es lo que el programa dice
del proyecto de prueba): la combinada G1 (C14 + C19) y la aislada G3 (C13) salen NO VERIFICADAS y
sus huellas se SUPERPONEN; la planta lo detecta (`interferencia.G1.G3`, FAIL, «se superponen
zapata con zapata») y el proyecto queda RECHAZADO, igual que por la conectada G2. Es coherente con
la regla R1, que había propuesto combinar C13 con C14 porque sus aisladas se pisan. La pantalla no
lo esconde: el estado del proyecto no puede ser CONFORME.

## 3. Decisiones y recomendaciones

**F11-1, decisión del proyectista.** Una columna sin SX/SY declarado junto a otra con SX/SY:
- **A.** Seguir rechazando el grupo, pero avisarlo antes: en la pestaña 02 («C1 no tiene sismo y
  sus vecinas sí») y en el 422, que diga cómo resolverlo.
- **B.** Un botón en la pestaña 02, «Completar con cero los casos que faltan», que el proyectista
  pulsa a sabiendas: el cero queda DECLARADO, como pide el contrato («aunque alguno valga cero»).
- **C.** Que la derivación tome como cero un caso no declarado, sin preguntar. No se recomienda:
  convierte «no lo escribí» en «vale cero», que es otra lectura del contrato de cargas (§3, §9).

**Decisión del proyectista (2026-11-03): A + B.** Implementado:
- **A, el aviso.** `lib/elementos.ts::casosFaltantes` compara cada columna con cargas con las
  demás: en la lista de la pestaña 02 sale «sin SX, SY (otras columnas los declaran)», y en la
  barra de estado «N con casos incompletos». Una columna sin ninguna carga no entra: ya tiene su
  aviso «sin cargas». El 422 de `/grupos/crear` ya no dice «Fuera del alcance de esta versión»
  sino «Faltan casos de carga», y dice cómo completarlos.
- **B, el botón.** «Completar con cero los casos que faltan», en la misma lista
  (`completarConCero`): escribe los casos que faltan con todos sus valores en cero, como cargas
  a mano, y lo dice («Declarados en cero: C1 (SX, SY)»). Se deshace con Deshacer. En la tabla de
  cargas del elemento esos casos llevan el rótulo «declarado en cero», para que no se confundan
  con un caso vacío. Lo declarado no se toca, y el programa nunca pone un cero por su cuenta
  (la opción C quedó descartada).
- Pruebas: `ui/src/lib/elementos.test.ts` (los casos que faltan, el cero solo a pedido, lo
  declarado intacto); `tests/test_proyecto_planta_pantalla.py::test_columnas_con_distintos_casos_de_carga_dicen_como_completarlos`
  (el 422 y, declarado el cero, el grupo se crea con CM, CV, SX y SY); y el E2E del flujo
  completo, que ahora pasa por el aviso y el botón (captura `flujo_06_casos_incompletos`).

**F11-4, corregido (2026-11-03).** Es presentación de lo que el motor ya entrega; no cambia
ningún estado, número ni texto del motor, y `planta/` no se toca:
- `api/proyecto_planta.py::rechazos_del_motor` lee la respuesta del endpoint de la tipología,
  que la planta ya guarda (`motor.Resultado.respuesta`), y la pasa como `rechazos` en cada grupo
  de `/disenar` y de `/comparar`, **solo cuando el motor no aceptó ninguna geometría**. Los
  campos son los mismos que muestra el diseño individual (`ComparadorAlternativas`):
  - aislada: `discarded` (motivo, recuento y la explicación del ejemplo);
  - combinada: `discard_groups` (rótulo y aspecto, recuento, causa principal, ejemplo y
    referencias) y `unresolved_groups`; una geometría puede tener varias causas, y se dice que
    los recuentos no se suman;
  - conectada: `rejections_by_reason` con el titular del motor, que trae su diagnóstico
    (`connected_diagnosis`), y como ejemplo el primero de cada motivo en la muestra `rejected`.
    Un motivo sin ejemplo en la muestra queda sin ejemplo: no se inventa.
  Los motivos van de más a menos frecuente.
- Si los rangos los estimó el programa (`auto_ranges`, o algún rango en planta sin declarar),
  se avisa que no haber hallado una geometría no prueba que no exista, y que en el diseño
  individual del grupo se pueden declarar rangos manuales. No se sugiere ningún valor.
- Pantalla: bloque «Por qué el motor no aceptó ninguna de las N geometrías» en el detalle del
  grupo, y «Rechazo más frecuente» en la tabla del comparador.
- Pruebas: `tests/test_proyecto_planta_pantalla.py` (una aislada imposible: el reparto es el
  del propio `/api/design`, en `/disenar` y en `/comparar`; conectada y combinada desde una
  respuesta escrita a mano; sin rechazos cuando hay aceptadas o error), y
  `ui/src/components/RechazosMotor.test.tsx`. Quitando el orden por recuento, la prueba falla.

## 4. Pruebas

| Suite | Resultado (2026-11-03) |
|---|---|
| pytest completo | 2945 pasan, 4 omitidas (10 min) |
| Vitest | 174 pasan (29 archivos) |
| `tsc` y build | sin errores |
| E2E, suite completa (31) | 30 pasan en la corrida completa (32,6 min); `productividad` «aislada por casos» se pasó de los 5 min de espera del diseño por la carga de la máquina y pasa sola (2,3 min). El flujo completo, 6,7 min |

**La máquina.** 8 GB de memoria con unos 350 MB libres durante la suite: los E2E más pesados
tardan el doble y alguno llega al límite de espera. No es un defecto del programa, pero hay que
tenerlo en cuenta al leer un fallo por tiempo. Y la suite no debe correr con el programa abierto
desde `Abrir programa.bat`: usa el mismo puerto 8000 y Playwright lo reutiliza (una corrida
falló entera cuando ese servidor se cerró a mitad).
