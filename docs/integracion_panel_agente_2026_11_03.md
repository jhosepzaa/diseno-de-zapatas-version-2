# Panel integrado del agente · 2026-11-03

**Actualización tras F11:** el panel vive ahora en **04 Agente**, sobre el borrador único
de `main`; 03 se llama **Cimentaciones**. «04 Proyecto completo» no se monta porque
duplicaba ETABS, grupos y archivo con otro borrador. El montaje descrito abajo queda como
historial de la primera entrega. Los contratos del agente y su validación se actualizan en
`cierre_f11_agente_2026_11_03.md`.

El panel de conversación se monta en **04 Proyecto completo**, conectado al mismo
proyecto que se edita manualmente. Antes de activarlo se muestra el aviso de privacidad
y se valida el proyecto completo. Sin credenciales el modo manual sigue disponible.
No se ha llamado a Anthropic ni evaluado el comportamiento del modelo real.

## Sincronización y aprobación

Antes de un mensaje se sincronizan las ediciones manuales con la sesión. Cada propuesta
conserva una revisión de los datos que la originaron. Si esos datos cambian, su botón
Aceptar se deshabilita y el servidor rechaza una aceptación antigua con 409. Se puede
rechazar una tarjeta antigua y conservar la decisión en el registro actual.

Una respuesta tardía no reemplaza ediciones hechas mientras se esperaba. Un candado
por sesión impide que un mensaje, una sincronización y una aceptación se pisen; el
indicador de herramienta sigue accesible. La validación final precede a marcar una
tarjeta como aceptada o rechazada. No se aplican acciones automáticamente.

Aceptar o rechazar cambia el registro y por ello la revisión: las otras tarjetas
pendientes también exigen revisión. Esto es protección de la interacción, no un cambio
de los estados de ingeniería. Las evaluaciones guardadas se invalidan al sincronizar
otro proyecto. Las herramientas y las prohibiciones de datos de ingeniería se conservan.

Los campos aditivos `revision` y `revision_proyecto` son cadenas de identidad, no
parámetros numéricos. La API admite clientes anteriores sin revisión de petición; la
comprobación de revisión de la tarjeta sigue siendo obligatoria al aceptarla. No se
modifican los contratos del motor, `api/unit_fields.py` ni los congelamientos.

Las sesiones y las tarjetas pendientes siguen viviendo en memoria del servidor local.
Finalizar la conversación cierra la vista de esa conversación; las decisiones ya
respondidas permanecen en el proyecto y se conservan al guardar el archivo v2.

## Validación local

- Python de agente y auditoría de campos de API: 67 pruebas aprobadas.
- Geometría y verificación de elementos utilizadas en la revisión de Juliaca: otras
  24 pruebas existentes aprobadas.
- Vitest completo: 170 pruebas aprobadas en 28 archivos.
- TypeScript, ESLint de archivos modificados y build aprobados; Vite conserva su aviso
  de tamaño de algunos paquetes.
- Dos recorridos de Chrome contra la API real y conversación simulada aprobados:
  propuesta sin aplicar, aceptación, descarga v2 y registro; edición manual, tarjeta
  anterior inhabilitada, sincronización y rechazo de la nueva.
- Tres mutaciones detectadas: aceptar tarjeta de otro proyecto; consultar el modelo con
  revisión antigua; aplicar en interfaz una aceptación tardía sobre una edición manual.
  Las mutaciones se ejecutan en memoria o mediante transformación de Vite, sin dejar
  código mutado en el repositorio.

La primera comparación del navegador confrontaba el JSON crudo del ejemplo con el
JSON normalizado de Pydantic y detectó campos por defecto añadidos. Se corrigió la
prueba para comparar la misma normalización antes y después; se conserva la igualdad
completa de elementos, materiales y qa. Los dos recorridos finales pasan.

No se ha ejecutado la batería completa de ingeniería en esta entrega. La última completa
registrada es la del cierre manual del 01-11. Antes de integrar en main sigue siendo
obligatorio ejecutar Python completo con freeze, Vitest y build. Esta entrega queda en
la rama de planta, sin push ni integración a main.

## Reproducir los recorridos sin proveedor

Desde la raíz, con el intérprete Python del proyecto:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:AGENTE_PRUEBA_LOCAL='1'
py -3 -B -m tests.agente.servidor_integracion
```

El servidor sirve `ui/dist` y la API en **127.0.0.1:8023**, exclusivamente para pruebas
locales. En otra consola, desde `ui`:

```powershell
$env:E2E_BASE_URL='http://127.0.0.1:8023'
$env:E2E_CHANNEL='chrome'
$env:E2E_AGENTE_SIMULADO='1'
npx playwright test e2e/agente_integrado.e2e.ts
```

El servidor de prueba sustituye únicamente la conversación por una propuesta de nombre
del ejemplo; no utiliza una clave ni contacta al proveedor. No usarlo con proyectos
reales ni confundirlo con el servidor normal del programa.

## Puerta hacia C4

La integración local permite pasar a la evaluación real cuando el proyectista decida
configurar `ANTHROPIC_API_KEY` en el servidor normal. No enviarla por el chat. El modelo
se configura con `AGENTE_MODELO`. La revisión de documentación oficial del 03-11 confirma
los nombres de modelo y opciones que usa el cliente existente:
[modelo configurado](https://platform.claude.com/docs/en/models/opus-5-5/overview) y
[respaldo ante rechazo](https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback).
No se cambian por esta revisión.

Autenticación, acceso de la cuenta, pruebas de trampa, comportamiento real, consumo y
costo siguen sin medir. C4 continúa pendiente. La memoria contextual existente no es
entrenamiento estadístico ni aprendizaje automático de los pesos del modelo.
