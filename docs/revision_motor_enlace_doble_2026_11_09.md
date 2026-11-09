# Revisión del motor y enlace del doble lindero al proyecto · 2026-11-09

## Resultado y alcance

Se recibe **6185a83** en `claude/agente`, mediante avance local desde la entrega anterior.
Implementación y evidencia confirmadas en **6488031**; el cierre documental lo sigue.
No se escribe `main` ni se publica esta revisión. La entrega del motor incorpora el reparto
del punto medio, los cruces L8, la declaración L9, las zapatas lejanas buscadas, su caché y
la memoria conjunta de corridas. Se enlaza al proyecto importado sin modificar `engine/`,
los contratos existentes de API ni los congelamientos recibidos.

El enlace está disponible en **03 Cimentaciones → Proyecto en planta → Doble lindero**.
Permite revisar conexiones, declarar los datos faltantes, conservarlos en el proyecto,
crear un grupo pendiente y verificarlo con las herramientas deterministas. Crear un grupo
no lo aprueba. La petición independiente del motor sigue accesible, claramente rotulada
como ensayo que no comprueba el lote del proyecto.

**El edificio no queda diseñado ni conforme:** la configuración propuesta invade el
lindero frontal con las zapatas 79 y 84. Se informa como RECHAZADA por contención.

## Reconstrucción del caso

El proyecto conserva sus **38 elementos físicos** y continúa **sin grupos aprobados**.
La plantilla del sistema reúne dos líneas completas, A/E (`linea_1`/`linea_2`), y cuatro
columnas interiores: **26 miembros físicos**, recuperando **56 nudos fuente** y **224
vectores CM/CV/SX/SY**. Los 12 elementos restantes necesitan su propia agrupación.
No se suman además las cargas agregadas de los paños. El apoyo 125 de escalera se conserva
en el proyecto; esta plantilla no le asigna una cimentación.

La comprobación independiente de resultantes suma, desde los datos archivados, P, Hx,
Hy y los momentos globales `Mx + P·X`, `My + P·Y`. Contrasta las cuatro familias sin
llamar a la función de traslado ensayada. Las dimensiones proceden de los centros CAD
aprobados, manteniendo el traslado de referencia que conserva la resultante global.

| Conexiones propuestas | L entre ejes | b preliminar | h inicial = L/7 |
| --- | ---: | ---: | ---: |
| A1, E1, A2, E2 | 2,65 m | 0,25 m | 0,378571 m |
| Eje3, Eje4, Eje5, Eje6 | 6,60 m | 0,25 m | 0,942857 m |

**Fuente de esta regla:** declaración del proyectista en este chat el 2026-11-09;
confirmó expresamente L entre ejes. El ancho no puede superar el de las columnas y, si
no verifica, se aumenta el peralte. Los extremos de estas ocho vigas tienen el mismo
ancho transversal; no se elige arbitrariamente entre columnas distintas.
La regla queda registrada por proyecto y trazada como INFO, sin carácter normativo.
No determina el peralte efectivo d ni verifica resistencia o rigidez.

FS al deslizamiento = **1,25** se sincroniza desde la declaración que ya figuraba en el
registro común del caso. No se cambia ningún valor general del programa.

## Hallazgos y pendientes del motor

1. **Lindero frontal:** centros 79/84 en Y=0; calle desde Y < −0,125 m. La zapata
   concéntrica mínima del rango recibido tiene L=1,00 m, por lo que llega a Y=−0,50 m:
   invade **0,375 m**. Mantener el centro y aumentar sus dimensiones no lo resuelve.
   La poda geométrica deja traza FAIL antes de ejecutar el barrido. No se desplazan ni
   suprimen apoyos. Hace falta revisar la solución frontal con la sesión del motor y el
   proyectista; el contrato actual de zapata lejana no tiene ancla transversal.
2. **Cruces interiores L8:** se conservan 106/116 en Eje3, 71 en Eje4, 66 en Eje5 y 96
   en Eje6. El motor los trata como NO VERIFICADO; el enlace no los omite para obtener
   CONFORME. Zapatas y corridas mantienen además el rechazo por ocupar secciones ajenas.
3. **Aumento del peralte:** el motor recibe b/h/d fijos. Se pide a su propietario la
   búsqueda de h con rango y paso explícitos y un tratamiento declarado de d. La entrega
   actual no realiza esa optimización. No se reutilizan las dimensiones del ensayo de Claude.
4. **Datos pendientes:** d de cada viga; apoyo en terreno; tratamiento del peso propio y,
   si es EXPLÍCITO, cota del fondo; recubrimiento superior. Rigidez y declaraciones L5/L9
   conservan su condición pendiente hasta declaración del proyectista. Faltan también las
   declaraciones de anclaje/refuerzo de los muros que correspondan; no las contesta el agente.
5. **Memoria conjunta:** el contrato recibido ya incluye corridas. Se solicita ampliarlo
   para `doble_lindero`; hasta recibirlo se deshabilita su memoria conjunta para evitar
   un informe incompleto. La memoria nativa independiente sigue siendo un ensayo del motor.
6. **Rótulo de zapatas lejanas:** `engine/reports/double_edge_report.py::_tabla_lejanas`
   todavía afirma que sus dimensiones se declararon y no se buscan, incluso con el nuevo
   barrido. Se solicita corregir esa presentación a su propietario.

## Agente y persistencia

El modelo de proyecto conserva L9 por elemento y lo transmite al motor. El campo false
no se agrega a las peticiones históricas que lo omitían; retirar una declaración True
también retira su efecto. Se comprueba compatibilidad con los congelamientos existentes.
La interfaz permite una declaración individual explícita y devuelve a pendiente los
grupos afectados.

El agente consulta una **memoria contextual revisable del proyecto**: decisiones humanas
aceptadas y respuestas anteriores a tarjetas, con origen y fecha. Una aceptación no se
convierte en preferencia implícita; tampoco se importan criterios de otro edificio.
No cambia pesos ni se entrena una red neuronal. No puede completar L5/L9, d, peso propio
o rigidez. Rechaza proponer como solución el sistema que invade el lote.

La plantilla guardada contiene conexiones y declaraciones, incluso incompletas; las cargas,
geometría y cruces se regeneran desde el proyecto. La revisión usa firmas para impedir aplicar
una respuesta obsoleta. Los campos se bloquean durante las consultas, tras detectar en E2E
que una edición simultánea podía perderse al llegar la respuesta de revisión.
No se activa Anthropic ni se necesita la clave para estas comprobaciones.

## Validación

- Auditoría dirigida de la entrega recibida: **117 aprobadas**.
- Contratos planta/ETABS/agente y contratos del motor: **449 aprobadas, 1 omitida**.
- Compatibilidad posterior a la corrección de serialización L9: **18 aprobadas, 1 omitida**,
  incluidos los congelamientos del proyecto; no se regeneran baselines.
- Batería Python completa: **3247 aprobadas, 4 omitidas, 0 fallos**, en 697,99 s.
  Focal de cierre tras los últimos cambios del adaptador: **372 aprobadas, 1 omitida**.
- Interfaz: **198 Vitest aprobadas**; tipos, lint y compilación verificados.
- Seis mutaciones en memoria: contención, omisión de cruces, duplicación de reacción,
  divisor del peralte, pérdida de L9 y promoción de tarjetas a criterio. Las pruebas
  detectan los seis defectos deliberados; los archivos del motor no se alteran.
- Navegador con API real y compilación final: **4 recorridos aprobados**, en 25,5 s.
  Incluyen ensayo/memoria nativos, archivo inválido, corrida importada y enlace del edificio
  con persistencia de d, cota de viga y L9 individual. Cero solicitudes al agente.
  Capturas revisadas; la reapertura se comprueba volviendo al panel desde Proyecto en planta.

El cambio de baseline recibido pertenece al motor: frente al corte anterior solo cambian
79 hojas numéricas de Z3/Z12/Z14, sin cambios de estado. Esta revisión no añade cambios
a esos archivos ni amplía tolerancias o tiempos límite de pruebas.

Evidencia: `docs/datos/validacion_doble_lindero_2026_11_09.json`. La instancia temporal
de prueba se detiene al finalizar; no se alteran servicios del usuario.

## Coordinación y siguiente paso

El canal común es `D:/zapata-codex/docs/coordinacion_claude_codex_agente.md`; el dato del
caso queda en `proyectos/Edificio-4-niveles/datos_compartidos.json` y en el registro del
proyecto. Se anotan la regla aprobada y los pedidos anteriores. Esta coordinación documental
no implica sincronización automática entre los historiales de los chats.

Siguiente paso de ingeniería: resolver el frente y el aumento de peralte con el propietario
del motor; después completar las declaraciones, aprobar las agrupaciones y ensayar una
planta pequeña completa con contención/interferencias. Solo después corresponde la prueba
real del agente con la clave de Anthropic configurada en el servidor local.
