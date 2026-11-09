"""De la reacción de ETABS a la carga sobre la zapata, en la convención del motor (DI-10).

UNA SOLA IMPLEMENTACIÓN. Nadie más convierte signos ni ejes de ETABS.

DERIVACIÓN (para el modelo de prueba que la CONFIRMA, ver `etabs/prueba_signos.py`)
    ETABS entrega la reacción del apoyo SOBRE LA ESTRUCTURA, en ejes globales:
    F1, F2, F3 (fuerzas en X, Y, Z) y M1, M2, M3 (momentos alrededor de X, Y, Z), con Z hacia
    arriba. La acción de la estructura sobre la zapata es la reacción cambiada de signo:

        F_zapata = −(F1, F2, F3)        M_zapata = −(M1, M2, M3)

    El motor usa E.050 art. 28.1 (`docs/convenciones_ejes.md`):
        P  : compresión positiva, hacia abajo        → P  = −F_zapata,z = +F3
        Hx : fuerza horizontal en +X sobre la zapata → Hx = F_zapata,x  = −F1
        Hy : ídem en +Y                              → Hy = F_zapata,y  = −F2
        Mx : momento que desplaza la resultante a lo largo de +X (ex = Mx/P).

    Una carga P hacia abajo aplicada en (e, 0, 0) produce sobre la zapata el momento
    r × F = (e, 0, 0) × (0, 0, −P) = (0, +e·P, 0): alrededor de +Y y POSITIVO. Su
    excentricidad es +e, de modo que Mx = +M_zapata,Y = −M2.
    La misma carga en (0, e, 0): (0, e, 0) × (0, 0, −P) = (−e·P, 0, 0), alrededor de +X y
    NEGATIVO, con excentricidad +e: My = −M_zapata,X = +M1.

    Resultado:   P = F3    Mx = −M2    My = +M1    Hx = −F1    Hy = −F2
    M3 (torsión alrededor de Z) no entra en el motor: se informa y no se usa.

    Esto es una DERIVACIÓN, no una confirmación. La lectura queda deshabilitada mientras el
    modelo de respuesta conocida, analizado en la MISMA versión de ETABS, no dé estos signos
    (`confirmada`). Así lo exige la DI-10.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

CONFIRMACIONES = Path(__file__).resolve().parent / "confirmaciones"


@dataclass(frozen=True)
class Reaccion:
    """Reacción de un apoyo en ejes globales de ETABS, en kN y kN·m."""

    F1: float
    F2: float
    F3: float
    M1: float
    M2: float
    M3: float


@dataclass(frozen=True)
class CargaZapata:
    """Carga sobre la zapata en la convención del motor (E.050 art. 28.1), kN y kN·m."""

    P_kN: float
    Mx_kNm: float
    My_kNm: float
    Hx_kN: float
    Hy_kN: float
    torsion_kNm: float | None   # M3 informativo; None si la fuente no lo exporta. No se sustituye por cero.


def reaccion_a_carga(r: Reaccion) -> CargaZapata:
    return CargaZapata(P_kN=r.F3, Mx_kNm=-r.M2, My_kNm=r.M1, Hx_kN=-r.F1, Hy_kN=-r.F2, torsion_kNm=-r.M3)


# ------------------------------------------------------------------ confirmación


@dataclass(frozen=True)
class CasoConocido:
    """Un patrón del modelo de prueba y la carga que la estática dice que recibe la zapata."""

    patron: str
    descripcion: str
    esperado: CargaZapata


# Columna empotrada de 3,00 m en (5; 7), con dos brazos en su cabeza: uno de 0,50 m hacia +X y
# otro de 0,30 m hacia +Y. Los valores esperados son estática a mano, sin ETABS.
CASOS_CONOCIDOS: tuple[CasoConocido, ...] = (
    CasoConocido("PEX", "100 kN hacia abajo en la punta del brazo +X (e = 0,50 m)",
                 CargaZapata(P_kN=100.0, Mx_kNm=50.0, My_kNm=0.0, Hx_kN=0.0, Hy_kN=0.0, torsion_kNm=0.0)),
    CasoConocido("PEY", "80 kN hacia abajo en la punta del brazo +Y (e = 0,30 m)",
                 CargaZapata(P_kN=80.0, Mx_kNm=0.0, My_kNm=24.0, Hx_kN=0.0, Hy_kN=0.0, torsion_kNm=0.0)),
    CasoConocido("PHX", "10 kN en +X en la cabeza de la columna (h = 3,00 m): la resultante se va a +X",
                 CargaZapata(P_kN=0.0, Mx_kNm=30.0, My_kNm=0.0, Hx_kN=10.0, Hy_kN=0.0, torsion_kNm=0.0)),
    CasoConocido("PHY", "10 kN en +Y en la cabeza de la columna (h = 3,00 m): la resultante se va a +Y",
                 CargaZapata(P_kN=0.0, Mx_kNm=0.0, My_kNm=30.0, Hx_kN=0.0, Hy_kN=10.0, torsion_kNm=0.0)),
)

TOLERANCIA_CONFIRMACION = 1e-6   # relativa a la mayor carga del caso; ruido del solver


def comprobar(reacciones: dict[str, Reaccion]) -> list[str]:
    """Diferencias entre la conversión aplicada a las reacciones de ETABS y la estática."""
    errores = []
    for caso in CASOS_CONOCIDOS:
        if caso.patron not in reacciones:
            errores.append(f"Falta el patrón {caso.patron}.")
            continue
        obtenido = reaccion_a_carga(reacciones[caso.patron])
        escala = max(abs(v) for v in vars(caso.esperado).values()) or 1.0
        for campo, esperado in vars(caso.esperado).items():
            valor = getattr(obtenido, campo)
            if abs(valor - esperado) > TOLERANCIA_CONFIRMACION * escala:
                errores.append(f"{caso.patron}.{campo}: ETABS convertido da {valor:.6g}, la estática {esperado:.6g}.")
    return errores


def confirmada(version: str) -> tuple[bool, str]:
    """¿Está confirmada la conversión para esta versión de ETABS? (DI-10)."""
    archivo = CONFIRMACIONES / f"etabs{version}.json"
    if not archivo.exists():
        return False, f"No hay modelo de prueba analizado en ETABS {version}: la lectura no se habilita."
    datos = json.loads(archivo.read_text(encoding="utf-8"))
    reacciones = {k: Reaccion(**v) for k, v in datos["reacciones"].items()}
    errores = comprobar(reacciones)
    if errores:
        return False, "La conversión NO coincide con el modelo de prueba: " + " ".join(errores)
    return True, (f"Confirmada con el modelo de respuesta conocida analizado en ETABS {datos['version_etabs']} "
                  f"el {datos['fecha']}.")
