"""Acciones explícitas del proyectista en la pantalla de planta; reutilizan la derivación C2."""

import copy
from datetime import datetime, timezone

from planta import modelo, unidades


def registrar(datos: dict, accion: str, resumen: str, justificacion: str = "") -> dict:
    """Registro local de una acción explícita, sin inferir aceptación de ingeniería."""
    salida = copy.deepcopy(datos)
    ahora = datetime.now(timezone.utc).isoformat()
    salida.setdefault("registro", []).append({
        "id": f"manual-{ahora}-{accion}", "fecha": ahora, "autor": "proyectista",
        "accion": accion, "resumen": resumen, "justificacion": justificacion,
        "respuesta": "aceptada", "respondida_en": ahora,
    })
    return modelo.guardar(modelo.abrir(salida))


def grupo(datos: dict, accion: str, id_: str, tipologia=None, miembros=None, peticion=None,
          alternativa=None, regla=None, motivo="") -> dict:
    proyecto = modelo.abrir(unidades.regenerar_peticiones(datos))
    salida = modelo.guardar(proyecto)
    grupos = salida.setdefault("grupos", [])
    actual = next((g for g in grupos if g["id"] == id_), None)
    ahora = datetime.now(timezone.utc).isoformat()
    if accion == "crear":
        if actual is not None:
            raise ValueError(f"El grupo {id_} ya existe.")
        grupos.append({"id": id_, "tipologia": tipologia, "miembros": miembros,
                       "propuesta": {"origen": "regla" if regla else "proyectista", "regla": regla,
                                     "justificacion": motivo, "propuesto_en": ahora},
                       "aprobacion": {"estado": "pendiente"}, "peticion": copy.deepcopy(peticion or {})})
    else:
        if actual is None:
            raise ValueError(f"El grupo {id_} no existe.")
        if accion == "aprobar":
            actual["aprobacion"] = {"estado": "aprobado", "decidido_en": ahora}
        elif accion == "retirar":
            actual["aprobacion"] = {"estado": "rechazado", "decidido_en": ahora}
        elif accion == "eliminar":
            grupos.remove(actual)
        elif accion == "editar":
            actual["peticion"] = copy.deepcopy(peticion or {})
            actual["aprobacion"] = {"estado": "pendiente"}
            actual["alternativa_elegida"] = None
        elif accion == "elegir":
            if not alternativa:
                raise ValueError("Falta el identificador de alternativa.")
            # Se verifica al volver a diseñar; nunca se confunde selección con conformidad.
            actual["alternativa_elegida"] = alternativa
        else:
            raise ValueError("Acción de grupo desconocida.")
    salida.setdefault("registro", []).append({
        "id": f"manual-{ahora}-{id_}", "fecha": ahora, "autor": "proyectista", "accion": accion,
        "resumen": f"{accion}: {id_}", "respuesta": "aceptada", "respondida_en": ahora,
    })
    return unidades.regenerar_peticiones(salida)
