# Importación de ETABS: muros entre caras · 2026-11-12

## Problema

Lo reportó el proyectista: al importar un modelo de ETABS 22, el programa lee todo, pero no deja
importar los muros junto a las columnas porque «se superponen».

La causa: la propuesta (`etabs/elementos.py::proponer_elementos`) tomaba cada pier como placa
rectangular «de nodo extremo a nodo extremo». En ETABS un muro llega al EJE de la columna o del muro
que lo recibe, así que en planta se metía dentro de ellos. El modelo de prueba «MOD 01 1908 V1 PLACA 1a»
daba 13 pares superpuestos.

Esto tenía dos consecuencias:
- el proyecto no admite elementos superpuestos, de modo que había que elegir uno de cada par;
- el nudo del eje quedaba dentro de dos piezas, y la asignación de apoyos lo declaraba AMBIGUO y no
  lo daba a ninguna.

La importación por F2K/Excel (`planta/importacion.py`) ya cortaba los paños en las caras de las
columnas: la de ETABS no.

## Decisiones del proyectista (2026-11-12)

| Caso | Regla |
|---|---|
| Un muro termina en el eje de una columna | Empieza en la cara de la columna (pedido directo del proyectista) |
| Un muro termina dentro de otro muro continuo (en T) | Empieza en la cara del muro continuo; ese muro no cambia |
| Esquina en L: los dos muros terminan en el mismo nudo | El muro más largo conserva la esquina y el otro empieza en su cara. Con igual largo, la conserva el de nombre anterior |
| Una columna en medio de un muro | El muro se parte en dos tramos, `P-1` y `P-2`, que empiezan en las caras de la columna |

Es una regla de INTERPRETACIÓN de la geometría de entrada, no un criterio normativo.

## Implementación

En `etabs/elementos.py`:
- `Muro` y `_muros_entre_caras` aplican las cuatro reglas sobre el eje de cada placa rectangular.
- `_tramo_ocupado` define la «cara»: el borde de la otra pieza dentro de la banda del espesor del
  muro.
  - Con piezas alineadas, es su cara.
  - Con piezas giradas, es lo justo para que dejen de superponerse: quedan en contacto sin solaparse.
- Una columna cuenta solo si toca el EJE del muro.
- El origen de cada placa guarda:
  - `largo_entre_nodos_m`, el largo de ETABS;
  - `caras: {inicio, fin}`, la pieza de la que arranca y en la que termina;
  - `tramo: "k de n"` cuando el muro se parte.
- La pantalla (`EtabsPanel.tsx`) lo rotula: «entre caras: P1A y C3», «tramo 1 de 2 de P6A».

Lo que **no** cambia:
- **Placa en L:** no se recorta, porque está fuera de alcance (P12-10 a P12-13). Una columna dentro
  de ella sigue informándose como superpuesta: es el caso C18 con P8.
- **Muros que se cruzan** sin que ninguno termine en el otro (en X) siguen superpuestos: no hay regla
  decidida para ellos.
- **Un muro que queda entero dentro de una columna** no se importa, y se dice por qué en «no se
  importan».
- **Las cargas no se tocan en este paso.** Los apoyos de ETABS se asignan después por coordenadas
  (`etabs/asignacion.py`, DI-10). Ahora el nudo del eje cae dentro de una sola pieza:
  - en una columna, el nudo de su eje va a la columna, con la parte de la reacción del muro que
    ETABS da en ese nudo. No se reparte nada que ETABS no entregue;
  - en una T, el nudo va al muro continuo;
  - en una esquina, al muro que la conserva.
- **Un apoyo que no queda en ninguna pieza** se informa como «apoyo sin elemento». Por ejemplo, un
  nudo de la malla del muro que quede dentro de la columna sin estar en su eje. Nunca se asigna al
  más cercano.

## Resultado con el modelo «PLACA 1a»

- De 13 pares superpuestos queda 1: C18 dentro del ala de P8, una placa en L.
- Se resuelven:
  - 6 muros contra columna;
  - 2 en T (P1C y P1D en P1A);
  - 3 esquinas en L (P1A con P1B y con P1E; P6A con P6B);
  - 1 columna en medio (C19 parte P6A en P6A-1 y P6A-2).
- Con todo importado salvo P8, la asignación de apoyos no deja ninguno ambiguo y ningún elemento sin
  apoyo.
- Ejemplo a mano: P1C iba de x = 0 a 2,75 m. Ahora va de 0,15 m (cara de P1A, de 0,30 m) a 2,625 m
  (cara de C3, de 0,25 m a lo largo de X): largo 2,475 m.

## Pruebas

- `tests/etabs/test_elementos_caras.py` (14), con valores escritos a mano para cada regla:
  - extremos, T, L, empate y columna en medio;
  - muro entero dentro de una columna y muros cruzados;
  - columna girada en contacto exacto;
  - el modelo real, la asignación sin ambigüedades y las rutas de la API.
- Dos mutaciones detectadas: sin recorte por columnas fallan 9; con la regla de la esquina invertida
  fallan 4.
- `tests/etabs/test_elementos.py`: las cuatro pruebas que fijaban el comportamiento anterior (P1C de
  nodo a nodo, C3 superpuesta con P1C, 29 elementos) se actualizaron a la decisión.
- `tests/etabs`, `tests/planta` y `tests/agente`: 398 aprobadas. Vitest 212, con
  `EtabsPanel.test.tsx` nueva. Tipos y lint limpios; `ui/dist` recompilada.
- No se probó con ETABS abierto: la lectura real necesita ETABS 22 en la máquina. La propuesta y la
  asignación se probaron con la lectura guardada del modelo «PLACA 1a».
