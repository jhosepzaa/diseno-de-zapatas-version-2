# Pestaña 01 Terreno: grilla de ejes y limpieza · 2026-11-12

Pedido del proyectista: quitar de la pestaña lo que no es relevante para el diseño («el S2 o esas
cosas»), y dar una grilla que ayude a dibujar el terreno, con longitudes editables y vértices que
encajen en ella. Solo cambia la interfaz: `engine/`, `api/`, `planta/` y `tests/freeze/` no se tocan.

## 1. Qué se quitó y por qué

Criterio: se quita lo que ningún cálculo de la cimentación lee. Evidencia en el propio motor,
`engine/codes/peru/e030_site.py`: «La cimentación no los vuelve a usar. Ninguna verificación de
zapata lee este módulo. Zona y perfil sí entran en E.030 art. 65.1».

| Elemento de la pestaña | Lo usa el diseño | Qué se hizo |
|---|---|---|
| S, T_P y T_L (Tablas N° 4 y N° 5) | No: son del análisis sísmico de la estructura | Quitado de la pantalla |
| V̄s30 | No: solo servía para interpolar S, T_P y T_L | Quitado de la pantalla |
| Z (Tabla Nº 1) como dato mostrado | No | Quitado de la pantalla |
| Pestaña lateral «Zona» | — | Quitada; su aviso pasó al panel «Datos» |
| Mosaicos grandes de tipo de suelo y zona en la cinta | — | Quitados de la cinta |
| Tipo de suelo (S0–S4) y zona sísmica (1–4) | Sí, pero solo para el AVISO de E.030 art. 65.1 (DI-6), que informa si la norma pide elementos de conexión | **Se conservan**, compactos y opcionales, en «Datos › Sitio sísmico» |

- Tipo de suelo y zona ya no figuran en «Faltan datos del proyecto»: el archivo del proyecto nunca
  los exigió (`faltantesProyecto` ya los excluía). Se pueden dejar sin elegir, o deseleccionar
  pulsando otra vez el elegido.
- **No se borra ningún dato del archivo.** `vs30_m_s`, `perfil_suelo` y `zona_sismica` siguen en el
  modelo v2 (`planta/modelo.py`) y un proyecto que los trae los conserva. La memoria de cálculo sigue
  mostrando su tabla de sitio cuando el proyecto declara zona y perfil: no se cambió.
- **Decisión que queda al proyectista:** quitar también el tipo de suelo y la zona. Hacerlo deja el
  aviso del art. 65.1 sin poder evaluarse («sin determinar»), en la pantalla, en el comparador de la
  planta y en el agente. No cambia ningún estado de verificación, pero es un aviso normativo: no se
  retira sin su aprobación (CLAUDE.md §3).

## 2. Grilla de ejes

Ayuda de DIBUJO. Ningún cálculo la lee: al diseño entra el polígono del lote, validado en la planta.

- **Modelo** (`ui/src/lib/grilla.ts`): origen y separaciones entre ejes verticales (A, B, C…) y
  horizontales (1, 2, 3…), con tres interruptores (ver, imán, arrastre).
- **Crear:** «Grilla del lote» pone un eje por cada coordenada distinta de los vértices; «Grilla
  regular» pide número de tramos y separación en cada dirección.
- **Editar:** panel lateral «Grilla». Cada separación es un campo; se añaden y quitan ejes al final;
  el origen se mueve.
- **Los vértices siguen a los ejes:** al cambiar una separación o el origen, los vértices que estaban
  sobre un eje (a menos de 1 mm) se mueven con él. Cambiar A–B de 14 a 16,5 m alarga el lote. Es un
  solo paso del historial. Se puede apagar.
- **Imán:** al arrastrar un vértice, cada coordenada se pega al eje más cercano si está a menos de
  una distancia proporcional al zoom; si no, a la rejilla fina de 0,05 m de siempre. El eje al que se
  pega se resalta y la barra de estado dice «Sobre el eje C · 2».
- **Encajar lote:** lleva cada vértice a su eje más cercano.
- **Contorno como lote:** el lote pasa a ser el rectángulo exterior de la grilla.
- **Dibujo:** ejes de trazo y punto con globos abajo y a la izquierda y las separaciones entre ellos.
  La vista ajustada les deja sitio.

### Unidades y persistencia

- Se guarda en **metros**, no en la unidad del proyecto: cambiar de unidades no la toca. La pantalla
  la lleva a la unidad del proyecto con el factor `to_si` de `/api/reference` (CLAUDE.md §9 bis); no
  hay tabla de equivalencias nueva.
- Vive en el borrador del navegador (`BorradorPlanta.grilla`, opcional) y entra en deshacer/rehacer.
  `App.tsx` la conserva cuando otra pestaña o una tarjeta del agente reemplaza el borrador.
- **No va al archivo del proyecto.** El modelo v2 es estricto (`extra="forbid"`) y es de la sesión de
  planta. Al abrir un archivo, la grilla se vuelve a crear con «Grilla del lote». Si el proyectista
  la quiere dentro del archivo, hace falta un campo `terreno.grilla` en `planta/modelo.py`,
  clasificado en `api/unit_fields.py`: pedido anotado en el registro de coordinación, sin urgencia.

## 3. Otras mejoras de la pestaña

- Los campos de coordenadas de los vértices y de las separaciones confirman al salir o con Intro:
  escribir «12.5» es un paso del historial y no cuatro.
- «Revisar lindero» pasó a la fila de su grupo: fuera de ella partía la cinta y tapaba el rótulo.
- El rótulo «Límite del terreno» va en el centroide del área: en un lote en L caía sobre el vértice
  de la esquina entrante.
- La pestaña lateral «Suelo» se llama «Datos», que es lo que contiene (proyecto, unidades, suelo,
  materiales y sitio sísmico).

## 4. Pruebas

- Vitest: 210 en 36 archivos antes del último ajuste; `grilla.test.ts` (9), `lote.test.ts` con el
  centroide y `proyectoPlanta.test.ts` actualizados, 26/26 después. Tipos y lint limpios.
- Playwright, un trabajador: `terreno.e2e.ts`, `terreno_grilla.e2e.ts` (nueva) y las dos de
  `lindero_revision.e2e.ts`, 4/4. De las nueve pruebas de `flujo_completo`, `experiencia_proyecto`,
  `lindero_alineacion` y `archivos_y_barras`, siete pasan y dos fallan por el entorno (abajo);
  `flujo_completo.e2e.ts`, repetida con el servidor SIN clave, pasa (5,8 min).
- Comprobado a mano en el navegador integrado, sobre `ui/dist` recompilada: crear la grilla, cambiar
  una separación (el lote la sigue), añadir un eje, arrastrar V3 hasta el eje C (queda en 12,00;
  12,00) y recargar (la grilla sigue).
- No se corrió la batería completa de Playwright ni pytest: no cambia código de Python.

### Dos fallos de entorno, no de este cambio

- `flujo_completo.e2e.ts` espera el mensaje «No hay clave de API en el servidor». Con la variable
  `ANTHROPIC_API_KEY` ya creada, un servidor arrancado desde la app la hereda y la prueba falla en ese
  paso. **Las pruebas de navegador se corren con la clave fuera del entorno**
  (`env -u ANTHROPIC_API_KEY npx playwright test …`), también para no gastar crédito por accidente.
- `experiencia_proyecto.e2e.ts › visor individual` exige un recurso `/assets/FoundationViewer-…`, que
  solo existe en la interfaz compilada: contra el servidor de desarrollo (puerto 5173) falla siempre.
