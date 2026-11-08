# Preparación de la versión de prueba · 2026-11-05

Implementación: commit `3e2c4ff`, rama `claude/agente`. Entrega local, sin push.

La planta puede revisar los archivos reales y conservar los datos aprobados del edificio.
Todavía no diseña de principio a fin este edificio dual: faltan los contratos y cálculos
de muros de albañilería, apoyo sin sección, corrida y conectada de doble lindero de la
fase D13 del motor. Una lectura correcta de archivos no acredita una cimentación.

## Datos recuperados y coordinación

Se incorporaron los commits documentales del motor hasta `ae20171`, mediante el merge
`2dd4e79`, conservando los dos historiales de coordinación. No se copiaron archivos de
motor modificados sin commit. Se recuperaron qa, Df, resistencias y los supuestos aprobados
D13-8; no se pidió al proyectista que repitiera datos ya entregados.

Los valores originales, sus unidades y su origen quedan en
`proyectos/Edificio-4-niveles/datos_compartidos.json`. El archivo
`proyectos/Edificio-4-niveles/proyecto-preparado.zapata.json` se abre en el programa:
contiene el lindero confirmado, suelo y materiales en SI. No contiene elementos ficticios
ni cimentaciones diseñadas. El borrador anterior de solo lindero se conserva.

| Dato | Original | Valor del archivo preparado |
|---|---|---|
| qa | 2,5 kgf/cm² | 245,16625 kPa |
| Df | 1,70 m | 1,70 m |
| f'c armado | 210 kgf/cm² | 20,593965 MPa |
| fy | 4200 kgf/cm² | 411,8793 MPa |
| γ relleno, SUPUESTO APROBADO | 1,80 tonf/m³ | 17,65197 kN/m³ |
| μ, SUPUESTO APROBADO | 0,50 | 0,50 |
| γ armado, SUPUESTO APROBADO | 2,40 tonf/m³ | 23,53596 kN/m³ |

S2, Z4 y sobrecarga cero conservan el origen de D13-8. Las resistencias de diseño y matriz
del ciclópeo quedan separadas y reservadas al contrato futuro por material; no reemplazan
el f'c del concreto armado. Toda conversión usa `engine/units/unit_registry.py`.

El protocolo está en `docs/protocolo_coordinacion_chats.md`. La consulta común usa rutas
**absolutas** en `D:/zapata-codex/`: dos worktrees no comparten un archivo por tener el mismo
nombre. El otro chat debe recibir una vez la instrucción de lectura y registro que contiene
ese documento. No se ha establecido mensajería ni sincronización automática entre chats.

## F2K y Excel, sin ETABS ni proveedor de IA

Nuevo lector determinista `etabs/intercambio.py`, disponible por
`POST /api/planta/etabs/archivos/leer`. Recibe rutas locales y correspondencia declarada.
Admite la exportación SAFE 12 de este caso y el formato de hojas del Excel recibido;
no es un lector universal de cualquier F2K o libro de Excel.

En **01 Terreno → Revisar lindero → Revisar F2K y Excel** se cargan las rutas del caso,
se revisan casos/hojas y la declaración del sismo final, y se lee sin aplicar datos al
proyecto. La vista permite inspeccionar cargas por apoyo y descargar el intercambio JSON.

- 71 apoyos, 24 secciones originales, 59 tramos y 284 vectores CM/CV/SX/SY.
- CM y CV desde el F2K; SXDISEÑO/SYDISEÑO desde **AJ:AO**, con signos y escalamiento ya
  declarados. No se recalcula CQC, no se escoge otro modo ni se escala otra vez.
- SERVICIO contrasta CM+CV por identificador y componente; no se suma como otro caso.
  Se verifica el intervalo de redondeo de los decimales de las fuentes, sin inventar una
  tolerancia de diseño. Las colas binarias del Excel se distinguen de precisión decimal.
- El mismo conversor existente transforma reacciones a cargas; Mx desplaza la resultante
  en X. Se conservan fuentes, hashes, filas/celdas y trazas de control y agregación.
- Cinco líneas geométricas rectas: A/E con 26 nudos cada una; B/C/D con cuatro cada una.
  Las columnas de cada línea son un subconjunto de sus nudos y se cuentan **una vez**.
- Seis columnas sueltas: 66, 71, 79, 84, 89 y 94. Apoyo sin sección/línea: **125**,
  con sus cargas relevantes conservadas. D13-6 A ya está aprobada: combinada con muro D y
  columnas 115/116. Falta implementarla en el motor; no se inventa una columna para 125.
- Se ofrecen alineaciones geométricas en X; no se infiere por ello una viga ni un pórtico.
- El F2K omite MZ en 835/CM: queda **desconocido**, nunca cero. Su control queda
  NO VERIFICADO. Los motores actuales tampoco verifican la torsión M3 conservada por punto.

El archivo intermedio conserva las secciones **originales** del F2K, incluida C3 de 24×25.
La corrección aprobada a 25×25 permanece en el registro compartido para la aplicación
posterior; no se falsifica el archivo fuente. No se agrega 0,15·P a las columnas A/E:
el proyectista declaró que la inserción ya está incluida en sus momentos.

La herramienta existente `leer_etabs` puede revisar este par F2K/Excel mediante lecturas
A… sin abrir ETABS. A… no se puede aplicar como si fuera una lectura COM L….
No se atribuye al F2K una versión de ETABS ni cota de base que no contiene.

## Barras verticales: excepción aprobada en planta

Se implementa `docs/prompt_codex_barra_vertical_por_defecto.md`: al faltar un campo,
la planta deriva **1/2 pulgada con gancho**, rotulado **SUPUESTO**. Una declaración
explícita prevalece por campo; `False` es “sin gancho” y no es dato faltante.
La entrada directa al motor sigue conservando `None` y NO VERIFICADO sin datos.

Se guardan orígenes separados de barra y gancho, con traza INFO de procedencia; esa traza
no afirma que el anclaje cumpla. El motor calcula su verificación. Archivos anteriores
siguen abriendo y el origen sobrevive al cambio de unidades y al guardado.

En **04 Agente**, sin activar el proveedor, se pueden declarar barras para un elemento o
todos, mediante aceptación explícita. La actualización regenera peticiones de grupos antes
de aplicarse y descarta respuestas tardías tras otra edición. El agente también dispone
de una tarjeta específica, que exige una solicitud explícita del usuario; no elige FS ni
otros datos reservados. Las ocho herramientas se conservan.

El conocimiento contextual distingue D13 aprobado de D13 implementado y conserva las
limitaciones del motor instalado. No se han hecho llamadas reales a Anthropic.

## Verificación y pendientes de entrega

Resultados finales, diff del congelamiento de proyecto y commit de entrega: ver la entrada
de esta fecha en `docs/coordinacion_claude_codex_agente.md` y los JSON en `docs/datos/`.
Se usa `PYTHONDONTWRITEBYTECODE=1`. No se regenera ningún baseline.

- Planta/ETABS/agente: 300 aprobadas y una omitida; revisión final del lector: 12 aprobadas.
- Vitest: 193 aprobadas; lint y build aprobados. Siete recorridos de navegador aprobados.
- Python completa: 2928 aprobadas, 149 fallos y cuatro omitidas. Los 148 fallos anteriores
  siguen reproducidos; el único nodo fallido adicional es el congelamiento numérico P2.
  La barra aprobada eleva el peralte de G3 de 0,40 a 0,45 m, el concreto de 1,656 a
  1,863 m³ y el acero de 56,0501775 a 59,3919225 kg. No se oculta ni se acepta automáticamente
  ese diff: queda para el dueño de freeze y el proyectista. P1 no cambia sus números.
- Evidencia: `docs/datos/validacion_version_prueba_2026_11_05.json` y
  `docs/datos/diff_barras_proyecto_2026_11_05.json`. Fuentes originales con hashes intactos.

Durante la comprobación final, el motor publicó `018d414` y `fc1c583` para el acero superior
P12. No se incorporan en esta entrega de planta: son posteriores a la sincronización
documental y queda pendiente su cierre de congelamientos P12-20 e integración validada.
El conocimiento del agente distingue esa decisión aprobada del motor que realmente importa.

Cinco mutaciones en memoria detectadas: matriz de signos F2K invertida, lectura de G:L en
vez de AJ:AO, nudos repetidos, barra por defecto incorrecta y tratamiento erróneo de False.
Se reproducen con `python -B tests/etabs/mutaciones_intercambio.py <mutación>`, para
`signos`, `tabla`, `duplicacion`, `barra` y `gancho`; cada una exige un fallo de la prueba.
La reconstrucción independiente cubre el vector real 125 y una resultante de línea conocida.
Se corrige además una traza de alineación manual sin referencias que intentaba guardar
un resultado numérico nulo: ahora cuenta referencias, manteniendo el error de ajuste ausente.

Para cerrar la primera prueba completa del edificio:

1. Motor: entregar D13 con DTO de muro/nudos/columnas, apoyo sin sección, material por
   elemento, corrida y doble lindero. Publicar geometrías inequívocas para la contención.
2. Planta: conectar ese contrato al intercambio, previsualizar altas/actualizaciones y
   aplicar solo con aceptación; trasladar C3 y los supuestos específicos de barras del caso.
3. Ejecutar diseño de planta pequeña, reconstrucción y mutación de verificaciones nuevas;
   revisar huellas, interferencias, estados, memoria y congelamientos con su dueño.
4. Con la clave configurada **localmente** como `ANTHROPIC_API_KEY` y el modelo en
   `AGENTE_MODELO`, realizar la prueba real del proveedor, permisos y tarjetas. La clave
   no se envía por el chat ni se escribe en archivos de proyecto, navegador o Git.

La clave no bloquea la revisión manual de archivos ni las pruebas locales del programa.
