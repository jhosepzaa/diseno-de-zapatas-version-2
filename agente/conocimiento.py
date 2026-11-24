"""Contexto curado del proyecto; no es entrenamiento ni cambia criterios de cálculo.

Cada ficha identifica procedencia y estado. Se devuelve una copia para que una sesión no
pueda convertir por accidente una propuesta pendiente en una regla global.
"""

from copy import deepcopy


_FICHAS = (
    {
        'id': 'platea_ac7_solucion_a', 'fecha': '2026-11-24', 'estado': 'decidido',
        'alcance': 'sistema de zapatas y vigas cuyas vigas son todas cortas; todos los proyectos',
        'contenido': (
            'Si la fusión AC-7 (vigas con ℓn < 4h en una dirección de §21.4 o §21.5) uniría todas las zapatas en una, '
            'el programa no funde: entrega el sistema con las vigas cortas NO VERIFICADAS, sin la exigencia sísmica '
            'de §21.12.3.3, y la entrada ac7_platea con el número de vigas cortas y la parte del lote que cubren las '
            'zapatas. Explicar que la cimentación trabaja como una losa y que corresponde evaluar una platea, que el '
            'programa todavía no modela (solución B, planteada, con decisiones pendientes). No presentar ese sistema '
            'como conforme ni proponer números de platea. Si la fusión es parcial y el sistema fundido despega (por '
            'ejemplo, muros estructurales en X y albañilería en Y), la planta vuelve a las aisladas: decirlo y '
            'remitir al proyectista, sin cambiar el sistema declarado.'
        ),
        'fuente': 'docs/criterios_diseno_para_agente.md §10; docs/propuesta_platea_solucion_b.md',
    },
    {
        'id': 'evaluacion_externa_m1_m10', 'fecha': '2026-11-23', 'estado': 'decidido',
        'alcance': 'mejoras M1 a M10 tras comparar con expedientes y memorias; todos los proyectos',
        'contenido': (
            'Al comparar con una memoria ajena, explicar antes las diferencias de práctica: P/A sin peso de zapata ni '
            'relleno, presión neta peruana σn = σt − γm·hf − s/c, As mínimo con d, fy de 4200 kgf/cm². La memoria del '
            'programa trae desglose de la presión de servicio y flexión por metro. Base NETA = q_bruta − γ·Df: si el '
            'estudio da σn, pedir σt con base BRUTA. Grado 60 declarado da ρ mínimo 0,0018 con 4200 kgf/cm²; preguntar '
            'el grado, no suponerlo. Gancho de la parrilla inferior: la planta supone 90° como SUPUESTO si falta; el '
            'motor directo nunca. Tabla de cargas por columna en Columnas y Placas: momentos en la convención del '
            'programa, sismo por dirección a nivel de resistencia confirmado al importar; no convertir signos ni '
            'niveles. Corrida sin solución por L ≤ 10B: el motor prueba la combinada bajo muro y lo rotula. Armado '
            'declarado: se verifica, no se sustituye; si no cumple se rechaza y no se cambia para que pase. Sección T '
            'invertida opcional en combinada y corrida (§15.7 al ala, punzonamiento con d total solo si bw ≥ c + d, '
            'alma con estribos §11.5). Winkler disponible en combinada y corrida: solo con k_s declarado por el '
            'proyectista, Ig, presión con la mayor de Winkler y rígido, responde §15.2.6; nunca proponer un k_s.'
        ),
        'fuente': 'docs/criterios_diseno_para_agente.md §9; docs/mejoras_evaluacion_externa_m1_m10.md',
    },
    {
        'id': 'fase14_planta_total', 'fecha': '2026-11-13', 'estado': 'decidido',
        'alcance': 'reglas del programa y disponibilidad real del motor',
        'contenido': (
            'En 03 Cimentaciones existe Proponer toda la cimentación. Calcula con reglas locales, '
            'sin la API de Anthropic, y explica T1 (interior), R1 (vecindad), T3 (lindero) y T4 '
            '(muros interiores). Aplicar crea grupos pendientes, nunca aprobados. Lee sus estados '
            'reales y los elementos sin propuesta. E1 prefiere zapata por columna al ras con viga '
            'por eje y corrida ciclópea bajo muros; E2 es cuerpo rígido por eje, sin balasto. '
            'El motor aún no entrega esas tipologías nuevas: hoy se propone doble lindero con '
            'corridas armadas donde sea representable. No lo describas como equivalente exacto a SAFE. '
            'En la importación EDB se conservan muros entre caras y al ras del lindero, con traslado '
            'de cargas desde sus nudos. Albañilería, confinamiento y apoyos sin sección se declaran. '
            'Preparar la importación archiva los nudos para las corridas sin exigir el F2K. '
            'Una columna en varias líneas requiere pertenencia declarada; no inventes un reparto '
            'ni cuentes su reacción dos veces. El agente explica la propuesta del botón y no '
            'sustituye sus reglas ni declara μ, FS, k_s o rigidez.'
        ),
        'fuente': 'docs/fase14_cimentacion_como_sesion17.md; docs/prompt_codex_boton_cimentacion_total.md',
    },
    {
        'id': 'etabs_modos_identidad', 'fecha': '2026-11-13', 'estado': 'decidido',
        'alcance': 'identificación de fuentes y limitación de su interpretación',
        'contenido': (
            'Una combinación que selecciona un modo modal se identifica por caso y número de modo. '
            'Modos distintos del mismo caso Modal no duplican la fuente; dos alias del mismo modo sí. '
            'El lector conserva ModeNumber de GetCaseList_1 y usa las reacciones firmadas de la '
            'combinación elegida, sin sumar todos los modos ni inventar factores. En lecturas antiguas '
            'sin ModeNumber hay que volver a leer el modelo. Un modo individual no acredita por sí solo '
            'las magnitudes del sismo final de diseño ni equivale a SXDISEÑO/SYDISEÑO corregidos. '
            'Explicar la procedencia y pedir al proyectista la definición de las fuentes finales si falta. '
            'No sustituir automáticamente un espectro por un modo ni convertir esta corrección en '
            'una aprobación de ingeniería.'
        ),
        'fuente': 'docs/correccion_etabs_identidad_modal_2026_11_13.md',
    },
    {
        'id': 'cad_escala_y_lindero', 'fecha': '2026-11-05', 'estado': 'decidido',
        'alcance': 'propuesta de registro CAD corregible; sin suponer parámetros de ingeniería',
        'contenido': (
            'El proyectista autoriza inferir dimensiones del CAD desde correspondencias con apoyos/ejes '
            'del modelo y corregirlas con ayuda del agente. Se estima una similitud uniforme con '
            'residuos visibles; no se deforman ejes ni se reasignan apoyos en silencio. El Excel de '
            'reacciones por sí solo no contiene distancias. Las confirmaciones de propiedad y calle '
            'pertenecen al documento de cada proyecto y no se transfieren a otros edificios. '
            'La escala sigue siendo una estimación '
            'documental, corregible y revisable antes de aplicar.'
        ),
        'fuente': 'docs/continuacion_lindero_4niveles_2026_11_05.md',
    },
    {
        "id": "placa_columna_borde",
        "fecha": "2026-10-31",
        "estado": "pendiente",
        "alcance": "investigacion; fuera del diseno implementado",
        "contenido": (
            "Estudiar muro y columnas de borde como conjunto, previa revision de conectividad, "
            "pier, geometria y EMS. Una cimentacion comun o platea es una alternativa por "
            "evaluar, no una solucion aprobada. No ignorar el muro ni contar dos veces las "
            "reacciones compartidas. La coincidencia en planta no demuestra pertenencia al muro."
        ),
        "fuente": "docs/investigacion_placas_holgura_vecinos_2026_10_31.md#2",
    },
    {
        "id": "holgura_preliminar",
        "fecha": "2026-11-03",
        "estado": "decidido",
        "alcance": "criterio del programa decidido por el proyectista; ajustable con el uso",
        "contenido": (
            "Holgura minima entre cimentaciones de grupos distintos: 0,10 m cuando el proyecto "
            "no declara otra (planta.verificaciones.HOLGURA_MINIMA_PROGRAMA_M), decision del "
            "proyectista del 2026-11-03 para dar libertad al diseno; sustituye la propuesta "
            "aproximada de 1,00 m del 2026-10-31. Es criterio del programa, no exigencia RNE, y "
            "no demuestra independencia geotecnica. Un valor declarado en el proyecto manda."
        ),
        "fuente": "docs/fase11_cierre_e2e_auditoria.md (holgura minima, 2026-11-03)",
    },
    {
        "id": "busqueda_vecinos",
        "fecha": "2026-10-31",
        "estado": "pendiente",
        "alcance": "propuesta de algoritmo; aun no implementada",
        "contenido": (
            "No se identifico un radio maximo universal. Se propuso estudiar huellas y vecinos "
            "interiores elegibles por distancia y factibilidad. El codigo actual sigue "
            "necesitando el umbral declarado por el proyectista; no afirmar que ya usa una "
            "busqueda adaptativa ni asignar un radio supuesto."
        ),
        "fuente": "docs/investigacion_placas_holgura_vecinos_2026_10_31.md#4",
    },
    {
        "id": "P12-1", "fecha": "2026-11-04", "estado": "decidido",
        "alcance": "placa rectangular; tres tipologias",
        "contenido": (
            "La placa rectangular se admite como columna alargada, con element_type=PLACA. "
            "El rotulo no cambia las ecuaciones. Placas en L, T, Y e irregulares esperan "
            "P12-10 a P12-13; no sustituirlas por rectangulos. Conjuntos placa-columnas de "
            "borde y nucleos siguen fuera de alcance."
        ),
        "fuente": "docs/fase12_implementacion_placas.md#1",
    },
    {
        "id": "P12-4", "fecha": "2026-11-04", "estado": "decidido",
        "alcance": "dato opcional del proyectista",
        "contenido": (
            "soil.FS_overturning_seismic_required permite declarar el FS al volteo con sismo "
            "por separado. Sin declararlo se conserva el comportamiento del motor. El agente "
            "no propone ni escribe ese FS; lo declara el proyectista."
        ),
        "fuente": "docs/fase12_implementacion_placas.md#1",
    },
    {
        "id": "P12-5", "fecha": "2026-11-04", "estado": "decidido",
        "alcance": "anclaje de columnas y placas rectangulares; tres tipologias",
        "contenido": (
            "Cada elemento conserva vertical_bar (designacion del catalogo) y "
            "vertical_bar_hooked. Sin barra o sin declarar el gancho, el anclaje queda "
            "NO VERIFICADO sin TBD en la llamada directa. La excepción aprobada de planta usa "
            "1/2 pulgada con gancho como SUPUESTO cuando falta, conserva declaraciones y permite "
            "cambios por tarjeta a pedido explícito del usuario. Declararlos no "
            "demuestra que el anclaje cumpla: lo verifica el motor."
        ),
        "fuente": "docs/fase12_implementacion_placas.md §1.1; excepción: docs/prompt_codex_barra_vertical_por_defecto.md",
    },
    {
        "id": "P12-6", "fecha": "2026-11-04", "estado": "decidido",
        "alcance": "refuerzo superior por levantamiento sismico y ganchos independientes",
        "contenido": (
            "El motor ya disena acero superior por levantamiento (P12-6 A y P12-14 a P12-19). "
            "TBD-C16 fue cerrado por la sesion del motor. El gancho superior se declara "
            "aparte del inferior (P12-21 B), nunca se supone. Declarar barra vertical no "
            "demuestra que ese refuerzo ni su desarrollo cumplan; se lee su traza real."
        ),
        "fuente": "docs/fase12_implementacion_placas.md §1.2",
    },
    {
        "id": "P12-9", "fecha": "2026-11-04", "estado": "decidido",
        "alcance": "campo de presion de diseno; tres tipologias",
        "contenido": (
            "Una resultante factorizada fuera de la huella, o Pu no positiva, deja "
            "design_field en FAIL y rechaza la geometria. Explicar la traza del motor; "
            "no recalcular el campo ni presentar esa alternativa como solucion."
        ),
        "fuente": "docs/fase12_implementacion_placas.md §1.2",
    },
)


def consultar() -> list[dict]:
    """Fichas revisables que puede leer el agente, sin promoverlas a datos de proyecto."""
    d13 = {
        'D13-1':'Corrida armada disponible: contrato StripDesignRequest, /api/design-strip y /api/report-strip, recibido de main 25aa1a4. La planta conserva miembros físicos y recupera los nudos originales archivados, una sola vez; no suma también sus paños. El motor clasifica su alcance (L>10B).',
        'D13-2':'MURO_ALBANILERIA ya está disponible. Paños entre caras de columnas aprobados el 2026-11-08, conservando línea y nudos únicos. No sustituirlo por PLACA. SIN_REFUERZO solo con muro confirmado como confinado; en caso contrario se pide la declaración.',
        'D13-3':'Reparto longitudinal de cuerpo rígido declarado. Sin declaración, NO VERIFICADO. No suponer k_s. Desde M4 (2026-11-23) el proyectista puede declarar Winkler con su k_s, que también responde §15.2.6.',
        'D13-4':'Doble lindero disponible en la entrega 6185a83: dos corridas con vigas eje por eje, solo CUERPO_RIGIDO y EQUILIBRIO_EN_CIMENTACION. L1/L2/L6: reparto tributario y restitución por viga, componente REPARTO sin estabilizar ni reducirla. El punto medio se reparte por mitades. L3/L7: por encima del umbral de torsión queda NO VERIFICADO con TBD-C17; su diseño está aplazado. L5/L9 son declaraciones del proyectista, no verificaciones calculadas ni permisos para levantar FAIL. L8: declarar los cruces de vigas; no omitirlos para obtener CONFORME. El enlace a planta aplica además contención exacta e interferencias. Que pase el motor no demuestra que quepa en el terreno. No adoptar dimensiones/ganchos/declaraciones del ensayo real como datos del edificio.',
        'D13-5':'Solo está implementada la corrida de concreto armado. Simple/ciclópeo no disponible aunque C2 lo limita a corridas. No enviar otro material por el contrato armado.',
        'D13-6':'La carga de escalera APOYO_SIN_SECCION se conserva en combinada, con dimensiones cero y sin barra; no punzona ni ancla. Su grupo con muro D y 115/116 está aprobado, pero no se crea automáticamente al importar. El contrato de corrida también usa APOYO_SIN_SECCION para sus nudos fuente de muro, recuperados sin duplicar paños; eso no convierte la escalera en un muro.',
        'D13-7':'La corrida debe mantener la paridad de verificaciones y trazabilidad; una decisión aprobada no significa que ya exista esa verificación.',
        'D13-8':'Los datos y supuestos aprobados se registran por proyecto con origen, unidad y fuente. Consultar datos_compartidos.json del caso; no extrapolarlos a otros edificios.',
        'P12-barra-supuesta':'Excepción aprobada 2026-11-05: la planta usa 1/2 pulgada con gancho cuando falta, como SUPUESTO. Una declaración explícita prevalece. Cambios por elemento o globales requieren petición del usuario y tarjeta; el motor directo conserva None sin dato.',
    }
    d13['D13-4']+=' Actualización 2026-11-11, main e28006c recibido, entrega 7eb5c6b: memoria conjunta, V1 (ancho desde el motor), V2 (depth_search con recubrimiento y estribo declarados) y far_lines disponibles. El motor ya resuelve la combinada de cuatro columnas 79+84+89+94 y los ejes vía de tres huellas, con dos vanos por eje (V3-d a V3-g, docs/fase13_v3_combinada_lejana.md §9). La planta deriva la combinada de cuatro columnas desde sus centros y verifica las huellas finales de la alternativa y ambos vanos físicos por eje. En esos ejes peso EXPLÍCITO y depth_search se rechazan con 422; no sustituir declaraciones. Sin depth_search la sección es fija y el motor no deriva d desde el armado. La regla antigua b no mayor que columna fue modificada por el proyectista en V1. Las 12 aceptadas del ensayo no son resultados del archivo importado. No afirmar que el edificio está resuelto.'
    d13['D13-4'] += (
        ' Autorización del 2026-11-12: catálogo preliminar de planta para vigas y recubrimiento. '
        'El agente propone activarlo con tarjeta. Cada supuesto tiene procedencia y conserva las declaraciones explícitas. '
        'El d fijo con barra inicial y el apoyo sin reacción de terreno conservan NO VERIFICADO hasta confirmación. '
        'La rigidez depende de la declaración explícita y el peso EXPLICITO en ejes vía queda pendiente del motor. '
        'Consultar docs/criterios_preliminares_vigas_2026_11_12.md y criterios_preliminares_vigas de leer_proyecto.'
    )
    return deepcopy(list(_FICHAS)) + [
        {'id':id_, 'fecha':'2026-11-10' if id_=='D13-4' else '2026-11-05','estado':'decidido','alcance':'contrato aprobado; consultar disponibilidad real del motor',
         'contenido':contenido,'fuente':('docs/fase13_paso5_doble_lindero.md; docs/fase13_v3_combinada_lejana.md; docs/coordinacion_claude_codex_agente.md' if id_=='D13-4' else 'docs/prompt_codex_barra_vertical_por_defecto.md' if id_.startswith('P12') else 'docs/fase13_analisis_cimentacion_corrida.md §9')}
        for id_,contenido in d13.items()]
