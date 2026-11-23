"""M9 (decisiones del proyectista, 2026-11-23): importar una tabla de cargas por columna al proyecto.

Para cargar un proyecto externo (un expediente, una memoria) sin escribir las cargas elemento por elemento. No
calcula: lee la tabla, la valida y devuelve las cargas por tipo CM, CV, SX y SY de cada elemento, para que la
pantalla las muestre antes de reemplazar las del proyecto.

Decisiones:
- se importa en el PROYECTO, por id de elemento;
- los momentos van en la CONVENCIÓN DEL PROGRAMA: el componente x es el momento que desplaza la carga a lo largo
  de X (ex = Mx/P, E.050 art. 28.1; `docs/convenciones_ejes.md`), no el momento alrededor del eje X. No se
  introduce ninguna conversión de signos: el proyectista adapta la tabla;
- el sismo va POR DIRECCIÓN y a nivel de RESISTENCIA, como SX y SY del proyecto (DI-9). Quien importa lo confirma;
  un sismo de servicio no se convierte (no se inventa el factor).

Formato: primera fila con los nombres de las columnas, separadas por tabulador (lo que se copia de Excel), punto y
coma o coma. Los números en las unidades del proyecto; con tabulador o punto y coma se admite la coma decimal.

Columnas: `id` (o `elemento`, `columna`), y `<magnitud><caso>[<componente>]`:
- magnitud P (axial), M (momento) o H (cortante en la base);
- caso D (CM), L (CV), SX o SY;
- componente x o y. La exige M y H de D y L; en el sismo, sin componente se entiende la de su dirección
  (MSx = momento del sismo X a lo largo de X).
Ejemplos: `PD PL PSx PSy MDx MDy MLx MLy MSx MSy`, o con los cruzados `MSXy`, `MSYx`.

PD y PL son obligatorias. Una columna que la tabla no trae vale cero, y la vista previa lo dice; una celda vacía en
una columna que sí trae es un error, porque no se sabe si es cero o falta.
"""
from __future__ import annotations

import re

CASOS = {"D": "CM", "L": "CV", "SX": "SX", "SY": "SY"}
_PATRON = re.compile(r"^(P|M|H)(D|L|SX|SY)(X|Y)?$")
_ALIAS_ID = {"ID", "ELEMENTO", "COLUMNA", "ELEMENT"}
_CAMPO = {("P", None): "P_kN", ("M", "X"): "Mx_kNm", ("M", "Y"): "My_kNm", ("H", "X"): "Hx_kN", ("H", "Y"): "Hy_kN"}
SISMO_NO_CONFIRMADO = (
    "La tabla trae sismo: confirme que está a nivel de RESISTENCIA, como SX y SY del proyecto (DI-9). Un sismo de "
    "servicio no se convierte."
)
CONVENCION = (
    "Momentos en la convención del programa: el componente x desplaza la carga a lo largo de X (ex = Mx/P, E.050 "
    "art. 28.1), no es el momento alrededor del eje X."
)


class TablaInvalida(ValueError):
    """La tabla no se puede leer sin suponer algo: se rechaza entera y se dice dónde."""


def _separador(cabecera: str) -> str:
    if "\t" in cabecera:
        return "\t"
    if ";" in cabecera:
        return ";"
    return ","


def _columna(nombre: str) -> tuple[str, str, str | None] | str:
    limpio = re.sub(r"[\s_()\[\]]", "", nombre).upper()
    if limpio in _ALIAS_ID:
        return "id"
    m = _PATRON.match(limpio)
    if m is None:
        raise TablaInvalida(
            f"Columna «{nombre}» no reconocida. Use id y P, M o H seguido del caso D, L, SX o SY y, para los "
            f"momentos y cortantes, de la componente x o y (por ejemplo PD, MDx, PSx, MSy)."
        )
    magnitud, caso, componente = m.groups()
    if magnitud == "P" and componente is not None:
        raise TablaInvalida(f"Columna «{nombre}»: la carga axial no lleva componente x ni y.")
    if magnitud in ("M", "H") and componente is None:
        if caso in ("D", "L"):
            raise TablaInvalida(
                f"Columna «{nombre}»: diga la componente (x o y). El componente x es el momento que desplaza la "
                f"carga a lo largo de X."
            )
        componente = caso[1]                 # sismo sin componente: la de su dirección
    return magnitud, caso, componente


def _numero(texto: str, sep: str, fila: int, nombre: str) -> float:
    t = texto.strip()
    if t == "":
        raise TablaInvalida(f"Fila {fila}, columna «{nombre}»: celda vacía. Escriba 0 si la carga es nula.")
    if sep != "," and "," in t and "." not in t:
        t = t.replace(",", ".")
    try:
        return float(t)
    except ValueError:
        raise TablaInvalida(f"Fila {fila}, columna «{nombre}»: «{texto.strip()}» no es un número.") from None


def leer(texto: str, ids_del_proyecto: list[str], sismo_resistencia_confirmado: bool) -> dict:
    """Las cargas por tipo de cada elemento de la tabla, y los avisos de la vista previa."""
    lineas = [l for l in texto.replace("\r\n", "\n").replace("\r", "\n").split("\n") if l.strip()]
    if len(lineas) < 2:
        raise TablaInvalida("La tabla necesita una fila de nombres de columna y al menos una fila de datos.")
    sep = _separador(lineas[0])
    nombres = [n.strip() for n in lineas[0].split(sep)]
    columnas = [_columna(n) for n in nombres]
    if columnas.count("id") != 1:
        raise TablaInvalida("La tabla necesita una columna id (o elemento, columna) y solo una.")
    claves = [c for c in columnas if c != "id"]
    vistas = {}
    for c, n in zip(columnas, nombres):
        if c == "id":
            continue
        clave = (c[0], c[1], None if c[0] == "P" else c[2])
        if clave in vistas:
            raise TablaInvalida(f"Las columnas «{vistas[clave]}» y «{n}» dicen lo mismo.")
        vistas[clave] = n
    for obligatoria in (("P", "D", None), ("P", "L", None)):
        if obligatoria not in vistas:
            raise TablaInvalida(f"Falta la columna P{obligatoria[1]}: la carga axial {CASOS[obligatoria[1]]} es obligatoria.")
    sismicas = sorted({c[1] for c in claves if c[1] in ("SX", "SY")})
    if sismicas and not sismo_resistencia_confirmado:
        raise TablaInvalida(SISMO_NO_CONFIRMADO)

    casos_presentes = ["CM", "CV"] + [CASOS[s] for s in sismicas]
    posibles = {(mag, caso, comp) for caso in ("D", "L", *sismicas)
                for mag, comp in (("P", None), ("M", "X"), ("M", "Y"), ("H", "X"), ("H", "Y"))}
    ausentes = sorted(f"{m}{c}{'' if k is None else k.lower()}" for m, c, k in posibles - set(vistas))

    conocidos = set(ids_del_proyecto)
    filas, desconocidos = {}, []
    for n_fila, linea in enumerate(lineas[1:], start=2):
        celdas = linea.split(sep)
        if len(celdas) != len(columnas):
            raise TablaInvalida(f"Fila {n_fila}: tiene {len(celdas)} celdas y la cabecera {len(columnas)}.")
        id_ = celdas[columnas.index("id")].strip()
        if not id_:
            raise TablaInvalida(f"Fila {n_fila}: sin id de elemento.")
        if id_ in filas:
            raise TablaInvalida(f"El elemento {id_} aparece dos veces.")
        cargas = {tipo: {"tipo": tipo, "P_kN": 0.0, "Mx_kNm": 0.0, "My_kNm": 0.0, "Hx_kN": 0.0, "Hy_kN": 0.0,
                         "origen": "manual"} for tipo in casos_presentes}
        for c, nombre, celda in zip(columnas, nombres, celdas):
            if c == "id":
                continue
            magnitud, caso, componente = c
            campo = _CAMPO[(magnitud, None if magnitud == "P" else componente)]
            cargas[CASOS[caso]][campo] = _numero(celda, sep, n_fila, nombre)
        if id_ not in conocidos:
            desconocidos.append(id_)
            continue
        filas[id_] = [cargas[t] for t in casos_presentes]
    if not filas:
        raise TablaInvalida("Ningún id de la tabla es un elemento del proyecto.")
    avisos = [CONVENCION, "Al aplicar, las cargas de cada elemento de la tabla se REEMPLAZAN por las de la tabla ("
              + ", ".join(casos_presentes) + "); las que no trae la tabla se quitan."]
    if sismicas:
        avisos.append(f"Sismo {', '.join(CASOS[s] for s in sismicas)} a nivel de resistencia, confirmado al importar.")
    if ausentes:
        avisos.append("Columnas que la tabla no trae, tomadas como cero: " + ", ".join(ausentes) + ".")
    if desconocidos:
        avisos.append("Ids que no son elementos del proyecto, no se importan: " + ", ".join(desconocidos) + ".")
    sin_fila = [i for i in ids_del_proyecto if i not in filas]
    if sin_fila:
        avisos.append("Elementos del proyecto sin fila en la tabla, conservan sus cargas: " + ", ".join(sin_fila) + ".")
    return {"elementos": [{"id": i, "cargas": c} for i, c in filas.items()], "casos": casos_presentes,
            "columnas_ausentes": ausentes, "ids_desconocidos": desconocidos, "sin_fila": sin_fila, "avisos": avisos}
