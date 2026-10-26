# Handoff: Visor 3D paramétrico de cimentaciones (CIMA)

## Overview
Interfaz de visualización 3D para un programa de diseño de cimentaciones. Un único modelo paramétrico se transforma entre tres tipologías — **Zapata aislada**, **Zapata combinada** y **Zapata conectada** — con transiciones animadas, generación automática de armadura, cotas, ejes, cargas, cortes de sección y panel de propiedades editable.

## About the Design Files
Los archivos de este paquete son **referencias de diseño creadas en HTML** (prototipo funcional con three.js 0.184). No son código de producción para copiar tal cual. La tarea es **recrear este diseño en el entorno existente del programa** (React, Vue, Electron, Qt WebEngine, etc.) usando sus patrones y librerías. Si aún no existe entorno, se recomienda **React + three.js (o @react-three/fiber) + TypeScript**. La lógica de geometría/armadura del prototipo es sólida y puede portarse casi directamente a módulos TS.

Abrir `Cimentacion 3D.html` en un servidor local (`npx serve .`) para ver el comportamiento de referencia.

## Fidelity
**Alta fidelidad (hifi).** Colores, tipografía, espaciados, estados y animaciones son finales. Recrear con precisión.

## Arquitectura recomendada
Separar en capas (el prototipo las mezcla en un solo archivo):
1. **`params`** — objeto de estado único (ver abajo). Fuente de verdad; el motor de cálculo lo escribe/lee.
2. **`layout(tipo, params)`** → función pura que devuelve cajas `{cx,cy,cz,sx,sy,sz,o}` para `foot1, foot2, col1, col2, beam, soil`. `o` = opacidad/presencia (0–1).
3. **`buildRebar(tipo, params)`** → función pura que devuelve lista de barras `{eje, pos, largo, diámetro, material, delay, nombre}`.
4. **Renderer 3D** — consume layout + barras. No conoce reglas estructurales.
5. **Anotaciones** — cotas/ejes/cargas derivadas del layout, proyectadas a etiquetas HTML.
6. **UI** — header, overlays del visor, panel de propiedades.

Así el motor de cálculo solo cambia `params` y todo se regenera.

## Parámetros (modelo de datos)
Unidades SI: m, kN, MPa. Expuesto en el prototipo como `window.FOUNDATION_PARAMS`.

| Clave | Default | Descripción |
|---|---|---|
| columnWidth / columnDepth | 0.30 / 0.30 | Sección de columna (X / Z) |
| columnHeight | 1.20 | Altura de columna sobre NTN (y=0) |
| columnPosition | 2.40 | Separación entre ejes C1–C2 (combinada) |
| footingLength / footingWidth | 1.80 / 1.80 | L (X) y B (Z) de zapata. En combinada, L total = footingLength + columnPosition |
| footingThickness | 0.45 | h |
| footingDepth | 1.50 | Df (fondo de zapata a -Df) |
| footingOffsetX / footingOffsetY | 0 / 0 | Excentricidad zapata respecto a columna. OffsetY se aplica como -Z |
| beamLength / beamWidth / beamDepth | 3.50 / 0.30 / 0.60 | Viga de conexión: luz libre entre zapatas, ancho, peralte |
| barDiameter / barSpacing / concreteCover | 0.012 / 0.20 / 0.075 | Malla de zapata |
| colBarDiameter / tieDiameter / tieSpacing | 0.016 / 0.008 / 0.15 | Columna: 8 barras longitudinales + estribos |
| beamBarDiameter | 0.016 | Viga: 3 sup + 3 inf |
| fc / fy | 21 / 420 | MPa |
| P1 / P2 | 620 / 780 | Cargas de servicio kN |

**Restricciones (`sanitize`)**: L ≥ b+0.3; B ≥ t+0.3; 0.25 ≤ h ≤ 1.5; Df ≥ h+0.2; excentricidad limitada para que la columna quede sobre la zapata (margen 0.05); peralte viga ≤ Df−0.05; ancho viga ≤ B−0.2; separación barras 0.08–0.40; recubrimiento 0.04–0.12.

**Separación en conectada**: `s = footingLength + footingOffsetX + beamLength` (derivado, solo lectura).

## Sistema de coordenadas
Three.js Y-up. NTN en y=0. Columna C1 en x=0,z=0. Eje longitudinal A = X. En el gizmo se rotula Z hacia arriba (convención de ingeniería): X→rojo `#c4533f`, Y(=−Z three)→verde `#4f9a5b`, Z(=Y three)→azul `#3a74b3`.

## Layouts por tipología (estados clave)
Todas las cajas: zapata con `cy = -Df + h/2`; columna desde el tope de zapata hasta `columnHeight`.
- **iso**: foot1 en (ex, _, ez) de L×h×B. col2 invisible (o=0, desplazada +1.6 en Y). foot2 y beam ocultos.
- **comb_pre** (intermedio): iso + col2 visible en x=s.
- **comb**: foot1 centrado en ex + s/2 con largo L + s.
- **split** (intermedio): foot1 vuelve a L; foot2 aparece en x=s.
- **conn0** (intermedio): foot2 y col2 en x=sConn; viga con largo 0 en x = cw/2.
- **conn**: viga de x=cw/2 a x=sConn−cw/2, `cy = -Df + bd/2`, alto bd, ancho bw (viga apoyada al fondo de la zapata, penetra en ambas).
- **soil**: caja envolvente con margen 1.3 m en X/Z y 0.9 m bajo el fondo.

### Rutas de transición (interpolación lineal de todos los campos con easeInOutCubic)
- iso→comb: `iso → comb_pre → comb` (“Agregar columna C2”, “Unificar zapata”)
- comb→conn: `comb → split → conn0 → conn` (“Separar cimentaciones”, “Zapatas independientes”, “Viga de conexión”)
- iso→conn: `iso → comb_pre → split → conn0 → conn`
- Inversas en orden inverso (etiquetas “Retirar viga”, “Acercar zapatas”, “Unificar zapata”, “Reducir zapata”, “Retirar columna C2”, “Retirar zapata Z-2”).
- 0.9 s por segmento. Al inicio el acero se desvanece en 0.3 s. Al terminar se regenera la armadura con animación de crecimiento (paso final “Armadura”).
- Si el usuario pide otra tipología durante una transición, se encola y se ejecuta al terminar.
- La cámara re-encuadra hacia el bbox destino en 1.4 s (slerp de dirección + lerp de distancia/target).

## Reglas de armadura
- **Malla inferior de zapata**: barras en X a `y = fondo + r + Ø/2`, barras en Z una capa encima (+Ø). Distribuidas con `spread(a,b,s)` = n = max(2, round(span/s)+1) equidistantes, dentro del recubrimiento con margen 1.5Ø. Ganchos verticales en ambos extremos hasta `tope − r`.
- **Combinada**: además malla superior en X, omitiendo barras dentro del ancho de columna (±t/2+0.02).
- **Conectada**: se omiten los ganchos de Z1 (lado +X) y Z2 (lado −X) en la franja de la viga.
- **Columna**: 8 barras (4 esquinas + 4 intermedias) con recubrimiento 0.04 + Ø estribo. Bajan hasta encima de la malla de zapata y terminan con pata de 90° de 0.25 m (recortada al recubrimiento) hacia afuera. Estribos (4 tramos rectos) a `tieSpacing` desde tope de zapata +0.05.
- **Viga**: 3 barras inf. (sobre malla de zapata + barras de columna) y 3 sup.; recubrimiento 0.04. Estribos @0.20 solo en luz libre entre zapatas (±0.05).
- Animación de aparición: cada barra crece en escala desde 0 en 0.3 s (easeOutCubic) con `delay` escalonado (malla → columnas → viga).
- Peso de acero: Σ largo·π·Ø²/4·7850 kg/m³ (estimado, se muestra en Resumen).
- Las barras son cilindros de 12 segmentos. Para producción, considerar InstancedMesh (cientos de barras).

## Screens / Views
Una única pantalla, grid de 2 columnas: `minmax(0,1fr) 316px`, filas `56px 1fr`, alto 100vh.

### Header (56px, blanco, borde inferior `#e3e5e8`)
Grid 3 columnas `1fr auto 1fr`, padding 0 16px.
- Izquierda: logotipo (cuadrado 22px borde 2px `#1b1f24` con cuadrado interior 8px), “CIMA” 13px/600 tracking .08em, separador 1×18px, subtítulo “Proyecto demo · Ejes 1–2 · Nivel de cimentación” 12px `#69717b`.
- Centro: rótulo “TIPO DE CIMENTACIÓN” (Plex Mono 10.5px/500, uppercase, .08em, `#69717b`) + control segmentado grande: Aislada / Combinada / Conectada, cada uno con glifo 30×18px (planta esquemática). Activo: fondo blanco, texto acento, sombra `0 1px 2px rgba(20,24,30,.1), 0 0 0 1px rgba(20,24,30,.04)`.
- Derecha: “SI · m · kN · MPa” Mono 11px `#69717b`.

### Visor 3D (fondo `#eceef0`)
Overlays absolutos:
- **Arriba-izq (16px)**: segmentado de modos Modelo / Transparente / Armadura / Sección (atajos 1–4). Debajo, en modo Sección: sub-segmentado “Longitudinal A–A / Transversal”. Debajo, toggles tipo chip: Cotas (D), Suelo (S), Ejes, Cargas — checkbox 12px, activo fondo acento con check blanco.
- **Arriba-der (16px)**: gizmo de orientación canvas 96×96 circular (fondo blanco 70%), clic en eje alinea vista, clic en vacío = iso. Debajo, botonera vertical: Isométrica, Planta, Frontal, Lateral, — , Restablecer (R).
- **Abajo-centro (bottom 16px)**: barra de pasos de transición — `[ORIGEN] — paso — paso — … — [DESTINO]`. Paso activo: texto acento + barra de progreso de fondo `--acc-soft`. Hechos: texto ink. Pendientes: `#9aa1a9`. Se atenúa a opacidad .72 3.5 s después de terminar. Estado inicial: texto de ayuda.
- **Abajo-izq (bottom 62px)**: leyenda de materiales con muestras 10×10.
- **Abajo-der**: botones de exportación “Exportar OBJ + MTL”, “Exportar GLB” (de three-d-stage.js).
- **Contenedor ≤900px**: barra de pasos a la izquierda con bottom 62px, leyenda sube a 104px; ≤640px se oculta la leyenda.

### Modos de visualización
| Modo | Opacidad concreto | Opacidad aristas | Armadura |
|---|---|---|---|
| Modelo | 1 | .38 | oculta |
| Transparente (default) | .20 | .55 | visible |
| Armadura | 0 | .28 | visible |
| Sección | 1 + plano de corte | .38 | visible |

Sección: plano de recorte local (`z=0` longitudinal A–A, o `x = eje de C2` o C1 transversal). Caras de corte con textura rayada a 45° (canvas 64px, paso 16px; suelo paso 10px) escalada a ~0.16 m. Etiqueta “CORTE A–A / 1–1 / 2–2” (fondo `#c4683f`, blanco) y etiqueta de recubrimiento “r = 7.5 cm”. Suelo: opacidad .16 normal, .10 sección, .08 armadura.

### Anotaciones (etiquetas HTML proyectadas cada frame)
- Cotas (líneas acento, depthTest off, ticks oblicuos 45°): L, B, h, Df, s (entre ejes, sobre columnas), Lv (luz libre viga). Etiquetas: fondo blanco 94%, texto acento, Mono 11px/500, radio 3px, anillo 1px oklch(0.85 0.05 250).
- Tags de elemento: “C1 0.30×0.30”, “C2 …” (fondo `#1b1f24`), “VC-1 0.30×0.60” (fondo `#55636f`).
- Ejes: líneas discontinuas acento (dash .14/gap .08, opacidad .6), burbujas circulares 22px con “1”, “2” en el extremo trasero (−Z) y “A” en el eje longitudinal.
- NTN ±0.00 en esquina del suelo.
- Cargas: flechas hacia abajo sobre columnas, largo 0.3 + P/1000·0.5 m, etiqueta “P1 = 620 kN”. En combinada: resultante R en color acento en `xR = P2·s/(P1+P2)` y marca de centroide “CG” de la zapata.

### Panel de propiedades (316px, blanco, borde izq.)
- Cabecera: código (Mono 10.5px acento uppercase: “Z-1” / “Z-1 · Z-2 · VC-1”), título 17px/600 (“Zapata aislada/combinada/conectada”), descripción 12.5px `#69717b`.
- Secciones con título Mono 10.5px/600 uppercase .1em: Geometría, Columna(s), Viga de conexión (solo conectada), Material, Armadura de zapata, Cargas de servicio (combinada/conectada), Resumen.
- Fila: grid `30px 1fr auto`, alto mín. 32px: símbolo (Mono 12px/600), etiqueta 12.5px gris, input 108×28px (borde `#e3e5e8`, radio 6px, fondo `#fafbfb`, Mono 12.5px alineado a la derecha, unidad “m”/“kN” en `#9aa1a9`). Focus: borde acento + anillo 3px `--acc-soft`.
- Selects para f'c (21/28/35 MPa), fy (420/280 MPa), Ø (10/12/16/20 mm).
- Filas de solo lectura: separación en conectada, refuerzo de columna/viga, conteo de barras, excentricidad R–CG (combinada), Resumen (área m², volumen m³, acero kg) en color acento.
- Editar un valor → `sanitize()` → regenera armadura (sin animación) → actualiza panel y modelo en tiempo real.

## Design Tokens
Colores UI:
- `--bg #f3f4f5`, `--panel #ffffff`, `--line #e3e5e8`, `--line2 #eceef0`, `--view #eceef0`
- `--ink #1b1f24`, `--mute #69717b`, `--faint #9aa1a9`
- `--acc oklch(0.55 0.13 250)` (≈ `#2f6fae`), hover `oklch(0.45 0.13 250)`, `--acc-soft oklch(0.955 0.018 250)`
- `--steel oklch(0.62 0.13 45)`

Materiales 3D (MeshStandardMaterial):
- Zapata `#d6d3cc`, Columna `#c3bfb7`, Viga `#a9b5c1` (rugosidad .92, metal 0)
- Acero principal `#c4683f` (r .42, m .3), Estribos `#8f5a44` (r .5, m .25)
- Suelo `#cdbd9f` transparente; aristas `#353b43`; grilla `#c3c8ce/#d7dbe0` 40 m paso 0.5 m
- Rayado de corte: zapata `#bdb9b1/#8e8981`, columna `#b3aea6/#86817a`, viga `#9fabb7/#77838f`, suelo `#d6c8ac/#b9a887`

Tipografía: **IBM Plex Sans** (400/500/600) para UI, **IBM Plex Mono** (400/500/600) para valores, cotas y rótulos. Base 13px/1.4.
Radios: 3px (etiquetas), 5–7px (botones), 9–10px (contenedores segmentados/pasos).
Sombras: segmento activo (arriba); barra de pasos `0 4px 16px rgba(20,24,30,.06)`.
Easing: easeInOutCubic para geometría y cámara; easeOutCubic para barras.

## Iluminación / escena
Provista por `three-d-stage.js` (renderer, luz de estudio, OrbitControls, sombras, exportadores). En el prototipo el suelo de sombra del stage se oculta, la luz key se intensifica a 1.9 y su cámara de sombra se amplía a ±12 m. `renderer.localClippingEnabled = true` para los cortes.

## Exportación
OBJ+MTL y GLB del grupo `cimentacion` (subgrupos `concreto` y `armadura`, mallas nombradas: `zapata_Z1`, `columna_C1`, `viga_conexion_VC1`, `Z1_inf_L_3`, `C1_estribo_4_a`, …). Antes de exportar se eliminan temporalmente objetos invisibles y los marcados `userData.noExport` (aristas).

## State Management
- `params` (objeto anterior) — persistente/proyecto.
- `type`: 'iso' | 'comb' | 'conn'
- `mode`: 'modelo' | 'transparente' | 'armadura' | 'seccion'; `secAxis`: 'long' | 'trans'
- `flags`: { dims, soil, axes, loads } (todos true por defecto)
- `transition`: { keys, from, to, t0 } | null; `pending` tipo encolado
- `rebar`: lista de barras + tiempo de inicio de revelado
- `camTween`: interpolación de cámara activa (se cancela al arrastrar)

## Interactions resumen
- Atajos: 1–4 modos, D cotas, S suelo, R restablecer vista (ignorados si el foco está en un input).
- Orbitar/zoom/pan: OrbitControls con amortiguación.
- Vistas: Isométrica dir (1.05, 0.78, 1.4); Planta (0,1,ε); Frontal (0,0.02,1); Lateral (1,0.02,0). Encuadre: bbox de elementos visibles + márgenes, distancia = r / sin(fov/2) · 1.12.

## Notas / pendientes
- La resultante y el “Resumen” son cálculos geométricos/estáticos de demostración; el diseño estructural real lo debe proveer el motor de cálculo del programa.
- Conectar el panel a la persistencia/undo del programa.

## Files
- `Cimentacion 3D.html` — prototipo completo (layout, lógica paramétrica, armadura, anotaciones, UI).
- `three-d-stage.js` — web component visor/exportador three.js (renderer, luces, controles, exportación OBJ/GLB).
