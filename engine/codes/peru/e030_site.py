"""E.030 (2026) — parámetros de sitio: factor de zona Z, perfil de suelo, factor S y períodos.

FUENTE
======
`docs/normativa/fuentes/E.030 Diseño sismorresistente (2026).pdf`, contrastado el 2026-10-27
con dos extractores independientes (`docs/normativa/texto/` y `pdftotext -layout`), págs. 9 y
13 (`docs/fase1_decisiones_interfaz_cima.md`, DI-6):
- Tabla Nº 1, factores de zona «Z» (art. 11.1);
- Tabla N° 3, clasificación de los perfiles de suelo (art. 14.7), aquí solo por V̄s30;
- Tabla N° 4, factor de suelo «S»;
- Tabla N° 5, períodos «TP» y «TL»;
- nota (*) de las tablas 4 y 5, para los intervalos de S2 y S3.

PARA QUÉ SIRVE AQUÍ
===================
**Solo informa** (DI-6, decidido por el proyectista):
- Las fuerzas sísmicas llegan del análisis de la estructura, donde ya intervienen Z, S, TP y
  TL. La cimentación no los vuelve a usar.
- Ninguna verificación de zapata lee este módulo.
- Zona y perfil sí entran en E.030 art. 65.1, que se evalúa con
  `engine.beam.connecting_beam.SeismicContext.triggers_e030_65_1`: una sola implementación.

INTERPRETACIÓN DECLARADA DE LA NOTA (*)
=======================================
La nota manda interpolar «linealmente entre los extremos del intervalo en función de las
velocidades de ondas de corte», sin decir qué extremo corresponde a qué velocidad. Aquí:
- el PRIMER valor impreso del intervalo corresponde al límite RÍGIDO del perfil, es decir, a
  la V̄s mayor;
- el SEGUNDO, al límite BLANDO.

Es interpretación, y la sostienen tres hechos de las mismas tablas:
1. Los intervalos empalman sin salto en los bordes de los perfiles. El S de S1 (1,00) es el
   primer valor de S2; el último de S2 es el primero de S3, en cada zona; y lo mismo en TP
   (0,4 · 0,4–0,6 · 0,6–0,9) y en TL (2,5 · 2,5–2,0 · 2,0–1,6).
2. Sin V̄s, la nota manda tomar el mayor S y TP = 0,6 s, TL = 2,0 s (S2) o TP = 0,9 s,
   TL = 1,60 s (S3). Son exactamente los segundos valores: el lado conservador, el blando.
3. Físicamente, a menor velocidad de ondas de corte el suelo amplifica más.

No se aplica E.030 art. 14.8 (período predominante Ts en la Zona 4): exige un ensayo H/V que
el programa no recibe.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

Perfil = Literal["S0", "S1", "S2", "S3", "S4"]
PERFILES: tuple[Perfil, ...] = ("S0", "S1", "S2", "S3", "S4")
ZONAS = (1, 2, 3, 4)

FUENTE = "E.030 (2026)"

# Tabla Nº 2 — nombres de los perfiles, literales. S5 no figura en las Tablas N° 3 a N° 5: la
# norma lo excluye de la clasificación y prohíbe construir sobre él salvo estudio de sitio.
NOMBRE_PERFIL: dict[str, str] = {
    "S0": "Roca",
    "S1": "Suelos muy rígidos",
    "S2": "Suelos rígidos",
    "S3": "Suelos intermedios",
    "S4": "Suelos blandos",
    "S5": "Suelos excepcionales",
}
TEXTO_S5 = (
    "«Se prohíbe las construcciones apoyadas sobre estos perfiles, salvo que, se efectúe un "
    "estudio específico para el sitio» (E.030 (2026), Tabla Nº 2). El programa no da "
    "parámetros para S5."
)

# Tabla Nº 1 — factores de zona «Z».
FACTOR_Z: dict[int, float] = {4: 0.45, 3: 0.35, 2: 0.25, 1: 0.10}

# Tabla N° 3 — V̄s30 de cada perfil, en m/s: (mínimo incluido, máximo excluido).
VS30_M_S: dict[str, tuple[float | None, float | None]] = {
    "S0": (800.0, None),
    "S1": (550.0, 800.0),
    "S2": (350.0, 550.0),
    "S3": (200.0, 350.0),
    "S4": (None, 200.0),
}

# Tabla N° 4 — factor «S». Un intervalo es (valor del límite rígido, valor del límite blando).
# None = «Requiere un análisis de respuesta de sitio» (Z4, S4).
FACTOR_S: dict[int, dict[str, float | tuple[float, float] | None]] = {
    4: {"S0": 0.80, "S1": 1.00, "S2": (1.00, 1.10), "S3": (1.10, 1.20), "S4": None},
    3: {"S0": 0.80, "S1": 1.00, "S2": (1.00, 1.15), "S3": (1.15, 1.20), "S4": 1.30},
    2: {"S0": 0.80, "S1": 1.00, "S2": (1.00, 1.30), "S3": (1.30, 1.40), "S4": 1.70},
    1: {"S0": 0.80, "S1": 1.00, "S2": (1.00, 1.30), "S3": (1.30, 1.60), "S4": 2.40},
}
TEXTO_S_SIN_VALOR = "Requiere un análisis de respuesta de sitio"

# Tabla N° 5 — períodos en s, con la misma convención de intervalos.
PERIODO_TP: dict[str, float | tuple[float, float]] = {
    "S0": 0.3, "S1": 0.4, "S2": (0.4, 0.6), "S3": (0.6, 0.9), "S4": 1.2,
}
PERIODO_TL: dict[str, float | tuple[float, float]] = {
    "S0": 3.0, "S1": 2.5, "S2": (2.5, 2.0), "S3": (2.0, 1.6), "S4": 1.6,
}


class VsFueraDelPerfil(ValueError):
    """La V̄s30 declarada no cae en el intervalo del perfil elegido (Tabla N° 3)."""


@dataclass(frozen=True)
class ParametrosSitio:
    zona: int
    perfil: Perfil
    Z: float
    S: float | None
    TP_s: float
    TL_s: float
    vs30_m_s: float | None
    # «tabla» (valor único), «interpolado» (con V̄s) o «sin_vs» (el valor que fija la nota).
    origen: Literal["tabla", "interpolado", "sin_vs"]
    nota: str
    referencias: tuple[str, ...]


def _valor(celda: float | tuple[float, float], fraccion_blanda: float | None) -> tuple[float, bool]:
    """Valor de una celda. Para un intervalo: con fracción, la interpolación; sin ella, el
    límite blando (el que fija la nota (*) cuando no hay V̄s). Devuelve (valor, es_intervalo)."""
    if not isinstance(celda, tuple):
        return celda, False
    rigido, blando = celda
    if fraccion_blanda is None:
        return blando, True
    return rigido + fraccion_blanda * (blando - rigido), True


def parametros_sitio(zona: int, perfil: str, vs30_m_s: float | None = None) -> ParametrosSitio:
    """Z, S, TP y TL de E.030 (2026) para una zona y un perfil. Solo informa (DI-6).

    Con `vs30_m_s` se interpolan los intervalos de S2 y S3; debe caer dentro del intervalo del
    perfil según la Tabla N° 3, o se rechaza: el programa no reclasifica el suelo."""
    if zona not in FACTOR_Z:
        raise ValueError(f"Zona sísmica {zona!r}: E.030 define las zonas 1 a 4 (Tabla Nº 1).")
    if perfil == "S5":
        raise ValueError(TEXTO_S5)
    if perfil not in VS30_M_S:
        raise ValueError(f"Perfil {perfil!r}: E.030 define S0, S1, S2, S3 y S4 (Tabla N° 3).")

    lo, hi = VS30_M_S[perfil]
    fraccion: float | None = None
    if vs30_m_s is not None:
        if vs30_m_s <= 0 or (lo is not None and vs30_m_s < lo) or (hi is not None and vs30_m_s >= hi):
            rango = (f"≥ {lo:.0f}" if lo is not None else "") + (" y " if lo is not None and hi is not None else "") \
                + (f"< {hi:.0f}" if hi is not None else "")
            raise VsFueraDelPerfil(
                f"V̄s30 = {vs30_m_s:g} m/s no corresponde al perfil {perfil}, que la Tabla N° 3 "
                f"define con V̄s30 {rango} m/s."
            )
        if lo is not None and hi is not None:
            fraccion = (hi - vs30_m_s) / (hi - lo)

    S, s_int = (None, False) if FACTOR_S[zona][perfil] is None else _valor(FACTOR_S[zona][perfil], fraccion)
    TP, tp_int = _valor(PERIODO_TP[perfil], fraccion)
    TL, _ = _valor(PERIODO_TL[perfil], fraccion)
    con_intervalo = s_int or tp_int

    refs = ["E.030 (2026) Tabla Nº 1", "E.030 (2026) Tabla N° 4", "E.030 (2026) Tabla N° 5"]
    if not con_intervalo:
        origen, nota = "tabla", "Valores únicos de las tablas."
    elif fraccion is not None:
        origen = "interpolado"
        nota = (
            f"Interpolado linealmente con V̄s30 = {vs30_m_s:g} m/s entre los extremos del intervalo "
            f"del perfil {perfil} ({lo:.0f}–{hi:.0f} m/s), nota (*) de las Tablas N° 4 y N° 5. "
            "Se toma el primer valor impreso en el límite rígido y el segundo en el blando: es "
            "interpretación del programa, coherente con el empalme de los intervalos entre "
            "perfiles."
        )
        refs.append("E.030 (2026) Tabla N° 3")
    else:
        origen = "sin_vs"
        nota = (
            "Sin V̄s30: el mayor valor del intervalo para S y los períodos que fija la nota (*) de "
            "las Tablas N° 4 y N° 5."
        )
    if S is None:
        nota += f" Factor S: «{TEXTO_S_SIN_VALOR}» (Tabla N° 4, Z4 · S4)."
    nota += " Solo informa: la cimentación no usa estos valores (DI-6)."

    return ParametrosSitio(
        zona=zona, perfil=perfil, Z=FACTOR_Z[zona], S=S, TP_s=TP, TL_s=TL, vs30_m_s=vs30_m_s,
        origen=origen, nota=nota, referencias=tuple(refs),
    )


def tablas() -> dict:
    """Las tablas tal como las imprime la norma, para mostrarlas sin calcular nada."""
    return {
        "fuente": FUENTE,
        "nombre_perfil": dict(NOMBRE_PERFIL),
        "texto_S5": TEXTO_S5,
        "factor_Z": {str(z): v for z, v in FACTOR_Z.items()},
        "vs30_m_s": {p: list(r) for p, r in VS30_M_S.items()},
        "factor_S": {str(z): {p: (list(c) if isinstance(c, tuple) else c) for p, c in fila.items()}
                     for z, fila in FACTOR_S.items()},
        "TP_s": {p: (list(c) if isinstance(c, tuple) else c) for p, c in PERIODO_TP.items()},
        "TL_s": {p: (list(c) if isinstance(c, tuple) else c) for p, c in PERIODO_TL.items()},
        "texto_S_sin_valor": TEXTO_S_SIN_VALOR,
        "convencion_intervalos": "[valor en el límite rígido, valor en el límite blando] (interpretación declarada)",
    }
