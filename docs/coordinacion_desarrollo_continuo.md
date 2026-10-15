# Coordinación de desarrollo continuo — CIMA

**Actualización 2026-10-15:** la conciliación y el segundo ciclo funcional están
validados; el paquete vigente para los dos ciclos siguientes es
[`paquete_paralelo_claude_codex_2026_10_15.md`](paquete_paralelo_claude_codex_2026_10_15.md).
Prioriza formular transmisión §15.8 y permite a Claude empezar productividad y
pruebas reales de impresión. El plan siguiente conserva la propuesta del 14-10.

2026-10-14. Ciclo 1 implementado sobre `7eb72f5`. Codex mantiene motor/API y
Claude UI/producto en worktrees distintos. No se realizó otro merge ni publicación.
Commits del paquete y resultados reales en
[`desarrollo_ciclo1_2026_10_14.md`](desarrollo_ciclo1_2026_10_14.md).

## Contratos estables y entregas nuevas

UI-D1–D4 y D7–D9 siguen resueltos; D6 sigue como módulo auxiliar. UI-D10/D11
conservan errores por campo y su normalizador. **UI-D5: backend de documentación
implementado, enlace desde la UI pendiente de Claude.** Proyectos `.zapata.json`
y recientes locales continúan disponibles; no se introduce persistencia de servidor.
C1/H2 están aprobados y congelados. H2 no se vuelve a presentar como pendiente.

Diseño, informes, selección de alternativas, trazas `(scope,id)`, esquema 2D/3D,
unidades y D9 mantienen su contrato. Nuevas rutas reales: `/api/load-templates`,
`/api/load-templates/preview`, `/api/documentation`,
`/api/documentation/{document_id}`. Esquemas, unidades, condiciones, error 422 y
capturas reproducibles en [`contratos/ciclo1/README.md`](contratos/ciclo1/README.md).

Codex no reserva archivos de `ui/src` para este paquete. Claude puede trabajar
en `ui/src/lib/api.ts`, `components/LoadCasesEditor.tsx`, `components/Inicio.tsx`
y sus pruebas. Codex conserva `api/productivity.py`, `engine/domain/load_templates.py`
y sus tests. Para integrar se identifica el commit de entrega de cada rama,
se comprueba su estado y se solicita autorización de merge cuando corresponda.
Este documento no autoriza editar el worktree ajeno ni efectuar otro merge.

## Paquete listo para Claude, sin esperar cambios del motor

**C2-UI1, prioridad 1 — propuestas de combinaciones.** Añadir cliente tipado y
selector en `LoadCasesEditor`. Leer catálogo desde API, mostrar fuente/edición,
aplicabilidad y nivel; vincular nombres existentes; previsualizar ambos signos;
permitir editar y confirmar expresamente antes de añadir definiciones. Mantener
casos de todas las columnas en una sola actualización, conservar definiciones
previas, detectar colisiones de nombres y no tocar la petición ya calculada.
Mostrar casos no usados y CV ausente; rechazar presentación de la propuesta como
conjunto completo o conformidad. La entrada en modo directo no admite aplicar
plantillas a cargas ya combinadas. Fallos HTTP deben conservar mensaje y campo.

Aceptación UI: seleccionar y cancelar no cambia el proyecto; confirmar añade solo
las definiciones revisadas; nivel servicio/resistencia produce los factores del
backend; ambos signos visibles; CV `[]` no oculta un CV existente; colisiones y
errores se explican; misma estructura en columnas; navegar/cambiar formulario
no cambia resultados anteriores. Pruebas Vitest con las capturas del ciclo,
prueba HTTP con petición completa y recorrido a 390 px sin controles ocultos.

**C2-UI2, prioridad 1 — cerrar la parte UI de D5.** Mostrar los cuatro enlaces del
catálogo en Inicio; abrir HTML/PDF en pestaña nueva, URL resuelta con la base de
API. `available=false` deja el enlace inactivo con explicación. Conservar aviso
de registros históricos. Pruebas de catálogo vacío/ausente, error HTTP, MIME y
teclado/móvil. D5 se cierra cuando UI y navegación reales estén comprobadas.

**C3-UI1, prioridad 1 — memoria e impresión.** Utilizar la petición calculada y
`alternative_id` seleccionado, comprobar ventana emergente e impresión real,
encabezados/tablas/trazas en las cuatro capacidades. Archivos esperados:
`ui/src/lib/api.ts`, comparadores/vistas y pruebas dedicadas. No convertir
WARNING/NO VERIFICADO en conformidad ni sustituir alternativa inexistente.
Puede empezar con los contratos actuales mientras Codex trabaja en armado.

## Dos ciclos siguientes con trabajo paralelo

| Prioridad / ciclo | Agente | Tarea concreta | Dependencias | Archivos/módulos | Criterios de aceptación | Pruebas requeridas | Puede empezar ahora | Decisión del usuario |
|---|---|---|---|---|---|---|---|---|
| P1 · C2 | Codex | Selección comercial de armado longitudinal de viga, una capa por cara; contrato geométrico versionado | Catálogo de barras existente; revisar §§3.3.2/7.6/21.12 aplicables; recubrimientos, diámetro de estribo y agregado declarados | Nuevo `engine/reinforcement/beam_layout.py`, reutilizar `engine/beam/connecting_beam.py`, `axial_flexure.py`; DTO y tests nuevos | Área suministrada suficiente, barras caben, separación libre y centroides reales trazables; recalcular capacidad con esa geometría; mantener diseño anterior por defecto; declarar alcance de anclaje/detallado pendiente | Reconstrucción independiente de áreas/d/espacios; caso no caben; tracción/compresión/flexión con rutinas existentes; API y regresión de tres tipologías | Sí: formulación y contrato; implementación al sustentar aplicabilidad | Solo si surge interpretación material o cambia salida congelada; no para detalles rutinarios |
| P1 · C2 | Claude | Selector, vinculación y confirmación de plantillas | API v1 y capturas ya entregadas | `LoadCasesEditor.tsx`, `lib/api.ts`, tests | Confirmación explícita, factores solo del backend, cancelación sin mutación, conflictos de nombres visibles | Vitest; error 422; HTTP de diseño; teclado y móvil | Sí, paquete C2-UI1 listo | Ninguna para este alcance |
| P1 · C2 | Claude | Enlaces HTML/PDF de manuales, cierre UI-D5 | Catálogo de documentación ya entregado | `Inicio.tsx`, `lib/api.ts`, `Inicio.test.tsx` | Disponibilidad veraz, URL API, apertura real y aviso histórico | Vitest, HTTP/MIME, navegador/teclado/móvil | Sí, paquete C2-UI2 listo | Ninguna |
| P1 · C3 | Codex | Desarrollo/anclaje de barras de viga y exportación de longitudes verificadas; cantidades sin doble conteo | Geometría C2 estable; revisar §12/§21.12.3.1; reutilizar verificaciones de desarrollo existentes; longitudes/terminaciones declaradas | `development_check.py`, nuevo ayudante de desarrollo de viga, contrato de despiece; métricas conectadas solo como referencia | Longitud disponible frente a requerida por cara/sentido; no asumir gancho; despiece identifica barras y elementos; cantidades derivan solo de longitudes explícitas; conservar métricas/ranking actuales | Casos independientes de desarrollo recto/gancho y longitud insuficiente; suma por barras; solapes viga/zapatas; regresión | Sí: formulación; implementación consume contrato C2 | Solo ambigüedad de anclaje o ampliación que afecte modelo/baseline |
| P1 · C3 | Claude | Validar ventana de memoria e impresión en cuatro capacidades | Contratos de informes actuales, identidad y petición calculada | Comparadores, vistas, `lib/api.ts`, pruebas de memoria | Ventana real imprime alternativa seleccionada, tablas y trazas legibles; estados conservados | Vitest, navegador, impresión/PDF visual, móvil | Sí, no depende del armado C2 | Ninguna |
| P2 · C3 | Claude | Representar armado de viga y tabla de barras desde DTO | Entrega versionada C2; exportación C3 para longitudes | `BeamResultsView.tsx`, `ConnectedResultsView.tsx`, visor 3D y tests | Posiciones/diámetros del motor, alcance pendiente visible; sin inventar barras/anclajes | Fixture contractual, escena 2D/3D, tabla, accesibilidad/móvil | Estructura de componente ahora; datos finales tras C2 | Ninguna para representación del contrato |

El contrato geométrico de viga C2 y el de despiece C3 son **futuros**, sin endpoints
implementados en este ciclo. Cada entrega debe identificar unidades m/m²/mm,
origen de coordenadas, caras, diámetros, número, separación, d real y verificaciones
ejecutadas/pendientes. No se fabrica geometría de anclajes a partir de As requerida.
El despiece no altera silenciosamente las métricas ni el ranking histórico.

## Revisión acotada de líneas de ingeniería

- Armado de zapata aislada ya tiene catálogo, geometría por capas y verificaciones
  de desarrollo: reutilizarlos. La viga calcula As por cara y flexión/axial/cortante;
  falta convertir esa As en disposición comercial verificada. Las métricas conectadas
  ya evitan doble conteo de concreto; su acero de viga es una estimación sin
  anclajes/estribos, no un despiece.
- C1 longitudinal y H2 de punzonamiento están resueltos. H1 mantiene comparación
  literal de fy convertido; alterar la interpretación de grado requiere decisión.
- Base de columna/aplastamiento/dowels: siguiente prioridad A tras el armado;
  requiere formular transferencia y datos de columna/pedestal, áreas y fuerzas,
  contrastar §15.8 y crear benchmarks. No se afirma implementado por este ciclo.
- Despegue conectado, desplazamiento lateral/torsión y zapatas colgadas requieren
  formular reparto/equilibrio propios y contrastarlos antes de emitir verificaciones.
  TBD-C11 sigue condicionado a superestructura; C12 conectado requiere ampliación
  de análisis. El concreto solo de la combinada se conserva; admitir Vs necesita
  su propia formulación y decisión cuando cambie el criterio aprobado.
- Viga apoyada en suelo sigue rechazada; elegir interacción viga/suelo exige modelo
  y parámetros geotécnicos declarados. Zapata corrida, losa y muros necesitan sus
  modelos/benchmarks; columna circular necesita geometría crítica propia. Preparar
  especificaciones después de los contratos de armado; no habilitar formularios
  que simulen estas capacidades. Los benchmarks Aragón/Wight/Structville se conservan.
- Proyectos locales y memorias HTML ya existen. La ventana de impresión queda
  como prueba funcional prioritaria. CAD/DXF, múltiples cimentaciones y paquete de
  instalación se programan después de geometría/exportación verificadas. No se
  introduce un contrato de presupuesto sobre acero aún estimado.

## Controles compartidos en cada entrega

Ejecutar tests nuevos y afectados, freeze sin regeneración, y suite Python completa
cuando cambie contrato compartido/motor. Claude: Vitest, tipos, build, lint y
navegador con API real; confirmar identidad de alternativa, errores de consola,
estados/trazas y móvil. Exportar capturas con commit de origen; no reemplazan
baselines. Todo cambio numérico congelado se presenta por caso/claves con evidencia
y aprobación dirigida. No se requiere una auditoría general para estos paquetes.
