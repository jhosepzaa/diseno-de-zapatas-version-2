# Coordinación de motor y planta

Los chats no intercambian automáticamente lo conversado. Además, un archivo con el mismo
nombre en dos worktrees son dos archivos distintos. La coordinación se hace con datos
y decisiones persistidos, no suponiendo que el otro chat leyó la conversación.

## Ruta común de consulta

**Registro maestro:** `D:/zapata-codex/docs/coordinacion_claude_codex_agente.md`.
**Datos del caso:** `D:/zapata-codex/proyectos/Edificio-4-niveles/datos_compartidos.json`.
**Proyecto preparado:** `D:/zapata-codex/proyectos/Edificio-4-niveles/proyecto-preparado.zapata.json`.

La ruta absoluta importa. La copia homónima en `D:/Programa diseño de zapata/` no se
considera al día sin recibir los commits correspondientes. El registro maestro conserva
ambos historiales; los datos del caso distinguen declarado y SUPUESTO APROBADO.

## Rutina de cada sesión

1. Antes de comenzar una fase y antes de pedir un dato, leer el registro maestro y el JSON
   de datos. Confirmar qué commit y contrato usa la propia rama.
2. Registrar cada dato o decisión nueva con fecha, proyecto, valor y unidad, procedencia,
   si es declarado/supuesto, alcance y archivos afectados. No registrar claves de API.
3. Cada sesión registra su entrega y pedido a la otra en el maestro. Si otro está editándolo,
   preparar una entrada aparte y conciliar antes de reemplazarlo; no sobrescribir un bloque.
4. La sesión de planta consulta también los documentos **con commit** de la sesión del motor.
   No copia archivos de motor/API modificados pero aún sin commit.
5. Integrar por commits, conservando ambos registros. Resolver divergencias con el mensaje
   más reciente del proyectista o preguntando si no existe una precedencia clara.
6. Al cerrar, indicar commit, pruebas, dependencias y qué sigue pendiente. Leer no confirma
   un cálculo, y una decisión aprobada no demuestra que ya esté implementada.

La organización mantiene `CLAUDE.md` como reglas generales; el JSON es la fuente de datos
del edificio. El registro maestro es el canal entre sesiones. No se cambian ecuaciones,
parámetros, estados ni baselines para hacer coincidir las dos copias.

## Instrucción para pegar una vez al chat del motor

> Coordina esta tarea leyendo antes de cada fase y antes de pedirme datos:
> D:/zapata-codex/docs/coordinacion_claude_codex_agente.md y
> D:/zapata-codex/proyectos/Edificio-4-niveles/datos_compartidos.json.
> Registra allí tus nuevas decisiones, entregas y contratos, con fecha y commit.
> Conserva las entradas existentes. Si ya recibiste un dato en este chat, persístelo con
> su unidad y origen. No consideres actualizada tu copia homónima por tener el mismo nombre.

Esto permite que cada chat encuentre lo dicho al otro sin que el proyectista repita los
valores. Requiere que ambos ejecuten la rutina; no es sincronización en segundo plano
ni aprendizaje automático. Codex no ha enviado mensajes al chat externo de Claude.
