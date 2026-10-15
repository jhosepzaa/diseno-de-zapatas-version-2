# Contrato de productividad v1 — ciclo 1

2026-10-14. API implementada en `api/productivity.py`; ingeniería de propuestas en
`engine/domain/load_templates.py`. Es aditiva: las peticiones y respuestas de diseño,
informes, proyectos y unidades mantienen su contrato. La procedencia del código
ejecutado queda en `procedencia.json`.

## Plantillas editables

| Ruta | Entrada | Salida |
|---|---|---|
| `GET /api/load-templates` | ninguna | catálogo de 14 familias, fuente designada, páginas, factores y condiciones |
| `POST /api/load-templates/preview` | plantilla, identidades, vinculación y prefijo | una o dos `CombinationDefinition`, casos no usados y ausencias explícitas |

`cases` solo contiene `{name, kind, level?}`. No admite acciones P/M/H ni otros
campos. CM, CV, CVi, CS, CE, CL y CT son las categorías existentes. CS y CVi
requieren nivel `SERVICIO` o `RESISTENCIA`; las demás no admiten nivel.
`bindings` vincula cada rol de la fórmula con nombres declarados; sus claves deben
ser exactamente las de la plantilla. CM y CV permiten varios casos. CS/CVi exige
un caso/dirección por propuesta. La UI recoge identidades de la primera columna y
comprueba que sean iguales en las otras, como exige el contrato de diseño actual.

Los factores son adimensionales y se copian al contrato existente, sin derivar
acciones. CV `[]` declara ausencia expresa y se rechaza si hay algún CV en `cases`.
No se eligen casos por posición, no se cruzan ejes, no se combinan viento y sismo.
`unused_case_names` identifica casos que esta fórmula no usa; no certifica que
puedan omitirse del conjunto del proyecto. Las ramas 0,9 CM omiten CV por su
propia expresión. El prefijo debe ser no vacío; los nombres propuestos siguen
`prefijo / ecuación +` y `prefijo / ecuación −`, o sin signo para las seis
familias no reversibles. El cliente verifica colisiones con nombres existentes.

Fuente: E.060 designada por este proyecto, **propuesta 2019**, páginas PDF 54–55;
SHA-256 `bc4adcb2fc7199ef32de907271f1438381dd5f59cc0aead2a062c66a9957ac38`.
Se inspeccionaron ambas páginas renderizadas. La designación 9-3b se conserva
tal como aparece en esa fuente. Las familias son 9-1, 9-2, 9-3, 9-2a, 9-3b,
9-4, 9-5, 9-4a, 9-4b, 9-6, 9-7, 9-8, 9-9 y 9-10. Las ocho familias con
sismo/viento entregan ambos signos, con factores distintos según el nivel
declarado. CE/CL/CT requieren revisar las condiciones de aplicación publicadas.

Siempre `requires_confirmation=true`, `complete_design_set=false`. Todas las
definiciones propuestas son `FACTORIZADA`, incluso si CS/CVi se declaró a nivel
de servicio: ese nivel describe la acción original, no el uso de la combinación.
Las combinaciones de servicio para presiones de suelo siguen siendo declaración
del proyectista. `required_companion` señala la 9-1 complementaria donde corresponde;
no enumera ni valida el conjunto completo de combinaciones necesarias. Deben
revisarse también las otras ramas y disposiciones aplicables, incluidos los
efectos de preesfuerzo si existen. No se aplican 80 % sísmico, incrementos de qadm,
factores a acciones ya combinadas, ni modificaciones a un proyecto guardado.

La confirmación es una acción explícita de UI; este endpoint no guarda ni aplica
nada. Después de revisarla, la UI puede incorporar/editar las definiciones y
enviar la petición completa al endpoint de diseño existente. Los estados
PASS/INFO/WARNING/NO VERIFICADO/FAIL, el criterio NO_FAIL y el ranking no cambian.
Una propuesta no constituye una verificación de conformidad.

Errores de vinculación: 422 con `detail=[{loc:["body","bindings","CS"],msg,type}]`
(o la ruta afectada). Errores de esquema conservan la lista de Pydantic. El
normalizador existente de UI recibe ambas formas. `error_nivel.json` reproduce
un nivel incorrecto; los dos ejemplos sísmicos muestran la diferencia de factores.

## Documentación HTTP

| Ruta | Contrato |
|---|---|
| `GET /api/documentation` | `documents: [{id,title,media_type,url,available}]`, `note` |
| `GET /api/documentation/{document_id}` | bytes originales, MIME HTML/PDF, disposición `inline` |

Solo admite `manual`, `manual-pdf`, `guia` y `guia-pdf`. `available` depende de que
el archivo correspondiente exista. Si falta: 404. Otro id o una ruta de archivo:
404/422, sin exponer la carpeta `docs`. La UI utiliza el catálogo y abre la URL
relativa con la base habitual de la API. Estos manuales contienen registros
históricos; servirlos no equivale a revisar su contenido ni a actualizar sus PDF.

## Reproducción y entrega a Claude

`py -3 -B docs/contratos/ciclo1/generar_ejemplos.py` captura las respuestas y un
OpenAPI limitado a estas cuatro rutas con sus esquemas referenciados. Añadir
`--base-url http://127.0.0.1:8015` prueba el mismo contrato contra Uvicorn real.
El script solo escribe ejemplos en esta carpeta: no genera fixtures de diseño
ni baselines. `procedencia.json` identifica el commit ejecutado y el transporte.

Pruebas de backend: `tests/test_load_templates.py` (29) y
`tests/test_api_documentation.py` (10). Se comprueba también que una propuesta,
incorporada explícitamente junto con servicio y datos completos, llega al
endpoint de diseño existente. Claude implementa cliente tipado, selector,
vinculación, revisión y confirmación en su worktree; no debe copiar ecuaciones
al cliente. Paquete de tareas y aceptación en
[`../../coordinacion_desarrollo_continuo.md`](../../coordinacion_desarrollo_continuo.md).
