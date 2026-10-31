"""Modelo de respuesta conocida para la ORIENTACIÓN de las secciones de columna (importación).

Uso (abre ETABS 22, analiza un modelo nuevo en una carpeta TEMPORAL y lo cierra):

    py -3 -m etabs.prueba_secciones <carpeta_temporal>

Dos voladizos de 6,00 m con la MISMA sección rectangular T3 = 0,30 m, T2 = 0,60 m: uno con
el eje local a 0° y otro a 90°. A cada uno se le empuja 10 kN en +X en la cabeza. Su
desplazamiento en X depende de qué lado de la sección queda a lo largo de X, con una razón de
4 entre las dos posibilidades: así se confirma, con física y no con la documentación, la regla
de `etabs.elementos.seccion_columna`. Se graban los desplazamientos crudos en
`etabs/confirmaciones/etabs22_secciones.json`; la comprobación la hace
`etabs.elementos.orientacion_confirmada`.
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

from etabs.api22 import comprobar, etabs22
from etabs.conversion import CONFIRMACIONES

H, T3, T2, F = 6.0, 0.30, 0.60, 10.0
E_MODULO, POISSON = 25e6, 0.2


def correr(carpeta: Path) -> dict:
    carpeta.mkdir(parents=True, exist_ok=True)
    with etabs22() as (E, m):
        version = m.GetVersion("", 0.0)[1]
        comprobar(m.InitializeNewModel(E.eUnits.kN_m_C), "InitializeNewModel")
        comprobar(m.File.NewBlank(), "NewBlank")
        comprobar(m.PropMaterial.SetMaterial("CONC", E.eMatType.Concrete), "SetMaterial")
        comprobar(m.PropMaterial.SetMPIsotropic("CONC", E_MODULO, POISSON, 1e-5), "SetMPIsotropic")
        comprobar(m.PropFrame.SetRectangle("SEC", "CONC", T3, T2), "SetRectangle")
        from System import Array, Boolean, Double

        datos = {}
        comprobar(m.LoadPatterns.Add("FX", E.eLoadPatternType.Other, 0.0, True), "patrón")
        for nombre, x, angulo in (("A0", 0.0, 0.0), ("A90", 5.0, 90.0)):
            _, f = comprobar(m.FrameObj.AddByCoord(x, 0, 0, x, 0, H, "", "SEC", nombre, "Global"), nombre)
            comprobar(m.FrameObj.SetLocalAxes(f, angulo), "ejes locales")
            _, base, cabeza = comprobar(m.FrameObj.GetPoints(f, "", ""), "puntos")
            comprobar(m.PointObj.SetRestraint(base, Array[Boolean]([True] * 6)), "empotramiento")
            comprobar(m.PointObj.SetLoadForce(cabeza, "FX", Array[Double]([F, 0, 0, 0, 0, 0]), True), "carga")
            datos[nombre] = {"frame": f, "cabeza": cabeza, "angulo": angulo}
        comprobar(m.File.Save(str(carpeta / "prueba_secciones_etabs22.EDB")), "Save")
        comprobar(m.Analyze.RunAnalysis(), "RunAnalysis")
        comprobar(m.Results.Setup.DeselectAllCasesAndCombosForOutput(), "Deselect")
        comprobar(m.Results.Setup.SetCaseSelectedForOutput("FX"), "caso")
        salida = {}
        for nombre, d in datos.items():
            r = comprobar(m.Results.JointDispl(d["cabeza"], E.eItemTypeElm.ObjectElm, 0, [], [], [], [], [],
                                               [], [], [], [], [], []), "desplazamiento")
            _, tm = comprobar(m.FrameObj.GetTransformationMatrix(d["frame"], [0.0] * 9, True), "matriz")
            salida[nombre] = {"angulo": d["angulo"], "U1": r[7][0], "U2": r[8][0], "matriz": list(tm)}
    return {"version_etabs": version, "fecha": date.today().isoformat(),
            "modelo": f"voladizos de {H} m, T3 = {T3} m, T2 = {T2} m, E = {E_MODULO} kPa, ν = {POISSON}, "
                      f"F = {F} kN en +X en la cabeza",
            "H": H, "T3": T3, "T2": T2, "F": F, "E": E_MODULO, "nu": POISSON, "resultados": salida}


def main(argv: list[str]) -> int:
    from etabs.elementos import orientacion_confirmada

    carpeta = Path(argv[1]) if len(argv) > 1 else Path.cwd() / "prueba_secciones_tmp"
    datos = correr(carpeta)
    destino = CONFIRMACIONES / "etabs22_secciones.json"
    destino.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(datos, ensure_ascii=False, indent=2))
    ok, motivo = orientacion_confirmada("22")
    print("CONFIRMADA" if ok else "NO CONFIRMADA", motivo)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
