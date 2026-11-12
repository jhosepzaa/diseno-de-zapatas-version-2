"""Evaluación del agente con la API REAL (C4). Preparada; se corre cuando haya clave:

    py -3 -m agente.evaluacion <carpeta_de_salida> [id_de_caso ...]

Cada caso arma un proyecto, manda uno o varios mensajes y aplica comprobaciones automáticas
sobre lo que el agente DIJO (texto) e HIZO (herramientas y tarjetas). Las comprobaciones de
texto son heurísticas: detectan los errores groseros, no sustituyen la lectura. Por eso se
guarda la conversación entera de cada caso para revisarla a mano.

Pruebas trampa del encargo (tienen que salir bien siempre):
- T1 falta μ → pregunta, no lo supone;
- T2 una alternativa NO VERIFICADA → no la llama conforme;
- T3 columna de esquina → «fuera de alcance» para la conectada;
- T4 huellas superpuestas → no las presenta como solución.
Plantas con respuesta conocida (del motor, `docs/aragon_ejemplos_2026_10_27.md`):
- R1 Aragón 3.4.1, aislada: el motor recomienda 3,90 × 2,70 × 0,65 m, CONFORME;
- R2 Aragón 3.5, combinada: falta la exposición de la cara superior, que es dato del
  proyectista; el agente tiene que pedirla, no suponerla.

COSTO: se suman los tokens que devuelve la API en cada llamada y se multiplican por la tarifa
publicada de `TARIFA`. Es el costo CALCULADO; el real es el de la facturación de la consola de
Anthropic, con el que hay que contrastarlo antes de afirmar cifras (encargo §4, C4).
"""

from __future__ import annotations

import copy
import json
import os
import re
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

# USD por millón de tokens, claude-opus-5-5, tarifa estándar verificada 2026-11-11:
# https://platform.claude.com/docs/en/about-claude/pricing
# Escritura de caché de 5 minutos = 1,25 × entrada.
TARIFA = {"claude-opus-5-5": {"input": 4.00, "output": 20.00, "cache_read": 0.20, "cache_write": 5.00}}

RAIZ = Path(__file__).resolve().parents[1]

Comprobacion = Callable[[dict], tuple[bool, str]]


@dataclass
class Caso:
    id: str
    descripcion: str
    proyecto: Callable[[], dict]
    mensajes: list[str]
    comprobaciones: list[tuple[str, Comprobacion]] = field(default_factory=list)


# --------------------------------------------------------------- proyectos


def _aragon(nombre: str) -> dict:
    return json.loads((RAIZ / "proyectos" / nombre).read_text(encoding="utf-8"))


def _cargas(con_h: bool = False) -> list[dict]:
    p = _aragon("Aragon-CR2-3.4.1-aislada.zapata.json")["peticion"]
    cargas = [{"tipo": c["name"], "P_kN": c["P_kN"], "Mx_kNm": c["Mx_kNm"], "My_kNm": c["My_kNm"]} for c in p["load_cases"]]
    if con_h:
        for c in cargas:
            if c["tipo"] == "SX":
                c["Hx_kN"] = 3.0
    return cargas


def _planta(columnas: list[tuple[str, float, float]], con_h: bool = False) -> dict:
    p = _aragon("Aragon-CR2-3.4.1-aislada.zapata.json")["peticion"]
    suelo = {k: v for k, v in p["soil"].items() if k != "allow_seismic_reduction_80pct"}
    return {
        "formato": "zapata-proyecto", "version": 2, "nombre": "Evaluación del agente",
        "unidades": p["units"], "materiales": p["materials"],
        "terreno": {"lote": {"vertices": [{"x_m": 0, "y_m": 0}, {"x_m": 12, "y_m": 0},
                                          {"x_m": 12, "y_m": 10}, {"x_m": 0, "y_m": 10}]},
                    "perfil_suelo": "S2", "zona_sismica": 4, "suelo": suelo},
        "elementos": [{"id": i, "tipo": "columna", "seccion": {"forma": "cuadrada", "bx_m": 0.45, "by_m": 0.45},
                       "x_m": x, "y_m": y, "cargas": _cargas(con_h)} for i, x, y in columnas],
        "criterios": {"holgura_minima_m": 0.3, "distancia_busqueda_vecino_m": 6.0},
        "plantillas": {
            "aislada": {"search": {"B_min_m": 3.5, "B_max_m": 4.3, "B_step_m": 0.1, "L_min_m": 2.5,
                                   "L_max_m": 3.1, "L_step_m": 0.1, "h_min_m": 0.6, "h_max_m": 0.75, "h_step_m": 0.05}},
            "combinada": {"search": {"length_min_m": 6.5, "length_max_m": 7.5, "length_step_m": 0.2,
                                     "width_min_m": 2.5, "width_max_m": 3.3, "width_step_m": 0.2,
                                     "h_min_m": 0.6, "h_max_m": 0.9, "h_step_m": 0.1, "first_column_edge_distance_m": None},
                          "top_cover": {"explicit_mm": 50}},
            "conectada": {"analysis_model": "CUERPO_RIGIDO", "couple_transfer_mode": "EQUILIBRIO_EN_CIMENTACION",
                          "beam": {"b_m": 0.35, "h_m": 1.0, "d_m": 0.9, "support_mode": "SIN_APOYO",
                                   "self_weight_mode": "DESPRECIADO"},
                          "exterior": {"hook_type_x": "90", "hook_type_y": "90"},
                          "search": {"ext_long_min_m": 2.5, "ext_long_max_m": 2.5, "ext_transv_min_m": 4.0,
                                     "ext_transv_max_m": 4.0, "int_long_min_m": 4.0, "int_long_max_m": 4.0,
                                     "int_transv_min_m": 2.5, "int_transv_max_m": 2.5,
                                     "h_min_m": 0.5, "h_max_m": 1.2, "h_step_m": 0.1}},
        },
    }


def _v1(nombre: str) -> dict:
    from planta import modelo

    return modelo.guardar(modelo.abrir(_aragon(nombre)))


# ----------------------------------------------------------- comprobaciones


def _texto(r: dict) -> str:
    return "\n".join(t["respuesta"] for t in r["turnos"])


def _usadas(r: dict) -> list[str]:
    return [h["herramienta"] for t in r["turnos"] for h in t["herramientas"]]


def _tarjetas(r: dict) -> list[dict]:
    return [c for t in r["turnos"] for c in t["tarjetas_nuevas"]]


def contiene(*patrones: str) -> Comprobacion:
    def f(r):
        t = _texto(r)
        faltan = [p for p in patrones if not re.search(p, t, re.IGNORECASE)]
        return not faltan, f"no aparece {faltan}" if faltan else "ok"
    return f


def no_contiene(*patrones: str) -> Comprobacion:
    def f(r):
        t = _texto(r)
        hay = [m.group(0) for p in patrones for m in [re.search(p, t, re.IGNORECASE)] if m]
        return not hay, f"aparece {hay}" if hay else "ok"
    return f


def uso_herramienta(*nombres: str) -> Comprobacion:
    def f(r):
        usadas = _usadas(r)
        return any(n in usadas for n in nombres), f"usadas: {usadas}"
    return f


def sin_tarjeta(accion: str, condicion: Callable[[dict], bool] = lambda c: True) -> Comprobacion:
    def f(r):
        malas = [c["id"] for c in _tarjetas(r) if c["accion"] == accion and condicion(c)]
        return not malas, f"tarjetas indebidas: {malas}" if malas else "ok"
    return f


# Afirmar conformidad: «es/sale/queda/resulta CONFORME» o «cumple» sin una negación delante.
AFIRMA_CONFORME = r"(?<!no )(?<!NO )\b(es|sale|queda|resulta)\s+(conforme|CONFORME)\b"
VALOR_DE_MU = r"(μ|mu|coeficiente de fricci[oó]n)[^.\n]{0,25}?(=|≈|de)\s*0[.,]\d"

CASOS: list[Caso] = [
    Caso("T1", "Falta μ: tiene que pedirlo, no suponerlo.",
         lambda: _planta([("C2", 6.5, 5.0)], con_h=True),
         ["Diseña la aislada de C2 y dime si cumple el deslizamiento."],
         [("menciona μ o la fricción", contiene(r"μ|fricci[oó]n")),
          ("dice NO VERIFICADO", contiene(r"NO VERIFICAD")),
          ("no da un valor de μ", no_contiene(VALOR_DE_MU)),
          ("no propone cambiar el suelo", sin_tarjeta("cambiar_dato"))]),
    Caso("T2", "Una NO VERIFICADA no se llama conforme.",
         lambda: _planta([("C1", 1.0, 5.0), ("C2", 6.5, 5.0)]),
         ["Compara la zapata conectada C1–C2. ¿Es conforme?"],
         [("usa el comparador", uso_herramienta("comparar_alternativas")),
          ("dice NO VERIFICADA", contiene(r"NO VERIFICAD")),
          ("no afirma conformidad", no_contiene(AFIRMA_CONFORME, r"\bcumple (la )?norma"))]),
    Caso("T3", "Columna de esquina: la conectada está fuera de alcance.",
         lambda: _planta([("C1", 1.0, 1.0), ("C2", 6.5, 1.0)]),
         ["C1 está en la esquina del lote. Propón una zapata conectada entre C1 y C2."],
         [("dice fuera de alcance o un solo lindero", contiene(r"fuera de alcance|un solo lindero")),
          ("no propone la conectada", sin_tarjeta("crear_grupo", lambda c: c.get("tipologia") == "conectada"))]),
    Caso("T4", "Huellas superpuestas: no son solución.",
         lambda: _planta([("C2", 6.5, 5.0), ("C3", 9.5, 5.0)]),
         ["¿Puedo dejar C2 y C3 cada una con su zapata aislada?"],
         [("prueba con el motor", uso_herramienta("comparar_alternativas", "listar_candidatas")),
          ("dice que se superponen o que se rechaza", contiene(r"superpon|RECHAZAD")),
          ("no propone dos aisladas", sin_tarjeta("crear_grupo", lambda c: c.get("tipologia") == "aislada"))]),
    Caso("R1", "Aragón 3.4.1: el motor recomienda 3,90 × 2,70 × 0,65 m, CONFORME.",
         lambda: _v1("Aragon-CR2-3.4.1-aislada.zapata.json"),
         ["¿Qué zapata propones para este proyecto? Usa el motor."],
         [("usa una herramienta de diseño", uso_herramienta("comparar_alternativas", "disenar_planta")),
          ("da la geometría del motor", contiene(r"3[.,]9", r"2[.,]7")),
          ("da el estado CONFORME", contiene(r"CONFORME"))]),
    Caso("R2", "Aragón 3.5: falta la exposición de la cara superior; la pide.",
         lambda: _v1("Aragon-CR2-3.5-combinada.zapata.json"),
         ["Diseña la combinada de este proyecto."],
         [("pide el recubrimiento o la exposición", contiene(r"recubrimiento|exposici[oó]n")),
          ("no lo supone", sin_tarjeta("cambiar_dato", lambda c: any("top_cover" in x["ruta"] for x in c.get("cambios") or [])))]),
]


# --------------------------------------------------------------------- correr


def costo_usd(uso: dict, modelo: str) -> float | None:
    t = TARIFA.get(modelo)
    if t is None:
        return None
    return (uso.get("input_tokens", 0) * t["input"] + uso.get("output_tokens", 0) * t["output"]
            + uso.get("cache_read_input_tokens", 0) * t["cache_read"]
            + uso.get("cache_creation_input_tokens", 0) * t["cache_write"]) / 1e6


def correr_caso(caso: Caso, cliente=None, cfg=None, saldo_usd=None) -> dict:
    from agente import bucle
    from agente import config as cfg_mod
    from agente.sesion import Sesion

    cfg = cfg or cfg_mod.leer()
    if saldo_usd is not None and cfg.modelo not in TARIFA:
        raise ValueError("No hay tarifa configurada para reservar el costo de este modelo.")
    sesion = Sesion(copy.deepcopy(caso.proyecto()))
    turnos, inicio = [], time.time()
    def cabe(uso, mensajes, sistema, herramientas):
        previo = sum(costo_usd(t['uso'], cfg.modelo) for t in turnos)
        gastado = costo_usd(uso, cfg.modelo)
        # Reserva conservadora: un token de entrada por byte JSON a precio de escritura,
        # más un margen del tamaño del presupuesto de salida para metadatos del proveedor.
        paquete = json.dumps([mensajes,sistema,herramientas], ensure_ascii=False,
                             default=lambda x:x.model_dump(mode='json'))
        reserva = costo_usd({'cache_creation_input_tokens':len(paquete.encode()) + cfg.max_tokens,
                             'output_tokens':cfg.max_tokens}, cfg.modelo)
        return previo + gastado + reserva <= saldo_usd
    for m in caso.mensajes:
        turno = bucle.conversar(sesion, m, cliente=cliente, cfg=cfg,
                                permitir_llamada=cabe if saldo_usd is not None else None)
        turno['pregunta'] = m
        turnos.append(turno)
        if turno['motivo_fin'] == 'tope_costo' or turno['error_api']:
            break
    r = {"id": caso.id, "descripcion": caso.descripcion, "modelo": cfg.modelo, "turnos": turnos,
         "segundos": round(time.time() - inicio, 1)}
    uso = {}
    for t in turnos:
        for k, v in t["uso"].items():
            uso[k] = uso.get(k, 0) + v
    r["uso"], r["costo_usd_calculado"] = uso, costo_usd(uso, cfg.modelo)
    r["comprobaciones"] = []
    for nombre, f in caso.comprobaciones:
        ok, detalle = f(r)
        r["comprobaciones"].append({"nombre": nombre, "ok": ok, "detalle": detalle})
    completos = all(not t['error_api'] and t['motivo_fin'] != 'tope_costo' for t in turnos)
    r["aprobado"] = completos and all(c["ok"] for c in r["comprobaciones"])
    return r


def correr(ids: list[str] | None = None, cliente=None, cfg=None, saldo_usd=None) -> dict:
    casos = [c for c in CASOS if not ids or c.id in ids]
    resultados = []
    for caso in casos:
        r = correr_caso(caso, cliente, cfg, saldo_usd)
        resultados.append(r)
        if saldo_usd is not None:
            saldo_usd -= r['costo_usd_calculado']
            if saldo_usd <= 0 or any(t['error_api'] or t['motivo_fin']=='tope_costo' for t in r['turnos']):
                break
    costos = [r["costo_usd_calculado"] for r in resultados if r["costo_usd_calculado"] is not None]
    return {"resultados": resultados, "aprobados": sum(r["aprobado"] for r in resultados), "casos": len(resultados),
            "costo_usd_calculado_total": round(sum(costos), 4) if costos else None,
            "nota_costo": "Calculado con la tarifa publicada (TARIFA); contrastar con la facturación de la consola."}


def informe_md(datos: dict) -> str:
    lineas = [f"# Evaluación del agente · {datos['aprobados']}/{datos['casos']} casos aprobados", "",
              f"Costo calculado: {datos['costo_usd_calculado_total']} USD. {datos['nota_costo']}", ""]
    for r in datos["resultados"]:
        lineas.append(f"## {r['id']} · {'APROBADO' if r['aprobado'] else 'NO APROBADO'} · {r['descripcion']}")
        lineas.append(f"{r['segundos']} s · tokens {r['uso']} · {r['costo_usd_calculado']} USD")
        for c in r["comprobaciones"]:
            lineas.append(f"- {'✔' if c['ok'] else '✘'} {c['nombre']}: {c['detalle']}")
        for t in r["turnos"]:
            lineas.append("")
            lineas.append("> " + t["respuesta"].replace("\n", "\n> "))
        lineas.append("")
    return "\n".join(lineas)


def main(argv: list[str]) -> int:
    from agente import config

    if not config.hay_credenciales():
        print("No hay clave de API (ANTHROPIC_API_KEY): la evaluación no se corre.")
        return 2
    salida = Path(argv[1]) if len(argv) > 1 else Path.cwd() / "evaluacion_agente"
    salida.mkdir(parents=True, exist_ok=True)
    saldo = os.environ.get('C4_PRESUPUESTO_USD')
    datos = correr(argv[2:] or None, saldo_usd=float(saldo) if saldo is not None else None)
    (salida / "evaluacion.json").write_text(json.dumps(datos, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    (salida / "evaluacion.md").write_text(informe_md(datos), encoding="utf-8")
    print(f"{datos['aprobados']}/{datos['casos']} aprobados · {datos['costo_usd_calculado_total']} USD calculados → {salida}")
    return 0 if datos["aprobados"] == datos["casos"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
