# Lindero propuesto y aclaración de cargas · cuatro niveles · 2026-11-05

Actualización posterior: el proyectista confirma este contorno como todo el lindero y la
calle junto al eje 1; autoriza inferir escala desde referencias, con corrección asistida.
El resultado se integra y se entrega en `docs/continuacion_lindero_4niveles_2026_11_05.md`.
Las confirmaciones pendientes de este documento describen la revisión previa.

## Declaración del proyectista sobre el sismo

El proyectista aclara expresamente que **SXDISEÑO y SYDISEÑO ya incluyen el escalamiento
y son los valores con los que se diseña**. MODO X y MODO Y sirven exclusivamente para
extraer signos. La fuente a utilizar es **la última tabla de cada hoja, AJ3:AO73**, con
las seis componentes ya asignadas de signo. Se registra como entrada declarada por el
proyectista, sin elegir modos ni recalcular o volver a escalar el espectro.

Esta aclaración resuelve qué valores se deben leer. Las definiciones internas de los
modos no se mantienen como requisito para recibir esos valores declarados. Se conserva
su procedencia y la hipótesis aportada; no se atribuye simultaneidad exacta al método.
La tabla declarada se distingue de la importación de un espectro crudo sin signos.

Se consulta la revisión de la sesión principal:
`D:/Programa diseño de zapata/docs/fase13_revision_modelo_dual.md`, actualizada hasta
`ec371af`. Coincide en tratar el procedimiento como criterio del proyectista y en
utilizar los valores de la tabla final como datos.

## Hoja SERVICIO recibida y contrastada

El archivo ahora tiene SIGNO X, SIGNO Y y **SERVICIO**. Nuevo SHA-256:
`540b926060c9de8c33dce3157076af306a987694b63ad825b2f579a0c9e7b889`.
SERVICIO contiene 71 reacciones de Base de `Pm=CM+CV`, en tonf y tonf-m.

Se reproduce de forma independiente la comparación de la sesión principal:

`CM_ABOVE + CV_ABOVE` del F2K corresponde a `(-FX, -FY, +FZ, -MX, -MY, -MZ)` de
las reacciones de SERVICIO, tras convertir unidades por `engine/units/unit_registry.py`.
Para N·mm se componen las conversiones de N y mm del mismo registro, sin declarar factores.

| Componente | Diferencia absoluta máxima (kN o kN·m) |
|---|---:|
| FX | 0,000485615 |
| FY | 0,000488915 |
| FZ | 0,000483715 |
| MX | 0,000485125 |
| MY | 0,000460890 |
| MZ | 0,000478471 |

Es consistente con la precisión de los datos guardados. No es un permiso para ampliar
tolerancias de pruebas. SERVICIO se usa como **control**, no como un caso que se sume
otra vez a CM y CV. La transformación de reacciones del Excel sigue centralizada en
`etabs/conversion.py`; el F2K representa las acciones en la otra convención descrita.
No se mezclan las componentes de ambas fuentes sin transformar sus unidades y ejes.

Datos y comparación por apoyo: `docs/datos/servicio_y_sismo_declarado_4niveles_2026_11_05.json`.
El Excel original se lee en modo de solo consulta; no se modifica ni se exporta otra copia.

## Propuesta concreta del límite del terreno

Se reutiliza el DXF extraído con **AutoCAD 2027** del DWG cuyo hash permanece
`7220dc12dc291b8b8ba41939dca7309c4b69a4c66dbe149d9e036c5ea8dc6afa`.
El esquema de muros muestra dos caras laterales exteriores:

- `67BAE`: X CAD = 208,912638115569.
- `67BB0`: X CAD = 215,912638115569.
- Sus extremos comunes están en Y CAD = 87,247506984663 y 105,747506984663.

La envolvente rectangular mide **7,00 × 18,50 unidades de dibujo**. Si se confirma que
el dibujo está en metros, son **7,00 × 18,50 m**, área **129,50 m²**.
El área se obtiene también por las coordenadas del polígono y coincide con ancho × largo.
No se confunde con las distancias entre ejes A–E (6,90 m) y 1–8 (18,25 m).

Con origen en la intersección A–1, giro 0 y la hipótesis de metros:

| Vértice | X (m) | Y (m) |
|---|---:|---:|
| L1 | −0,050 | −0,125 |
| L2 | 6,950 | −0,125 |
| L3 | 6,950 | 18,375 |
| L4 | −0,050 | 18,375 |

Origen A–1 CAD: (208,962638115569; 87,372506984663), respaldado por cotas `67C12` y
`67C11`. No se ajustan las posiciones de los ejes interiores para forzar coincidencias.

![Lindero propuesto pendiente de confirmación](imagenes/lindero_propuesto_4niveles_2026_11_05.png)

**Esta es una propuesta por caras exteriores, no un lindero de propiedad acreditado por
el dibujo.** Falta confirmar que las cuatro caras delimitan realmente el predio, sin
áreas propias adicionales ni retiros, las unidades del DWG y qué lado da a la calle.
No se toma el nombre «final» del archivo como declaración de propiedad.

Datos medidos, handles y estado de propuesta:
`docs/datos/lindero_propuesto_4niveles_2026_11_05.json`.
La vista representa el esquema de muros y sus 18 columnas dibujadas; las otras columnas
del pórtico están en la planta estructural contigua. No se usa este esquema parcial
para omitir apoyos del modelo de 71 puntos.

Las columnas laterales del CAD tienen el centro desplazado respecto del eje donde el
F2K coloca las acciones. No se mueven las acciones ni se suma automáticamente un momento
por ese desplazamiento: la inserción/excentricidad del modelo debe contrastarse antes
de cambiar sus referencias. La propuesta del terreno no resuelve ese pendiente.

## Qué queda aplicado y qué no

Se registra la aclaración de los datos sísmicos y el control de SERVICIO. Se prepara una
propuesta de lote concreta para aprobación; **no se aplica todavía al proyecto**, ni
se modifican cargas, momentos, secciones o baselines. No se implementa aquí el lector de
producción ni el motor de corrida. El croquis y la evidencia son revisión documental.
Se actualizan coordinación y estado; no se escribe en la copia de trabajo de la sesión
principal ni se envían mensajes a otros chats.
