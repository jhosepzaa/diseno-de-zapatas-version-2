# Criterios de diseño de la cimentación, para el agente · 2026-11-14

Este documento recoge lo aprendido diseñando la cimentación del edificio de 4 niveles (Fase 14) para que el agente
de proyecto y el botón «Proponer toda la cimentación» lo apliquen en edificios parecidos. Cada criterio dice **en
qué situación** se aplica, **qué solución** se usa, **con qué ruta del motor** se calcula y **de dónde viene**:
una decisión del proyectista, una regla del programa o una lección de un ensayo.

No es norma. No autoriza a declarar μ, FS, k_s, rigidez ni ningún dato del proyecto: esos los da el proyectista. Un
criterio dice qué probar primero; el resultado lo decide el motor, y lo que el motor dice manda.

## 1. Cómo leer la planta antes de proponer

| Señal en los datos | Qué significa | Fuente |
|---|---|---|
| Columna con P de sismo (SX o SY) mayor que su carga muerta, y de signo opuesto en otra columna del mismo muro | Es el ala de un muro: el volteo del muro aparece como un par de fuerzas en sus extremos | Ensayo del eje 8, §7 de `docs/fase14_cimentacion_como_sesion17.md` |
| Muro que en ETABS llega al eje de una columna | Empieza en la cara de la columna | Decisión 2026-11-12, `docs/etabs_muros_entre_caras.md` |
| Elemento de ETABS con el eje sobre el lindero | Se importa al ras del lindero; la carga se traslada con M + P·Δ | Decisión 2026-11-13, mismo documento |
| Dos columnas a menos de unos 1,5 m | Sus zapatas se superponen: van en una combinada | Ensayo (79-84, 89-94, 66-95) |

Para encontrar los pares de un muro: las dos columnas de sus extremos tienen la P sísmica de la dirección del muro
con signos opuestos y de magnitud parecida (en el edificio: 6 con SY = +226,8 y 56 con SY = −221,6, extremos de la
línea 1; 95 con −140 y 96 con +154,7, extremos de MY3).

## 2. Qué solución usar

### 2.1 Columna interior, sin vecinas cercanas
Zapata aislada (`/api/design`).

### 2.2 Columnas de un eje contra un lindero (E1, E2)
Una zapata por columna, al ras del lindero, unidas por una viga de cimentación a lo largo del eje. Se calcula el eje
entero como un cuerpo rígido con una recta de presión, sin balasto: `/api/design-footing-axis`. Con dos columnas es la
conectada `CUERPO_RIGIDO` con `EQUILIBRIO_EN_CIMENTACION`.

- **E4:** en la dirección perpendicular al eje, cada zapata resiste sola su excentricidad, como una aislada de
  lindero; la viga no tiene rigidez a torsión.
- Pide la declaración de rigidez de E.060 §15.2.6. Sin ella el resultado queda NO VERIFICADO (TBD-C1); el agente
  pide la declaración, no la supone.

### 2.3 Muro entre zapatas (E5)
Cimiento corrido de concreto simple o ciclópeo bajo el tramo de muro, aunque L/B ≤ 10 (E.060 §22.10.2.1 lo admite en
cimientos corridos): `/api/design-plain-strip`. Solo bajo muros sin columnas de pórtico (§22.2.3 c). Con levantamiento
sísmico, el corrido simple es FAIL (C1). El f'c de diseño del ciclópeo es ≤ 10 MPa y el de la matriz ≥ 14 MPa.

### 2.4 Columna en tracción (E6)
Zapata de contrapeso: el peso de la zapata y del relleno, como carga muerta con el factor de la combinación (0,9 en
la ec. 9-5), equilibra la tracción con el suelo en contacto. El motor lo hace solo dentro de cualquier zapata de una
columna; la cara superior la diseña el acero superior (§21.12.2.4). Si el peso no alcanza, la zapata se arranca y se
rechaza; el anclaje (E.050 art. 31.3) no se diseña.

Lección del ensayo: el contrapeso pide peralte, y el peralte sube el acero mínimo de la cara superior, que pide
barras mayores con más longitud de desarrollo. Más peralte no siempre ayuda.

### 2.5 Esquina o lindero con el ala de un muro en tracción (E7)
Es el caso del eje 8. El eje rígido de E2 no basta: la zapata del ala tiene que resistir sola, en la dirección del
muro, una excentricidad que no le cabe. La solución es un **grupo de zapatas con vigas en X y en Y**
(`/api/design-footing-group`): una viga a lo largo del muro hasta la zapata de la siguiente columna del muro, que
equilibra el volteo con el par de las dos zapatas.

Cómo armar el grupo, de lo aprendido en el ensayo:
1. Las vigas del eje en X, como en 2.2.
2. Una viga en Y bajo cada muro que termina en una columna del eje, hasta la siguiente columna de ese muro (16-6,
   21-11).
3. Un muro corto con sus dos alas (MY3: 95-96) se une a una columna pesada más (66-95). Si no, el par cuelga de una
   sola zapata y se levanta con el sismo contrario.
4. **No cerrar mallas largas.** Con las vigas rígidas, una malla cerrada se comporta como una sola placa: en el
   ensayo con las líneas 1 y 2 completas (20 zapatas) despegaron las zapatas del extremo opuesto incluso con
   gravedad. Mejor grupos compactos alrededor del problema.
5. Columnas demasiado cercanas (≈ 1,5 m) no caben como zapatas separadas: hacen falta combinadas, que el grupo
   todavía no admite.
6. Revisar la sección de las vigas: en el ensayo, con 0,25 × 0,50 el momento de las vigas del eje 8 llegó a 580 kN·m.
   Hizo falta 0,30 × 0,90.

## 3. Lo que todavía no se resuelve (no prometerlo)

Pendiente de decisión del proyectista, al 2026-11-14:
- **Desarrollo de la barra perpendicular al lindero.** Con la columna de 0,25 m al ras, la barra solo dispone de
  0,175 m de ese lado (E.060 §15.6.2, a cada lado) y la regla del proyecto pide la ld completa a fy. Afecta a toda
  zapata al ras con columna de 0,25 en esa dirección.
- **Estabilidad de las zapatas de un grupo.** Hoy cada zapata se verifica sola con su carga corregida, como en la
  conectada; en un grupo atado por vigas lo resiste el conjunto.
- **Cuantía máxima de las vigas de cimentación**, que no se verifica.
- **Sección crítica del cortante del corrido simple** (lectura C3).

Sin implementar: combinadas dentro de un eje o de un grupo, búsqueda de la sección de las vigas del grupo, peso
propio EXPLÍCITO de las vigas del grupo.

## 4. Reglas que no cambian

- El motor calcula; la planta y el agente proponen y explican. Ningún criterio de este documento levanta un FAIL o un
  NO VERIFICADO.
- Ordenar alternativas no las aprueba; «aceptada» no es «conforme».
- Un supuesto se rotula como supuesto, con su procedencia, y el proyectista puede cambiarlo.
- El PDF de la sesión 17 es referencia de comparación, no fuente normativa.
