# Encargo a la sesión de planta: botón «Proponer toda la cimentación» · 2026-11-13

De: sesión principal (`main`). Para: sesión de planta (`claude/agente`, `D:/zapata-codex`).
Lo transmite el proyectista.

## Objetivo

El proyectista quiere un solo botón que proponga la cimentación de TODA la edificación y la dibuje en
el plano, sin chat. El resultado debe parecerse al del PDF «Sesión 17: Diseño de cimentaciones en SAFE»,
que diseña este mismo edificio. Análisis, comparación y decisiones:
`D:/Programa diseño de zapata/docs/fase14_cimentacion_como_sesion17.md` (léelo primero).

Decisiones del proyectista del 2026-11-13:
- **E1:** el lindero se resuelve como el PDF: zapata por columna al ras, viga de cimentación por eje y
  cimiento corrido ciclópeo bajo los muros. La corrida armada actual queda como alternativa.
- **E2:** cada eje con varias zapatas es un cuerpo rígido con una recta de presión. Sin balasto.
- **E3:** el botón decide con REGLAS DEL PROGRAMA. No llama a la API de Anthropic.

## Antes de empezar

- Recibe `main` por merge. Trae tu rama integrada (`5475cdd`) y dos cambios de la sesión principal en
  `etabs/`, hechos a pedido directo del proyectista:
  - `a296c1a`, muros entre caras;
  - `a9b0e22`, al ras del lindero: `proponer_elementos(geo, version, lote)`, `CLAVE_APOYO`, y
    `asignar` casa una columna desplazada con el apoyo de su `clave_importacion`.
  No reviertas esas reglas. Detalle: `docs/etabs_muros_entre_caras.md`.
- Reglas de siempre: no tocar `engine/`, los contratos existentes de `api/` ni `tests/freeze/`; no
  regenerar baselines; no inventar datos ni criterios; sin push salvo que el proyectista lo pida; aviso
  en el registro antes de una batería pesada; pruebas con la clave de Anthropic fuera del entorno.

## Parte 1 · El botón, con lo que el motor ya tiene

**1.1 Orquestador determinista** (`planta/`, módulo nuevo). Entrada: el proyecto. Salida: una propuesta
completa, sin escribir nada en el proyecto.
- Cada elemento queda en exactamente un grupo propuesto, o en una lista «sin propuesta» con su motivo.
  Ningún elemento se omite en silencio y ninguna carga se cuenta dos veces.
- Reglas, en este orden, reutilizando lo existente (`candidatas`, `comparador`, `corrida`,
  `doble_lindero`, `doble_cuatro`, `preliminares`):
  1. columna interior cuya aislada cabe y no interfiere → aislada;
  2. vecindad (R1) → combinada;
  3. columnas y muros del lindero → hoy, doble lindero con corridas armadas; cuando el motor entregue
     el eje de zapatas (parte 3), esa será la primera opción y la corrida armada la alternativa;
  4. muros interiores → corrida;
  5. lo que el motor no resuelve → «sin propuesta», con el motivo.
- Cada grupo guarda la regla que lo originó y por qué. Entre opciones, el orden del motor (menor volumen
  de concreto); «ordenar no aprueba».
- Los datos que falten (ganchos, recubrimientos, sección de viga, declaración de rigidez…) no se
  inventan. Se usan los supuestos ya AUTORIZADOS (barra vertical, perfil preliminar de vigas), rotulados
  SUPUESTO, y lo demás queda NO VERIFICADO con su pendiente.
- Determinista: la misma entrada da la misma propuesta. Sin llamadas a Anthropic.

**1.2 Ruta aditiva.** `POST /api/planta/proponer-todo` con `{proyecto}` → propuesta con, por grupo:
tipología, miembros, regla y motivo, estado y rótulo del motor, alternativa elegida, huellas para dibujar
y pendientes; más `sin_propuesta`, el estado del conjunto, las interferencias y un resumen (volumen de
concreto, masa de acero, número de piezas por tipología). Una segunda ruta, o un parámetro, aplica la
propuesta como grupos PENDIENTES: aprobar sigue siendo del proyectista.

**1.3 Pantalla.** Un botón «Proponer toda la cimentación» en la pestaña 03 Cimentaciones:
- dibuja en la planta todas las huellas, vigas incluidas, con el color de su estado;
- lista los grupos con su regla, y lo que quedó sin propuesta con su motivo;
- botones «Aplicar como grupos pendientes» y «Descartar»;
- indicador de avance mientras calcula: el barrido del doble lindero tarda minutos, y hay que decirlo.
Autorizado: el cambio mínimo en `ui/src/components/ProyectoCimentaciones.tsx` para montar el botón. El
componente nuevo va en `ui/src/agente/`. Anótalo en el registro.

**1.4 Honestidad del resultado.** La propuesta no es «la cimentación conforme». Cada grupo lleva su
estado real, y el conjunto no se presenta como conforme mientras haya algo NO VERIFICADO, RECHAZADO o
sin propuesta. No se usa «óptima».

## Parte 2 · Paridad de la importación desde el EDB con la F2K

El proyectista ahora lee su modelo real (`Proyecto final.EDB`) con el panel de ETABS. Con el lote sobre
los ejes ya se importan los 37 elementos, pero quedan diferencias con la importación F2K/Excel:
- los muros de albañilería entran como `placa`. Deben poder ser `muro` (albañilería), con `confinado` y
  su barra, por declaración del proyectista o leyendo de ETABS lo que lo distinga. No se adivina;
- el apoyo de la escalera (apoyo 216, sin sección) queda como «apoyo sin elemento». Debe poder entrar
  como `apoyo_sin_seccion`, como en la F2K;
- `planta/corrida.py` exige el archivo de nudos de la importación F2K: con elementos del EDB no se
  puede crear una corrida. Hay que dar el camino equivalente con los apoyos de la lectura de ETABS.
Sin esta parte, el botón no puede proponer corridas ni doble lindero en un proyecto importado del EDB.

## Parte 3 · Cuando el motor entregue lo nuevo

La sesión principal implementará en el motor:
- el **eje de zapatas conectadas**: en un eje perpendicular al lindero, zapata al ras en cada extremo,
  zapatas interiores (de una columna, o combinada de dos) y vigas entre ellas, como cuerpo rígido;
- la **corrida de concreto ciclópeo o simple** bajo muros (decisiones C1 a C3).
Avisará en el registro con el contrato (DTO y ruta). Entonces la planta deriva los ejes: columnas
alineadas en la dirección perpendicular al lindero, con sus extremos en linderos opuestos o en un
lindero y una zapata interior; y los tramos de muro entre zapatas para el corrido. Mientras tanto,
prepara la detección de ejes y de tramos de muro, sin inventar el contrato.

## Parte 4 · Agente

- `agente/conocimiento.py` e `instrucciones.py`: muros entre caras, al ras del lindero, E1 a E3 y la
  existencia del botón. El agente explica una propuesta; no la sustituye.
- El agente sigue sin proponer μ, FS ni k_s, y sin aprobar grupos.

## Validación

- Reconstrucción independiente de que la propuesta cubre todos los elementos y todos los apoyos una
  sola vez; determinismo (dos corridas, misma salida); mutaciones.
- Prueba con el proyecto importado y con una lectura del EDB.
- Recorrido de navegador: pulsar el botón, ver el plano, aplicar como pendientes, guardar y reabrir.
- Regresión sin tocar congelamientos.

## Entrega

Commits locales en `claude/agente`, entrada en el registro por parte cerrada con lo corrido y lo no
corrido, y qué necesita de la sesión principal.
