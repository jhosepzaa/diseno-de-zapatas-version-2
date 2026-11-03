# Flujo hacia la primera versión con agente · 2026-11-03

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

| Bloque | Estado |
|---|---|
| Modelo de proyecto y archivo v2 | Implementado |
| ETABS 22 y herramientas de planta | Implementados y probados; modelo real leído |
| Interfaz manual completa de planta | Integrada y probada con API real |
| Lindero de este proyecto | Alcance confirmado; tramo I2–P3 contrastado pero todavía sin confirmación de trazado; alineación CAD–ETABS pendiente |
| Lector CAD genérico dentro del programa | Pendiente; la revisión del DWG se hizo con herramientas locales de desarrollo |
| Agente: servidor, herramientas y tarjetas | Implementados y probados con respuestas simuladas |
| Panel de conversación en la aplicación | Componente existente, pendiente de montar y sincronizar con el proyecto actual |
| Evaluación con Claude real (C4) | Preparada, no ejecutada; sigue pendiente la clave |

## Siguiente trabajo

1. Terminar la definición del lindero: el contraste en AutoCAD no demuestra el tramo
   I2–P3. No sustituirlo por una cara de muro sin confirmación. Después, contrastar referencias
   comunes con ETABS y mostrar una superposición antes de aplicar coordenadas al proyecto.
2. Llevar la lectura y la vista previa del lindero a la aplicación. La extracción local de
   este DWG no equivale todavía a un importador CAD general ni a una herramienta del agente.
   Conservar fuente, unidades, alcance confirmado y transformación; revisar el contrato antes
   de ampliar las herramientas permitidas al agente.
3. Integrar el panel del agente, sincronizar los cambios manuales y proteger las tarjetas
   frente a cambios posteriores del proyecto. Probar conversación simulada, aceptación,
   rechazo, registro, errores y funcionamiento sin clave en la aplicación completa.
4. Revisar la configuración y compatibilidad del cliente Anthropic y elegir el modelo de
   configuración. Sin solicitudes reales al proveedor mientras no se autorice la evaluación.
5. Con la clave local, ejecutar C4: pruebas de datos faltantes, NO VERIFICADA, esquina,
   superposición, ejemplos conocidos y revisión humana de las conversaciones; medir consumo
   y contrastar el costo con la facturación. Corregir y repetir los casos que fallen.

## Punto para configurar la clave

**Al terminar la integración del panel y sus pruebas locales, antes de C4.** El proyectista
la configura en `ANTHROPIC_API_KEY` del servidor local; no la envía por el chat ni se guarda
en el proyecto, navegador o repositorio. El modelo se declara con `AGENTE_MODELO`.

Los datos del edificio real y el panel son líneas que pueden avanzar por separado. La
primera evaluación con el agente puede usar los ejemplos conocidos aunque falten el EMS
o una confirmación del lindero del edificio real. Eso no habilita diseñar el edificio con
datos supuestos. Resolver placas con columnas de borde o entrenar un modelo de aprendizaje
no es condición para la primera versión de alcance limitado a las tipologías actuales.

La primera versión con agente queda lista para prueba asistida tras integrar el panel y
superar la evaluación real; no basta con colocar la clave. No se compromete una fecha ni
se afirma comportamiento del modelo real antes de medirlo.
