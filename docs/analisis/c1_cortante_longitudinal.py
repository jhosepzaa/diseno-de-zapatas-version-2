"""Reconstrucción independiente C1 y comparación, sin modificar el motor/freeze.

Ejecutar desde la raíz: py -3 -B docs/analisis/c1_cortante_longitudinal.py
La función reconstruir no importa ni llama al motor. El adaptador inferior solo
obtiene entradas/peraltes y compara las dos demandas con la salida existente.
Los escenarios históricos son diagnósticos, no resultados de diseño publicados.
"""
from __future__ import annotations

import json
import math
import sys
import csv
import hashlib
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Carga:
    nombre: str
    x: float
    ancho: float
    p: float
    m: float = 0.0


def reconstruir(longitud: float, d: float, cargas: list[Carga]) -> dict:
    """Equilibrio por integrales y cortante por cuerpo libre izquierdo.

    w(x)=a+b*x; ∫w=P y ∫x*w=Σ(Pi*xi+Mi). Se resuelve el sistema
    2x2 explícito, independiente de la escritura del motor. El máximo anterior
    reproduce los puntos usados por el diagrama histórico (límite derecho en ejes).
    Se reporta aparte el máximo físico con ambos límites de los saltos.
    """
    p = math.fsum(c.p for c in cargas)
    primer_momento = math.fsum(c.p * c.x + c.m for c in cargas)
    i0, i1, i2 = longitud, longitud**2 / 2, longitud**3 / 3
    det = i0 * i2 - i1 * i1
    a = (p * i2 - primer_momento * i1) / det
    b = (primer_momento * i0 - p * i1) / det

    def v(x: float, incluir_eje: bool = True) -> float:
        descendente = math.fsum(
            c.p for c in cargas if c.x < x or (incluir_eje and c.x == x)
        )
        return a * x + b * x * x / 2 - descendente

    puntos = {0.0, longitud}
    for c in cargas:
        puntos.add(c.x)
        puntos.update(x for x in (c.x - c.ancho / 2, c.x + c.ancho / 2)
                      if 0 <= x <= longitud)
    # Extremos interiores de V cuando el campo lineal cambia de signo.
    if b and 0 < -a / b < longitud:
        puntos.add(-a / b)
    max_anterior = max(abs(v(x)) for x in puntos)
    max_fisico = max([max_anterior] + [abs(v(c.x, False)) for c in cargas])
    residuos = {
        "fuerza_kN": a * longitud + b * longitud**2 / 2 - p,
        "momento_kNm": a * longitud**2 / 2 + b * longitud**3 / 3 - primer_momento,
        "M_extremo_kNm": (a * longitud**2 / 2 + b * longitud**3 / 6
                          - math.fsum(c.p * (longitud - c.x) - c.m for c in cargas)),
    }
    secciones = []
    for c in cargas:
        for signo, lado in ((-1, "izquierda"), (1, "derecha")):
            cara = c.x + signo * c.ancho / 2
            propuesta = cara + signo * d
            fin = min(longitud, max(0, propuesta))
            lo, hi = sorted((cara, fin))
            interferencia = any(
                otra is not c and otra.x + otra.ancho / 2 > lo + 1e-9
                and otra.x - otra.ancho / 2 < hi - 1e-9 for otra in cargas
            )
            if interferencia:
                x, en_cara = min(longitud, max(0, cara)), True
            elif propuesta < -1e-9 or propuesta > longitud + 1e-9:
                continue
            else:
                x, en_cara = min(longitud, max(0, propuesta)), False
            secciones.append({"columna": c.nombre, "lado": lado, "x_m": x,
                              "en_cara": en_cara, "V_kN": v(x), "Vu_kN": abs(v(x))})
    campo_no_negativo = min(a, a + b * longitud) >= -1e-9
    gobernante = max(secciones, key=lambda s: s["Vu_kN"], default=None)
    return {
        "longitud_m": longitud, "d_m": d,
        "cargas": [c.__dict__ for c in cargas], "w0_kNm": a,
        "wL_kNm": a + b * longitud, "residuos": residuos,
        "maximo_anterior_kN": max_anterior, "maximo_fisico_kN": max_fisico,
        "metodo": "secciones_criticas" if campo_no_negativo else "maximo_diagrama",
        "secciones": secciones, "gobernante": gobernante,
        "Vu_actual_reconstruido_kN": (gobernante["Vu_kN"] if gobernante else 0)
        if campo_no_negativo else max_anterior,
    }


def comparar(layout, resultado) -> dict:
    """Leer dominio y salida; ningún resultado ni objeto del motor se modifica."""
    eje_x = layout.longitudinal_direction == "X"
    nombres = [c.name for c in layout.columns[0].loads.factored]
    reconstrucciones = {}
    for nombre in nombres:
        cargas = []
        for col in layout.columns:
            combo = next(c for c in col.loads.factored if c.name == nombre)
            cargas.append(Carga(
                col.label, layout.longitudinal_position_m(col),
                col.placement.column.bx_m if eje_x else col.placement.column.by_m, combo.P_kN,
                combo.Mx_kNm if eje_x else combo.My_kNm,
            ))
        reconstrucciones[nombre] = reconstruir(
            layout.longitudinal_length_m, resultado.d_bottom_m, cargas)
    anterior = max(nombres, key=lambda n: (reconstrucciones[n]["maximo_anterior_kN"], n))
    actual = max(nombres, key=lambda n: (reconstrucciones[n]["Vu_actual_reconstruido_kN"], n))
    vu = reconstrucciones[actual]["Vu_actual_reconstruido_kN"]
    assert math.isclose(vu, resultado.shear_longitudinal.Vu_kN, rel_tol=1e-8, abs_tol=1e-6)
    phi_vc = resultado.shear_longitudinal.phi_Vc_kN  # capacidad intacta; no se reinterpreta
    anterior_vu = reconstrucciones[anterior]["maximo_anterior_kN"]
    otros = [e.status.value for e in resultado.trace.entries if e.id != "shear_longitudinal"]
    # Solo un diagnóstico de aceptación NO_FAIL; no reemplaza el estado del motor.
    aceptable_otros = "FAIL" not in otros
    return {
        "combinaciones": reconstrucciones,
        "combo_anterior": anterior, "combo_actual": actual,
        "Vu_anterior_kN": anterior_vu, "Vu_actual_kN": vu, "phi_Vc_kN": phi_vc,
        "ratio_anterior": anterior_vu / phi_vc, "ratio_actual": vu / phi_vc,
        "estado_actual_motor": resultado.overall_status.value,
        "otros_estados": otros,
        "aceptacion_anterior_diagnostica": aceptable_otros and anterior_vu <= phi_vc,
        "aceptacion_actual": not resultado.overall_status.discards,
    }


def main() -> None:
    raiz = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(raiz))
    from engine.codes.peru.e060_concrete import E060ConcreteCode
    from engine.foundation.combined_solver import solve_combined_footing
    from engine.optimization.combined_generator import build_layout
    from engine.soil.contact_pressure import KernCheckModel
    from tests.freeze.cases import COMBINED_CASES
    from tests.test_combined_shear_concrete_only_cv import BARRIDOS, _resultados, _specs
    from tests.test_validacion_aragon_3_5_combinada import _geometria, _peticion
    from api import mapping, schemas
    from engine.domain.column import Column
    from engine.optimization.combined_generator import ColumnSpec
    from tests.freeze.snapshot import snapshot_candidate

    # La evidencia compara con el commit inicial incluso después del freeze C1.
    origen = "b39b320483903fe64b97ed0fee5ed6818dd97df3"
    baseline = json.loads(subprocess.run(
        ["git", "show", f"{origen}:tests/freeze/baseline.json"], cwd=raiz,
        capture_output=True, check=True).stdout.decode("utf-8"))
    salida = {"nota": "Diagnóstico C1; no es resultado de diseño ni baseline.", "freeze": {},
              "baseline_comparado_commit": origen,
              "hashes_checkout_al_ejecutar": {
                         nombre: hashlib.sha256((raiz / "tests/freeze" / nombre).read_bytes()).hexdigest()
                         for nombre in ("baseline.json", "baseline_connected.json",
                                        "reference_pre_5a_non_beam.json")}}
    for caso in COMBINED_CASES:
        resultado = solve_combined_footing(
            caso.layout, caso.h_m, soil=caso.soil, concrete=caso.concrete,
            steel=caso.steel, code=E060ConcreteCode(), contact_model=KernCheckModel(),
            top_cover=caso.top_cover)
        salida["freeze"][caso.name] = comparar(caso.layout, resultado)
        obtenido = snapshot_candidate(resultado)
        esperado = baseline[caso.name]
        salida["freeze"][caso.name]["snapshot_diff"] = {
            seccion: {clave: {"anterior": esperado[seccion].get(clave),
                             "actual": obtenido[seccion].get(clave)}
                      for clave in sorted(set(esperado[seccion]) | set(obtenido[seccion]))
                      if esperado[seccion].get(clave) != obtenido[seccion].get(clave)}
            for seccion in ("numeros", "estados", "referencias")
        }
        assert obtenido["trazas_en_fallo"] == esperado["trazas_en_fallo"]
        assert obtenido["n_descartes"] == esperado["n_descartes"]

    salida["barridos"] = {}
    filas_csv = []
    for nombre, (parametros, _) in BARRIDOS.items():
        filas, fallos_antes, fallos_ahora = [], 0, 0
        primeros_antes, primeros_ahora = {}, {}
        for (largo, ancho, h), resultado in _resultados(*parametros):
            comp = comparar(build_layout(_specs(), largo, ancho, 0.25), resultado)
            fallos_antes += comp["ratio_anterior"] > 1
            fallos_ahora += comp["ratio_actual"] > 1
            planta = f"{largo:g}x{ancho:g}"
            if comp["aceptacion_anterior_diagnostica"]:
                primeros_antes.setdefault(planta, h)
            if comp["aceptacion_actual"]:
                primeros_ahora.setdefault(planta, h)
            filas.append({"L_m": largo, "B_m": ancho, "h_m": h,
                          **{k: v for k, v in comp.items()
                             if k not in ("combinaciones", "otros_estados")}})
        filas_csv.extend({"barrido": nombre, **fila} for fila in filas)
        salida["barridos"][nombre] = {
            "geometrias_evaluadas_sin_parada": len(filas),
            "cortante_fail_anterior": fallos_antes, "cortante_fail_actual": fallos_ahora,
            "primer_h_por_planta_anterior": primeros_antes,
            "primer_h_por_planta_actual": primeros_ahora,
            "cambios_de_aceptacion": [f for f in filas if
                f["aceptacion_anterior_diagnostica"] != f["aceptacion_actual"]],
        }

    req = schemas.CombinedDesignRequest(**_peticion((7.2, 7.2), (4.2, 4.2), (0.75, 0.75)))
    specs = [ColumnSpec(
        label=c.label, column=Column(shape="cuadrada", bx_m=.5, by_m=.5),
        distance_from_first_m=c.distance_from_first_m, loads=mapping.build_loads(
            c.combinations, req.units, c.load_cases, req.combination_definitions))
        for c in req.columns]
    salida["aragon_7_2x4_2x0_75"] = comparar(
        build_layout(specs, 7.2, 4.2, .25), _geometria(7.2, 4.2, .75))
    destino = Path(__file__).with_name("c1_resultados.json")
    destino.write_text(json.dumps(salida, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with destino.with_name("c1_barridos.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(filas_csv[0]))
        writer.writeheader()
        writer.writerows(filas_csv)
    resumen = {k: {n: v for n, v in valores.items() if n not in ("combinaciones", "otros_estados")}
               for k, valores in salida["freeze"].items()}
    print(json.dumps({"freeze": resumen, "barridos": {
        k: {n: v for n, v in valores.items() if n != "filas"}
        for k, valores in salida["barridos"].items()},
        "aragon": {n: v for n, v in salida["aragon_7_2x4_2x0_75"].items()
                   if n not in ("combinaciones", "otros_estados")}}, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
