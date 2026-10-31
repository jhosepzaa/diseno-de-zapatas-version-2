"""Lectura directa de un modelo de ETABS 22 por su API (.NET), sin exportar tablas.

QUÉ HACE
1. Copia el `.EDB` a una carpeta TEMPORAL: el archivo del proyectista no se abre ni se toca.
2. Abre la copia en ETABS 22, fija las unidades en kN-m y, si algún caso no tiene
   resultados, analiza la copia.
3. Lee los apoyos (puntos con restricciones), sus coordenadas globales, los casos y
   combinaciones con su tipo, y las reacciones de cada apoyo en cada caso pedido.
4. Cierra ETABS sin guardar nada fuera de la carpeta temporal.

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


def _tabla(m, nombre: str) -> list[dict]:
    r = m.DatabaseTables.GetTableForDisplayArray(nombre, [], "All", 0, [], 0, [])
    if r[0] != 0:
        return []
    campos, n, datos = list(r[3]), r[4], list(r[5])
    k = len(campos)
    return [dict(zip(campos, datos[i * k:(i + 1) * k])) for i in range(n)]


def leer(ruta_edb: str | Path, casos: list[str] | None = None, carpeta_temporal: str | Path | None = None,
         analizar_si_falta: bool = True) -> LecturaEtabs:
    """Lee el modelo. `casos`: casos o combinaciones a leer; sin indicar, todos."""
    ok, motivo = confirmada("22")
    if not ok:
        raise PermissionError(motivo)
    origen = Path(ruta_edb)
    tmp = Path(carpeta_temporal) if carpeta_temporal else Path(tempfile.mkdtemp(prefix="etabs22_"))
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

        # Casos y combinaciones
        tipos_patron = {p: str(comprobar(m.LoadPatterns.GetLoadType(p, E.eLoadPatternType.Dead), "tipo patrón")[1])
                        for p in list(m.LoadPatterns.GetNameList(0, [])[2])}
        for fila in _tabla(m, "Load Case Definitions - Summary"):
            lectura.casos.append(CasoEtabs(fila["Name"], fila["Type"], tipos_patron.get(fila["Name"])))
        for combo in list(m.RespCombo.GetNameList(0, [])[2]):
            _, n, tipos, nombres_c, factores = comprobar(m.RespCombo.GetCaseList(combo, 0, [], [], []), f"combo {combo}")
            _, tipo_combo = comprobar(m.RespCombo.GetTypeOAPI(combo, 0), f"tipo de {combo}")
            lectura.casos.append(CasoEtabs(combo, COMBINACION, None,
                                           tuple((str(nombres_c[i]), float(factores[i])) for i in range(n)),
                                           int(tipo_combo)))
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
        lectura.base_etabs = [
            {k: fila[k] for k in ("OutputCase", "StepType", "FX", "FY", "FZ", "MX", "MY", "MZ", "X", "Y", "Z")}
            for fila in _tabla(m, "Base Reactions") if fila.get("OutputCase") in pedidos
        ]
        contrastar_base(lectura, pedidos)
    return lectura
