# Corrida armada en planta y arranque directo · 2026-11-08

Se incorpora **main 25aa1a4**, mediante **c17cc13**, a `claude/agente`.
Incluye la entrega del motor d86bb08 y su interfaz 022dbff. No se escribe main,
no se regeneran baselines ni se modifican algoritmos del motor.

## Programa

El programa abre directamente **01 Terreno**. Se retira del flujo la pantalla inicial
de tarjetas por tipología. El proyecto se trabaja en las mismas pestañas; el diseño
individual sigue disponible en **03 Cimentaciones**. Archivos recientes y manuales se
consultan en un menú del espacio de trabajo. La marca CIMA y el riel vuelven a Terreno.

En Cimentaciones, **Corrida armada · líneas importadas** permite revisar las líneas,
declarar recubrimiento superior y crear un grupo **pendiente** de aprobación. La rigidez
arranca como `NO_EVALUADA`; elegir la tipología no responde esa declaración.
El grupo se aprueba o rechaza con los controles existentes, se guarda en v2 y se puede
abrir en diseño individual para calcularlo y generar su memoria de corrida.

## Contrato y correspondencia

- `corrida` es la cuarta tipología del proyecto. Usa `StripDesignRequest`,
  `/api/design-strip` y `/api/report-strip`, conservando literalmente la petición.
- Los miembros del grupo siguen siendo las columnas y los paños físicos de la planta.
  La petición recupera los nudos originales archivados en la importación: **26, 26,
  4, 4 y 4** para las cinco líneas. Las columnas conservan su sección y anclaje;
  los otros nudos entran como `APOYO_SIN_SECCION`, sin sección ficticia.
- **No se suman también las cargas agregadas de los paños.** Cada nudo aparece una vez.
  El traslado a la línea física del muro conserva la resultante con la función existente
  y la decisión aprobada de importación. No se agrega otra excentricidad de inserción.
- Se compara la geometría y las cargas actuales con el archivo fuente. Si se editaron
  sin una nueva distribución nodal, se pide revisarla. Se admite el redondeo de unidades
  publicado por el registro; no se agrega una tolerancia física de distribución.
- Se permiten identificadores renombrados por su `clave_importacion`. Las colisiones
  entre etiquetas de columna y nudo, líneas parciales o mezcladas se rechazan.
- El archivo original SI permanece en el registro al cambiar unidades. También se admite
  migrar el archivo individual v1 de 022dbff, que se rotulaba `combinada` con `strip`,
  a un grupo `corrida`, conservando su exportación original sin pérdida.

La derivación exige coherencia de espesor, posiciones, cargas y número de nudos. La
huella se sitúa desde el primer nudo efectivo y la posición que devuelve el motor.
Contención, secciones ajenas, interferencias y orden del motor siguen siendo los de C2.
La traza identifica la expansión nodal con ámbito `proyecto`; los estados y rótulos
proceden del vocabulario único. El motor decide la clasificación L/B y las verificaciones.

Las rutas nuevas están en `api/planta_corridas.py`; `api/server.py` solo monta ese router.
Se reutilizan utilidades de presentación de la sesión principal sin modificar sus contratos.
Los ocho esquemas del agente admiten la corrida donde corresponde; sus declaraciones
de rigidez, barra/gancho y recubrimiento siguen protegidas. No se llamó a Anthropic.

## Límites que permanecen visibles

- El proyecto importado entregado se conserva **sin grupos creados automáticamente**.
  Que una línea se pueda probar no significa que admita una corrida ni que esté diseñada.
- A/E requieren la entrega posterior de doble lindero para el caso real. Los muros cortos
  B/C/D no se convierten en corridas por elegir el botón.
- Solo se reconstruyen líneas completas de la importación aprobada. No se inventa un
  reparto al modificar paños o cargas. Confinamiento y barra del muro los declara el
  proyectista; sin datos, el anclaje permanece pendiente. M3 sigue archivado.
- La memoria individual de corrida está disponible. **La memoria conjunta** de
  `api/memoria_proyecto.py` aún enumera tres tipologías: pedido registrado a su propietario.
  El botón conjunto queda inactivo si hay corridas aprobadas, con explicación y acceso al
  diseño individual. Se evita un error de servidor o una memoria que omita la corrida.
- Irregulares, concreto simple/ciclópeo y las declaraciones posteriores de L9 quedan fuera
  de este corte. Las notas recibidas sobre c5a6c76 y su corrección posterior se conservan;
  no se confunden con el código aquí validado.

## Validación y entrega

Implementación: **2498619**. Batería completa: **3143 aprobadas y 4 omitidas**, con
freeze y sin fallos; 359 de contratos con una omitida, y 9 focalizadas finales aprobadas
(incluyen la prueba de permisos añadida tras recoger la batería completa). Vitest:
**195/195** en 34 archivos, con límites originales. Tipos, lint y build aprobados.
Cuatro recorridos de navegador aprobados y tres repeticiones sobre la compilación final,
con comprobación de que el menú no tapa controles y revisión visual de capturas.
Servidor temporal detenido. Evidencia: `docs/datos/validacion_corrida_planta_2026_11_08.json`.
Los primeros intentos de Vitest tuvieron problemas del TEMP de Windows/carga simultánea;
la ejecución aprobada usa una carpeta temporal del workspace sin ampliar límites.
Los recorridos se adaptaron al indicador de conexión del encabezado al retirar Inicio.

Reconstrucción independiente: suma de P/Hx/Hy y momentos globales de cada una de las
cinco líneas para CM/CV/SX/SY, sin llamar al traslado probado. Tres mutaciones en memoria
detectadas: duplicar un nudo, cambiar la referencia de momentos y aceptar una distribución
obsoleta. No quedan mutaciones en fuentes o baselines.

Siguiente integración: recibir el doble lindero con el reparto corregido y sus cruces,
validarlo con A/E, y recibir la memoria conjunta ampliada. La aprobación de grupos y las
declaraciones pendientes del edificio siguen siendo acciones del proyectista.
