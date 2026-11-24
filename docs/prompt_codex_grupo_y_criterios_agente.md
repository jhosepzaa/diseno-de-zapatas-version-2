# Encargo a la sesión de planta: contratos de la Fase 14 y criterios del agente · 2026-11-14

Para pegar en la sesión de planta (rama `claude/agente`, `D:/zapata-codex`). Antes, integrar `main` en la rama.

---

Recibe `main` en `claude/agente`. Trae tres rutas nuevas del motor y un documento de criterios de diseño para el agente.
Usa el motor sin modificarlo; si te falta algo del motor o de un contrato, pídelo en el registro de coordinación.

## 1. Contratos disponibles (todos en `api/schemas.py`, respuesta en SI)

| Ruta | Petición | Respuesta | Para qué |
|---|---|---|---|
| `POST /api/design-footing-axis` | `FootingAxisDesignRequest` | `FootingAxisDesignResponse` | Eje de zapatas al ras unidas por una viga (E1, E2, E4). `axis` X o Y; cada zapata con `along_m`, `across_m`, `edge` INICIO/FIN, `transverse_edge` MIN/MAX y holguras |
| `POST /api/design-plain-strip` | `PlainStripDesignRequest` | `PlainStripDesignResponse` | Cimiento corrido simple o ciclópeo bajo un tramo de muro (E5, C1 a C3), con sus nudos (`WallNodeInput`) |
| `POST /api/design-footing-group` | `FootingGroupDesignRequest` | `FootingGroupDesignResponse` | Grupo de zapatas con vigas en X y en Y (E7). Cada zapata con `x_m`, `y_m`, `edge_x`, `edge_y` (MIN/MAX), `clearance_x_m`, `clearance_y_m`; cada viga con `label`, `a`, `b` y sección propia opcional (`beam`; sin ella, la común) |

Las tres:
- aceptan los tres modos de carga, incluido `combination_set = "E060_E030"`, y las unidades de la petición (están
  clasificadas en `api/unit_fields.py` y registradas en `/api/units/rewrite` como `eje_zapatas`, `corrido_simple` y
  `grupo_zapatas`);
- verifican las dimensiones si se declaran las tres (B, L, h) de TODAS las zapatas y las buscan si no se declara
  ninguna;
- devuelven `status` (CheckStatus crudo), `status_label`, `checks` con `scope`, `discard_reasons` y
  `stopped_because` cuando no hay solución.

La columna en tracción (E6, contrapeso) no tiene ruta: la resuelve el motor dentro de cualquier zapata de una columna.

## 2. Botón «Proponer toda la cimentación»

Sustituye, donde el motor ya lo entrega, el doble lindero con corridas armadas por la solución de E1:
1. Cada eje de columnas contra un lindero → `design-footing-axis`.
2. Cada tramo de muro entre zapatas → `design-plain-strip`.
3. Una columna de esquina o de lindero que es el ala de un muro y queda en tracción con el sismo → grupo con
   `design-footing-group`, armado según `docs/criterios_diseno_para_agente.md` §2.5 (viga bajo el muro hasta la
   siguiente columna del muro; un muro corto con sus dos alas se une a una columna pesada más; sin mallas largas
   cerradas).

Las columnas a menos de ≈ 1,5 m siguen en combinadas: el grupo todavía no las admite.

Rotula como SUPUESTO todo lo que el botón ponga sin dato (sección de viga, ganchos, barra vertical) y no declares
μ, FS, k_s ni la rigidez de E.060 §15.2.6.

## 3. Lo que debe aprender el agente

Añade a `agente/conocimiento.py` fichas con estado `decidido` y fuente `docs/criterios_diseno_para_agente.md` para:
- E4 a E9, con su situación, su solución y su ruta (E8: la viga toma la flexión de la zapata en su dirección; E9: sin
  deslizamiento ni volteo en zapatas atadas por vigas), la cuantía máxima de §21.5.2.1 en las vigas y C3;
- cómo reconocer las alas de un muro (§1 del documento) y cómo armar el grupo del eje 8 (§2.5);
- lo que todavía no se resuelve (§3), para que no lo prometa.

Una ficha explica y propone; no levanta un FAIL ni un NO VERIFICADO, y no convierte un supuesto del ensayo en dato del
edificio. Las dimensiones del ensayo del eje 8 (2,6 × 2,6 × 1,2 m, vigas de 0,30 × 0,90) no son resultados del
proyecto.

## 4. Al terminar

Registra la entrega en el documento de coordinación y avisa para integrarla en `main`.

---

## Actualización del 2026-11-15 (hecha en `main` a pedido directo del proyectista)

Para que «Proponer toda la cimentación» resolviera el edificio entero, la sesión principal tocó archivos de la planta.
Al recibir `main`, revisa y conserva:

- `planta/grupo_zapatas.py` (nuevo): la regla T5, un sistema de zapatas y vigas con zapata bajo muro, muros y escalera
  sobre vigas, ejes enteros entre linderos opuestos, supuestos rotulados y declaraciones desde la plantilla
  `grupo_zapatas` (`stiffness_declared`, `tension_punching_declared`, `factored_uplift_declared`,
  `supuestos_confirmados`). La geometría hallada queda guardada en el grupo (`fijar_geometria`).
- `planta/total.py`: T5 corre antes que las demás reglas; lo que no resuelve sigue con T1, R1, T3 y T4.
- `planta/modelo.py`, `derivacion.py`, `huellas.py`, `motor.py`, `evaluacion.py`, `pendientes_total.py`,
  `unidades.py`, `herramientas.py`: la tipología `grupo_zapatas` y la regla `T5`.
- `etabs/elementos.py::proponer_lote` y `POST /api/planta/etabs/lote/propuesta`: el lindero de partida desde el
  contorno del modelo; `EtabsPanel.tsx` lo toma si el proyecto no tiene lote y lo ofrece si tiene otro.
- `ui/src/agente/ProponerTodo.tsx`: panel de declaraciones del proyectista y tablas de zapatas y vigas del sistema.
- Pruebas: `tests/planta/test_grupo_zapatas.py`, `tests/etabs/test_lote_propuesta.py`.

Para el agente: fichas de `docs/criterios_diseno_para_agente.md` §5. Las lecturas de
`docs/fase14_cimentacion_como_sesion17.md` §9.4 quedaron confirmadas el 2026-11-16 como E10 a E13; E10 sigue siendo
una declaración por proyecto que el agente propone y no marca.

---

## Actualización del 2026-11-17 (hecha en `main` a pedido directo del proyectista)

«El programa tiene que saber distinguir cuáles son placas y cuáles son muros, con el material de cada elemento que se
encuentra en el ETABS.» Cambios en archivos de la planta, a revisar y conservar al recibir `main`:

- `etabs/lector_api22.py`: lee el material de cada muro (`GetWall`) y su tipo (`PropMaterial.GetMaterial`).
- `etabs/elementos.py`: `BordeMuro.material` y `tipo_material` (con valor por defecto, para que las lecturas
  archivadas antes sigan abriéndose); el pier de albañilería se propone como `muro` y el de concreto como `placa`.
- `ui/src/agente/PrepararEdb.tsx`: marca solos los muros de albañilería y los apoyos de ETABS sin elemento.
- `planta/total.py`: aviso de diagnóstico si las cargas verticales del sismo no suman casi cero (falta un apoyo,
  típicamente la escalera); no cambia estados. Texto más claro del aviso de lectura EDB sin preparar.
- Pruebas: `tests/etabs/test_elementos_material.py`.
- (mismo día, decisión A del proyectista) `planta/grupo_zapatas.py`: el núcleo —dos zapatas bajo muro que las reglas
  unirían por dos pares de columnas— se funde en una zapata combinada; traza NO VERIFICADA con TBD-C18 para la losa
  entre los muros. El agente debe cargar `docs/criterios_diseno_para_agente.md` §6 (decisiones de este día para todos
  los proyectos). Pruebas: `tests/planta/test_grupo_zapatas.py::test_el_nucleo_lleva_una_sola_zapata_combinada`.
- (2026-11-18) TBD-C18 cerrado: `engine/foundation/inner_planes.py` y `GroupFooting.inner_elements` (motor y API, sesión
  principal). En la planta, la zapata del núcleo no lleva carga propia (su muro principal va como carga con la marca
  `MARCA_MURO_PRINCIPAL`) y envía sus piezas interiores; la traza del núcleo pasa a INFO.
- (2026-11-19, pedido directo del proyectista) `etabs/lector_api22.py`: la copia temporal del modelo (`%TEMP%\etabs22_*`)
  se borra al terminar cada lectura, también si falla; al empezar se limpian los restos de más de 6 h. Una
  `carpeta_temporal` dada por quien llama no se toca. Pruebas: `tests/etabs/test_copia_temporal.py`.
- (2026-11-19, decisión del proyectista) `planta/grupo_zapatas.py` y `planta/total.py`: fila exterior del edificio
  que no toca el lote. Su columna conserva la viga de R-L si su zapata ya está en un sistema, y su zapata se evalúa
  centrada y al ras del lote (`clearance`), quedando la de menor volumen (`fila_exterior`, `con_fila_exterior`,
  `posicion_al_lote`, `elegir_posicion`). Sin solución, cada elemento muestra la causa del sistema. Pruebas:
  `tests/planta/test_grupo_zapatas_fila_exterior.py`. El agente carga `docs/criterios_diseno_para_agente.md` §7.
- (2026-11-20, pedido directo del proyectista: «falta la parte del diseño de acero») Fase 15. Cambios en archivos de
  la planta, a conservar al recibir `main`:
  - `planta/modelo.py`: `Terreno.sistema_x` y `sistema_y`;
  - `planta/grupo_zapatas.py`: `lateral_system_x/_y` en la petición, `vigas_cortas`, `fundir`, marca
    `MARCA_COLUMNA_PRINCIPAL` y la traza `fusion_*`;
  - `planta/total.py`: la fusión AC-7 en `resolver_t5` y el acero en el `detalle` (barras, estribos, anclaje, planilla);
  - `api/planta_corridas.py`: `acero` por grupo en `/disenar`;
  - `ui/src/agente/ProponerTodo.tsx`: tablas de acero y planilla.
  El agente carga `docs/criterios_diseno_para_agente.md` §8. Pruebas: `tests/test_fase15_detallado_vigas.py`.
- (2026-11-23, decisión M5 del proyectista, «SUPUESTO en la planta») `planta/ganchos.py` (nuevo), `planta/derivacion.py`
  (`peticion_efectiva` llama a `completar_ganchos` antes de las barras) y `planta/evaluacion.py` (traza
  `*.ganchos_supuestos`): sin declaración, gancho de 90° en la parrilla INFERIOR de aislada, combinada, corrida y
  conectada, marcado en la petición (`ganchos_supuestos`) y rotulado SUPUESTO (INFO). Lo declarado prevalece. La
  combinada y la corrida reciben esos ganchos por la API (`search.hook_type_longitudinal/_transverse`, sesión
  principal). `baseline_proyecto.json` regenerado con aprobación (solo estados). Pruebas:
  `tests/planta/test_ganchos_supuestos.py`; `tests/planta/test_c2_motor.py` admite la nueva entrada INFO.
  Documento: `docs/mejoras_evaluacion_externa_m1_m10.md`.
- (2026-11-23, decisión M9 del proyectista) `planta/tabla_cargas.py` (nuevo), `api/planta_tabla_cargas.py` (nueva
  ruta `POST /api/planta/tabla-cargas`, montada en `api/server.py`) y `ui/src/components/TablaCargasPanel.tsx`
  (botón «Importar tabla de cargas» en Columnas y Placas): tabla de cargas por columna al proyecto, momentos en la
  convención del programa, sismo por dirección a nivel de resistencia confirmado al importar. Pruebas:
  `tests/planta/test_tabla_cargas.py`. Documento: `docs/mejoras_evaluacion_externa_m1_m10.md` §M9.
- (2026-11-23, decisión M2 del proyectista, sesión principal) `/api/design-strip` puede devolver
  `designed_as = "combinada"` con `strip_fallback_note`: sin corrida aceptada por L ≤ 10B, verifica el mismo modelo
  bajo el muro como zapata combinada. La forma de la respuesta no cambia (mismas filas y huellas); la planta puede
  mostrar el rótulo y la nota.
- (2026-11-23, pedido directo del proyectista: «todas esas indicaciones adjúntalas en las instrucciones del agente»)
  `agente/conocimiento.py`: ficha `evaluacion_externa_m1_m10`; `agente/instrucciones.py`: párrafo que la remite;
  `docs/criterios_diseno_para_agente.md` §9. `tests/agente/test_conocimiento.py` cuenta 21 fichas. A conservar al
  recibir `main`.
- (2026-11-24, decisión del proyectista, solución A) `planta/grupo_zapatas.py`, `planta/total.py` y `planta/motor.py`:
  si la fusión AC-7 dejaría el sistema con una sola zapata o sin vigas, no se funde. Se entrega el sistema con las
  vigas cortas NO VERIFICADAS, sin `lateral_system_x/_y` en la petición (marca `vigas_cortas_sin_exigencia_sismica`,
  campo de planta que no llega al motor), con la traza `*.ac7_platea` (NO VERIFICADO, cobertura del lote) y una nota.
  `validar_peticion` del grupo devuelve `PLATEA_MOTIVO` en vez del error de validación del motor. Pruebas:
  `tests/planta/test_ac7_platea.py`. El agente: ficha `platea_ac7_solucion_a` (22 fichas) y `docs/criterios_diseno_para_agente.md` §10. La platea (solución B) queda planteada en `docs/propuesta_platea_solucion_b.md`.
