"""Modelo de respuesta conocida para confirmar la conversión de signos y ejes (DI-10).

Uso (abre ETABS 22, analiza un modelo nuevo en una carpeta TEMPORAL y lo cierra):

    py -3 -m etabs.prueba_signos <carpeta_temporal>

Arma, desde cero y por la API, una columna empotrada de 3,00 m en (5; 7) con dos brazos
en su cabeza (0,50 m hacia +X y 0,30 m hacia +Y), le aplica los cuatro patrones de
`etabs.conversion.CASOS_CONOCIDOS`, analiza y guarda las REACCIONES CRUDAS en
`etabs/confirmaciones/etabs22.json`. La comprobación contra la estática a mano la hace
`etabs.conversion.confirmada`, no este script: así lo grabado es el dato y la regla vive en
un solo sitio. No toca ningún modelo del proyectista.
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

from etabs.api22 import comprobar, etabs22
from etabs.conversion import CONFIRMACIONES, CASOS_CONOCIDOS, Reaccion, comprobar as comprobar_signos

X0, Y0, H = 5.0, 7.0, 3.0
BRAZO_X, BRAZO_Y = 0.5, 0.3


def correr(carpeta: Path) -> dict:
    carpeta.mkdir(parents=True, exist_ok=True)
    with etabs22() as (E, m):
        version = m.GetVersion("", 0.0)[1]
        comprobar(m.InitializeNewModel(E.eUnits.kN_m_C), "InitializeNewModel")
        comprobar(m.File.NewBlank(), "NewBlank")
        comprobar(m.PropMaterial.SetMaterial("CONC", E.eMatType.Concrete), "SetMaterial")
        comprobar(m.PropMaterial.SetMPIsotropic("CONC", 25e6, 0.2, 1e-5), "SetMPIsotropic")
        comprobar(m.PropFrame.SetRectangle("SEC", "CONC", 0.5, 0.5), "SetRectangle")
        _, col = comprobar(m.FrameObj.AddByCoord(X0, Y0, 0, X0, Y0, H, "", "SEC", "C1", "Global"), "columna")
        _, bx = comprobar(m.FrameObj.AddByCoord(X0, Y0, H, X0 + BRAZO_X, Y0, H, "", "SEC", "BX", "Global"), "brazo X")
        _, by = comprobar(m.FrameObj.AddByCoord(X0, Y0, H, X0, Y0 + BRAZO_Y, H, "", "SEC", "BY", "Global"), "brazo Y")
        _, base, cabeza = comprobar(m.FrameObj.GetPoints(col, "", ""), "puntos columna")
        _, _, punta_x = comprobar(m.FrameObj.GetPoints(bx, "", ""), "puntos brazo X")
        _, _, punta_y = comprobar(m.FrameObj.GetPoints(by, "", ""), "puntos brazo Y")
        from System import Array, Boolean, Double

        comprobar(m.PointObj.SetRestraint(base, Array[Boolean]([True] * 6)), "empotramiento")
        cargas = {
            "PEX": (punta_x, [0, 0, -100.0, 0, 0, 0]),
            "PEY": (punta_y, [0, 0, -80.0, 0, 0, 0]),
            "PHX": (cabeza, [10.0, 0, 0, 0, 0, 0]),
            "PHY": (cabeza, [0, 10.0, 0, 0, 0, 0]),
        }
        assert set(cargas) == {c.patron for c in CASOS_CONOCIDOS}
        for patron, (punto, valores) in cargas.items():
            comprobar(m.LoadPatterns.Add(patron, E.eLoadPatternType.Other, 0.0, True), f"patrón {patron}")
            comprobar(m.PointObj.SetLoadForce(punto, patron, Array[Double](valores), True), f"carga {patron}")
        ruta = carpeta / "prueba_signos_etabs22.EDB"
        comprobar(m.File.Save(str(ruta)), "Save")
        comprobar(m.Analyze.RunAnalysis(), "RunAnalysis")

        reacciones = {}
        for patron in cargas:
            comprobar(m.Results.Setup.DeselectAllCasesAndCombosForOutput(), "Deselect")
            comprobar(m.Results.Setup.SetCaseSelectedForOutput(patron), f"caso {patron}")
            r = comprobar(m.Results.JointReact(base, E.eItemTypeElm.ObjectElm, 0, [], [], [], [], [],
                                               [], [], [], [], [], []), f"reacción {patron}")
            n = r[1]
            if n != 1:
                raise RuntimeError(f"{patron}: se esperaba un resultado en el apoyo y hay {n}.")
            f1, f2, f3, m1, m2, m3 = (r[i][0] for i in range(7, 13))
            reacciones[patron] = {"F1": f1, "F2": f2, "F3": f3, "M1": m1, "M2": m2, "M3": m3}
    return {"version_etabs": version, "fecha": date.today().isoformat(), "unidades": "kN, kN·m",
            "modelo": f"columna empotrada en ({X0}; {Y0}), h = {H} m, brazos +X {BRAZO_X} m y +Y {BRAZO_Y} m",
            "reacciones": reacciones}


def main(argv: list[str]) -> int:
    carpeta = Path(argv[1]) if len(argv) > 1 else Path.cwd() / "prueba_signos_tmp"
    datos = correr(carpeta)
    errores = comprobar_signos({k: Reaccion(**v) for k, v in datos["reacciones"].items()})
    CONFIRMACIONES.mkdir(exist_ok=True)
    destino = CONFIRMACIONES / "etabs22.json"
    destino.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(datos, ensure_ascii=False, indent=2))
    print("CONFIRMADA" if not errores else "NO CONFIRMADA:\n" + "\n".join(errores))
    return 0 if not errores else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
