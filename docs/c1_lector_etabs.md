# C1 · Lector de ETABS 22, sin IA · 2026-10-30

Encargo: `docs/encargo_codex_agente.md` §4, C1. Decisiones: DI-7, DI-9, DI-10
(`docs/fase1_decisiones_interfaz_cima.md`).

## Decisiones del proyectista en esta etapa

| Fecha | Decisión |
|---|---|
| 2026-10-29 | Solo **ETABS 22** por ahora: «todavía no usemos etabs 2016» |
| 2026-10-30 | Modelo de trabajo: `D:\Practicas ING AYALA\MOD 01 1908 V1 PLACA 1a.EDB` |
| 2026-10-30 | El programa obtiene las reacciones **por sí mismo**, por la API de ETABS, sin exportar tablas. Es la vía de lectura directa de la DI-7, que pasa a ser la primera |
| 2026-10-30 | Correspondencia: **CM = combinación «CM»** (Carga Muerta + Peso Propio), **CV = combinación «CV»**, **SX = «Sismox»**, **SY = «Sismoy»** (casos estáticos, a nivel de resistencia). Motivo del proyectista: los estáticos dan las reacciones positivas y negativas que corresponden al diseño de cimentaciones |

## 1. Cómo se lee

`etabs/lector_api22.py`:
1. Copia el `.EDB` a una carpeta **temporal**. El archivo del proyectista no se abre.
2. Abre la copia en ETABS 22 por su API .NET (`ETABSv1.dll`) con `pythonnet` (`coreclr`).
   La vía COM con `comtypes` no sirve en ETABS 22, que no trae biblioteca de tipos.
3. Fija las unidades en kN-m. Si un caso pedido no tiene resultados, analiza la copia.
4. Lee los apoyos (puntos con restricciones) y sus coordenadas, los casos con su tipo, las
   combinaciones con sus componentes y factores, y las reacciones por apoyo y por caso.
5. Cierra ETABS.

Medido con el modelo PLACA 1a:
- 92 apoyos a z = −0,90 m: 32 empotrados (columnas) y 60 articulados (placas);
- la primera vez, el análisis tarda de 2 a 3,5 min; las lecturas siguientes, unos 50 s.

El resultado es el objeto común `etabs/lectura.py::LecturaEtabs`: reacciones por apoyo y por
caso, en SI y tal como las da ETABS (sobre la estructura, en ejes globales).

## 2. Signos y ejes (DI-10)

`etabs/conversion.py`, una sola implementación:

```text
P = F3     Mx = −M2     My = +M1     Hx = −F1     Hy = −F2      (M3, torsión, informativa)
```

- **Derivación:** la carga sobre la zapata es la reacción cambiada de signo, y `Mx` desplaza
  la resultante a lo largo de +X (E.050 art. 28.1).
- **Confirmación:** `etabs/prueba_signos.py` arma por la API una columna empotrada con brazos
  de 0,50 m en +X y 0,30 m en +Y, la analiza en ETABS 22 y guarda las reacciones crudas en
  `etabs/confirmaciones/etabs22.json`.
- La estática a mano coincide con error < 1e-11, y la lectura se habilita solo si
  `confirmada("22")` lo dice.

## 3. Conservación

`contrastar_base` suma las fuerzas y los momentos de todos los apoyos respecto del punto de
referencia de ETABS, y los compara con la tabla «Base Reactions» que ETABS calcula por su
cuenta.
- Así quedan comprobados a la vez que no falte ningún apoyo, sus coordenadas y los signos.
- En el modelo PLACA 1a coinciden los siete casos y combinaciones estáticos leídos.
- En espectros y envolventes no se compara, porque la suma de máximos no es el máximo de la
  suma; esos casos se dicen en `avisos`.

## 4. Correspondencia de casos (DI-9)

`etabs/correspondencia.py`. **La declara el proyectista**; `proponer` solo sugiere, con su
motivo, y si hay varias candidatas lo dice en vez de elegir. `validar` rechaza:
- un nombre que no existe;
- una combinación **factorizada**, porque el motor no factoriza una carga ya combinada
  (CLAUDE.md §9);
- un caso **contado dos veces**, por ejemplo «CM» junto con «Carga Muerta». Las combinaciones
  se desarman hasta sus casos base;
- **envolventes, espectros y sumas no lineales.** ETABS da el máximo de cada componente por
  separado y sin signo. Tomarlos juntos como ±S no cubre todas las combinaciones de signo:
  es una decisión pendiente, y en esta versión se rechazan.

Con el modelo PLACA 1a, la propuesta del programa coincide con la del proyectista.

## 5. Asignación a elementos y placas (DI-3, DI-10)

`etabs/asignacion.py`:
- **Columna:** apoyos a menos de 0,05 m de su punto. Es criterio del programa, editable en
  `criterios.tolerancia_asignacion_etabs_m`.
- **Placa:** apoyos dentro de su sección, ampliada en la tolerancia.
- Lo que no casa se informa y no se asigna al más cercano. Un apoyo que casa con dos
  elementos queda **ambiguo** y no se asigna a ninguno.
- **Suma respecto del punto del elemento**, la misma fórmula para columnas y placas:
  `P = ΣP_i`, `Mx = Σ[Mx_i + P_i·(x_i − x_e)]`, `My = Σ[My_i + P_i·(y_i − y_e)]`, `H = ΣH_i`.
  Los apoyos de un elemento tienen que estar al mismo nivel; si no, el elemento no se asigna.
- **Vista previa:** por elemento, «nuevo», «actualiza» (con las cargas de antes y las nuevas)
  o «sin apoyo». **Aplicar** escribe las cargas aceptadas con su origen ETABS (casos y
  apoyos) y regenera las peticiones de los grupos.

## 6. Rutas

| Ruta | Qué hace |
|---|---|
| `POST /api/planta/etabs/leer` | Lee una copia del modelo (1–4 min) y devuelve la lectura, su resumen y la propuesta de correspondencia |
| `POST /api/planta/etabs/correspondencia/propuesta` | Propuesta desde una lectura ya hecha |
| `POST /api/planta/etabs/vista-previa` | Qué recibiría cada elemento. No cambia nada |
| `POST /api/planta/etabs/aplicar` | Escribe las cargas aceptadas. Es la acción de la tarjeta «Aceptar» (DI-12); recalcula la vista en el servidor |

## 7. Validación

`tests/etabs/` (30 pruebas, sin abrir ETABS):
- la lectura real del modelo PLACA 1a, guardada como dato;
- la estática a mano del modelo de signos;
- CM = Muerta + Peso Propio reconstruido apoyo por apoyo;
- la suma de una placa reconstruida a mano;
- la tolerancia, la ambigüedad, la vista previa y la aplicación, en SI y en otras unidades.

`tests/etabs/test_lector_api22_real.py` abre ETABS de verdad, solo si se declara
`ETABS22_MODELO`.

Mutaciones detectadas:
- seis de signo y de eje;
- en la asignación: traslado de momentos, tolerancia y ambigüedad;
- en la correspondencia: doble conteo, envolvente y factor;
- en la conservación: momento en la base.

## 8. Pendiente

- **Importar los elementos desde ETABS** (columnas con su sección y placas por su etiqueta
  de pier), para no dibujarlos a mano. Exige confirmar con un modelo de prueba cómo se
  orientan T2 y T3 de la sección respecto de X e Y.
- **Espectros y envolventes como ±S:** decisión del proyectista si algún día se usan.
- **ETABS 2016:** cuando el proyectista lo pida. Su API sí funciona con `comtypes`, pero la
  conversión tiene que confirmarse en esa versión.
- **El lector de tablas exportadas:** ya no es la primera vía.
