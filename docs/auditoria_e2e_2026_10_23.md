# Auditoría E2E · 2026-10-23

Tras la ronda de correcciones (fases 0–5) y el modo de cargas por tipo. Navegador real (Edge
sin interfaz, Playwright 1.64.1) contra la API y la interfaz actuales.

**Resultado final: 25/25** (`npm run test:e2e`, 8,2 min, sin otra carga en la máquina).

## Comprobaciones añadidas en esta auditoría

- **Combinada** (`e2e/tipologias.e2e.ts`): visor principal con el selector del Top-N, armado
  orientativo y propiedades de la alternativa elegida. La memoria muestra la sección
  «Combinaciones de carga y envolvente», la nota del criterio E.060 + E.030, combinaciones
  de las seis familias (S1, S2 ±S, S3 ±S, U1, U2 ±S, U3 ±S) y la tabla de la combinación que
  gobierna cada verificación.
- **Conectada**: el visor principal con el selector de ternas, el acero dibujado (parrillas de
  las zapatas y viga orientativa), las propiedades con los pendientes abiertos y ningún 3D en
  Resultados. La captura queda en `ui/e2e/salida/conectada_visor.png`.

## Hallazgos

| # | Hallazgo | Evidencia | Impacto | Severidad | Recomendación |
|---|---|---|---|---|---|
| E1 | La prueba de la combinada fijaba el id `COMB-008` | Con los datos de ejemplo en el modo por tipos, COMB-008 sigue aceptada pero ya no está en el Top-5 de tarjetas | Falso fallo de la prueba, no del programa | baja | **Corregido**: la prueba toma el id de la 2.ª alternativa del propio selector |
| E2 | «C3 asociación real desde conectada» es sensible al tiempo | 4,0 min (agotó el límite) en una corrida; 1,1 min sola; 3,6 s en la corrida final | Fallos intermitentes cuando la máquina está cargada | baja | Vigilar; si se repite sin carga, perfilar la búsqueda conectada de esa petición |
| E3 | Una corrida quedó atascada 55 min en la prueba 23, con la API respondiendo | El worker y su Edge sin interfaz no avanzaban; se detuvieron y la repetición pasó entera | Ninguno en el programa: atasco del navegador de pruebas | baja | Ninguna, salvo que se repita |
| E4 | Los datos de EJEMPLO de la conectada no dan ninguna terna aceptada | 0 de 4320 con ARTICULADO y con CUERPO_RIGIDO; también con el ejemplo directo anterior. La zapata de lindero falla en todos los sistemas resueltos; la causa dominante es el desarrollo del acero en X (la primera lectura, que atribuía el rechazo a la presión y al punzonamiento, era incorrecta). La propia prueba ya lo anotaba | El usuario que prueba el ejemplo no ve resultados | media (experiencia de uso) | **Diagnosticado** (`docs/diagnostico_conectada_ejemplo_2026_10_23.md`): el ejemplo no declara gancho en la zapata de lindero y ninguna barra recta se desarrolla en 425 mm (ld mínima 448 mm). Con gancho de 90°: 166 ternas. **Corregido** con aprobación: el ejemplo declara gancho de 90° en Z1, y el titular y el panel diagnostican el caso |
| E5 | Con gancho, el ejemplo de la conectada de la pantalla tarda 80–150 s | Perfil: espera del barrido paralelo y unos 21 s en deserializar resultados de los procesos | Espera larga para quien prueba el ejemplo; no afecta a las E2E | media (experiencia de uso) | Perfilar la búsqueda automática de la conectada con 18 combinaciones y aligerar lo que devuelven los procesos |

## Pendientes que requieren aprobación

- ~~Regenerar `docs/contratos/ejemplos/conectada.respuesta.json`~~ **hecho** con aprobación
  (2026-10-23, commit `156305b`): solo se añadieron los campos de la fase 5.
- Volver a capturar las respuestas de prueba de la interfaz (`ui/src/test/fixtures/`),
  que siguen siendo las anteriores al modo por tipos.
