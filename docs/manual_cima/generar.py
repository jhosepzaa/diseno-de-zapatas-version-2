from pathlib import Path
from xml.sax.saxutils import escape
import json
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, Spacer, Table, TableStyle, Image, Frame, KeepTogether
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image as PILImage

ROOT = Path(__file__).resolve().parents[2]
TMP = ROOT / 'tmp/pdfs/manual-cima'
ASSETS = ROOT / 'docs/manual_cima/capturas'
TMP.mkdir(parents=True, exist_ok=True)
DEST = ROOT / 'output/pdf/CIMA-Manual-de-uso-paso-a-paso.pdf'
NAVY = colors.HexColor('#142F43')
TEAL = colors.HexColor('#087E8B')
BLUE = colors.HexColor('#245D91')
INK = colors.HexColor('#21374A')
MUTED = colors.HexColor('#546878')
PALE = colors.HexColor('#EDF6F7')
LINE = colors.HexColor('#D7E3E9')
W,H = A4
M = 44
CW = W - 2*M
for nm,fn in [('Body','arial.ttf'),('Body-Bold','arialbd.ttf'),('Body-Italic','ariali.ttf')]:
    pdfmetrics.registerFont(TTFont(nm, 'C:/Windows/Fonts/'+fn))
pdfmetrics.registerFontFamily('Body', normal='Body', bold='Body-Bold', italic='Body-Italic', boldItalic='Body-Bold')
ST = {
 'p': ParagraphStyle('p', fontName='Body', fontSize=10.5, leading=14.7, textColor=INK, spaceAfter=8),
 'small': ParagraphStyle('small', fontName='Body', fontSize=9, leading=12, textColor=MUTED, spaceAfter=7),
 'h': ParagraphStyle('h', fontName='Body-Bold', fontSize=12, leading=15.4, textColor=NAVY, spaceBefore=8, spaceAfter=7),
 'cell': ParagraphStyle('cell', fontName='Body', fontSize=9.8, leading=13.3, textColor=INK),
 'head': ParagraphStyle('head', fontName='Body-Bold', fontSize=9.4, leading=12.4, textColor=colors.white),
 'box': ParagraphStyle('box', fontName='Body', fontSize=10.2, leading=14.1, textColor=INK),
 'quote': ParagraphStyle('quote', fontName='Body', fontSize=10.5, leading=14.7, textColor=NAVY),
 'toc': ParagraphStyle('toc', fontName='Body', fontSize=11.2, leading=17, textColor=INK),
}

def p(text, style='p'): return Paragraph(text, ST[style])
def h(text): return p(text,'h')
def steps(items, start=1):
    out=[]
    for i,t in enumerate(items,start):
        out.append(p(f'<font color="#087E8B"><b>{i:02d}</b></font> &nbsp; {t}'))
    return out
def box(title, body, tint=PALE):
    t=Table([[p(title,'h')],[p(body,'box')]], colWidths=[CW])
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),tint),('BOX',(0,0),(-1,-1),0.6,LINE),('LEFTPADDING',(0,0),(-1,-1),12),('RIGHTPADDING',(0,0),(-1,-1),12),('TOPPADDING',(0,0),(-1,0),1),('BOTTOMPADDING',(0,0),(-1,0),4),('BOTTOMPADDING',(0,1),(-1,1),12)]))
    return [Spacer(1,4),t,Spacer(1,10)]
def table(headers, rows, widths):
    data=[[p(c,'head') for c in headers]]+[[p(str(c),'cell') for c in row] for row in rows]
    t=Table(data,colWidths=[CW*x for x in widths],repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),NAVY),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),9),('RIGHTPADDING',(0,0),(-1,-1),9),('TOPPADDING',(0,0),(-1,-1),8),('BOTTOMPADDING',(0,0),(-1,-1),8),('LINEBELOW',(0,0),(-1,0),0.5,NAVY),('LINEBELOW',(0,1),(-1,-1),0.45,LINE),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F5F8FA')])]))
    return [t,Spacer(1,10)]
def quote(text): return box('Puedes preguntarle',escape(text),colors.HexColor('#F0F4FB'))
def screen(name, caption, crop=None, width=None):
    cached_name=(Path(name).stem+'-recorte-'+str(crop[0])+'-'+str(crop[1])+'.png') if crop else name
    cached=ASSETS/cached_name
    source=cached if cached.exists() else TMP/name
    if not source.exists(): source=ROOT/'ui/e2e/salida'/name
    if not source.exists(): raise FileNotFoundError(source)
    if crop and source != cached:
        with PILImage.open(source) as im:
            # Crops use logical CSS pixels, regardless of screenshot pixel ratio.
            ratio=im.width/1440
            coords=tuple(round(x*ratio) for x in crop)
            im=im.crop(coords)
            source=TMP/(source.stem+'-recorte-'+str(crop[0])+'-'+str(crop[1])+'.png')
            im.save(source)
    with PILImage.open(source) as im: iw,ih=im.size
    dw=width or CW
    dh=dw*ih/iw
    obj=Image(str(source),width=dw,height=dh,hAlign='LEFT')
    return [Spacer(1,3),obj,Spacer(1,6),p(caption,'small'),Spacer(1,4)]

PAGES=[]
def page(title, sub, topic, body):
    PAGES.append({'title':title,'sub':sub,'topic':topic,'body':body})

page('Tu ruta de trabajo', 'Sigue el recorrido completo o salta al paso que necesites desde este índice.', 'ORIENTACIÓN', [
    *box('El flujo que usarás', '<b>Terreno y datos → importación → revisión de elementos → grupos → diseño → resultados y memoria.</b><br/>El agente puede acompañarte durante el recorrido. Las verificaciones las ejecutan las herramientas del programa.'),
    *table(['Capítulo','Página'],[
       ('<link href="#p3" color="#245D91">1. Abrir el programa y orientarte</link>','3-4'),
       ('<link href="#p5" color="#245D91">2. Terreno, unidades y revisión del lindero</link>','5-6'),
       ('<link href="#p7" color="#245D91">3. Preparar e importar ETABS</link>','7-10'),
       ('<link href="#p11" color="#245D91">4. Revisar columnas, muros y cargas</link>','11'),
       ('<link href="#p12" color="#245D91">5. Crear grupos y elegir la tipología</link>','12-15'),
       ('<link href="#p16" color="#245D91">6. Diseñar, comparar y leer los resultados</link>','16-17'),
       ('<link href="#p18" color="#245D91">7. Activar, consultar y usar el agente</link>','18-21'),
       ('<link href="#p22" color="#245D91">8. Guardar, actualizar y resolver problemas</link>','22-23'),
       ('<link href="#p24" color="#245D91">9. Ejercicio guiado y lista final de revisión</link>','24-25'),
       ('<link href="#p26" color="#245D91">Anexo. Preparar las exportaciones en ETABS</link>','26'),
    ],[.83,.17]),
    p('<b>Primera sesión.</b> Abre una copia del proyecto importado, revisa el lote y las cargas, y prueba un grupo pequeño. Después consulta al agente sobre los pendientes.'),
    p('<b>Cómo leer la guía.</b> Los nombres en negrita corresponden a botones o apartados. Las capturas muestran ejemplos locales. Los números del edificio de cuatro niveles pertenecen a ese caso y deben revisarse para cualquier otro proyecto.','small'),
])

page('Abrir el programa', 'Prepara una sesión y conserva una primera copia antes de modificar el proyecto.', 'INICIO', [
    *steps([
        'En la carpeta donde está instalado CIMA, ejecuta <b>Abrir programa.bat</b>. El entorno Python y las dependencias deben estar preparados en esa computadora.',
        'Se abrirá el navegador en <b>http://localhost:8000</b>. Mantén abierta la consola del servidor mientras usas el programa.',
        'Comprueba el indicador <b>MOTOR</b> en la cabecera. Si la página no carga, espera a que arranque el servidor y vuelve a abrir esa dirección.',
        'Para recuperar un trabajo, pulsa <b>Abrir proyecto</b> y elige su archivo <b>.zapata.json</b>. También puedes usar <b>Archivos recientes</b> en el mismo navegador.',
        'Pulsa <b>Guardar proyecto</b>. El navegador descargará el archivo. Conserva una copia con fecha antes de reemplazar cargas, modificar el lindero o probar otra agrupación.',
    ]),
    *box('Trabajar con el caso ya importado', 'Puedes abrir <b>proyectos/Edificio-4-niveles/proyecto-importado.zapata.json</b> desde la carpeta del programa. Contiene el lote, los datos preparados y los 38 elementos importados. Sus cimentaciones todavía requieren revisión y diseño.'),
    h('Al terminar la sesión'),
    p('Guarda el archivo y confirma la descarga en la carpeta elegida. Después puedes cerrar el navegador y detener el servidor con Ctrl+C en su consola. Cerrar la pestaña del navegador por sí solo deja el servidor funcionando.'),
    p('El borrador del navegador ayuda a recuperar la sesión en esa misma instalación. El archivo descargado es la copia que puedes trasladar, archivar y volver a abrir.','small'),
    h('Empezar un proyecto sin importar archivos'),
    p('En una sesión nueva, usa <b>01 Terreno</b> para definir el lote y los datos. Puedes partir de una forma rectangular, en L o trapezoidal, revisar sus medidas y editar los vértices. Después agrega las columnas en la pestaña 02 y completa sus cargas. Guarda el nuevo archivo antes de agrupar.'),
    *screen('01-inicio.png','Acciones de la cabecera para abrir, guardar y localizar proyectos recientes.',(895,4,1434,46)),
])

page('Reconocer las cuatro pestañas', 'Cada pantalla resuelve una parte del proyecto y comparte los mismos datos.', 'INICIO', [
    *screen('01-inicio.png','Las cuatro pestañas organizan el recorrido del proyecto.',(9,46,515,80)),
    *table(['Pantalla','Para qué la usarás'],[
      ('<b>01 Terreno</b>','Definir el polígono del lote, las unidades, el suelo y los materiales. Revisar el lindero e ingresar a la lectura F2K/Excel.'),
      ('<b>02 Columnas y Placas</b>','Revisar los elementos, sus centros, secciones, orientación y cargas. El nombre de la pestaña también incluye los muros regulares importados.'),
      ('<b>03 Cimentaciones</b>','Crear y aprobar grupos, comparar alternativas, ejecutar el diseño y consultar la planta, la vista 3D y la memoria.'),
      ('<b>04 Agente</b>','Preguntar, revisar explicaciones y decidir sobre tarjetas de propuesta. También muestra declaraciones y supuestos de barras verticales.'),
    ],[.28,.72]),
    h('Controles que conviene conocer'),
    p('<b>Guía</b> resume el recorrido. <b>Ajustar</b> encuadra el dibujo. Las capas de ejes, cotas y cargas ayudan a despejar la vista. El tema claro u oscuro cambia la presentación.'),
    *box('Tu papel como proyectista', 'Revisas las fuentes, declaras las condiciones reales y apruebas los cambios. El programa calcula y conserva la traza. El agente te ayuda a recorrer esa información y prepara propuestas revisables.'),
])

page('Terreno, unidades y datos del suelo', 'Completa los datos del proyecto antes de pedir un diseño definitivo.', '01 TERRENO', [
    *steps([
       'En <b>01 Terreno</b>, define o abre el contorno real del lote. Verifica sus medidas, el lado de la calle y las propiedades vecinas.',
       'Revisa las <b>unidades de entrada</b> antes de introducir valores. La pantalla indica la unidad de cada magnitud. Un dato en kgf/cm² debe ingresarse con esa unidad seleccionada.',
       'Completa la presión admisible del suelo, la profundidad de cimentación, el peso unitario y los demás datos exigidos por la petición. Usa el estudio de suelos y las declaraciones del proyectista.',
       'Revisa la resistencia del concreto, la del acero y el peso unitario del concreto. El proyecto usa un mismo suelo y unos mismos materiales para sus grupos.',
       'Declara la fricción suelo-concreto, los factores de seguridad y las condiciones adicionales cuando correspondan. Si falta una declaración necesaria, revisa su pendiente antes de interpretar el resultado.',
    ]),
    *box('Unidades durante la importación', 'La revisión F2K/Excel muestra <b>m, kN y kN·m</b>. El motor trabaja en SI y el proyecto gestiona las conversiones. Conserva las unidades que acompañan a cada valor, aunque un nombre técnico de campo termine en _kPa o _MPa.'),
    h('Perfil de suelo y zona sísmica'),
    p('En la actualización de Terreno, estos datos están en <b>Datos → Sitio sísmico</b> y son opcionales para guardar el proyecto. Se usan para avisos de alcance del sitio. Si tu edición muestra <b>Suelo</b> y botones de zona en la cinta, corresponde a la presentación anterior.'),
    p('Un valor preliminar o supuesto conserva esa condición hasta que lo revises y lo declares. El agente puede señalar qué falta y dónde resolverlo. Los parámetros geotécnicos requieren los datos del proyecto.'),
    *screen('02-terreno.png','Selección de unidades. Esta captura recorta los controles comunes a ambas presentaciones de Terreno.',(28,480,332,690),width=225),
])

page('Revisar y alinear el lindero', 'La propiedad y su contorno son la referencia de las cimentaciones.', '01 TERRENO', [
    *steps([
       'Pulsa <b>Revisar lindero</b> y abre el documento preparado <b>.lindero.json</b>. Contiene el contorno CAD, las fuentes y las referencias de alineación.',
       'En <b>Escala, alineación y correcciones</b>, comprueba escala, giro y posición. Usa referencias reconocibles en el CAD y en ETABS para estimar o corregir el ajuste.',
       'Revisa la superposición, el área, el perímetro y el frente de calle. Un error de ajuste pequeño ayuda a comparar referencias, pero todavía debes confirmar que sean los mismos puntos físicos.',
       'Lee <b>Fuentes y confirmaciones</b> y los pendientes. Tras cualquier corrección, actualiza la vista previa. Pulsa <b>Aceptar y aplicar lindero</b> cuando corresponda a la propiedad.',
    ]),
    *box('Qué debes tener para un nuevo DWG', 'Esta versión abre revisiones preparadas del lindero. La lectura directa de un DWG dentro del programa está pendiente. Para un nuevo plano, primero se necesita preparar su contorno, confirmar sus unidades y documentar las referencias comunes con ETABS.'),
    h('Usar la grilla de la actualización de Terreno'),
    p('<b>Grilla del lote</b> genera ejes desde los vértices. <b>Grilla regular</b> permite definir vanos y separaciones. El apartado <b>Grilla</b> ajusta ejes y origen. <b>Imán</b> ayuda a situar puntos.'),
    p('<b>Encajar lote</b> y <b>Contorno como lote</b> cambian el polígono real. Comprueba la propiedad antes de aplicarlos. La grilla sirve como apoyo de dibujo y actualmente se recrea al reabrir un archivo v2. El cálculo usa el polígono guardado.'),
    p('Si está activada la opción de que los vértices sigan a los ejes, cambiar separaciones u origen también desplaza los vértices asociados. Revisa las dimensiones del lote después de editar la grilla y vuelve a calcular lo afectado.'),
    p('Las referencias ETABS de esta revisión son una instantánea documental. Aceptar el lindero todavía deja por realizar la importación de elementos y cargas.','small'),
])

page('Elegir cómo importar ETABS', 'Prepara las fuentes y la correspondencia antes de incorporar cargas.', 'IMPORTACIÓN', [
    *table(['Ruta','Qué necesitas y cuándo usarla'],[
      ('<b>F2K + Excel</b><br/>Páginas 8-9','Exportación para SAFE y libro de cargas con las tablas finales de sismo corregido. Es la ruta preparada para el edificio de cuatro niveles.'),
      ('<b>Modelo EDB</b><br/>Página 10','ETABS 22 instalado y un modelo local. La extracción directa analiza una copia temporal y muestra geometría y cargas para revisar.'),
    ],[.27,.73]),
    h('Reúne estos archivos y decisiones'),
    p('Modelo o exportación identificados, coordenadas de los apoyos, unidades, casos de carga, secciones y orientación. Añade el lindero revisado y los centros reales del CAD. Conserva juntos los archivos que pertenecen a la misma revisión estructural.'),
    *table(['Tipo del proyecto','Correspondencia que declaras'],[
       ('CM','Carga muerta, sin volver a mayorarla al importarla.'),
       ('CV','Carga viva, identificada en las fuentes.'),
       ('SX / SY','Sismo de diseño por dirección, al nivel de resistencia declarado. Los nombres de ETABS pueden variar entre modelos.'),
    ],[.27,.73]),
    *box('Sismos corregidos del caso actual', '<b>SXDISEÑO</b> y <b>SYDISEÑO</b> ya incluyen el escalamiento declarado. Las tablas finales del Excel contienen sus signos corregidos. <b>MODO X</b> y <b>MODO Y</b> son la referencia usada para los signos. La importación usa la tabla final y conserva su procedencia.'),
    p('Los nombres sismox/sismoy de otro modelo no identifican automáticamente estas mismas fuentes. La correspondencia se revisa para cada edificio. Las componentes de cada vector se conservan juntas y se documentan las hipótesis del sismo de espectro.','small'),
])

page('Leer F2K y Excel', 'Ruta recomendada para las fuentes preparadas del edificio dual.', 'IMPORTACIÓN · PASO 1', [
    *steps([
       'En <b>01 Terreno → Revisar lindero</b>, pulsa <b>Revisar F2K y Excel</b>.',
       'Introduce las rutas locales completas de <b>Archivo F2K</b> y <b>Excel de signos y servicio</b>. El servidor local debe poder acceder a esas carpetas.',
       'Abre <b>Correspondencia de casos y hojas</b>. Declara CM, CV, SX, SY, las hojas de sismo y, cuando exista, la hoja de servicio.',
       'Confirma <b>La tabla final es el sismo de diseño con signos y escalamiento declarados</b> después de revisar el libro. Pulsa <b>Leer y revisar archivos</b>.',
    ]),
    *table(['Campo','Valor del caso de cuatro niveles'],[
       ('CM / CV','CM_ABOVE / CV_ABOVE'),
       ('SX / SY','SXDISEÑO / SYDISEÑO'),
       ('hoja_SX / hoja_SY','SIGNO X / SIGNO Y'),
       ('hoja_servicio / caso_servicio','SERVICIO / Pm=CM+CV'),
    ],[.42,.58]),
    p('El botón <b>Cargar rutas y casos del edificio de cuatro niveles</b> rellena este caso específico. Para otro edificio, sustituye las rutas y verifica todos los nombres.'),
    *box('Qué revisar en la lectura', 'Comprueba apoyos, coordenadas, líneas de muro y vectores por tipo. Usa <b>Apoyo a revisar</b> para contrastar P, Mx, My, Hx y Hy. <b>SERVICIO</b> contrasta CM+CV y se conserva como comprobación. <b>Fuentes y trazas</b> y <b>Descargar lectura completa</b> permiten auditar la lectura.'),
    *screen('03-importacion.png','La confirmación del sismo final habilita la lectura de las fuentes declaradas.',(47,696,714,776)),
])

page('Previsualizar y aceptar la importación', 'Revisar los archivos y aplicarlos al proyecto son pasos separados.', 'IMPORTACIÓN · PASO 2', [
    *steps([
       'Al final de la lectura, busca <b>Importar al proyecto</b>. Para el ejemplo actual, pulsa <b>Cargar geometría revisada del edificio</b>.',
       'Revisa las correspondencias de geometría y las declaraciones. Para un proyecto nuevo se necesita preparar esa configuración con centros, secciones, orientación, paños y asignación de apoyos.',
       'Pulsa <b>Previsualizar importación</b>. Comprueba los ID y cada fila marcada como <b>nuevo</b>, <b>actualiza</b> o <b>conflicto</b>. Resuelve los conflictos antes de continuar.',
       'Pulsa <b>Aceptar importación al proyecto</b>. Pasa a <b>02 Columnas y Placas</b>, revisa el resultado y guarda una copia del archivo.',
    ]),
    *table(['Control','Resultado esperado en el caso actual'],[
       ('Lectura de origen','71 apoyos y 284 vectores, con 5 líneas de muro.'),
       ('Elementos del proyecto','38 elementos físicos, distribuidos en 24 columnas, 13 paños de muro y el apoyo de escalera 125.'),
       ('Reimportación','Los mismos ID aparecen como actualiza. Revisa las diferencias y conserva una copia anterior.'),
    ],[.30,.70]),
    *box('Centros reales y conservación de las cargas', 'La geometría revisada puede desplazar el punto de aplicación desde el nudo ETABS al centro físico del CAD. La importación autorizada traslada los momentos conservando la resultante global y archiva los originales. Mantén esa referencia coherente para evitar sumar de nuevo la misma excentricidad.'),
    p('Las referencias del lindero y el recuento de nudos de origen pueden ser distintos al número de elementos físicos. Los paños de un muro conservan su línea y la trazabilidad de las cargas.','small'),
    *screen('04-previa.png','Detalle de la vista previa. Los ID de este ejemplo ya existen y aparecen como actualiza.',(33,380,840,478)),
])

page('Extraer directamente de un EDB', 'La ruta directa disponible se comunica con ETABS 22 instalado en la computadora.', 'IMPORTACIÓN · ETABS 22', [
    *steps([
       'En <b>02 Columnas y Placas</b>, pulsa <b>Extraer de ETABS 22</b>. Introduce la ruta completa del modelo <b>.EDB</b>.',
       'Pulsa <b>Leer modelo</b> y espera. El programa abre una copia temporal y obtiene el análisis si hace falta. La duración depende del modelo y del equipo.',
       'Revisa la geometría propuesta, las secciones, los giros y los elementos excluidos. Marca los que correspondan y pulsa <b>Importar N elementos</b>.',
       'Declara los casos de CM, CV, SX y SY. Revisa los nombres sugeridos frente a los casos y patrones reales del modelo.',
       'En <b>Vista previa de las cargas</b>, revisa apoyos y elementos de destino. Después usa <b>Aplicar cargas a N elementos</b>. Guarda y contrasta puntos conocidos.',
    ]),
    *box('Alcance de esta ruta', 'La lectura directa rechaza fuentes que no representan el contrato admitido, como espectros o envolventes que requieren otro tratamiento y casos ya factorizados. Para los sismos finales corregidos del ejemplo, usa <b>F2K + Excel</b>. El soporte directo de ETABS 16 sigue pendiente de validación con esa versión.'),
    h('Correspondencia por coordenadas'),
    p('La tolerancia de asignación del programa es <b>0,05 m</b> cuando no se declara otra. Los apoyos sin elemento, los elementos sin apoyo y las coincidencias ambiguas requieren revisión explícita. Comprueba también que el CAD y ETABS usen la misma escala y referencia.'),
    h('Comprobación de signos y ejes'),
    p('El lector convierte las reacciones a cargas sobre la cimentación. En CIMA, <b>Mx desplaza la resultante en X</b> y <b>My en Y</b>. Esa convención difiere del nombre del eje alrededor del cual gira un momento ETABS. Contrasta un caso conocido antes de usar una fuente nueva.'),
])

page('Revisar columnas, muros y cargas', 'Valida la representación física de la estructura antes de agrupar.', '02 COLUMNAS Y PLACAS', [
    *steps([
       'Activa <b>Ejes</b>, <b>Cotas</b> y <b>Cargas</b> según lo que necesites comprobar. Pulsa un ID en la lista para abrir su ficha.',
       'Contrasta centro X-Y, sección y ángulo con el plano estructural. Revisa las cuatro familias de carga y su origen.',
       'En los muros de albañilería, confirma el confinamiento solo cuando corresponda al sistema construido. Revisa la barra vertical y si lleva gancho.',
       'Corrige los datos con su procedencia y guarda. Después vuelve a revisar los grupos afectados por el cambio.',
    ]),
    *table(['Elemento','Qué debes comprobar'],[
       ('Columna rectangular','Dimensiones, orientación, centro y cargas. En el caso actual, las seis C3 se adoptaron de 25 × 25 cm por decisión del proyectista.'),
       ('Muro regular','Paño recto entre caras de columnas. La importación conserva la línea original para recuperar sus apoyos sin duplicar reacciones.'),
       ('Apoyo 125 de escalera','Tiene cargas relevantes y carece de una sección de columna. El proyecto lo conserva como apoyo sin sección, admisible en una combinada.'),
    ],[.29,.71]),
    *box('Barras verticales y alcance geométrico', 'Cuando falta el dato, la planta puede mostrar <b>1/2 con gancho</b> como SUPUESTO autorizado. Revisa y declara el detalle real para evaluar el anclaje. Las placas irregulares en L o T siguen fuera del alcance de diseño de este flujo.'),
    p('La pestaña conserva controles de otras representaciones de elementos. Para este encargo, el recorrido se limita a columnas y muros regulares. Mantén las cargas del apoyo de escalera dentro de la solución que se estudie.','small'),
    *screen('06-columna.png','Ficha de la columna 56. El centro físico es parte de la geometría revisada del ejemplo.',(29,307,332,503),width=210),
])

page('Crear y aprobar grupos', 'Un grupo define qué elementos compartirán una cimentación.', '03 CIMENTACIONES', [
    *steps([
       'Selecciona los elementos en la planta. En <b>03 Cimentaciones</b>, pulsa la tipología que corresponda a esa selección.',
       'Abre el grupo en la lista y revisa miembros, origen de la propuesta y <b>Datos de grupo</b>. Completa las declaraciones requeridas.',
       'Revisa las opciones propuestas por <b>Proponer agrupaciones</b> o por el agente. Cada propuesta necesita una decisión del proyectista.',
       'Pulsa <b>Aprobar</b> cuando el grupo represente tu intención de diseño. Después podrás incluirlo en <b>Diseñar planta</b>.',
    ]),
    *table(['Tipología','Uso en el flujo'],[
       ('<b>Aislada</b>','Un elemento con su zapata, dentro del lote y compatible con los grupos vecinos.'),
       ('<b>Combinada</b>','Varios apoyos en una huella. La posición la elige el programa cuando no se declara una posición fija. Requiere el recubrimiento superior.'),
       ('<b>Conectada</b>','Sistema de zapata exterior, viga y zapata interior. Exige declaraciones del modelo, del apoyo y del peso de la viga.'),
       ('<b>Corrida armada</b>','Líneas rectas de muro y sus columnas. Se prepara desde el apartado de corridas, como explica la página 13.'),
    ],[.27,.73]),
    *box('Qué significa aprobar', 'Aprobar un grupo autoriza estudiarlo con esa tipología y esos miembros. La conformidad se conoce después del cálculo, las verificaciones y la revisión de pendientes. Puedes volver un grupo a pendiente cuando cambien sus datos.'),
    *screen('07-cimentaciones.png','La selección habilita las tipologías y la comparación de opciones.',(14,91,578,153)),
])

page('Preparar una corrida armada', 'Usa las líneas importadas del muro para conservar todas las reacciones una sola vez.', '03 CIMENTACIONES · CORRIDAS', [
    *screen('corrida-importada-pendiente.png','Apartado de corridas. La captura ilustra una selección de recubrimiento que debe corresponder al detalle real.',(8,346,351,774),width=205),
    *steps([
       'Despliega <b>Corrida armada · líneas importadas</b>. Declara el recubrimiento superior según la exposición y el armado previstos.',
       'Revisa <b>Rigidez longitudinal de la corrida</b>. Sin evaluar deja la condición pendiente. Una declaración de cuerpo rígido exige tu evaluación.',
       'Pulsa <b>Revisar líneas para corrida</b>. Comprueba la geometría, los nudos y las columnas de la línea. Después usa <b>Crear corrida [línea]</b>.',
       'Revisa el grupo creado, completa barras y confinamiento en la pestaña 02, aprueba el grupo y ejecuta su diseño.',
    ]),
    *box('Qué recupera la herramienta', 'La corrida usa los nudos originales del muro y conserva sus columnas. Mantén esa procedencia para contabilizar las cargas una sola vez. Una línea no recta o una condición fuera de alcance debe resolverse antes de diseñarla.'),
])

page('Conectar el doble lindero al proyecto', 'Recupera líneas, cruces y reacciones del proyecto importado.', '03 CIMENTACIONES · DOBLE LINDERO', [
    *steps([
       'Pulsa <b>Doble lindero</b> dentro de <b>03 Cimentaciones</b>. Usa el recorrido <b>Conectar doble lindero con el proyecto importado</b>.',
       'Pulsa <b>Revisar conexiones del proyecto</b>. Revisa las conexiones sugeridas, los miembros, las intersecciones y la combinada C4 del caso preparado.',
       'Completa las secciones b, h y d, el apoyo de la viga, el tratamiento del peso propio y su cota de fondo cuando corresponda. Revisa también los ganchos y recubrimientos.',
       'Puedes activar <b>Usar criterios preliminares de vigas y recubrimiento</b>. Revisa los campos rotulados SUPUESTO y declara los que hayas comprobado.',
       'Guarda las declaraciones en el proyecto. Usa la verificación de geometría y la prueba de la propuesta antes de crear y aprobar el grupo definitivo.',
    ]),
    *box('El ensayo independiente tiene otro propósito', '<b>Ensayo independiente con JSON</b> sirve para una prueba técnica separada. La conexión con el proyecto importado es la que permite revisar el lote, las fuentes y las cargas reales de esta planta.'),
    h('Pendientes que debes reconocer'),
    p('Los ejes vía del caso actual necesitan resolver el peso propio explícito en el motor. Cuando falte ese soporte, el recorrido conserva el pendiente. La declaración de rigidez y las condiciones constructivas también requieren tu revisión. El sistema puede dejar alternativas <b>NO VERIFICADAS</b>.'),
    p('Un eje vía puede contener varios tramos físicos. El predimensionamiento de cada tramo usa su distancia entre ejes. Comprueba las dimensiones y la geometría efectiva en la traza y en la memoria.','small'),
    *screen('doble-cuatro-revision.png','Acciones para revisar las conexiones y activar el catálogo autorizado.',(440,244,990,318)),
])

page('Entender los criterios preliminares', 'El catálogo autorizado da un punto de partida y conserva la procedencia de cada supuesto.', 'PREDIMENSIONAMIENTO', [
    *table(['Campo','Punto de partida del perfil actual'],[
      ('Recubrimiento superior de cimentación','50 mm, sujeto a revisión de exposición y detalle.'),
      ('Recubrimiento de viga para estimar d','75 mm, con la hipótesis de vaciado contra terreno.'),
      ('Estribo / barra inicial de la viga','3/8 y 5/8 del catálogo. La barra inicial se usa para estimar d fijo.'),
      ('Ancho y altura iniciales','Regla V1 del programa y h inicial = L/7. L es la distancia entre ejes del tramo físico.'),
      ('Apoyo de la viga','SIN_APOYO como supuesto. Requiere confirmar la condición constructiva.'),
      ('Peso propio de ejes ordinarios','EXPLICITO, con fondo a nivel de la base común como geometría preliminar editable.'),
      ('Peso propio de ejes vía','Pendiente de soporte explícito del motor.'),
      ('Gancho inferior de la combinada C4','90° longitudinal y transversal, sujeto a las verificaciones del motor.'),
      ('Rigidez de la viga','Queda pendiente de evaluación por el proyectista.'),
    ],[.40,.60]),
    *box('Cómo usarlos', 'Activa el catálogo y revisa cada campo. Los valores explícitos que ya declaraste se conservan. Confirma un dato como propio solo cuando hayas revisado su detalle. El d fijo estimado, el apoyo y la cota constructiva supuestos pueden conservar verificaciones pendientes.'),
    p('<b>Dos barras con funciones distintas.</b> La barra inicial de la viga para estimar d es distinta de la barra vertical del elemento soportado. El supuesto de barra vertical 1/2 con gancho se revisa en su propio apartado.'),
    p('Estos valores documentan el perfil autorizado de esta versión. Son criterios de partida del programa y deben revisarse para la exposición, las cargas y la construcción de cada proyecto.','small'),
])

page('Diseñar y comparar alternativas', 'Empieza con un grupo pequeño y revisa los límites de la búsqueda.', 'CÁLCULO', [
    *steps([
      'Comprueba que los grupos que vas a calcular estén <b>aprobados</b> y que sus peticiones contengan los datos requeridos.',
      'Para estudiar una selección, usa <b>Comparar opciones</b>. Revisa el estado de cada opción, su volumen de concreto, acero y motivos de rechazo.',
      'Pulsa <b>Diseñar planta</b> para los grupos aprobados. Espera a que termine el cálculo y revisa los avisos antes de repetir una solicitud.',
      'Consulta las huellas en planta, el resumen de grupos y la vista <b>3D</b>. Verifica los miembros sin cimentación y los grupos que aún estén pendientes.',
      'Si cambias cargas, geometría, datos del suelo, declaraciones o el lote, vuelve a revisar los grupos afectados y ejecuta de nuevo el diseño.',
    ]),
    *table(['Comprobación de planta','Cómo interpretar su resultado'],[
      ('Contención','La huella debe caber en el polígono. Una huella exterior puede quedar RECHAZADA aunque el motor haya aceptado su diseño individual.'),
      ('Interferencias','La superposición de huellas de grupos distintos provoca rechazo. Se comprueba también la geometría de las vigas cuando corresponde.'),
      ('Holgura','Una separación menor que la declarada genera observación. Si no se declara otra, el criterio actual del programa es 0,10 m.'),
      ('Vecindad','La distancia máxima para buscar vecinos es un criterio del proyecto. Declárala para ejecutar las reglas que la necesitan.'),
    ],[.27,.73]),
    *box('Orden y alcance de la búsqueda', 'El orden del motor favorece el menor volumen de concreto dentro de las alternativas estudiadas. Revisa los rangos, los avisos de borde y cualquier búsqueda truncada. Usa plantas pequeñas y rangos acotados para las primeras pruebas.'),
    p('Al comparar, prioriza <b>CONFORME</b> frente a observaciones y pendientes. Entre alternativas del mismo estado, expresa tu preferencia, por ejemplo igualar peraltes o reducir excavación. Revisa por qué una recomendación se aparta del orden del motor.'),
    p('La interacción de bulbos de presión y las cimentaciones a distinto nivel quedan como limitaciones declaradas del análisis de planta.','small'),
])

page('Leer estados y generar la memoria', 'El estado visible resume la verificación y debe leerse junto con su traza.', 'RESULTADOS', [
    *table(['Rótulo','Qué significa y qué hacer'],[
      ('<b>CONFORME</b>','Las verificaciones implementadas aplicables resultan favorables y quedan sin pendiente abierto. Revisa de todos modos el alcance y las hipótesis.'),
      ('<b>ACEPTADA CON OBSERVACIONES</b>','Hay observaciones. Lee su motivo y decide cómo atenderlo o justificarlo.'),
      ('<b>NO VERIFICADA</b>','Hay una condición que no se ha demostrado. Puede faltar un dato, una declaración o una capacidad del modelo. Lee la acción pendiente.'),
      ('<b>RECHAZADA</b>','Falla una condición implementada. Revisa el motivo y la traza antes de cambiar la propuesta.'),
    ],[.38,.62]),
    h('Revisión de una alternativa'),
    p('Comprueba su ID, dimensiones, posición, cargas y combinaciones. Abre la traza para ver entradas, ecuación, sustitución, resultado, unidad, hipótesis y referencia. Atiende los pendientes de cada componente y del conjunto.'),
    *steps([
      'Cuando exista un diseño calculado, pulsa <b>Memoria del proyecto</b>. Comprueba que los grupos y la alternativa evaluada sean los que deseas documentar.',
      'Revisa los estados, verificaciones ejecutadas, hipótesis, limitaciones y pendientes de la memoria. La vista 3D ayuda a interpretar la geometría.',
      'En el navegador, usa <b>Imprimir → Guardar como PDF</b> para archivar el informe. Si se bloquea la ventana de memoria, permite esa ventana para la dirección local del programa.',
    ]),
    *box('Una aprobación conserva su significado', 'Aceptar una tarjeta o aprobar un grupo registra tu decisión sobre el proyecto. Para afirmar conformidad, usa el <b>status_label</b> del resultado y revisa todas las condiciones pendientes.'),
])

page('Activar el agente de Claude', 'La conversación se conecta desde el servidor local mediante la API de Anthropic.', '04 AGENTE · PREPARACIÓN', [
    *steps([
      'Abre <b>04 Agente</b> y lee el aviso de privacidad. El programa envía a Anthropic la geometría, cargas, suelo, materiales y resultados que consulta el agente.',
      'Si ya configuraste la clave, reinicia el servidor local para que herede la variable. Pulsa <b>Comprobar disponibilidad</b> y revisa el mensaje.',
      'Cuando esté disponible, pulsa <b>Activar el agente</b>. Comprueba el modelo configurado que muestra el panel y escribe tu primera pregunta.',
    ]),
    *box('Configurar la clave en Windows', 'Si hace falta configurarla, abre <b>Editar las variables de entorno de esta cuenta</b>. Crea una variable de usuario llamada <b>ANTHROPIC_API_KEY</b> y coloca allí su valor de forma privada. Cierra y vuelve a abrir el servidor del programa. La clave permanece en la configuración local.'),
    h('Qué comprobar antes de conversar'),
    p('<b>Comprobar disponibilidad</b> revisa la configuración local. Una respuesta favorable todavía no demuestra que Anthropic acepte una llamada o que exista saldo. La primera respuesta real necesita conexión y una cuenta API habilitada.'),
    p('El modelo se configura en el servidor. La suscripción de una aplicación de chat y el consumo de su API se gestionan por separado. Si aparece un error de conexión, autenticación o saldo, conserva el mensaje y revisa esa configuración.'),
    h('Controlar el gasto'),
    p('Las consultas al modelo consumen saldo de la API. Empieza pidiendo una revisión de datos, limita el estudio a uno o pocos grupos y evita repetir tareas ya respondidas. Consulta el consumo real en la consola de Anthropic. El diseño manual y las herramientas locales siguen disponibles sin activar la conversación.'),
    p('La clave se introduce únicamente en la configuración local prevista. Mantén ese valor fuera del proyecto, de los mensajes del chat y de los documentos compartidos.','small'),
    *screen('08-agente.png','La comprobación de disponibilidad se inicia desde el panel del agente.',(425,884,617,926),width=245),
])

page('Qué preguntarle al agente', 'Da el objetivo, los elementos afectados y el resultado que quieres revisar.', '04 AGENTE · CONSULTAS', [
    p('Con el agente activado, escribe en <b>Mensaje para el agente</b> y pulsa <b>Enviar</b>. Espera su respuesta y revisa el indicador de herramienta. Puedes continuar con una pregunta sobre el mismo grupo o resultado.'),
    *quote('Resume mi proyecto y los datos pendientes. Separa lo que debo declarar de las limitaciones del motor.'),
    *quote('Revisa la procedencia de CM, CV, SX y SY. Indica qué archivos se usaron y si hay apoyos sin asignar o cargas compartidas.'),
    *quote('Compara las alternativas disponibles para los elementos que he seleccionado. Muestra estado, volumen, acero y motivos de rechazo.'),
    *quote('Explica por qué esta alternativa está NO VERIFICADA. Identifica la traza y qué acción permitiría resolver cada pendiente.'),
    *quote('Prepara una propuesta de agrupación para estos elementos. Muéstrame sus miembros, tipología y motivo antes de que yo decida.'),
    *quote('Explica qué completaría el catálogo preliminar de vigas y recubrimiento. Si corresponde, propón su activación mediante una tarjeta.'),
    h('Una buena primera pregunta'),
    p('Empieza por el resumen y los pendientes. Luego acota la conversación a un grupo, una alternativa o una traza. Identifica el elemento o el grupo por su ID y cita el resultado que te genera dudas.'),
    p('Ejemplo de alcance acotado: <i>“Antes de ejecutar un lote, revisa los datos de un solo grupo aprobado y dime qué herramientas habría que usar.”</i> El cálculo del motor puede tardar incluso cuando la consulta al agente es breve.','small'),
])

page('Revisar las tarjetas del agente', 'El agente propone cambios y el proyectista decide cuáles aplicar.', '04 AGENTE · DECISIONES', [
    *steps([
      'Lee la respuesta y el indicador de herramienta. Puede estar leyendo el proyecto, buscando candidatas, comparando, diseñando lo aprobado o consultando pendientes.',
      'Cuando aparezca una tarjeta, comprueba la acción, los elementos o grupos afectados, los datos actuales y la justificación.',
      'Revisa el estado de la alternativa y el orden del motor. Si la recomendación usa otra preferencia, pide que explique el motivo.',
      'Pulsa <b>Aceptar</b> para aplicar la propuesta revisada o <b>Rechazar</b> para descartarla. Comprueba el cambio en la pestaña correspondiente y guarda el proyecto.',
      'Si el proyecto cambió desde que se preparó la tarjeta, solicita una propuesta nueva con los datos vigentes.',
    ]),
    *table(['Puede acompañarte en','Requiere tu revisión o declaración'],[
      ('Leer, comparar y explicar trazas con las herramientas del programa.','Datos de suelo, criterios, rigidez, exposición, detalle y condiciones reales del proyecto.'),
      ('Preparar propuestas de grupos, correspondencias o cambios permitidos.','Aceptar o rechazar cada cambio y comprobar su efecto en el proyecto.'),
      ('Proponer activar el catálogo autorizado.','Revisar los supuestos, conservar valores explícitos y confirmar el detalle real.'),
    ],[.50,.50]),
    *box('Qué significa que “aprenda”', 'El proyecto registra propuestas, justificaciones y decisiones que pueden usarse como contexto de futuras consultas. Esa memoria permite conservar criterios revisables. El modelo neuronal no se reentrena automáticamente con cada uso del programa.'),
    p('La conversación organiza las herramientas deterministas. Las ecuaciones y las verificaciones salen del motor, con su traza. Para un caso fuera de alcance, el agente debe identificar la limitación.','small'),
    *screen('agente_tarjeta_f11_10_1440.png','Tarjeta ilustrativa de una prueba local simulada, sin consulta a la API.'),
])

page('Qué datos puede pedirte', 'Prepara esta información para resolver pendientes de manera ordenada.', '04 AGENTE · DATOS NECESARIOS', [
    *table(['Tema','Qué preparar o declarar'],[
      ('<b>Terreno y referencias</b>','Contorno de propiedad, lado de calle, unidades CAD y puntos comunes con ETABS. Confirmación de las correcciones de escala, giro y posición.'),
      ('<b>Suelo y materiales</b>','Presión admisible, profundidad, pesos unitarios, fricción, factores de seguridad y resistencias. Procedencia de los datos y condiciones adicionales aplicables.'),
      ('<b>Importación</b>','Rutas accesibles, casos CM/CV/SX/SY, hojas correctas y confirmación de que el sismo final ya tiene sus signos y escalamiento.'),
      ('<b>Elementos</b>','Centros y secciones reales, orientación, barra vertical y gancho, confinamiento del muro y solución para apoyos con cargas y sin sección.'),
      ('<b>Agrupación</b>','Miembros y tipología que apruebas, holgura del proyecto, distancia de búsqueda del vecino y preferencias para comparar alternativas.'),
      ('<b>Vigas y corridas</b>','b, h y d, recubrimientos, detalle de acero y ganchos, apoyo, rigidez evaluada, tratamiento del peso propio y cota de fondo cuando proceda.'),
      ('<b>Resultado</b>','Cómo resolver una observación, un dato faltante, una condición constructiva o una limitación de alcance identificada en la traza.'),
    ],[.28,.72]),
    *box('Una respuesta que ayuda a cerrar el pendiente', 'Indica el grupo o elemento, el campo, su valor o declaración, la unidad y la procedencia. Ejemplo de formato: <i>“Para el grupo [ID], el dato [campo] es [valor] [unidad], según [fuente o decisión].”</i>'),
    p('En el caso de cuatro niveles ya hay datos compartidos y decisiones registradas. Revisa primero los valores que muestra el proyecto y sus supuestos para aprovechar lo declarado.','small'),
])

page('Guardar, reabrir y actualizar fuentes', 'Conserva la versión del proyecto y la de sus archivos de origen.', 'ARCHIVO Y CONTINUIDAD', [
    *steps([
      'Guarda una copia <b>.zapata.json</b> tras importar, revisar un lindero, aceptar propuestas o modificar declaraciones.',
      'Usa nombres que identifiquen fecha y revisión. Archiva junto al proyecto los F2K, Excel, CAD y el documento de revisión del lindero que se utilizaron.',
      'Para comprobar la copia, ábrela con <b>Abrir proyecto</b> y revisa nombre, lote, elementos, cargas, grupos y declaraciones.',
      'Si cambia ETABS o el Excel, guarda el proyecto anterior. Lee las nuevas fuentes, previsualiza las filas actualiza/nuevo y revisa los conflictos.',
      'Después de aplicar los cambios, repasa los grupos afectados, sus condiciones, el ajuste con el lote y los resultados. Ejecuta de nuevo los cálculos necesarios.',
    ]),
    *box('Qué conserva el archivo de proyecto', 'El formato v2 reúne los datos del terreno, elementos, cargas, grupos, declaraciones y registros del proyecto. Las decisiones y las fuentes importadas dejan trazabilidad. Mantén también los archivos originales para contrastar o volver a importar.'),
    h('Qué debes comprobar al cambiar de equipo'),
    p('Las rutas locales de las fuentes pueden cambiar. Actualízalas antes de leer de nuevo los archivos. Los elementos ya importados viajan con el proyecto. La conexión directa necesita ETABS 22 instalado y la conversación necesita su configuración local de API.'),
    p('El borrador y los recientes pertenecen al navegador. La grilla de la actualización de Terreno se recrea al reabrir v2. Para conservar decisiones duraderas, comprueba el registro del proyecto y el archivo guardado.','small'),
    h('Mantener la conversación al día'),
    p('Si modificaste datos en otra pestaña, pide al agente que vuelva a leer el proyecto antes de recomendar un cambio. Conserva los acuerdos que importan como datos, declaraciones o decisiones registradas.'),
])

page('Resolver los problemas más comunes', 'Revisa la causa concreta antes de repetir una importación o un cálculo.', 'AYUDA', [
    *table(['Qué ocurre','Qué revisar'],[
      ('El programa no abre o el motor no responde.','Ejecuta Abrir programa.bat, conserva la consola abierta y revisa el error. Confirma la dirección local y que la instalación tenga sus dependencias.'),
      ('No se encuentra el F2K o el Excel.','Verifica la ruta absoluta, el nombre y los permisos de la cuenta del servidor. Usa archivos de la misma revisión.'),
      ('No se reconoce una hoja o caso.','Contrasta los nombres exactos en Correspondencia de casos y hojas. Revisa que el libro contenga las tablas finales requeridas.'),
      ('Apoyo sin elemento o coincidencia ambigua.','Revisa origen, escala, giro, centros y tolerancia. Resuelve la correspondencia explícitamente.'),
      ('Importar o diseñar aparece deshabilitado.','Lee los campos y avisos pendientes, la confirmación de sismo final, los conflictos y la aprobación de grupos.'),
      ('La alternativa queda NO VERIFICADA.','Abre la traza. Distingue datos o declaraciones que puedes completar de capacidades del motor aún pendientes.'),
      ('No aparece el agente o la clave.','Reinicia el servidor tras configurar la variable y usa Comprobar disponibilidad. Mantén el valor de la clave en privado.'),
      ('La API devuelve un error.','Revisa conexión, configuración del modelo y saldo en Anthropic. Si persiste un error de herramientas o esquema, conserva el mensaje y solicita soporte.'),
      ('La memoria no se abre o el cálculo tarda.','Permite la ventana local de memoria. Espera al cálculo y revisa el estado del servidor. Empieza por un grupo pequeño.'),
    ],[.39,.61]),
    p('Para solicitar ayuda, registra la versión del programa, los pasos, el grupo o elemento afectado y el mensaje completo. Una captura y una copia del proyecto permiten reproducir el caso.','small'),
])

page('Primer recorrido con el edificio dual', 'Ejercicio de uso sobre una copia del proyecto de cuatro niveles.', 'EJEMPLO GUIADO', [
    *steps([
      'Abre <b>proyectos/Edificio-4-niveles/proyecto-importado.zapata.json</b> y guarda una copia de trabajo con otro nombre.',
      'En <b>01 Terreno</b>, revisa el lote y el frente junto al eje 1. Contrasta los datos del suelo, los materiales y sus unidades con lo ya declarado para este edificio.',
      'En <b>02 Columnas y Placas</b>, comprueba los 38 elementos. Examina una columna de borde, una C3 de 25 × 25 cm, un paño y el apoyo 125 de la escalera.',
      'Si quieres recorrer la importación, vuelve a <b>Revisar lindero → Revisar F2K y Excel</b>. Carga las rutas del caso, comprueba los nombres y previsualiza. Con esos ID ya importados, las filas deben identificarse como actualiza.',
      'En <b>03 Cimentaciones</b>, revisa las líneas para corrida y las conexiones de doble lindero. Completa los datos reales disponibles y lee los supuestos del catálogo.',
      'Crea y aprueba un grupo pequeño que corresponda a la solución que quieres estudiar. Ejecuta su diseño y lee el estado, la contención y los pendientes.',
      'Si decides activar el agente, empieza con: <i>“Resume los pendientes del proyecto y dime cuáles puedo resolver declarando datos.”</i> Revisa cualquier tarjeta antes de aceptarla.',
      'Guarda de nuevo la copia. Si existe un resultado calculado, abre su memoria y conserva el PDF junto a esta revisión del proyecto.',
    ]),
    *box('Qué debería quedar claro al terminar', 'Podrás identificar de dónde salen las cargas, qué representa cada elemento, qué grupo está aprobado y qué verificaciones siguen pendientes. El doble lindero completo puede requerir la entrega del motor para el peso propio explícito de ejes vía, además de las declaraciones reales que correspondan.'),
])

page('Lista de revisión antes de entregar', 'Usa esta página como control de cierre de cada revisión del proyecto.', 'CIERRE', [
    *table(['Revisión','Comprobación'],[
      ('Terreno','Lote y calle confirmados. Escala, giro y referencias contrastados. Huellas contenidas en la propiedad.'),
      ('Entradas','Suelo, materiales y unidades revisados. Datos explícitos y supuestos identificados.'),
      ('Cargas','CM/CV/SX/SY trazables. Sismos finales identificados. Cargas compartidas y escalera contabilizadas una sola vez.'),
      ('Elementos y grupos','Centros y secciones correctos. Barras, ganchos y confinamiento revisados. Miembros y tipologías aprobados.'),
      ('Resultados','Estados leídos con sus trazas. Interferencias, holguras y elementos sin diseño revisados. Pendientes y limitaciones visibles.'),
      ('Archivo y memoria','Proyecto guardado y reabierto. Fuentes archivadas. Memoria de las alternativas correctas y revisión identificada.'),
    ],[.28,.72]),
    h('Glosario rápido'),
    p('<b>Apoyo</b> es el punto del que se obtienen reacciones. <b>Elemento</b> representa la columna, el paño o el apoyo físico en el proyecto. <b>Grupo</b> reúne los miembros de una cimentación. <b>Alternativa</b> es una geometría evaluada. <b>Huella</b> es su proyección en planta. <b>Traza</b> documenta el cálculo y sus hipótesis. <b>Supuesto</b> identifica un dato preliminar con procedencia pendiente de revisión.'),
    h('Edición y fuentes de esta guía'),
    p('Edición del <b>12 de noviembre de 2026</b>. Describe la entrega de planta/agente 06c3cf7 y la actualización de Terreno de main 4310269. Algunas opciones dependen de que esa entrega esté integrada y compilada en tu instalación. Las capturas son del programa local y del caso de cuatro niveles.','small'),
    p('La guía se contrastó con las pantallas y contratos de importación, grupos, corridas, doble lindero y agente, con el registro de coordinación, los datos compartidos del edificio y el documento de criterios preliminares del 12-11-2026. Documenta el uso y el alcance implementado. Para justificar un diseño, consulta la traza y las fuentes normativas que identifica la memoria.','small'),
])

page('Preparar las exportaciones en ETABS', 'Referencia de menús para reunir las fuentes de una importación revisable.', 'ANEXO · ARCHIVOS DE ORIGEN', [
    h('Exportación para SAFE en formato F2K'),
    *steps([
      'Abre y analiza la revisión estructural que vas a transferir. Identifica el nivel y el plano de referencia de las cargas para las cimentaciones.',
      'Usa <b>File → Export → Story as SAFE V12 .f2k File</b>. El rótulo puede variar según la versión. Selecciona el nivel y los casos que necesitas exportar.',
      'Revisa las opciones de cargas del nivel y de los niveles superiores. CSI documenta <b>Floor loads and loads from above</b> para transferencias de cimentación. Contrasta qué parte representa la carga requerida en tu modelo.',
      'Guarda el F2K e identifica su revisión. Revisa unidades, coordenadas, casos y cargas de puntos conocidos antes de incorporarlo a CIMA.',
    ]),
    p('Referencia de menús y opciones: <link href="https://docs.csiamerica.com/help-files/etabs/Menus/File/Export/Export.htm" color="#245D91">CSI · Export</link> y <link href="https://web.wiki.csiamerica.com/wiki/spaces/safe/pages/1802798/Import%2BETABS%2Binto%2BSAFE%2BFAQ" color="#245D91">CSI · Import ETABS into SAFE FAQ</link>.','small'),
    h('Exportar tablas de resultados a Excel'),
    *steps([
      'Tras el análisis, usa <b>Display → Show Tables</b> o <b>File → Export → ETABS Tables to Excel</b>.',
      'Selecciona las reacciones de los apoyos, sus coordenadas y la información de unidades necesaria. Revisa los filtros de selección, casos y pasos para incluir los resultados que correspondan.',
      'Conserva las tablas originales. Para el flujo F2K/Excel del caso actual, prepara el libro con las hojas y tablas finales que se describen en las páginas 7 y 8.',
    ]),
    p('Referencia de tablas y filtros: <link href="https://docs.csiamerica.com/help-files/etabs/Keyboard_Commands_and_Special_Features/Choose_Tables_form.htm" color="#245D91">CSI · Choose Tables</link> y <link href="https://docs.csiamerica.com/help-files/etabs/Keyboard_Commands_and_Special_Features/Table_Options_form.htm" color="#245D91">CSI · Table Options</link>.','small'),
    *box('El formato del libro importa', 'Una exportación genérica de tablas puede necesitar preparación para el lector disponible. Conserva los ID, casos, unidades y componentes de cada vector. Usa el libro revisado del caso actual como referencia. La corrección modal de signos debe estar declarada y revisada para ese análisis.'),
])

def header(c, num, data):
    c.setFillColor(NAVY); c.rect(0,H-49,W,49,fill=1,stroke=0)
    c.setFillColor(colors.white); c.setFont('Body-Bold',13); c.drawString(M,H-31,'CIMA')
    c.setFont('Body',9); c.drawRightString(W-M,H-30,'MANUAL DE USO · PASO A PASO')
    c.setFillColor(TEAL); c.setFont('Body-Bold',9); c.drawString(M,H-77,data['topic'])
    title=Paragraph(data['title'],ParagraphStyle('title',fontName='Body-Bold',fontSize=23,leading=27,textColor=NAVY))
    _,th=title.wrap(CW,65); title.drawOn(c,M,H-90-th)
    sub=Paragraph(data['sub'],ST['small']); _,sh=sub.wrap(CW,40); sub.drawOn(c,M,H-98-th-sh)
    return H-111-th-sh

def footer(c, num, total):
    c.setStrokeColor(LINE); c.setLineWidth(.6); c.line(M,44,W-M,44)
    c.setFont('Body',8.3); c.setFillColor(MUTED)
    c.drawString(M,29,'CIMA · Edición 12 nov 2026')
    if num>2:
        c.setFillColor(BLUE); c.drawCentredString(W/2,29,'Volver al índice')
        c.linkRect('', 'p2',(W/2-48,23,W/2+48,39),relative=0,thickness=0)
    c.setFillColor(MUTED); c.drawRightString(W-M,29,f'{num:02d} / {total:02d}')

def cover(c,total):
    c.bookmarkPage('p1'); c.addOutlineEntry('CIMA · Manual de uso','p1',level=0)
    c.setFillColor(NAVY); c.rect(0,0,W,H,fill=1,stroke=0)
    c.setFillColor(TEAL); c.rect(0,H-14,W,14,fill=1,stroke=0)
    c.setStrokeColor(colors.HexColor('#668693')); c.setLineWidth(1)
    c.rect(M,H-92,20,20,stroke=1,fill=0); c.rect(M+5,H-87,10,10,stroke=1,fill=0)
    c.setFont('Body-Bold',19); c.setFillColor(colors.white); c.drawString(M+33,H-89,'CIMA')
    c.setFont('Body',10); c.drawString(M,H-137,'DISEÑO Y REVISIÓN DE CIMENTACIONES')
    c.setFont('Body-Bold',36); c.drawString(M,H-207,'Manual de uso')
    c.setFont('Body-Bold',29); c.drawString(M,H-249,'paso a paso')
    intro=Paragraph('Desde los archivos de ETABS hasta la planta de cimentaciones, la memoria y la conversación con el agente de Claude.',ParagraphStyle('cover',fontName='Body',fontSize=14,leading=21,textColor=colors.HexColor('#DCEAF0')))
    _,hh=intro.wrap(465,100); intro.drawOn(c,M,H-281-hh)
    # Conceptual workflow, drawn natively so it stays sharp when zoomed.
    y=333
    for i,(n,t) in enumerate([('01','Terreno'),('02','Importación'),('03','Diseño'),('04','Agente')]):
        x=M+i*129
        c.setFillColor(colors.HexColor('#24485C')); c.roundRect(x,y,118,91,7,fill=1,stroke=0)
        c.setFillColor(colors.HexColor('#74D1D5')); c.setFont('Body-Bold',10); c.drawString(x+13,y+65,n)
        c.setFillColor(colors.white); c.setFont('Body-Bold',11); c.drawString(x+13,y+29,t)
    c.setStrokeColor(colors.HexColor('#74D1D5')); c.line(M,291,W-M,291)
    c.setFont('Body-Bold',12); c.setFillColor(colors.white); c.drawString(M,261,'Columnas y muros regulares')
    c.setFont('Body',11); c.drawString(M,239,'Aisladas · combinadas · conectadas · corridas armadas')
    note=Paragraph('Incluye importación F2K + Excel, lectura EDB en ETABS 22, revisión del lindero, declaraciones de vigas, tarjetas del agente y solución de problemas.',ParagraphStyle('covernote',fontName='Body',fontSize=11,leading=16,textColor=colors.HexColor('#DCEAF0')))
    _,hh=note.wrap(460,100); note.drawOn(c,M,198-hh)
    c.setFillColor(colors.HexColor('#BFD6E1')); c.setFont('Body',9)
    c.drawString(M,70,'Edición 12 de noviembre de 2026 · Guía del programa en desarrollo')
    c.drawString(M,52,'Uso acompañado por el proyectista · Ejemplo del edificio dual de cuatro niveles')
    c.showPage()

def build():
    DEST.parent.mkdir(parents=True,exist_ok=True)
    c=canvas.Canvas(str(DEST),pagesize=A4,pageCompression=1)
    c.setTitle('CIMA | Manual de uso paso a paso')
    c.setAuthor('CIMA · Proyecto de diseño de cimentaciones')
    c.setSubject('ETABS, lindero, planta de cimentaciones y agente de Claude')
    c.setKeywords('CIMA, manual de usuario, ETABS, F2K, cimentaciones, agente, Claude')
    total=1+len(PAGES)
    cover(c,total)
    report=[]
    for num,data in enumerate(PAGES,2):
        c.bookmarkPage(f'p{num}'); c.addOutlineEntry(data['title'],f'p{num}',level=1)
        top=header(c,num,data)
        story=list(data['body'])
        frame=Frame(M,58,CW,top-58,leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0,showBoundary=0)
        frame.addFromList(story,c)
        report.append({'page':num,'title':data['title'],'bottom':round(frame._y,1),'unused':len(story)})
        if story:
            (TMP/'maquetacion.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
            raise RuntimeError(f'Página {num} desborda: {len(story)} bloques pendientes, y={frame._y:.1f}')
        footer(c,num,total); c.showPage()
    c.save()
    (TMP/'maquetacion.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'PDF creado: {total} páginas · {DEST.stat().st_size:,} bytes')
    print(DEST)

if __name__=='__main__': build()

