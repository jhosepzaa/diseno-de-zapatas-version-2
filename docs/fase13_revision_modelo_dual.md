# Fase 13 · Revisión del modelo de la edificación dual (F2K y plano)

Fecha: 2026-11-05. Sesión principal. Tipo de tarea: **revisión de datos de entrada**. No cambia el
motor.

## Archivos revisados

Entregados por el proyectista en `D:\Modelo para el programa\`:

| Archivo | Qué es |
|---|---|
| `ARCHIVO EXPORTACIÓN.F2K` | Exportación de ETABS a SAFE 12.2.0, texto, unidades N y mm, guardado el 21/04/2023 desde `MODELO EDIFICIO 4 PISOS.EDB` |
| `ESTRUCTURACIÓN FINAL-EDIFICIO 4 NIVELES.dwg` | AutoCAD 2018 (AC1032), unidades en metros. Se convirtió a DXF en el directorio temporal con la consola de AutoCAD 2021 (`accoreconsole.exe`, comando `DXFOUT`) y se leyó como texto |
| `MODELO EDIFICIO 4 PISOS.EDB` | Modelo de ETABS. No se usó |

La lámina del DWG contiene la arquitectura de las cuatro plantas, un corte y tres plantas
estructurales:
- «ESTRUCTURACIÓN & PREDIMENSIONAMIENTO»: 24 columnas, vigas VP y VS;
- una planta de muros, con ejes A–E y 1–8 y los rótulos MY-1 a MY-5: 18 columnas;
- «ESTRUCTURACIÓN PRELIMINAR»: 24 columnas, otra versión.

## Lo que trae el F2K

| Contenido | Detalle |
|---|---|
| Ejes | X: A = 0, B = 2,30, C = 3,45, D = 4,60, E = 6,90 m. Y: 1 = 0, 2 = 4,40, 3 = 5,65, 4 = 7,90, 5 = 10,25, 6 = 14,05, 7 = 15,85, 8 = 18,25 m |
| Columnas | 24 puntos de carga con sección (XDIM × YDIM): 12 de 0,40 × 0,25 m en los ejes A y E; 6 de 0,30 × 0,25 m (pórtico interior); 6 de 0,24 × 0,25 m (confinamiento de muros interiores) |
| Muros | Todos de **albañilería** y todos en la **dirección Y**. Vienen como vigas de SAFE de 2,80 m de peralte, con las propiedades «M-Soga e=13» y «M-Cabeza e=24». En los ejes A y E corren de 0 a 18,25 m; en B y D, de 5,65 a 7,90 m; en C, de 15,85 a 18,25 m |
| Cargas de los muros | Cargas puntuales en los nudos del muro, cada 0,70 a 0,76 m, de unos 20 a 47 kN de CM por nudo |
| Componentes | FX, FY, FZ, MX, MY y MZ en cada punto: las cortantes horizontales sí vienen |
| Casos de carga | **Solo CM_ABOVE y CV_ABOVE** (cargas de los pisos superiores). ΣFZ: CM = 4846,5 kN y CV = 866,9 kN. ΣFX = ΣFY = 0, como corresponde a la gravedad |
| Muros de concreto (placas) | Ninguno |

El sistema es de pórticos de concreto armado en X y de albañilería en Y.

## Contraste con el plano (planta de muros, ejes A–E)

| Aspecto | Resultado |
|---|---|
| Ejes | Coinciden: B = 2,302 m, C = 3,450 m, D = 4,597 m, E = 6,900 m; 1–8 iguales |
| Columnas interiores de 0,24 × 0,25 m | En el plano son de 0,25 × 0,25 m y están centradas en su eje |
| **Columnas de los ejes A y E** | **No están centradas en el eje.** En el plano la cara exterior está 0,05 m fuera del eje y el centro de la columna 0,15 m hacia adentro. En ETABS la carga está en el eje |
| Muros laterales | En el plano tienen 0,15 m entre líneas, con la cara exterior en la de la columna; en ETABS, 0,13 m (soga) |
| Ancho exterior | 7,00 m entre las caras exteriores de los muros laterales; largo exterior 18,50 m |
| Columnas de 0,30 × 0,25 m (A–E/1–2 a 2,80 y 4,10 m; eje C en 5 y 6) | Están en el F2K y en «ESTRUCTURACIÓN & PREDIMENSIONAMIENTO», con las mismas posiciones al centímetro. **No aparecen** en la planta de muros, que solo dibuja muros y sus columnas |
| Eje 6 | En «PREDIMENSIONAMIENTO» está a 14,10 m; en el F2K y en la planta de muros, a 14,05 m |

## Lo que falta o hay que aclarar

1. **No hay sismo en el F2K.** Hay que volver a exportar con los casos sísmicos X e Y, o
   entregar la tabla de reacciones en la base de ETABS por caso de carga. Si el sismo es
   espectral, las reacciones salen sin signo: el programa arma CM ± S y eso alcanza para las
   combinaciones, pero hay que saberlo.
2. **Lindero del terreno.** No está dibujado. Hipótesis a confirmar: rectángulo de 7,00 × 18,50 m
   en las caras exteriores de los muros, con los muros laterales como medianeras. Falta además
   saber qué lado da a la calle (en la arquitectura, las tiendas están en el eje 1).
3. **Excentricidad de las columnas de los ejes A y E.** La carga de ETABS está en el eje y la
   columna real está corrida 0,15 m. Al llevar la carga al centro real de la columna, el momento
   cambia en P·e = 0,15·P. Hay que decidir qué geometría manda: la del plano o la de ETABS.
4. **Punto (3,45; 5,65) m.** Lleva 32,3 kN de CM y 6,7 kN de CV, sin sección. No es columna ni
   cae sobre un muro; en el plano está sobre la viga del eje 3, entre B y D. Hay que saber qué
   es: ¿una columna que nace en la viga, una reacción de escalera…?
5. **Datos del suelo y de los materiales.** Faltan qa, γ, Df, μ y lo demás del estudio de suelos,
   f'c y fy, y, si se usa concreto ciclópeo en los cimientos corridos, su f'c.
6. **E.070 Albañilería.** No está en `docs/normativa/fuentes/`.

## Qué cimentaciones aparecen en este edificio

Es una lectura preliminar para orientar las decisiones de la fase 13, **sin diseño**:
- **Corridas excéntricas** bajo los muros laterales A y E, de 18,25 m, en el lindero, con seis
  columnas de 0,40 × 0,25 m dentro de cada una. Exige decidir cómo se reparte en la corrida la
  carga concentrada de esas columnas. El F2K modela el muro sobre la cimentación como una viga de
  2,80 m de peralte, es decir, como un elemento rígido.
- Muros interiores cortos (B y D entre 3 y 4; C entre 7 y 8), con sus columnas de confinamiento.
- Columnas de pórtico interiores:
  - en los ejes 1 y 2, las de 2,80 y 4,10 m están a 1,30 m entre ejes: probablemente combinada;
  - en el eje C, en 5 y 6: aisladas o conectadas.
