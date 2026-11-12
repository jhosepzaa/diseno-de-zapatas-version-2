# Manual de uso de CIMA

Edición del 12 de noviembre de 2026. Entrega solicitada por el proyectista.

El documento final está en [CIMA-Manual-de-uso-paso-a-paso.pdf](../../output/pdf/CIMA-Manual-de-uso-paso-a-paso.pdf).
Tiene 26 páginas, índice y marcadores, capturas de la interfaz y ejemplos de preguntas.
Documenta la importación F2K/Excel, la lectura directa de ETABS 22, el lindero,
elementos, grupos, corridas, doble lindero, estados, memoria y agente de Claude.

## Regenerar

Desde la raíz, en Windows, con ReportLab y Pillow instalados en el intérprete elegido
y las fuentes Arial de Windows disponibles:

```powershell
py -3 docs/manual_cima/generar.py
```

La generación usa capturas archivadas en esta carpeta y produce el PDF en `output/pdf/`.
Es una herramienta documental independiente de los cálculos del programa.
Los archivos auxiliares se escriben en `tmp/pdfs/manual-cima/`.
Las dependencias PDF son opcionales para el programa y no se añadieron a requirements.txt.

## Verificación de esta edición

- 26 páginas A4 renderizadas e inspeccionadas visualmente.
- 26 marcadores y 38 enlaces internos o externos revisados por estructura.
- Texto extraíble, sin caracteres de sustitución y dentro de los límites de página.
- Detalle de la vista previa recortado para conservar dos filas completas.
- Capturas nuevas con un servidor temporal sin credenciales heredadas y sin mensajes al agente.
- Tarjeta Aceptar/Rechazar identificada expresamente como ejemplo de una prueba simulada.
- Cero llamadas a Anthropic. No se leyó ni imprimió la clave.

La edición describe planta/agente 06c3cf7 y la actualización de Terreno 4310269.
Indica las diferencias de presentación y los pendientes actuales. Los menús de exportación
de ETABS se contrastaron con la ayuda oficial de CSI, enlazada en el anexo del PDF.
Para una edición nueva deben actualizarse texto, capturas y referencias de versión,
volver a renderizar y revisar todas las páginas.
