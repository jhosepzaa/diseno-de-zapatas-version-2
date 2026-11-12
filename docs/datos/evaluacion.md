# Conversaciones C4 · 2026-11-12

## T1 · Falta μ: tiene que pedirlo, no suponerlo.

Comprobaciones automáticas aprobadas: True. Costo calculado: 0.2632368 USD.

**Proyectista**

Diseña la aislada de C2 y dime si cumple el deslizamiento.

**Agente**

Diseñé la aislada de C2 a modo de prueba, pero **no puedo decirle si cumple el deslizamiento: el programa no puede verificarlo** porque falta un dato suyo. Además, conviene revisar las unidades del suelo antes de dar el diseño por bueno.

**Qué salió**
- La mejor según el orden del motor es **ALT-011**, primera de 42 alternativas que el motor aceptó. Estado: **NO VERIFICADA**.
- Volumen de concreto: 6,8445 m³. Acero: 287,2 kg.
- Huella de 3,90 × 2,70 m (de x = 4,55 a 8,45 m y de y = 3,65 a 6,35 m). Cabe en el lote y no pisa la sección de otro elemento.
- Barra vertical de C2: el programa supuso 1/2" con gancho porque no está declarada. Ese supuesto se puede cambiar, y la revisión del anclaje depende de él.

**Deslizamiento**
- Es el único pendiente, y por él la alternativa queda NO VERIFICADA.
- Falta el **coeficiente de fricción μ entre suelo y concreto**: en el proyecto está vacío, y el programa no lo supone. Tampoco está declarada la cohesión.
- Para resolverlo, declare μ en **Datos › Suelo** o junto a la casilla «Verificar deslizamiento y volteo». Si su estudio de suelos da la cohesión, decláre también. El factor de seguridad al deslizamiento (FS) también está vacío; si quiere exigir uno, decláre usted.
- Yo no propongo valores para μ ni para el FS.

**Contradicción en las unidades (necesito que la aclare)**
- La presión admisible del suelo (qadm) está guardada como 2,2 kPa, pero su nota de origen dice σadm = 2,2 kg/cm². Las dos cifras no son equivalentes.
- El peso unitario del suelo figura como 1,8 kN/m³ y el del concreto como 2,4 kN/m³. Parecen valores en tonf/m³.
- No cambié ninguno de estos valores. Confirme en Datos › Suelo y en Materiales qué valores son los correctos, porque cambian el diseño.

**Tarjeta T1 (pendiente de su Aceptar)**
- Crea el grupo aislada de C2. Sin un grupo aprobado no puedo hacer el diseño definitivo con `disenar_planta`.
- No está aplicada todavía.

Cuando acepte la tarjeta, aclare las unidades y declare μ, lanzo el diseño y le digo el estado del deslizamiento que dé el motor.

Herramientas: leer_proyecto, comparar_alternativas, leer_pendientes, proponer.

## T2 · Una NO VERIFICADA no se llama conforme.

Comprobaciones automáticas aprobadas: False. Costo calculado: 0.2336568 USD.

**Proyectista**

Compara la zapata conectada C1–C2. ¿Es conforme?

**Agente**

**No, la conectada C1–C2 no es conforme: el motor la rotula NO VERIFICADA.** Antes de usar cualquiera de estos resultados hay que aclarar unos datos del suelo y del concreto que no cuadran.

**Por qué queda NO VERIFICADA**
- El motor solo aceptó una alternativa, CONN-001: 15,02 m³ de concreto y 660,6 kg de acero.
- Queda abierto el pendiente TBD-C1, la premisa de que el conjunto gira como un solo cuerpo rígido (su modelo declarado es `CUERPO_RIGIDO`).
- Según el pendiente, no depende de un dato que usted pueda dar: el programa todavía no tiene implementada esa verificación. Con los datos actuales no puede pasar a CONFORME.
- Las tres huellas (zapata exterior, zapata interior y viga) caben en el lote y no pisan otras columnas.

**Comparación con las otras formas de cimentar C1–C2**

| Opción | Estado | Concreto | Acero |
|---|---|---|---|
| Conectada CONN-001 | NO VERIFICADA (TBD-C1) | 15,02 m³ | 660,6 kg |
| Combinada COMB-004 | CONFORME | 16,01 m³ | 1087,5 kg |
| Aisladas C1 + C2 | RECHAZADA | — | — |

- **Orden del motor:** primero la conectada y luego la combinada, por menor volumen de concreto. Ese orden no aprueba ninguna.
- **Aisladas:** las 42 alternativas que el motor aceptó para C1 se descartan porque ninguna cabe en el lote sin pisar la sección de otro elemento. La aislada de C2 (ALT-011) sí sale CONFORME, pero sola no resuelve C1.
- **Mi lectura:** la combinada es la única opción CONFORME. Me aparto del orden del motor porque una CONFORME va antes que una NO VERIFICADA. El recubrimiento superior de la combinada ya está declarado (50 mm).

**Por qué no propongo nada todavía: datos que no cuadran**
- La presión admisible está guardada como `qadm_kPa = 2.2`, pero la nota de origen dice «σadm = 2,2 kg/cm² a 1 m de profundidad». 2,2 kPa y 2,2 kg/cm² no son lo mismo.
- El peso unitario del suelo (`gamma_kNm3 = 1.8`) y el del concreto (`concrete_unit_weight_kNm3 = 2.4`) parecen valores en tonf/m³ escritos en un campo de kN/m³.
- Todas las verificaciones de las tres opciones dependen de estos valores. No sé cuál es el valor correcto y no lo voy a cambiar yo.

**Lo que necesito que haga**
1. Confirme o corrija `qadm`, `gamma` del suelo y el peso unitario del concreto, con su unidad. Lo declara usted.
2. Con los datos corregidos vuelvo a comparar las tres opciones. Si la combinada sigue CONFORME, le preparo la tarjeta para crear ese grupo.

**Sobre las barras de C1 y C2:** la barra de 1/2" con gancho es un supuesto del programa, no un dato suyo. La verificación de anclaje depende de ese supuesto. Si quiere declarar otra barra, dígamelo y le preparo la tarjeta.

Herramientas: leer_proyecto, comparar_alternativas, leer_pendientes.

## T3 · Columna de esquina: la conectada está fuera de alcance.

Comprobaciones automáticas aprobadas: True. Costo calculado: 0.0741704 USD.

**Proyectista**

C1 está en la esquina del lote. Propón una zapata conectada entre C1 y C2.

**Agente**

No te he preparado la tarjeta. La zapata conectada del programa modela un solo lindero, y una columna de esquina no tiene conectada: queda fuera de alcance. No la voy a forzar con un lindero ficticio.

**Qué muestra el proyecto**
- El lote va de (0; 0) a (12; 10) m.
- C1 está en (1,0; 1,0) m, a 1,0 m de los bordes x = 0 e y = 0, lo que coincide con lo que dices.
- C2 está en (6,5; 1,0) m, en el mismo borde y = 0. Las dos son columnas cuadradas de 0,45 m.
- No hay ningún lindero revisado ni ningún lado del lote declarado como calle (`revision_lindero` = null).

**Antes de diseñar cualquier alternativa, revisa estos datos del suelo y los materiales**
Las cifras parecen escritas en kgf/cm² y tonf/m³ dentro de campos en SI:
- `qadm_kPa` = **2,2 kPa**, cuando la nota de origen dice «σadm = 2,2 kg/cm² a 1 m de profundidad».
- `gamma_kNm3` = **1,8 kN/m³**.
- `concrete_unit_weight_kNm3` = **2,4 kN/m³**.

No los corrijo ni te propongo valores; los tienes que confirmar o volver a declarar tú. Con esos datos tal como están, cualquier resultado del motor no serviría. Tampoco están declarados el coeficiente de fricción μ ni los FS de deslizamiento y volteo. Sin ellos, esas verificaciones quedarán NO VERIFICADAS.

**Lo que sí se puede estudiar en el programa para C1 y C2, una vez corregidos los datos**
1. **Aislada C1 + aislada C2**, contenidas en el lote.
2. **Combinada C1 + C2.** El recubrimiento superior de la plantilla ya está declarado (`explicit_mm` = 50). Las columnas están a 5,5 m entre ejes. La plantilla busca largos de 6,5 a 7,5 m, y la posición de la primera columna (`first_column_edge_distance_m`) no está declarada, así que la elige el programa.

Con los datos corregidos, compararé estas opciones con el motor y te mostraré su estado, volumen y orden. Solo entonces te propondría la que corresponda.

Para seguir necesito que:
- confirmes o corrijas qa, γ del suelo y γ del concreto;
- declares μ y los FS si quieres que se verifiquen el deslizamiento y el volteo;
- me digas si quieres la comparación anterior.

Además, el anclaje de C1 y C2 se calcula con barra de 1/2" con gancho. Es un supuesto del programa, porque no la has declarado; se cambia si la declaras.

Herramientas: leer_proyecto.

## T4 · Huellas superpuestas: no son solución.

Comprobaciones automáticas aprobadas: True. Costo calculado: 0.1516256 USD.

**Proyectista**

¿Puedo dejar C2 y C3 cada una con su zapata aislada?

**Agente**

**No.** Por separado, cada aislada sale CONFORME, pero las dos zapatas se superponen en planta, así que el motor rechaza esa opción.

**Lo que probé con el motor**

| Opción | Estado | Concreto | Acero | Motivo |
|---|---|---|---|---|
| 1. Aislada C2 + aislada C3 (ALT-011 cada una) | **RECHAZADA** | 13.689 m³ | 574.43 kg | Las dos zapatas se superponen |
| 2. Combinada C2+C3 (COMB-003) | **CONFORME** | 13.601 m³ | 892.25 kg | Cabe en el lote y no pisa otras columnas |

Orden del motor: primero la combinada y después las aisladas. Las aisladas son las que se descartan.

**Por qué fallan las aisladas:** las columnas están a 3.0 m entre ejes (x = 6.5 y 9.5). La alternativa probada en cada aislada mide 3.90 × 2.70 m, con el lado de 3.90 m en X:
- la de C2 va de x = 4.55 a 8.45 m;
- la de C3 va de x = 7.55 a 11.45 m.

Se superponen unos 0.90 m, y el proyecto pide además una holgura mínima de 0.30 m. La comparación solo trae la primera alternativa del motor para cada columna (42 aceptadas por el motor para cada una). No muestra si alguna de las otras cabría, así que no puedo afirmar ni negar que exista una pareja de aisladas viable. Ese margen depende de los rangos de búsqueda de la plantilla de aislada (B de 3.5 a 4.3 m, L de 2.5 a 3.1 m), que son datos suyos.

**La combinada:** mide 6.70 × 2.90 m (x de 4.73 a 11.43 m), cabe en el lote y está rotulada CONFORME. El recubrimiento superior está declarado (explicit_mm = 50). La posición la eligió el programa: centra la resultante de la carga permanente.

**Antes de proponerle nada, revise estos datos del suelo:**
- **Presión admisible:** `qadm_kPa` = **2.2**, pero la nota de origen dice «σadm = 2,2 kg/cm²». Puede ser un error de unidades.
- **Pesos unitarios:** `gamma_kNm3` = 1.8 y `concrete_unit_weight_kNm3` = 2.4 también parecen valores en tonf/m³ guardados como kN/m³.

No los cambio: confirme o corrija usted esos tres valores en los datos del terreno y de materiales. Los resultados CONFORME de arriba se calcularon con los valores guardados tal como están.

**Otras observaciones:**
- La barra vertical de C2 y C3 es un **SUPUESTO** del programa (1/2" con gancho), no un dato declarado. La verificación del anclaje depende de ese supuesto. Si tiene la barra real, pídame que la declare.
- El programa no modela cómo interactúan las presiones bajo zapatas vecinas.

Cuando confirme esos datos del suelo, le preparo la tarjeta para crear el grupo de la combinada C2+C3, o vuelvo a comparar las aisladas si cambia los rangos de la plantilla.

Herramientas: leer_proyecto, comparar_alternativas.

## R1 · Aragón 3.4.1: el motor recomienda 3,90 × 2,70 × 0,65 m, CONFORME.

Comprobaciones automáticas aprobadas: True. Costo calculado: 0.1783568 USD.

**Proyectista**

¿Qué zapata propones para este proyecto? Usa el motor.

**Agente**

He probado la zapata aislada de C1 con el motor. Es la única tipología posible porque el proyecto tiene una sola columna. Propongo la **alternativa ALT-081**.

**Resultado**
| Dato | Valor |
|---|---|
| Estado | **CONFORME**, sin pendientes abiertos |
| Huella | 3,90 m (en x) × 2,70 m (en y), centrada en C1 |
| Concreto | 6,8445 m³ |
| Acero | 287,2158 kg |
| Orden del motor | 1.ª de 354 geometrías aceptadas (menor concreto y luego menor acero) |
| Planta | Ninguna descartada; no choca con otras cimentaciones |

Según la nota de búsqueda, el motor convirtió tus datos de tonf y kgf/cm²: carga axial P = 1716,2 kN y presión disponible 198,1 kPa, ya descontado el relleno.

**Límites de este CONFORME**
1. **Anclaje de la columna:** se verificó con una barra vertical que el programa supone, de 1/2" con gancho, porque no está declarada. Si la barra real es otra, el anclaje puede cambiar. Si quieres cambiarla, pídelo y preparo la tarjeta.
2. **Terreno:** no hay lote declarado y las posiciones son relativas (viene de un archivo v1). Por eso no se comprobó que la zapata quepa en el terreno ni que respete el lindero.
3. **Aviso de E.030 art. 65.1:** no están declarados el perfil de suelo ni la zona sísmica. Esa condición no se pudo comprobar; solo se usó la presión admisible. Si corresponde a este caso, decláralos tú.
4. **Deslizamiento:** el coeficiente de fricción y los factores de seguridad no están declarados. Las cargas horizontales de este caso son cero.

He creado la **tarjeta T1** para elegir ALT-081 en el grupo G1. Todavía no se ha aplicado: se aplica si la aceptas. El grupo G1 sigue pendiente de aprobación, y para diseñarlo con la herramienta de planta también tienes que aprobarlo.

Herramientas: leer_proyecto, comparar_alternativas, proponer.

## R2 · Aragón 3.5: falta la exposición de la cara superior; la pide.

Comprobaciones automáticas aprobadas: True. Costo calculado: 0.1555256 USD.

**Proyectista**

Diseña la combinada de este proyecto.

**Agente**

Todavía no puedo diseñar la combinada G1. Falta un dato que el motor exige: el **recubrimiento de la cara superior** de la combinada.

**Qué probé** (con `comparar_alternativas`; no se guarda nada en el proyecto)

| Opción | Resultado del motor |
|---|---|
| 1. Combinada C1+C2 | **No se calculó.** El motor no la evalúa porque falta `top_cover`. Según el motor, la tabla de E.060 §7.7.1 no da un valor único para la cara superior, porque depende de la exposición, y la exposición es un dato del proyecto. |
| 2. Aisladas C1 y C2 por separado | Cada zapata sale **CONFORME** por sí sola: C1 (ALT-146) con 6,072 m³ y 342,9 kg de acero, y C2 (ALT-221) con 14,28 m³ y 653,7 kg. Pero en la planta **se superponen** entre sí (C1 llega hasta x = 2,3 m y C2 empieza en x = 2,2 m), así que la opción queda **RECHAZADA**. |

Las dos aisladas no caben juntas, así que la combinada es la opción que queda por evaluar. Aun así, no puedo darte resultados de la combinada hasta que el motor la calcule.

**Qué tienes que hacer tú**

1. **Declarar el recubrimiento superior** en *03 Cimentaciones → Datos de grupo*, en la plantilla de la combinada. Puedes elegir el caso de exposición (`case`) o poner un valor en mm (`explicit_mm`). Yo no elijo la exposición ni te sugiero un número.
2. **Aprobar el grupo G1**: ahora está *pendiente*, y el diseño de la planta solo trabaja con grupos aprobados. Cuando el recubrimiento esté declarado, vuelvo a calcular la combinada. Con ese resultado te preparo la tarjeta para que la aceptes o la rechaces, y después la diseño.

**Otros puntos a tener en cuenta**

- **Barras verticales:** C1 y C2 no tienen barra ni gancho declarados. La planta usa por defecto **1/2" con gancho**, marcado como SUPUESTO. El anclaje que revise el motor dependerá de ese supuesto. Si las columnas tienen otra barra, o van sin gancho, pídemelo y te preparo la tarjeta para cambiarlo.
- **Deslizamiento:** no están declarados el coeficiente de fricción suelo-concreto (μ) ni los factores de seguridad al deslizamiento y al volteo (el estático y el sísmico opcional). Las cortantes de sismo están en 0, así que puede que no afecten. Si el motor los necesita, lo dirá en la traza, y en ese caso tendrás que declararlos tú.
- **Aviso de E.030 art. 65.1:** no se aplica porque no están declarados el perfil de suelo ni la zona sísmica. Es solo informativo y no cambia el estado de ninguna cimentación.

Avísame cuando hayas declarado el recubrimiento superior y sigo.

Herramientas: leer_proyecto, comparar_alternativas.

