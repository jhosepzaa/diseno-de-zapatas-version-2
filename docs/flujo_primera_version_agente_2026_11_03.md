# Flujo hacia la primera versión con agente · 2026-11-03

Actualización 2026-11-05: el caso activo es el edificio de cuatro niveles. Lindero completo
y calle junto al eje 1 confirmados; escala inferida y correcciones integradas en la revisión.
Borrador listo para abrir, alcance y siguientes pasos en
`continuacion_lindero_4niveles_2026_11_05.md`. Las referencias a Juliaca conservan su historial.

## Flujo del programa

```mermaid
flowchart TD
    A[ETABS 22: geometría y reacciones] --> C[Proyecto: terreno, materiales, elementos, cargas y grupos]
    B[Plano CAD: lindero revisado y alineado] --> C
    C --> D[Herramientas de planta: candidatas, comparador y lotes]
    D --> E[Motor: aislada, combinada y conectada]
    E --> F[Resultados, trazas, contención e interferencias]
    C --> G[Agente de Claude: consulta herramientas y explica]
    F --> G
    G --> H[Tarjetas de propuesta]
    H --> I[Proyectista: Aceptar o Rechazar]
    I --> C
```

El programa se usa también en modo manual. El agente no realiza las verificaciones ni
escribe parámetros de ingeniería; una propuesta solo se aplica mediante la acción del
proyectista. El registro y los estados del motor se conservan.

## Estado comprobado

Navegación vigente tras incorporar la integración aprobada de `main` (`a4b464e`):

1. **01 Terreno:** lote, revisión del lindero, suelo, materiales y unidades.
2. **02 Columnas y Placas:** elementos e importación/revisión de ETABS.
3. **03 Cimentaciones:** datos de grupo, aprobación, comparación y diseño por lotes.
4. **04 Agente:** conversación y tarjetas, con el mismo borrador del proyecto.

«04 Proyecto completo» queda histórico: duplicaba ETABS, grupos y archivos con un
borrador distinto. La revisión del lindero se conserva en 01 y se guarda también en
archivos incompletos, sin inventar suelo para guardarlos.

| Bloque | Estado |
|---|---|
| Modelo de proyecto y archivo v2 | Implementado |
| ETABS 22 y herramientas de planta | Implementados y probados; modelo real leído |
| Interfaz manual completa de planta | Integrada y probada con API real |
| Lindero de este proyecto | Alcance, I2–P3 y superposición de trabajo aprobados; contorno en ejes ETABS preparado, discrepancias aplazadas |
| Revisión del lindero en 01 Terreno | Integrada: carga, vista previa, aceptación y archivo con fuente y trazas |
| Lector CAD genérico dentro del programa | Pendiente; la revisión del DWG se hizo con herramientas locales de desarrollo |
| Agente: servidor, herramientas y tarjetas | Implementados y probados con respuestas simuladas |
| Panel de conversación en la aplicación | Montado y sincronizado; aceptación, rechazo y protección ante cambios probados localmente |
| Contratos F11 del agente | Recubrimiento superior exigido al proponer y aceptar combinadas; posición no declarada elegida por el programa; pendientes tomados de la guía única de la API |
| Adaptación P12 de planta/agente | Placa rectangular y anclaje por elemento propagados en la rama de planta; UI/E2E con placas posteriores; integración en main espera el diff de freeze del motor |
| Alcance reformulado el 2026-11-05 | Columnas y muros rectos de concreto/albañilería; se añade corrida como objetivo de desarrollo, todavía sin motor; placas irregulares fuera de esta etapa |
| Evaluación con Claude real (C4) | Preparada, no ejecutada; sigue pendiente la clave |

## Siguiente trabajo

1. Usar el contorno en ejes ETABS aprobado para continuar. Conservar las discrepancias
   aplazadas, integrar en pantalla la placa rectangular admitida por P12-1 y completar los datos declarados antes
   del diseño real. Ver `alineacion_cad_etabs_juliaca_2026_11_03.md`.
   Placas en L e irregulares quedan fuera de esta etapa; el estado de P12 está en
   `p12_derivacion_elementos_agente_2026_11_04.md`.
2. Revisión del lindero integrada: cargar el archivo preparado, revisar y aplicar al
   borrador, con fuente, unidades, alcance, transformación y trazas conservados. La lectura
   directa de DWG sigue pendiente; no se amplían las herramientas del agente. Ver
   `revision_lindero_integrada_2026_11_03.md`.
3. Panel integrado y pruebas locales cerrados. Mantener las protecciones de revisión al
   añadir el futuro lector CAD. La adaptación al flujo vigente y F11 se documentan en
   `cierre_f11_agente_2026_11_03.md`.
4. Compatibilidad del cliente contrastada con documentación oficial; el modelo sigue
   configurable. Sin solicitudes reales al proveedor mientras no se autorice la evaluación.
5. Con la clave local, ejecutar C4: pruebas de datos faltantes, NO VERIFICADA, esquina,
   superposición, ejemplos conocidos y revisión humana de las conversaciones; medir consumo
   y contrastar el costo con la facturación. Corregir y repetir los casos que fallen.

## Punto para configurar la clave

**Al terminar la integración del panel y sus pruebas locales, antes de C4.** El proyectista
la configura en `ANTHROPIC_API_KEY` del servidor local; no la envía por el chat ni se guarda
en el proyecto, navegador o repositorio. El modelo se declara con `AGENTE_MODELO`.

Los datos del edificio real y el panel son líneas que pueden avanzar por separado. La
primera evaluación con el agente puede usar los ejemplos conocidos aunque falten el EMS
o la alineación del lindero del edificio real. Eso no habilita diseñar el edificio con
datos supuestos. Resolver placas con columnas de borde o entrenar un modelo de aprendizaje
no es condición para la primera versión de alcance limitado a las tipologías actuales.

La primera versión con agente queda lista para prueba asistida tras integrar el panel y
superar la evaluación real; no basta con colocar la clave. No se compromete una fecha ni
se afirma comportamiento del modelo real antes de medirlo.

El entrenamiento de una red neuronal queda aplazado por indicación del proyectista.

La reformulación del 2026-11-05 y sus datos necesarios para el caso nuevo están en
`alcance_columnas_muros_corridas_2026_11_05.md`. Antes de extender este flujo a corridas
hay que definir su contrato con la sesión del motor; este documento no afirma que la
cuarta tipología ya esté implementada.
