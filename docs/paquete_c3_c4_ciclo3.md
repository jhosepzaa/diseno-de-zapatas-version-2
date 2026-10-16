# C3/C4 · paquete del siguiente ciclo

2026-10-16. Fuentes de contrato: [suplemento propio de Codex](contratos_c3_c4_codex_ciclo2.md),
[OpenAPI y capturas reales](contratos/c3_c4_ciclo2/README.md),
[acta técnica](c3_c4_ciclo2_2026_10_16.md).
No se edita el worktree ajeno ni se presupone merge. El contrato compartido histórico
permanece intacto; Claude puede leer este suplemento en `D:\zapata-codex`.
Contrastar primero sus avances actuales para no volver a encargar tareas ya terminadas.

## Codex · P1 · C3-GEOMETRIA-3D

**Objetivo:** resolver distancias libres entre curvas de gancho y tramos rectos,
y publicar geometría de detalle del motor para representar sin cálculos en UI.
**Dependencias:** DTO StandardHookGeometry, envolventes y checks bilaterales actuales;
fuente §§3.3/7.1/7.2/7.6/12.5. Declarar agregado y otras barras relevantes si se
pretende cerrar separación constructiva, sin confundirlo con desarrollo resistente.
**Archivos:** `engine/reinforcement/column_anchors.py`, DTO aditivo en
`engine/domain/column_transfer.py`, reportes/contrato y pruebas independientes.
**Aceptación:** segmentos/arcos y coordenadas por lado; comprobar distancia real
entre superficies, tangencias/retornos y cabida; incertidumbre fuera del detalle
representado conserva NO VERIFICADO. No inventar barras de una jaula completa.
La imagen de un gancho no certifica su desarrollo ni la columna.
**Pruebas:** curvas separadas con cajas que se cruzan, choque real, mínima distancia,
ganchos a distintas cotas, cruce con fuste recto, unidades y coherencia escena/DTO.
**Primera acción segura:** construir oráculo geométrico y casos analíticos de distancia,
antes de sustituir el rechazo conservador por envolventes.

## Codex · P1 · C4-CONTINUIDAD

**Objetivo:** primer componente verificable de continuidad y anclaje longitudinal
de viga, asociado a apoyos/elementos reales, manteniendo la sección separada.
**Dependencias:** posiciones de barras C4, asociación por contexto y detalle bilateral;
fuente §21.12.3.1 y §§12.2/12.5/12.12/12.13. Las cotas y longitudes de apoyos,
terminaciones y demandas por extremos deben declararse; no deducirlas de un dibujo.
**Archivos:** DTO nuevo en `engine/beam/` o dominio, helper de continuidad en
`engine/reinforcement/`, API/contrato propios y tests. Reutilizar desarrollo en su
orientación correcta, sin copiar el algoritmo vertical como si fuera horizontal.
**Aceptación:** barras continuas realmente identificadas, longitudes disponibles
por extremo, sección crítica y anclaje por mecanismo; límites/empalmes no resueltos
siguen pendientes. complete_beam_design no cambia hasta cubrir todo lo aplicable.
**Pruebas:** apoyo con longitud suficiente/insuficiente, extremo libre, orientación,
ambos signos de momento, ausencia de datos y caso que pasa sección pero falla anclaje.
**Primera acción segura:** matriz de datos/extremos y oráculos normativos, sin tocar
el solver histórico. El N–M general de C3 sigue como tarea posterior de formulación.

## Claude · P1 · UI-C3-ASOCIADA

**Objetivo:** selector y comprobación de interfaz enlazados al cálculo real.
**Dependencias:** tres rutas asociadas y DTO nuevos; petición calculada inmutable.
**Archivos:** cliente/tipos en `ui/src/lib`, formularios y tabla de resultados C3,
fixtures y pruebas según su estructura actual. No editar motor/API de Codex.
**Aceptación:** contexto de la petición calculada; selección por cuatro claves del
motor; display_id solo visible; no hash ni selección por índice en TS. Preservar
el rechazo de fuente editada, elemento inexistente, muro/pedestal no representado,
422 y alternativa rechazada. Mostrar asociación frente a verificación local y estado
de origen; verification=null no produce un panel conforme anterior reutilizado.
**Pruebas:** Vitest con capturas, reordenación, cambio de alternativa, formulario
editado, apoyo equivocado, NO VERIFICADO de origen; API/frontend reales, consola,
teclado y ancho 390 px. No inferir acciones redistribuidas ni propiedades ausentes.
**Primera acción segura:** tipos/cliente y render de provenance/estados desde capturas.

## Claude · P1 · UI-ANCLAJE-Y-MEMORIA

**Objetivo:** entrada de ganchos por cada lado y presentación de checks/reservas,
además del cortante C4 con compresión, y memoria de la misma petición evaluada.
**Dependencias:** StandardHookGeometry, checks de recta/gancho/compresión y Vc de C4;
infraestructura de memoria existente de Claude. No depende de la futura escena 3D.
**Archivos:** formulario/resultados C3/C4, cliente de memoria y tests UI/navegador.
**Aceptación:** distinguir columna/dowels de parrilla, datos por lado y unidades;
no aplicar reducciones ni completar geometría por omisión. Mostrar cola/doblado,
proyección real, separación no demostrada y compresión sin crédito de gancho.
C4 mantiene confinamiento/anclaje pendientes pese a V calculado. No dibujar curvas
ni metrados inventados antes del DTO geométrico del motor. Memoria incluye claves,
elemento/alternativa y estado de la misma evaluación, con formulario editado aparte.
**Pruebas:** casos bilateral, falta de hook, gancho que no cabe, inversión axial,
separación pendiente, tracción axial C4 pendiente, ventana bloqueada, impresión
real y móvil. Registrar evidencia nueva de C3/C4, no atribuirle pruebas históricas.
**Primera acción segura:** tabla por lado y estados usando las capturas, sin cálculos TS.

## Pendientes que requieren tratamiento separado

El mínimo legado Mn sin phi tiene diff de **18 casos/36 claves**, no aplicado;
[alcance y experimento](analisis/c3_c4_ciclo2/impacto_minimo.json).
Si se autoriza corregir consumidores/referencias, preparar cambio dirigido y revisión
por caso, incluidos textos/trazas; nunca regenerar en bloque. No bloquea las tareas
anteriores. También queda pendiente revisar la aplicación del tope sqrt(fc) en
consumidores históricos del capítulo 11; no se propaga desde esta ampliación.

Antes de una integración futura: commits y árboles identificados, contrato revisado,
Python/freeze, UI/Node/tipos/build/lint y recorrido real. Ningún plan autoriza un merge.
