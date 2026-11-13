# Fase 14 · Cimentación de toda la edificación, como la sesión 17 · 2026-11-13

Pedido del proyectista: que el programa proponga con un botón la cimentación de toda la edificación,
la muestre en el plano y dé un resultado similar al del PDF «Sesión 17: Diseño de cimentaciones en
SAFE» (curso de sistemas mixtos, IBM Structure), que diseña el mismo edificio de 4 niveles del proyecto.

El PDF es **referencia de comparación, no fuente normativa** (CLAUDE.md §8): de él no se toma ningún
coeficiente ni criterio de cálculo. Los datos que declara (qa, Df, f'c…) son datos de proyecto.

## 1. Qué hace el PDF

### Datos

| Dato | Valor del PDF |
|---|---|
| Presión admisible | qa = 2,40 kg/cm² |
| Profundidad mínima de cimentación | 1,50 m |
| Concreto estructural / ciclópeo / acero | f'c = 210 kg/cm² / f'c = 100 kg/cm² / fy = 4200 kg/cm² |
| Peralte de zapatas | hz = 0,60 m (se aumenta si no cumple) |
| Peralte del cimiento corrido | hz = 0,70 m |
| Ancho mínimo del cimiento corrido | B = 0,50 m |
| Vigas de cimentación | VC 0,25 × 0,50 m, f'c = 210 kg/cm² |
| Relleno y concreto sobre la zapata | γ promedio 2,1 t/m³ × (Df − hz): 1,89 t/m² en zapatas y 1,05 t/m² en el corrido |
| Sobrecarga del primer piso | 0,20 t/m² |
| Recubrimiento | 10 cm al eje del acero (d = 0,50 m con hz = 0,60 m) |
| Coeficiente de balasto | 4,80 kg/cm³ (tabla según qa) |

### Cargas

- Reacciones de ETABS en la base: solo Fz, Mx y My. Las horizontales se suprimen.
- Sismo dinámico con los signos corregidos con los modos: modo 1 en X y modo 3 en Y.
- Servicio: CM + CV; CM + CV ± 0,8·SX; CM + CV ± 0,8·SY.
- Últimas: 1,4 CM + 1,7 CV; 1,25 (CM + CV) ± S; 0,9 CM ± S, en X y en Y; envolvente.

### Solución

Lectura de las plantas de las páginas 28, 29, 41 y 43:

- **Una zapata por columna.** Las de los ejes A y E van al ras del lindero. Predimensionadas con
  Az = Ps/qa: 1,20 × 1,20 m las principales y 1,00 × 1,00 m las demás, y se agrandan donde no cumplen.
- **Zapatas combinadas** en las columnas B y D de los ejes 1 y 2 (una combinada por eje, a lo largo de X).
- **Cimiento corrido** bajo los muros portantes y la tabiquería: a lo largo de A y E entre zapatas, y en
  los muros interiores.
- **Vigas de cimentación** en X, sobre los ejes 1, 2, 4, 5, 6 y 8, de A a E pasando por las zapatas
  interiores. Se añaden porque, sin ellas, las zapatas del lindero superan qa por la excentricidad.
- **Verificaciones:** presión ≤ qa en servicio; corte y punzonamiento con la razón demanda/capacidad
  de SAFE (≤ 1), con φ de corte 0,85; flexión por franjas en X e Y.
- **Ejemplo detallado, zapata A-5:** 1,20 × 1,20 m, H = 0,60 m, NFZ = −1,50 m, ∅3/8" @ 0,15 en X y en Y;
  Vu = 9,84 t en la franja B frente a φVc = 39,17 t.

## 2. Qué hace hoy el programa con ese edificio

- Ejes A y E: una **zapata corrida armada** a lo largo de toda la línea (columnas y muros juntos), unida a
  la otra línea por vigas eje por eje (doble lindero, decisión L2 A).
- Columnas 79, 84, 89 y 94 (B y D de los ejes 1 y 2): una combinada de cuatro columnas (V3-e A).
- Resto de columnas interiores: aisladas, o combinadas por vecindad.
- Ensayo real del 2026-11-11 (DL-001): corridas de 1,40 m y 1,20 m de ancho, combinada de
  4,85 × 1,80 × 0,60 m, 51,9 m³ de concreto armado.

## 3. Comparación

| Aspecto | PDF (SAFE) | Programa hoy | Qué se hace |
|---|---|---|---|
| Columnas del lindero | Zapata por columna al ras, con viga de cimentación | Corrida armada por línea | **E1:** tipología nueva, «eje de zapatas conectadas» |
| Muros | Cimiento corrido ciclópeo, B ≥ 0,50 m | Dentro de la corrida armada | **E1:** corrida de concreto ciclópeo (decisiones C1 a C3, ya tomadas el 2026-11-07, sin implementar) |
| Modelo del suelo | Balasto (Winkler) y losa flexible por elementos finitos | Equilibrio, sin k_s (D13) | **E2:** cuerpo rígido por eje. No se adopta el balasto |
| Combinaciones de servicio | CM + CV; CM + CV ± 0,8 S | Las mismas, más CM ± 0,8 S | Sin cambio |
| Combinaciones últimas | E.060 §9.2 | Las mismas | Sin cambio |
| Fuerzas horizontales | Suprimidas | Se usan: deslizamiento y volteo | Sin cambio: el programa verifica más |
| Peso de zapata y relleno | γ promedio 2,1 t/m³ | Concreto y relleno por separado | Sin cambio |
| Sobrecarga | 0,20 t/m² | `soil.surcharge_kPa`, solo sin sismo | Dato del proyectista |
| Peralte efectivo | h − 10 cm | h − recubrimiento − barra | Sin cambio |
| Importación desde el EDB | — | Los muros de albañilería entran como «placa» | Paridad con la importación F2K (sesión de planta) |

**Lo que NO será igual, y por qué.** SAFE reparte la presión con balasto y una losa flexible; el programa,
con equilibrio de cuerpo rígido. Las presiones, los momentos de las vigas y las dimensiones saldrán del
mismo orden, no idénticas. Una diferencia con el PDF se documenta; no se fuerza el motor para coincidir.

## 4. Decisiones del proyectista (2026-11-13)

| Decisión | Elegido |
|---|---|
| **E1 · Lindero** | Como el PDF: zapata por columna al ras + viga de cimentación por eje + cimiento corrido ciclópeo bajo los muros. La corrida armada (L2 A) queda como alternativa comparable |
| **E2 · Modelo del eje** | Cuerpo rígido por eje: una recta de presión sobre todas las zapatas del eje (extiende L1 A y V3-f A). Pide la declaración de rigidez de E.060 §15.2.6 |
| **E3 · Botón** | Reglas del programa, sin llamar a la API de Anthropic: mismo resultado en cada clic y cada elección explicada |
| **Al ras del lindero** | Lo que ETABS modela con el eje sobre el lindero se importa al ras (`docs/etabs_muros_entre_caras.md`) |

## 5. Plan

### Sesión principal (motor, API existente, resto de la interfaz)

1. **Eje de zapatas conectadas** (`engine/foundation/footing_axis.py`, nuevo):
   - estática con `engine/analysis/rigid_axis.py`, que ya resuelve N huellas con cada carga en su
     posición real;
   - por combinación: presión de servicio (con la reducción del 80 % y el incremento del 30 % por las
     reglas existentes), despegue (rechazo), cargas corregidas de cada zapata;
   - cada zapata, con sus cargas corregidas, por las verificaciones de la aislada (una columna) o de
     la combinada (dos columnas, ejes 1 y 2);
   - cada viga, con el diagrama del eje, por el diseño de viga existente (`engine/beam/`);
   - búsqueda de dimensiones, traza con hipótesis, paridad de verificaciones comunes;
   - ruta nueva, DTO, clasificación de unidades, memoria y pantalla.
2. **Corrida de concreto ciclópeo o simple** bajo muros, según C1 a C3.
3. **Pedidos abiertos de la planta:** peso propio EXPLÍCITO y búsqueda del peralte en los ejes vía.

Subdecisiones que aparecerán en el paso 1 y se consultarán con evidencia antes de implementarlas:
- cómo se trata el momento transversal de la columna del lindero (hoy, en la conectada, la zapata va
  centrada sobre su columna en esa dirección);
- la carga del muro que llega a la zapata de la columna cuando el corrido se interrumpe en ella;
- qué exige el programa cuando una combinación con sismo levanta una zapata del eje.

### Sesión de planta (Codex)

Encargo completo: `docs/prompt_codex_boton_cimentacion_total.md`.

1. Botón «Proponer toda la cimentación», con las tipologías que el motor ya tiene.
2. Paridad de la importación desde el EDB con la F2K (muros de albañilería, apoyo de la escalera).
3. Enlace del eje de zapatas y de la corrida ciclópea cuando el motor los entregue.

## 6. Estado al 2026-11-13

- Hecho: importación al ras del lindero (`a9b0e22`), integración de la rama de planta (`5475cdd`), este
  análisis y el encargo a la sesión de planta.
- Sin empezar: el eje de zapatas conectadas y la corrida ciclópea en el motor. Hasta entonces el botón
  propondrá el lindero con la corrida armada, y el resultado no se parecerá todavía al del PDF.
