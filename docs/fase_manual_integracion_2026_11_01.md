# Integración del flujo manual de planta · 2026-11-01

Encargo del proyectista: completar el flujo manual y comprobarlo con ETABS; permite abrir
ETABS. No se activa Anthropic. Se mantienen pendientes las placas con columnas de borde,
el valor definitivo de holgura y el nuevo criterio de búsqueda de vecinos.

## Pantallas y persistencia

- Nueva pestaña **04 Proyecto completo**, manteniendo el diseño individual en 03.
- El botón **Extraer cargas de ETABS** de 02 conduce a la nueva pantalla.
- Materiales declarados por el proyectista; sin resistencias ni pesos supuestos en el borrador.
- El archivo v2 completo conserva grupos, peticiones, criterios, plantillas, registro y origen
  de migración. Terreno y Columnas siguen editando sus partes del mismo proyecto.
- Guardar deriva las peticiones y valida en el servidor. Abrir valida v2 o migra v1.
- La conversión de unidades usa `/proyecto/unidades`; requiere un proyecto completo validable.
- Las cargas ETABS conservan origen y correspondencia. Una edición manual cambia su origen a
  manual, evitando atribuir a ETABS valores que ya editó el proyectista.

## Importación

El usuario introduce la ruta, lee una copia, revisa geometría, superposiciones y elementos
no importables, elige cuáles importar, confirma casos y revisa el antes/después de las cargas.
Aplicar y la importación de elementos quedan en el registro. Las reacciones ambiguas se
muestran y no se asignan al más cercano. Ninguna superposición identifica por sí sola la
pertenencia estructural de una columna a una placa.

Al cambiar el proyecto o la correspondencia, la vista previa anterior no se puede aplicar.
Una respuesta tardía no reemplaza un proyecto que se editó durante la operación.

## Agrupación y diseño

- El proyectista selecciona miembros en orden y tipología. Las placas no son seleccionables.
- Formulario para rangos, ganchos, recubrimiento superior y declaraciones principales de la
  conectada. Los datos específicos adicionales pueden editarse en la petición avanzada.
- Crear deja el grupo pendiente. Aprobar es una acción distinta; no equivale a CONFORME.
- Editar sus datos lo devuelve a pendiente y retira la alternativa seleccionada.
- Comparación de opciones, incluida una opción de aisladas separadas; no guarda alternativas.
- Diseño secuencial de grupos aprobados, con rótulos del servidor, volumen, acero, pendientes,
  trazas e interferencias. Se marca el cálculo anterior cuando cambian los datos.
- La conformidad de algunos grupos no se presenta como conformidad de una planta incompleta.

Ruta aditiva: `/api/planta/grupos/manual`. No se cambia el contrato de diseño existente.

## Comprobación real de ETABS

Modelo: `D:\Practicas ING AYALA\MOD 01 1908 V1 PLACA 1a.EDB`.
La ejecución del 2026-11-01 duró 630,6 s, de los que 546 s correspondieron al análisis de la
copia. Se leyeron 92 apoyos, 32 empotrados. Se contrastaron reacciones de base de Carga Muerta,
Peso Propio, Carga Viva, Sismox, Sismoy, CM y CV. El SHA-256 del original permaneció idéntico.
El resultado local queda en `.pytest_cache/manual_etabs_20261101.json` (no versionado).

Defecto de compatibilidad encontrado y corregido: la tabla Base Reactions puede omitir
StepType cuando se muestran solamente casos estáticos. Es la única columna que se trata
como opcional; no se rellenan fuerzas, momentos ni coordenadas ausentes. Hay prueba de
regresión en `tests/etabs/test_base_sin_paso.py`.

No se han asignado datos de suelo al edificio real ni emitido un diseño de su cimentación.
Las pruebas de diseño utilizan el ejemplo de Aragón ya existente en las pruebas del proyecto.

## Validación

- Batería Python completa, incluidos `tests/freeze`: **2898 aprobadas, 3 omitidas**,
  en 2294,23 s. Se ejecutó sin bytecode ni caché de pytest.
- Después de añadir las últimas dos pruebas de contrato, ejecución focalizada final:
  **6 aprobadas** (`tests/planta/test_manual.py` y `tests/etabs/test_base_sin_paso.py`).
- Vitest completo: 165 aprobadas antes de añadir el caso de error del servidor; las cinco
  pruebas finales del panel, incluido ese caso, también aprobadas.
- TypeScript, ESLint de los archivos de interfaz modificados y build de producción aprobados.
  Vite conserva el aviso de tamaño de algunos paquetes; no impide compilar.
- Navegador: **2 aprobadas** en `ui/e2e/planta_manual.e2e.ts`, con API local real. Una crea,
  aprueba, diseña, guarda y reabre un grupo. La otra importa geometría y confirma y aplica
  CM/CV/Sismox/Sismoy usando la lectura real guardada de ETABS. Solo se sustituye la llamada
  que volvería a abrir ETABS; conversión, asignación y aplicación pasan por la API real.
- Tres mutaciones deliberadas detectadas: editar sin retirar aprobación, actuar sin registrar
  y exigir StepType en una tabla estática que no lo incluye. Se mutó código en memoria;
  no se cambió el código durante la batería completa.

La fixture de diseño está versionada en `ui/e2e/fixtures/planta_manual.zapata.json`, derivada
del ejemplo Aragón de `tests/planta/test_c2_motor.py`. La prueba de importación usa la lectura
local reciente o, si no existe, la lectura ETABS ya versionada en `tests/etabs/datos/`.
Ninguna prueba de esta entrega llama a Anthropic. La comprobación manual del registro es
independiente del cálculo: crear y aprobar producen dos entradas; al reabrir se conservan
ambas, los miembros, la petición y la aprobación, pero se exige recalcular los resultados.

## Pendiente

No se cierra C4 ni se certifica el diseño del edificio real. Faltan los datos de ingeniería
del proyecto y las decisiones pendientes indicadas al inicio. La memoria contextual no es
entrenamiento estadístico. La entrega queda en `claude/agente`, sin push ni integración a main.
