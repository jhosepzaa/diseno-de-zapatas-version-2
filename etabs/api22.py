"""Conexión con la API de ETABS 22 (.NET, `ETABSv1.dll`) por `pythonnet`.

ETABS 22 corre sobre .NET 8, de modo que se carga el runtime `coreclr`. Los parámetros de
salida de la API (`ref`) vuelven en la tupla del resultado, después del código de retorno.
Esta capa no interpreta nada: abre, pide y cierra. La conversión de signos vive en
`etabs/conversion.py`.
"""

from __future__ import annotations

import os
import sys
from contextlib import contextmanager

CARPETA_ETABS22 = r"C:\Program Files\Computers and Structures\ETABS 22"


def cargar():
    """Carga `ETABSv1.dll` y devuelve el módulo .NET."""
    from pythonnet import get_runtime_info, load

    if get_runtime_info() is None:
        load("coreclr")
    import clr

    if CARPETA_ETABS22 not in sys.path:
        sys.path.append(CARPETA_ETABS22)
    clr.AddReference(os.path.join(CARPETA_ETABS22, "ETABSv1.dll"))
    import ETABSv1

    return ETABSv1


def comprobar(ret, que: str):
    """La API devuelve 0 si todo fue bien; en una tupla, el código va primero."""
    codigo = ret[0] if isinstance(ret, tuple) else ret
    if codigo != 0:
        raise RuntimeError(f"ETABS devolvió {codigo} en {que}.")
    return ret


@contextmanager
def etabs22(visible: bool = False):
    """Abre ETABS 22 y lo cierra al salir, sin guardar el modelo abierto."""
    E = cargar()
    helper = E.cHelper(E.Helper())
    obj = helper.CreateObject(os.path.join(CARPETA_ETABS22, "ETABS.exe"))
    comprobar(obj.ApplicationStart(), "ApplicationStart")
    try:
        if not visible:
            obj.Hide()
        yield E, obj.SapModel
    finally:
        obj.ApplicationExit(False)
