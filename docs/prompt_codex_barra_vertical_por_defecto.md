# Pedido a la sesión de planta: barra vertical por defecto en el agente (2026-11-05)

Texto para copiar en Codex. Lo redactó la sesión principal y lo aprobó el proyectista.

---

**Contexto.**
- La fase 12 añadió al motor la verificación del anclaje del elemento soportado (E.060 §15.7 y
  §21.12.2.1, decisión P12-5 A).
- Cada columna o placa lleva dos datos opcionales:
  - `vertical_bar`: designación del catálogo, por ejemplo `1/2"`;
  - `vertical_bar_hooked`: si la barra termina en gancho (`true`/`false`).
- Están en `SupportedElementInput` (`api/schemas.py`), la base de `ColumnInput`,
  `CombinedColumnInput` y `ConnectedColumnInput`.
- Sin esos datos, el anclaje queda NO VERIFICADO y la alternativa entera también, aunque todo
  lo demás cumpla. Es dato del proyecto, no TBD.

**Decisión del proyectista (2026-11-05).** El agente declara por defecto **1/2" con gancho**
(`vertical_bar = '1/2"'`, `vertical_bar_hooked = true`) en todo elemento cuyo proyecto no
declare otra cosa. Debe poder cambiarlo cuando el usuario lo pida, por elemento o para todo el
proyecto.

**Lo que hay que hacer:**
1. **Valor por defecto en la derivación de las peticiones.** Hoy son `planta/` y el puente
   del proyecto en planta.
   - Si el elemento no trae barra, se envía 1/2" con gancho.
   - Debe quedar registrado como **SUPUESTO**, no como dato del proyectista, para que la
     memoria y la interfaz lo distingan. Por ejemplo, un campo de origen del dato:
     `"supuesto_agente"` frente a `"proyectista"`.
2. **El agente puede cambiarlo a pedido del usuario:**
   - por elemento, por ejemplo «la columna C-3 lleva 3/4" sin gancho»;
   - para todo el proyecto, por ejemplo «todas las columnas con 5/8"».
   - Valida la designación contra el catálogo (`engine/codes/peru/rebar_catalog_peru.py`;
     una designación fuera del catálogo da 422).
   - Un valor que el usuario declara pasa a origen `"proyectista"` y el agente no lo vuelve a
     suponer.
3. **Fichas del agente (DI-12):**
   - la barra por defecto es un SUPUESTO que el agente PROPONE y el usuario puede corregir;
   - no es una ruta prohibida;
   - el agente debe decir que el anclaje depende de ese supuesto cuando una alternativa lo use.
4. **Memoria e interfaz:** donde se muestre la barra, rotularla «supuesto (1/2" con gancho,
   por defecto)» mientras el usuario no la declare.
5. **Primer uso, el edificio dual de cuatro niveles** (`docs/fase13_revision_modelo_dual.md`).
   Por ahora el proyectista acepta los supuestos de la sesión principal:
   - **5/8" con gancho** en las columnas de pórtico (0,40 × 0,25 y 0,30 × 0,25 m);
   - **1/2" con gancho** en las de confinamiento (0,24 × 0,25 m).

   Sirve de prueba del punto 2.

**Límites.** CLAUDE.md §15 sigue valiendo:
- **No tocar `engine/` ni `tests/freeze/`.**
- El valor por defecto vive en la planta y el agente, no en el motor: el motor sigue
  recibiendo `None` cuando nadie declara nada, y entonces el anclaje queda NO VERIFICADO.
  Es lo correcto para quien llame al motor sin el agente.
- `tests/freeze/baseline_proyecto.json` (proyectos P1 y P2) cambiará: los grupos que pasaron
  a NO VERIFICADA por la fase 12 volverán a evaluarse con la barra supuesta.
  - **No lo regeneres.**
  - Anota en `docs/coordinacion_claude_codex_agente.md` el diff por proyecto que obtengas
    (grupos, estados, peraltes), y la sesión principal lo presentará al proyectista para su
    aprobación.
  - Un 1/2" con gancho puede no anclar en una zapata delgada y hacer que la búsqueda elija
    un peralte mayor: es esperado (E.060 §15.7).

**Pruebas que esperamos:**
- valor por defecto aplicado y rotulado como supuesto;
- cambio por elemento y global;
- designación inválida rechazada;
- un valor del usuario que no se sobrescribe;
- el anclaje en PASS con 1/2" con gancho en una zapata de 0,50 m.

**Al terminar,** anota la entrega en `docs/coordinacion_claude_codex_agente.md`, con el diff
de `baseline_proyecto.json` sin regenerar.
