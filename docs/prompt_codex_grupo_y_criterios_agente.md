# Encargo a la sesión de planta: contratos de la Fase 14 y criterios del agente · 2026-11-14

Para pegar en la sesión de planta (rama `claude/agente`, `D:/zapata-codex`). Antes, integrar `main` en la rama.

---

Recibe `main` en `claude/agente`. Trae tres rutas nuevas del motor y un documento de criterios de diseño para el agente.
Usa el motor sin modificarlo; si te falta algo del motor o de un contrato, pídelo en el registro de coordinación.

## 1. Contratos disponibles (todos en `api/schemas.py`, respuesta en SI)

| Ruta | Petición | Respuesta | Para qué |
|---|---|---|---|
| `POST /api/design-footing-axis` | `FootingAxisDesignRequest` | `FootingAxisDesignResponse` | Eje de zapatas al ras unidas por una viga (E1, E2, E4). `axis` X o Y; cada zapata con `along_m`, `across_m`, `edge` INICIO/FIN, `transverse_edge` MIN/MAX y holguras |
| `POST /api/design-plain-strip` | `PlainStripDesignRequest` | `PlainStripDesignResponse` | Cimiento corrido simple o ciclópeo bajo un tramo de muro (E5, C1 a C3), con sus nudos (`WallNodeInput`) |
| `POST /api/design-footing-group` | `FootingGroupDesignRequest` | `FootingGroupDesignResponse` | Grupo de zapatas con vigas en X y en Y (E7). Cada zapata con `x_m`, `y_m`, `edge_x`, `edge_y` (MIN/MAX), `clearance_x_m`, `clearance_y_m`; cada viga con `label`, `a`, `b` y sección propia opcional (`beam`; sin ella, la común) |

Las tres:
- aceptan los tres modos de carga, incluido `combination_set = "E060_E030"`, y las unidades de la petición (están
  clasificadas en `api/unit_fields.py` y registradas en `/api/units/rewrite` como `eje_zapatas`, `corrido_simple` y
  `grupo_zapatas`);
- verifican las dimensiones si se declaran las tres (B, L, h) de TODAS las zapatas y las buscan si no se declara
  ninguna;
- devuelven `status` (CheckStatus crudo), `status_label`, `checks` con `scope`, `discard_reasons` y
  `stopped_because` cuando no hay solución.

La columna en tracción (E6, contrapeso) no tiene ruta: la resuelve el motor dentro de cualquier zapata de una columna.

## 2. Botón «Proponer toda la cimentación»

Sustituye, donde el motor ya lo entrega, el doble lindero con corridas armadas por la solución de E1:
1. Cada eje de columnas contra un lindero → `design-footing-axis`.
2. Cada tramo de muro entre zapatas → `design-plain-strip`.
3. Una columna de esquina o de lindero que es el ala de un muro y queda en tracción con el sismo → grupo con
   `design-footing-group`, armado según `docs/criterios_diseno_para_agente.md` §2.5 (viga bajo el muro hasta la
   siguiente columna del muro; un muro corto con sus dos alas se une a una columna pesada más; sin mallas largas
   cerradas).

Las columnas a menos de ≈ 1,5 m siguen en combinadas: el grupo todavía no las admite.

Rotula como SUPUESTO todo lo que el botón ponga sin dato (sección de viga, ganchos, barra vertical) y no declares
μ, FS, k_s ni la rigidez de E.060 §15.2.6.

## 3. Lo que debe aprender el agente

Añade a `agente/conocimiento.py` fichas con estado `decidido` y fuente `docs/criterios_diseno_para_agente.md` para:
- E4 a E9, con su situación, su solución y su ruta (E8: la viga toma la flexión de la zapata en su dirección; E9: sin
  deslizamiento ni volteo en zapatas atadas por vigas), la cuantía máxima de §21.5.2.1 en las vigas y C3;
- cómo reconocer las alas de un muro (§1 del documento) y cómo armar el grupo del eje 8 (§2.5);
- lo que todavía no se resuelve (§3), para que no lo prometa.

Una ficha explica y propone; no levanta un FAIL ni un NO VERIFICADO, y no convierte un supuesto del ensayo en dato del
edificio. Las dimensiones del ensayo del eje 8 (2,6 × 2,6 × 1,2 m, vigas de 0,30 × 0,90) no son resultados del
proyecto.

## 4. Al terminar

Registra la entrega en el documento de coordinación y avisa para integrarla en `main`.
