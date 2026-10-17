# Decisión de disposición geométrica de propuestas de acero

2026-10-17. El usuario solicita propuestas y detallado visibles. No autoriza cambiar freezes. CLAUDE.md §3 requiere resolver la nueva hipótesis física antes de convertirla en propuesta de armado.

## Evidencia reproducible

En la fixture aislada ALT-001, X tiene 21 barras @ 0,10 m: ocupan 2,00 m entre centros, pero quedan 1,8405 m útiles descontando recubrimiento libre y medio diámetro en ambos bordes. Y: 26 barras @ 0,10 m ocupan 2,50 m y quedan 2,3405 m. El visor histórico comprime el espaciamiento sin declararlo y su límite geométrico ni siquiera descuenta el radio. Datos exactos en `analisis/armado_visual_2026_10_17/discrepancia_geometrica.json`.

En combinada las barras longitudinales y transversales no tienen una disposición conjunta resuelta: seleccionar el orden de capas modifica el d real. La viga histórica solo devuelve áreas; C4 comercial sí dispone barras por cara. Un dibujo de jaula no puede suplir esos datos.

## A — propuestas geométricas separadas, recomendada

Autorizar un módulo aditivo de propuestas que conserve n y diámetro del cálculo de origen, y acomode las barras uniformemente entre los límites de recubrimiento libre, con `s_real=(ancho-2c-db)/(n-1)`. Publicar separadamente separación nominal del cálculo y separación física propuesta, con comprobación de cabida y discrepancias explícitas; no sustituir resultados, d, métricas, estados ni aceptación del solver histórico.

Cada propuesta identifica alternativa/elemento/grupo. Las posiciones nuevas son propuestas, no armado certificado. Si se requiere orden de capas de combinada, orientación/longitud de ganchos o anclajes todavía no declarados, exigir ese dato y mantener el componente NO VERIFICADO; no elevar el resultado global a PASS. Una disposición que no cabe no se dibuja como válida. No reducir n ni cambiar diámetro silenciosamente.

Esta decisión autoriza la hipótesis de distribución geométrica, no una corrección estructural de referencias congeladas. Antes de usarla como diseño final se debe comprobar el armado real y sus d en los componentes aplicables. Se conservan C1/H2 y todas las referencias. No hay claves de baseline autorizadas para cambiar.

## B — geometría existente únicamente

Mostrar solo posiciones ya resueltas y comprobables (C4 y geometrías declaradas C3), publicar tablas de propuestas históricas y registrar la discrepancia, sin generar nuevos repartos. No permite completar automáticamente las parrillas combinadas/conectadas que no caben con su separación nominal.

Las dos opciones permiten continuar publicando los datos y verificaciones existentes de C3/C4. El módulo no certificará un despiece completo mientras falten anclajes, confinamiento o continuidad.

## Resolucion

El usuario aprobo expresamente A el 17-10-2026: propuestas geometricas separadas. No autoriza cambiar baselines ni estados globales.
