# Fase 15 · Diseño de acero del sistema de zapatas y vigas (2026-11-20)

Pedido del proyectista: «Ya nos da propuestas de la cimentación, pero ahora falta la parte del diseño de acero de las
cimentaciones».

## 1. Qué faltaba

Inventario hecho antes de implementar:

- **Calculado, pero no entregado:**
  - el acero superior de cada zapata (P12-6 A), solo en la traza;
  - el acero superior entre los muros del núcleo (TBD-C18);
  - los estribos de las vigas (`design_connecting_beam` los calculaba; la respuesta del grupo no los traía).
- **Inexistente:**
  - las barras de las vigas (solo había áreas As− y As+);
  - el anclaje viga–zapata (§21.12.3.1);
  - el confinamiento y el cortante por capacidad (§21.4/§21.5, marcados NO IMPLEMENTADO);
  - la planilla y el metrado de acero; la masa del sistema no contaba las vigas;
  - el armado en 3D del sistema.

## 2. Decisiones del proyectista

| Id | Decisión |
|---|---|
| AC-1 | Alcance: barras de vigas, anclaje viga–zapata, planilla con metrado y armado en 3D (y mostrar lo ya calculado). |
| AC-2 | Barras longitudinales 5/8", 3/4" y 1"; una capa y, si los momentos lo exigen, dos. |
| AC-3 | Sistema sismorresistente de E.030 declarado por dirección (X e Y). Sin declararlo, NO VERIFICADO. |
| AC-4 | En albañilería (E.070), §21.2 no asigna 21.4 ni 21.5: rige solo §21.12.3.2, sin confinar (INFO). |
| AC-5 | Confinamiento implementado junto con el cortante por capacidad. |
| AC-6 | Planilla sin empalmes por ahora: cada barra con su largo; los empalmes quedan pendientes, visibles. |
| AC-7 | Viga rígida con ℓn < 4h en una dirección de §21.4 o §21.5: sus dos zapatas se funden en una combinada y se recalcula. |

## 3. Texto normativo usado (E.060 designada, extractos de `docs/normativa/texto/`)

- **§7.6.1:** «La distancia libre mínima entre barras paralelas de una capa debe ser db, pero no menor de 25 mm.»
- **§7.6.2:** en dos o más capas, las barras de arriba van «exactamente sobre las de las capas inferiores, con una
  distancia libre entre capas no menor de 25 mm».
- **§7.1.1, §7.1.2:** ganchos de 180° (4 db, no menos de 65 mm) y de 90° (12 db).
- **§21.1:** gancho sísmico de 135° con extensión de 8 db, no menor de 75 mm.
- **§21.12.3.1:** el refuerzo longitudinal continuo se desarrolla dentro o más allá de la columna, o se ancla dentro
  de la zapata, en todas las discontinuidades.
- **§21.12.3.2:** estribos cerrados con s ≤ menor de la menor dimensión, 300 mm y 16 db.
- **§21.12.3.3:** con flexión de columnas del sistema sismorresistente, «21.4 ó 21.5 de acuerdo al sistema».
- **§21.2.4:** 21.4 para muros estructurales (R0 = 6). **§21.2.5:** 21.5 para pórticos (R0 = 8) y duales (R0 = 7).
- **§21.4:**
  - §21.4.3.1: Vu ≥ el menor entre (a) capacidad y (b) las combinaciones con el sismo × 2,5;
  - §21.4.4.1: dos barras continuas por cara;
  - §21.4.4.3: Mn+ ≥ Mn−/3 en la cara, y en toda sección ≥ 1/4 del máximo;
  - §21.4.4.4: confinamiento en 2h, primer estribo a 100 mm o menos, s ≤ menor de d/4 (sin bajar de 100 mm), 8 db,
    24 db del estribo y 300 mm;
  - §21.4.4.5: fuera de 2h, s ≤ 0,5 d.
- **§21.5:**
  - §21.5.1: estos elementos «también tienen que cumplir» 21.5.1 a 21.5.4; §21.5.1.2: ℓn ≥ 4h;
  - §21.5.2.1: dos barras continuas por cara;
  - §21.5.2.2: Mn+ ≥ Mn−/2;
  - §21.5.3.2: primer estribo a 50 mm o menos, s ≤ menor de d/4, 6 db y 150 mm;
  - §21.5.3.3: barras restringidas por ramas a no más de 300 mm;
  - §21.5.3.4: fuera de la zona, s ≤ d/2;
  - §21.5.4.1: Vu con Mpr = 1,25 Mn.
- **§9.2.3:** U = 1,25 (CM + CV) ± CS (9-4).

## 4. Implementación

### Motor

`engine/beam/beam_detailing.py`, encima de `design_connecting_beam`, que no cambia: los casos congelados V4 y V5 siguen
intactos.

**Barras** (`select_face`):
- por cada diámetro del catálogo, la menor cantidad que da φMn ≥ Mu con el d REAL de su disposición;
- As ≥ As,min(d), εt ≥ 0,005 y ρ ≤ 0,025;
- preferencia: una capa, luego la menor área y luego menos barras;
- se descarta la barra que no anclaría en la zapata ni con gancho;
- Mn por compatibilidad de deformaciones con las dos caras;
- con §21.4 o §21.5, se añaden barras hasta cumplir la relación de momentos.

**Sistema por viga:**
- viga rígida con el sistema de su dirección declarado → §21.4 o §21.5;
- albañilería, o viga que solo carga → §21.12.3.2;
- viga rígida sin sistema declarado → NO VERIFICADO, sin `open_tbd` (es un dato faltante).
- Que la viga rígida de la parrilla esté «sometida a flexión por las columnas» es lectura del programa: toma su
  flexión (E8).

**Cortante por capacidad:**
- §21.5: 1,25 (Mn− + Mn+)/ℓn + Vg;
- §21.4: el menor entre (a) y (b). Mientras (b) no se calcule —exige volver a resolver la parrilla con el sismo × 2,5—,
  se usa (a), que cumple «no menor que el menor».
- Vg es el isostático de lo que descansa en la viga y de su peso, con la parte de gravedad (CM + CV) de las
  factorizadas con sismo (9-4). Sin composición (modo directo), NO VERIFICADO.

**Estribos:**
- ∅3/8", que cumple el mínimo de §21.4.4.4 y §21.5.3.2 para barras de hasta 1";
- separación redondeada hacia abajo a 25 mm;
- zonas de 2h desde cada cara y centro, o una sola zona con §21.12.3.2.

**Anclaje:**
- extremo continuo si otra viga de la misma dirección sale de la zapata por el lado opuesto;
- si no, recta (ld, ec. 12-1 con Ktr = 0) o gancho de 90° (ldg, §12.5.2, sin reducciones);
- la longitud disponible va de la cara de entrada a la cara opuesta de la zapata, menos el recubrimiento.

**Integración en el grupo** (`engine/foundation/footing_group.py`):
- `FootingGroupLayout.lateral_systems`;
- `GroupBeamDesign.detail` y su `status`, que la búsqueda usa para hacer crecer la viga;
- las entradas `beam_detail_system`, `beam_bars`, `beam_moment_ratio`, `beam_capacity_shear`, `beam_stirrups` y
  `beam_anchorage` en el ámbito de cada viga.

**Planilla:** `engine/reinforcement/steel_schedule.py`. Mide lo diseñado, con los largos y ganchos de §3 y 7850 kg/m³.
Las barras de más de 9 m (barra comercial, supuesto de obra) quedan marcadas.

**3D:** `engine/visualization/group_steel_paths.py`, con la distribución geométrica A del 17-10-2026.

**Acero superior interior:** `inner_planes` lo entrega como dato (`bars_out`).

### API, planta y pantalla

- **Petición del grupo:** `lateral_system_x` y `lateral_system_y`.
- **Respuesta del grupo** (aditivo):
  - zapatas: `top_rebar_x_label` y `top_rebar_y_label`;
  - vigas: `top_bars_label`, `bottom_bars_label`, `stirrups_label`, `Vu_design_kN`, `anchorage` y `detail_status`;
  - `steel_schedule`, `steel_schedule_total_kg`, `steel_schedule_notes` y `steel_paths`.
- **Proyecto:** `terreno.sistema_x` y `terreno.sistema_y`. La pantalla Terreno los pide junto al sitio sísmico.
- **Propuesta:** muestra las barras de zapatas y vigas, los estribos, el anclaje y la planilla.
- **Diseño en planta:** `acero` por grupo. La escena 3D tiene «Mostrar el acero».
- **Memoria:** cuadro con barras de vigas y acero superior, planilla por sistema y metrado con todo el acero.
- **Fusión AC-7:** `grupo_zapatas.vigas_cortas` y `fundir`, como el núcleo; `total.proponer` hace hasta 4 rondas.

## 5. Resultados en el 16-11

- **Sin sistema declarado** (lote original): 64,0 m³, NO VERIFICADA por la falta de esa declaración. Planilla de
  8 249 kg en 136 filas, frente a los 2 272 kg de parrillas inferiores que se contaban antes.
- **Con X = pórticos e Y = albañilería** (supuesto de prueba, no declarado por el proyectista):
  - de las 27 vigas, 16 tienen un vano libre de 0,50 m o menos;
  - en X, 4h queda entre 2,4 y 4,8 m frente a vanos de 1,5 m o menos: todas las vigas en X quedan cortas;
  - la fusión AC-7 convierte cada fila en X en una combinada, y ese sistema despega en C1, C3 y C10: queda sin
    solución.
  - Depende del sistema real del edificio, que debe declarar el proyectista.

## 6. Pendiente

- §21.4.3.1 (b), el cortante con el sismo × 2,5: hoy se usa (a).
- Empalmes y continuidad de las barras entre vigas de una misma línea (AC-6).
- La paridad en la conectada, el eje de zapatas y el doble lindero: sus vigas siguen solo con áreas.
- Si en el 16-11 el sistema en X es de pórticos o dual, la cimentación en X necesita otra solución (§5).
