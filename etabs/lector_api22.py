"""Lectura directa de un modelo de ETABS 22 por su API (.NET), sin exportar tablas.

QUÉ HACE
1. Copia el `.EDB` a una carpeta TEMPORAL: el archivo del proyectista no se abre ni se toca.
2. Abre la copia en ETABS 22, fija las unidades en kN-m y, si algún caso no tiene
   resultados, analiza la copia.
3. Lee los apoyos (puntos con restricciones), sus coordenadas globales, los casos y
   combinaciones con su tipo, y las reacciones de cada apoyo en cada caso pedido.
4. Cierra ETABS sin guardar nada fuera de la carpeta temporal.
5. Borra la carpeta temporal con la copia y los archivos de análisis (pedido del proyectista, 2026-11-19: las copias
   no deben acumularse). Al empezar, borra también las que hayan quedado de lecturas interrumpidas hace más de
   `HORAS_RESTOS` horas. Solo se tocan carpetas que crea este lector (prefijo `PREFIJO_TEMPORAL` en la carpeta
   temporal del sistema); una `carpeta_temporal` dada por quien llama es suya y no se borra.

No decide NADA de ingeniería: no dice qué caso es carga muerta ni qué sismo usar. Eso es la
correspondencia de casos, que la declara el proyectista (DI-9).
"""

from __future__ import annotations

import shutil
import tempfile
import time
from pathlib import Path

from etabs.api22 import comprobar, etabs22
from etabs.conversion import Reaccion, confirmada
from etabs.lectura import Apoyo, CasoEtabs, LecturaEtabs, ValorReaccion, contrastar_base

COMBINACION = "Combinación"
PREFIJO_TEMPORAL = "etabs22_"
HORAS_RESTOS = 6          # una lectura tarda minutos: una carpeta más vieja es un resto, no una lectura en curso
REINTENTOS_BORRADO = 10   # ETABS puede tardar en soltar los archivos después de cerrarse


def _borrar_carpeta(tmp: Path) -> bool:
    """Borra la carpeta temporal; reintenta mientras ETABS suelta sus archivos. True si quedó borrada."""
    for _ in range(REINTENTOS_BORRADO):
        shutil.rmtree(tmp, ignore_errors=True)
        if not tmp.exists():
            return True
        time.sleep(1.0)
    return not tmp.exists()


def limpiar_restos(base: str | Path | None = None, horas: float = HORAS_RESTOS) -> list[str]:
    """Borra las carpetas `etabs22_*` de lecturas anteriores que quedaron (por un corte o un error) y tienen más de
    `horas`. Devuelve las que borró."""
    raiz = Path(base) if base else Path(tempfile.gettempdir())
    limite = time.time() - horas * 3600.0
    borradas = []
    for c in raiz.glob(PREFIJO_TEMPORAL + "*"):
        try:
            if c.is_dir() and c.stat().st_mtime < limite and _borrar_carpeta(c):
                borradas.append(c.name)
        except OSError:
            continue
    return borradas


def _combinacion(m, nombre: str) -> CasoEtabs:
    """GetCaseList_1 conserva el modo, que la firma antigua descarta."""
    _, n, _, nombres, modos, factores = comprobar(
        m.RespCombo.GetCaseList_1(nombre, 0, [], [], [], []), f"combo {nombre}")
    if not (len(nombres) == len(modos) == len(factores) == n):
        raise ValueError(f"«{nombre}»: metadatos de combinación incompletos; no se puede identificar cada modo.")
    _, tipo = comprobar(m.RespCombo.GetTypeOAPI(nombre, 0), f"tipo de {nombre}")
    return CasoEtabs(nombre, COMBINACION, None,
                     tuple((str(nombres[i]), float(factores[i])) for i in range(n)),
                     int(tipo), tuple(int(modos[i]) for i in range(n)))


def _tabla(m, nombre: str) -> list[dict]:
    r = m.DatabaseTables.GetTableForDisplayArray(nombre, [], "All", 0, [], 0, [])
    if r[0] != 0:
        return []
    campos, n, datos = list(r[3]), r[4], list(r[5])
    k = len(campos)
    return [{c: _punto_decimal(v) for c, v in zip(campos, datos[i * k:(i + 1) * k])} for i in range(n)]


def _punto_decimal(v):
    """ETABS writes table numbers with the Windows decimal separator
    (e.g. "-1,25"); downstream code calls float(), so numeric text gets a decimal point."""
    if isinstance(v, str):
        t = v.strip()
        if "," in t and "." not in t:
            cand = t.replace(",", ".", 1)
            try:
                float(cand)
                return cand
            except ValueError:
                return v
    return v


def _geometria(E, m, lectura: LecturaEtabs):
    """Columnas (barras que llegan a un apoyo) y bordes inferiores de los muros con pier."""
    from etabs.elementos import BordeMuro, ColumnaEtabs, GeometriaEtabs

    apoyos = {a.nombre: a for a in lectura.apoyos}
    geo = GeometriaEtabs()
    for f in list(comprobar(m.FrameObj.GetNameList(0, []), "barras")[2]):
        _, p1, p2 = comprobar(m.FrameObj.GetPoints(f, "", ""), "puntos de barra")
        apoyo = p1 if p1 in apoyos else p2 if p2 in apoyos else None
        if apoyo is None:
            continue
        a = apoyos[apoyo]
        otro = p2 if apoyo == p1 else p1
        c2 = comprobar(m.PointObj.GetCoordCartesian(otro, 0.0, 0.0, 0.0, "Global"), "coordenadas")
        if abs(c2[1] - a.x_m) > 1e-6 or abs(c2[2] - a.y_m) > 1e-6:
            lectura.avisos.append(f"La barra {f} llega al apoyo {apoyo} y no es vertical: no se importa como columna.")
            continue
        _, seccion, _ = comprobar(m.FrameObj.GetSection(f, "", ""), "sección")
        etiqueta = comprobar(m.FrameObj.GetLabelFromName(f, "", ""), "rótulo")[1]
        tipo = str(comprobar(m.PropFrame.GetTypeOAPI(seccion, E.eFramePropType.Rectangular), "tipo de sección")[1])
        T3 = T2 = None
        if tipo == "Rectangular":
            r = comprobar(m.PropFrame.GetRectangle(seccion, "", "", 0.0, 0.0, 0, "", ""), "rectángulo")
            T3, T2 = r[3], r[4]
        _, matriz = comprobar(m.FrameObj.GetTransformationMatrix(f, [0.0] * 9, True), "ejes locales")
        geo.columnas.append(ColumnaEtabs(f, etiqueta, apoyo, a.x_m, a.y_m, seccion, tipo, T3, T2, tuple(matriz)))
    cotas = {round(a.z_m, 6) for a in lectura.apoyos}
    tipos_material: dict[str, str] = {}   # material → su tipo en ETABS («Concrete», «Masonry»…)
    for area in list(comprobar(m.AreaObj.GetNameList(0, []), "paños")[2]):
        _, _, puntos = comprobar(m.AreaObj.GetPoints(area, 0, []), "puntos de paño")
        if not any(p in apoyos for p in list(puntos)):
            continue
        base = []
        for p in list(puntos):
            c = comprobar(m.PointObj.GetCoordCartesian(p, 0.0, 0.0, 0.0, "Global"), "coordenadas")
            if round(c[3], 6) in cotas:
                base.append((c[1], c[2]))
        if len(base) != 2:
            lectura.avisos.append(f"El paño {area} toca la base con {len(base)} puntos: no se lee como muro.")
            continue
        pier = comprobar(m.AreaObj.GetPier(area, ""), "pier")[1]
        prop = comprobar(m.AreaObj.GetProperty(area, ""), "propiedad")[1]
        muro = m.PropArea.GetWall(prop, E.eWallPropType.Specified, E.eShellType.ShellThin, "", 0.0, 0, "", "")
        if muro[0] != 0 or not pier or pier == "None":
            lectura.avisos.append(f"El paño {area} no es un muro con pier: no se importa.")
            continue
        material = str(muro[3])
        if material not in tipos_material:
            r = m.PropMaterial.GetMaterial(material, E.eMatType.Concrete, 0, "", "")
            tipos_material[material] = str(r[1]) if r[0] == 0 else ""
            if r[0] != 0:
                lectura.avisos.append(f"No se pudo leer el tipo del material «{material}»: sus muros se proponen como placas.")
        geo.bordes.append(BordeMuro(pier, area, float(muro[4]), base[0], base[1], material, tipos_material[material]))
    return geo


def _base_reacciones(m, pedidos):
    """StepType puede omitirse al mostrar solo casos estáticos; fuerzas y coordenadas no."""
    return [
        {**{k: fila[k] for k in ("OutputCase", "FX", "FY", "FZ", "MX", "MY", "MZ", "X", "Y", "Z")},
         "StepType": fila.get("StepType")}
        for fila in _tabla(m, "Base Reactions") if fila.get("OutputCase") in pedidos
    ]


def leer(ruta_edb: str | Path, casos: list[str] | None = None, carpeta_temporal: str | Path | None = None,
         analizar_si_falta: bool = True) -> LecturaEtabs:
    """Lee el modelo. `casos`: casos o combinaciones a leer; sin indicar, todos."""
    ok, motivo = confirmada("22")
    if not ok:
        raise PermissionError(motivo)
    origen = Path(ruta_edb)
    if not origen.is_file():
        raise FileNotFoundError(f"No existe el modelo «{origen}».")
    propia = carpeta_temporal is None
    if propia:
        limpiar_restos()
    tmp = Path(carpeta_temporal) if carpeta_temporal else Path(tempfile.mkdtemp(prefix=PREFIJO_TEMPORAL))
    try:
        lectura = _leer_copia(origen, tmp, casos, analizar_si_falta)
    finally:
        # La copia se borra siempre que la carpeta sea de este lector, también si la lectura falló.
        borrada = _borrar_carpeta(tmp) if propia else True
    if not borrada:
        lectura.avisos.append(f"No se pudo borrar la copia temporal «{tmp}»: se borrará en la próxima lectura.")
    return lectura


def _leer_copia(origen: Path, tmp: Path, casos, analizar_si_falta) -> LecturaEtabs:
    tmp.mkdir(parents=True, exist_ok=True)
    copia = tmp / origen.name
    if copia.resolve() != origen.resolve():
        shutil.copy2(origen, copia)

    with etabs22() as (E, m):
        version = m.GetVersion("", 0.0)[1]
        comprobar(m.File.OpenFile(str(copia)), "OpenFile")
        comprobar(m.SetPresentUnits(E.eUnits.kN_m_C), "SetPresentUnits")
        lectura = LecturaEtabs(version_etabs=version, archivo=str(origen), via="api22")

        # Apoyos
        _, n, nombres = comprobar(m.PointObj.GetNameList(0, []), "GetNameList")
        for nombre in list(nombres):
            _, restr = comprobar(m.PointObj.GetRestraint(nombre, []), f"restricciones de {nombre}")
            if any(restr):
                _, x, y, z = comprobar(m.PointObj.GetCoordCartesian(nombre, 0.0, 0.0, 0.0, "Global"), "coordenadas")
                lectura.apoyos.append(Apoyo(nombre, x, y, z, tuple(bool(v) for v in restr)))
        resortes = []
        for p in list(nombres):
            ret = m.PointObj.GetSpring(p, [])
            if ret[0] == 0 and any(ret[1]):
                resortes.append(p)
        if resortes:
            lectura.avisos.append(f"Hay {len(resortes)} puntos con resortes: este lector solo lee apoyos restringidos.")
        niveles = sorted({round(a.z_m, 6) for a in lectura.apoyos})
        if len(niveles) > 1:
            lectura.avisos.append(f"Los apoyos están a {len(niveles)} niveles distintos: {niveles} m.")

        lectura.geometria = _geometria(E, m, lectura)

        # Casos y combinaciones
        tipos_patron = {p: str(comprobar(m.LoadPatterns.GetLoadType(p, E.eLoadPatternType.Dead), "tipo patrón")[1])
                        for p in list(m.LoadPatterns.GetNameList(0, [])[2])}
        for fila in _tabla(m, "Load Case Definitions - Summary"):
            lectura.casos.append(CasoEtabs(fila["Name"], fila["Type"], tipos_patron.get(fila["Name"])))
        for combo in list(m.RespCombo.GetNameList(0, [])[2]):
            c = _combinacion(m, combo)
            lectura.casos.append(c)
            if any(c.modos_componentes):
                fuentes = ", ".join(f"«{sub}», modo {modo}" for (sub, _), modo
                                    in zip(c.componentes, c.modos_componentes) if modo)
                lectura.avisos.append(
                    f"«{combo}» contiene modos individuales ({fuentes}). "
                    "Revisar magnitudes y escalamiento antes de declararlo como sismo de diseño; "
                    "no equivale por sí solo a la respuesta espectral completa.")
        pedidos = casos or [c.nombre for c in lectura.casos if not c.tipo.startswith("Modal")]
        desconocidos = sorted(set(pedidos) - {c.nombre for c in lectura.casos})
        if desconocidos:
            raise ValueError(f"Casos o combinaciones que no existen en el modelo: {desconocidos}")

        # ¿Hay resultados? Si no, se analiza la copia.
        _, nc, nombres_casos, estados = comprobar(m.Analyze.GetCaseStatus(0, [], []), "GetCaseStatus")
        sin = [c for c, s in zip(list(nombres_casos), list(estados)) if s != 4]   # 4 = terminado
        no_combos = [c for c in pedidos if c in set(nombres_casos)]
        faltan = [c for c in no_combos if c in sin] if no_combos else sin
        if faltan:
            if not analizar_si_falta:
                raise RuntimeError(f"Casos sin resultados: {faltan}")
            t = time.time()
            comprobar(m.Analyze.RunAnalysis(), "RunAnalysis")
            lectura.avisos.append(f"Se analizó la copia temporal ({time.time() - t:.0f} s): sin resultados en {faltan}.")

        # Reacciones de todos los apoyos, caso por caso
        apoyos = {a.nombre for a in lectura.apoyos}
        es_combo = {c.nombre for c in lectura.casos if c.tipo == COMBINACION}
        for caso in pedidos:
            comprobar(m.Results.Setup.DeselectAllCasesAndCombosForOutput(), "Deselect")
            if caso in es_combo:
                comprobar(m.Results.Setup.SetComboSelectedForOutput(caso), f"combo {caso}")
            else:
                comprobar(m.Results.Setup.SetCaseSelectedForOutput(caso), f"caso {caso}")
            r = m.Results.JointReact("All", E.eItemTypeElm.GroupElm, 0, [], [], [], [], [],
                                     [], [], [], [], [], [])
            if r[0] != 0:
                lectura.avisos.append(f"{caso}: ETABS no devolvió reacciones (código {r[0]}).")
                continue
            n = r[1]
            obj, pasos = list(r[2]), list(r[5])
            f = [list(r[i]) for i in range(7, 13)]
            for i in range(n):
                if obj[i] not in apoyos:
                    continue
                lectura.reacciones.setdefault((obj[i], caso), []).append(
                    ValorReaccion(str(pasos[i] or ""), Reaccion(*(f[k][i] for k in range(6)))))

        # Conservación: la suma de las reacciones leídas, con su momento respecto del punto de
        # referencia de ETABS, tiene que dar la reacción en la base que ETABS calcula por su
        # cuenta. Contrasta a la vez que no falte ningún apoyo, sus coordenadas y los signos.
        comprobar(m.DatabaseTables.SetLoadCasesSelectedForDisplay(list(pedidos)), "casos para tablas")
        comprobar(m.DatabaseTables.SetLoadCombinationsSelectedForDisplay(list(pedidos)), "combos para tablas")
        lectura.base_etabs = _base_reacciones(m, pedidos)
        contrastar_base(lectura, pedidos)
    return lectura
