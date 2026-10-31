# Fase 8 · De la planta a las cimentaciones · 2026-10-31

Plan: `docs/plan_integracion_interfaz_cima.md` §5, fase 8. Decisiones que aplica: DI-3 (placas
fuera de alcance), DI-4 (las reglas proponen, el comparador decide y el proyectista aprueba),
DI-5 (linderos desde el polígono), DI-11 (interferencias) y DI-6 (E.030 art. 65.1 solo informa).

Tipo de tarea: **implementación**. La ingeniería de la fase ya existía: las herramientas de
planta de la sesión de planta (`planta/`, C2, `docs/c2_herramientas_de_planta.md`):
- candidatas R1–R3;
- comparador y diseño por lotes;
- contención en el lote e interferencias;
- derivación de la petición de cada grupo.

Esta fase es el producto que las usa. No cambia el motor ni ningún resultado congelado.

## 1. El recorrido

En la pestaña 03, con columnas en el proyecto, se abre **«Proyecto en planta»**. El diseño
individual sigue a un clic, «Diseño individual», y desde él se vuelve con «Proyecto en planta».

1. **Datos de grupo** (`DatosDeGrupo.tsx`). Lo que es solo del grupo, una vez por tipología, en
   las `plantillas` del archivo v2:
   - aislada: ganchos;
   - combinada: el recubrimiento de la cara superior;
   - conectada: modelo de análisis, reparto del par, sección, apoyo, peso propio y rigidez de
     la viga, y ganchos de cada zapata.

   También los **criterios**: la holgura mínima entre cimentaciones y la distancia de búsqueda
   del vecino. Nada tiene valor por defecto que decida por el proyectista: lo que falta se
   dice.
2. **Agrupar**, de tres maneras:
   - «Proponer agrupaciones», con las reglas R1–R3;
   - elegir columnas en la planta y crear el grupo con su tipología;
   - «Comparar opciones» para la selección: cada una en su aislada, todas en una combinada y,
     con dos, la conectada. Muestra estado, concreto y acero, en el orden del motor.

   El grupo se crea **pendiente**.
3. **Aprobar** cada grupo en su detalle. Se puede rechazar, volver a pendiente, quitar o fijar
   la alternativa del motor.
4. **«Diseñar planta».** El motor diseña los grupos aprobados y la planta verifica contención e
   interferencias.
   - Estado del proyecto en el vocabulario único, con los pendientes, las interferencias, el
     aviso de E.030 art. 65.1 y el concreto y el acero totales.
   - Estado de cada grupo.
   - Todas las cimentaciones en planta, coloreadas por estado, o **en una sola escena 3D**.
5. **«Ver en el diseño individual».** Abre el grupo con su petición vigente, con resultados,
   3D, traza y memoria. El nombre dice de qué proyecto y de qué grupo viene. Al volver, el
   diseño de la planta sigue ahí.

**Un diseño de un estado anterior se dice.** El estado mostrado lleva la firma del proyecto
con que se pidió; si el proyecto cambia, avisa «vuelva a diseñar la planta».

## 2. Rutas de la pantalla (`api/proyecto_planta.py`)

Son de la sesión principal y envuelven, sin reescribir, las funciones de `planta/`:

| Ruta | Qué hace |
|---|---|
| `POST /api/proyecto-planta/grupos/crear` | Grupo PENDIENTE con la petición derivada (`base_de`, `ordenar_miembros`, `peticion_efectiva`, lo mismo que el agente al aceptar «crear grupo»). 422 legible si faltan datos de grupo, si un miembro ya tiene grupo vivo o si es una placa |
| `POST /api/proyecto-planta/disenar` | `comparador.disenar_planta` y, por grupo, las **piezas 3D**: huella en SI con cota de fondo y de cara superior |
| `POST /api/proyecto-planta/comparar` | `comparador.comparar` |
| `POST /api/proyecto-planta/candidatas` | `candidatas.listar` |

Todas **regeneran** primero las peticiones de los grupos (`unidades.regenerar_peticiones`). Al
editar un elemento en la pestaña 02, la petición guardada deja de casar y la planta daría 422.

**Cotas de la escena (solo dibujo):**
- zapatas: fondo en −Df y cara superior en −Df + h, con el h de la alternativa del motor;
- viga: fondo en −Df + z_b y su canto;
- columnas: desde la cara superior de su zapata hasta 0,6 m sobre el terreno.

## 3. Lo que la pantalla no hace

- No calcula: ordena, aprueba y presenta. Las huellas en SI se dibujan con el factor `to_si`
  del motor.
- No aprueba nada por su cuenta. Las reglas y el comparador solo proponen.
- No reacomoda zapatas para evitar una interferencia: la informa (DI-11).
- La enumeración de opciones a comparar es la de las tipologías del motor, no una regla de
  ingeniería: cuál conviene lo dice el comparador y lo decide el proyectista.

## 4. Pruebas

| Suite | Qué cubre |
|---|---|
| `tests/test_proyecto_planta_pantalla.py` (8) | Grupo pendiente con petición derivada; orden de la combinada; datos que faltan; miembro repetido y placa; **cotas 3D reconstruidas a mano** desde la alternativa pedida al motor por su cuenta; elemento movido después de agrupar; proyecto en cm; comparar y candidatas con grupos viejos. Una mutación (d en lugar de h) se detecta |
| `ui/src/lib/gruposPlanta.test.ts` (6) | Grupos en el borrador, sin grupo, aprobar con fecha, huérfanos, opciones a comparar, huella en la unidad del proyecto |
| `ui/e2e/proyecto_planta.e2e.ts` | El recorrido entero con el motor real: datos de grupo, propuestas, grupos desde la planta, aprobación, diseño, estado NO VERIFICADA por la conectada (TBD-C1) y CONFORME en las aisladas, escena 3D, grupo en el diseño individual y vuelta. Sin errores de consola |

Comprobado en el navegador en tema claro y en teléfono.

## 5. Pendiente

- **Diseño por lotes de plantas grandes:** cada grupo se diseña con el barrido del motor, y una
  conectada automática tarda unos 20 s (fase 7). Para decenas de grupos conviene no repetir
  los que no cambiaron (fase 10).
- **El archivo v2 completo** (guardar y abrir el proyecto en planta con sus grupos): el
  borrador vive en el navegador.
- **Sesión de planta:** `agente/sesion.py` puede usar `api.proyecto_planta.crear_grupo` en
  vez de su copia del alta del grupo (anotado en la coordinación).
