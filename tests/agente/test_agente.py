"""Agente de proyecto (C3) con un cliente SIMULADO de la API de Anthropic.

El cliente devuelve respuestas guionadas (qué herramienta pide el modelo y con qué entrada);
las herramientas corren de verdad contra la planta y el motor. Así se prueba lo que es del
programa —esquemas, permisos, tarjetas, registro, errores— sin gastar en la API. Lo que depende
del criterio del modelo (que pregunte por μ, que no llame conforme a una NO VERIFICADA…) se
evalúa en C4 con la API real."""

import copy
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from agente import bucle, config
from agente.sesion import ErrorHerramienta, Sesion
from api.server import app
from etabs.lectura import desde_json
from tests.planta.test_c2_motor import PLANTA, _datos

CFG = config.Config(modelo="claude-opus-5-5", esfuerzo="high", respaldo=True, max_rondas=6)
LECTURA = Path(__file__).resolve().parents[1] / "etabs" / "datos" / "placa1a_lectura.json"


def _uso():
    return SimpleNamespace(input_tokens=100, output_tokens=20, cache_read_input_tokens=80, cache_creation_input_tokens=0)


def _herramienta(nombre, entrada, i=1):
    return SimpleNamespace(type="tool_use", id=f"toolu_{i}", name=nombre, input=entrada)


def _texto(t):
    return SimpleNamespace(type="text", text=t)


class Simulado:
    """Cliente con la forma de `anthropic.Anthropic`: devuelve un guion y guarda las peticiones."""

    def __init__(self, guion):
        self.guion, self.peticiones = list(guion), []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._crear))
        self.messages = SimpleNamespace(create=self._crear)

    def _crear(self, **kw):
        self.peticiones.append(copy.deepcopy({k: v for k, v in kw.items() if k != "messages"}) | {"n_mensajes": len(kw["messages"])})
        bloques, motivo = self.guion.pop(0)
        return SimpleNamespace(content=bloques, stop_reason=motivo, usage=_uso())


@pytest.fixture
def sesion():
    return Sesion(_datos(PLANTA))


# ------------------------------------------------------------------ esquemas


def _objetos(e):
    if isinstance(e, dict):
        if e.get("type") == "object" and "properties" in e:
            yield e
        for v in e.values():
            yield from _objetos(v)
    elif isinstance(e, list):
        for v in e:
            yield from _objetos(v)


def test_herramientas_estrictas():
    defs = bucle.definiciones("todas")
    assert len(defs) == 8 and all(d["strict"] is True for d in defs)
    texto = json.dumps(defs)
    for clave in ("minLength", "maxLength", "minItems", "\"default\"", "\"title\""):
        assert clave not in texto
    for d in defs:
        for o in _objetos(d["input_schema"]):
            assert o["additionalProperties"] is False and sorted(o["required"]) == sorted(o["properties"])


# --------------------------------------------------------------------- bucle


def test_bucle_ejecuta_la_herramienta_y_responde(sesion):
    cli = Simulado([
        ([_herramienta("comparar_alternativas", {"opciones": [[{"tipologia": "combinada", "miembros": ["C2", "C3"]}]]})], "tool_use"),
        ([_texto("La combinada C2–C3 sale CONFORME.")], "end_turn"),
    ])
    r = bucle.conversar(sesion, "¿Combino C2 y C3?", cliente=cli, cfg=CFG)
    assert r["respuesta"] == "La combinada C2–C3 sale CONFORME." and r["motivo_fin"] == "end_turn"
    assert [h["herramienta"] for h in r["herramientas"]] == ["comparar_alternativas"] and r["herramientas"][0]["ok"]
    resultado = json.loads(sesion.mensajes[2]["content"][0]["content"])
    assert resultado["opciones"][0]["status_label"] == "CONFORME"  # Barra supuesta aprobada y verificada por el motor.
    assert "O1.1" in sesion.evaluaciones
    p = cli.peticiones[0]
    assert p["model"] == "claude-opus-5-5" and p["fallbacks"] == "default" and p["betas"] == [config.BETA_RESPALDO]
    assert p["output_config"] == {"effort": "high"} and "tool_choice" not in p
    assert p["system"][0]["cache_control"] == {"type": "ephemeral"}
    assert r["uso"]["input_tokens"] == 200 and r["uso"]["cache_read_input_tokens"] == 160


def test_sin_respaldo_usa_la_api_estable(sesion):
    cli = Simulado([([_texto("Hola.")], "end_turn")])
    bucle.conversar(sesion, "Hola", cliente=cli, cfg=config.Config("claude-opus-5-5", "high", False, 6))
    assert "fallbacks" not in cli.peticiones[0] and "betas" not in cli.peticiones[0]


def test_error_de_herramienta_vuelve_al_modelo(sesion):
    cli = Simulado([
        ([_herramienta("proponer", {"accion": "crear_grupo", "resumen": "r", "justificacion": "j",
                                    "tipologia": "combinada", "miembros": ["C2", "C99"]})], "tool_use"),
        ([_texto("C99 no existe.")], "end_turn"),
    ])
    r = bucle.conversar(sesion, "Agrupa", cliente=cli, cfg=CFG)
    (res,) = sesion.mensajes[2]["content"]
    assert res["is_error"] is True and "C99" in res["content"]
    assert r["tarjetas_nuevas"] == [] and not r["herramientas"][0]["ok"]


def test_tope_de_rondas(sesion):
    cli = Simulado([([_herramienta("leer_proyecto", {"secciones": ["criterios"]}, i)], "tool_use") for i in range(6)])
    r = bucle.conversar(sesion, "Bucle", cliente=cli, cfg=CFG)
    assert r["motivo_fin"] == "tope_de_rondas" and "tope de 6 rondas" in r["respuesta"]


def test_rechazo_del_modelo(sesion):
    r = bucle.conversar(sesion, "x", cliente=Simulado([([], "refusal")]), cfg=CFG)
    assert r["motivo_fin"] == "refusal" and "declinó" in r["respuesta"]


def test_sin_clave_queda_en_modo_manual(sesion):
    import anthropic
    import httpx2

    class SinClave(Simulado):
        def _crear(self, **kw):
            raise anthropic.AuthenticationError(
                "sin clave", response=httpx2.Response(401, request=httpx2.Request("POST", "https://api.anthropic.com")), body=None)

    r = bucle.conversar(sesion, "Hola", cliente=SinClave([]), cfg=CFG)
    assert r["motivo_fin"] == "sin_clave" and "modo manual" in r["respuesta"]
    assert sesion.mensajes == []


# --------------------------------------------------- permisos y tarjetas (DI-12)


@pytest.mark.parametrize("ruta", ["terreno.suelo.qadm_kPa", "terreno.suelo.mu_friction_soil_concrete",
                                  "criterios.holgura_minima_m", "grupos.G1.peticion.beam.stiffness_declaration",
                                  "grupos.G1.peticion.analysis_model", "elementos.C1.cargas"])
def test_nunca_propone_datos_del_proyectista(sesion, ruta):
    with pytest.raises(ErrorHerramienta, match="dato del proyectista"):
        sesion.ejecutar("proponer", {"accion": "cambiar_dato", "resumen": "r", "justificacion": "j",
                                     "cambios": [{"ruta": ruta, "valor": 0.5}]})
    assert sesion.tarjetas == {}


def test_tarjeta_aceptada_crea_el_grupo_y_queda_registrada(sesion):
    antes = copy.deepcopy(sesion.proyecto)
    (tid,) = sesion.ejecutar("proponer", {"accion": "crear_grupo", "resumen": "Combinar C2 y C3",
                                          "justificacion": "Sus aisladas se pisan; la combinada sale CONFORME.",
                                          "tipologia": "combinada", "miembros": ["C3", "C2"]}).values()
    assert sesion.proyecto == antes                       # proponer no cambia nada
    p = sesion.responder_tarjeta(tid, aceptar=True)
    (g,) = p["grupos"]
    assert g["miembros"] == ["C2", "C3"] and g["propuesta"]["origen"] == "agente"
    assert g["aprobacion"]["estado"] == "aprobado" and g["aprobacion"]["decidido_en"]
    (reg,) = p["registro"]
    assert (reg["autor"], reg["accion"], reg["respuesta"]) == ("agente", "crear_grupo", "aceptada")
    assert reg["justificacion"].startswith("Sus aisladas") and reg["respondida_en"]
    with pytest.raises(ValueError, match="ya fue respondida"):
        sesion.responder_tarjeta(tid, aceptar=False)


def test_tarjeta_rechazada_solo_deja_registro(sesion):
    (tid,) = sesion.ejecutar("proponer", {"accion": "crear_grupo", "resumen": "r", "justificacion": "j",
                                          "tipologia": "combinada", "miembros": ["C2", "C3"]}).values()
    p = sesion.responder_tarjeta(tid, aceptar=False)
    assert p["grupos"] == [] and p["registro"][0]["respuesta"] == "rechazada"


def test_cambiar_dato_permitido_regenera_la_peticion(sesion):
    (tid,) = sesion.ejecutar("proponer", {"accion": "crear_grupo", "resumen": "r", "justificacion": "j",
                                          "tipologia": "combinada", "miembros": ["C2", "C3"]}).values()
    sesion.responder_tarjeta(tid, aceptar=True)
    (tid,) = sesion.ejecutar("proponer", {"accion": "cambiar_dato", "resumen": "Más peralte", "justificacion": "j",
                                          "cambios": [{"ruta": "grupos.G1.peticion.search.h_max_m", "valor": 1.0}]}).values()
    p = sesion.responder_tarjeta(tid, aceptar=True)
    assert p["grupos"][0]["peticion"]["search"]["h_max_m"] == 1.0


def test_cargas_de_etabs_exigen_correspondencia_confirmada():
    datos = _datos([{"id": "C1", "tipo": "columna", "seccion": {"forma": "cuadrada", "bx_m": 0.4, "by_m": 0.4},
                     "x_m": 5.75, "y_m": 27.35}])
    datos["terreno"]["lote"]["vertices"] = [{"x_m": -1, "y_m": -1}, {"x_m": 16, "y_m": -1},
                                            {"x_m": 16, "y_m": 29}, {"x_m": -1, "y_m": 29}]
    datos["unidades"] = {}
    s = Sesion(datos)
    s.lecturas["L1"] = desde_json(json.loads(LECTURA.read_text(encoding="utf-8")))
    with pytest.raises(ErrorHerramienta, match="no está confirmada"):
        s.ejecutar("proponer", {"accion": "aplicar_cargas_etabs", "resumen": "r", "justificacion": "j", "lectura_etabs": "L1"})
    with pytest.raises(ErrorHerramienta, match="envolvente"):
        s.ejecutar("proponer", {"accion": "confirmar_correspondencia", "resumen": "r", "justificacion": "j",
                                "lectura_etabs": "L1", "correspondencia": {"CM": ["CM"], "CV": ["CV"], "SX": ["SDX AMP"], "SY": []}})
    (t1,) = s.ejecutar("proponer", {"accion": "confirmar_correspondencia", "resumen": "r", "justificacion": "j", "lectura_etabs": "L1",
                                    "correspondencia": {"CM": ["CM"], "CV": ["CV"], "SX": ["Sismox"], "SY": ["Sismoy"]}}).values()
    s.responder_tarjeta(t1, aceptar=True)
    (t2,) = s.ejecutar("proponer", {"accion": "aplicar_cargas_etabs", "resumen": "r", "justificacion": "j", "lectura_etabs": "L1"}).values()
    p = s.responder_tarjeta(t2, aceptar=True)
    assert [c["tipo"] for c in p["elementos"][0]["cargas"]] == ["CM", "CV", "SX", "SY"]
    assert [r["accion"] for r in p["registro"]] == ["confirmar_correspondencia", "aplicar_cargas_etabs"]


# ------------------------------------------------- explicar y leer pendientes


def test_explicar_rechazo_de_una_aislada_que_no_cabe(sesion):
    sesion.ejecutar("listar_candidatas", {"elementos": ["C1"]})
    ev = sesion.evaluaciones["A.C1"]
    alt = ev.resultado.aceptadas[0].id
    r = sesion.ejecutar("explicar_rechazo", {"grupo": "A.C1", "alternativa": alt})
    assert any(t["id"].startswith("contencion_lote") and t["status"] == "FAIL" for t in r["entradas_de_traza"])
    assert r["motivos"] and "vértice" in r["motivos"][0]
    with pytest.raises(ErrorHerramienta, match="no se sustituye"):
        sesion.ejecutar("explicar_rechazo", {"grupo": "A.C1", "alternativa": "ALT-999"})


def test_pendientes_de_la_conectada_con_su_tbd(sesion):
    sesion.ejecutar("comparar_alternativas", {"opciones": [[{"tipologia": "conectada", "miembros": ["C1", "C2"]}]]})
    r = sesion.ejecutar("leer_pendientes", {"grupo": "O1.1"})
    rigidez = next(p for p in r["pendientes"] if p["open_tbd"] == "TBD-C1")
    assert rigidez["id"] in ("rigid_body_premise", "uniform_pressure_premise")
    assert "Declare la rigidez" in rigidez["accion_que_lo_resuelve"]


def test_salidas_casan_con_los_esquemas(sesion):
    from planta import herramientas as h

    h.ListarCandidatasSalida.model_validate(sesion.ejecutar("listar_candidatas", {"elementos": None}))
    h.LeerPendientesSalida.model_validate(sesion.ejecutar("leer_pendientes", {"grupo": None}))
    alt = sesion.evaluaciones["A.C2"].resultado.aceptadas[0].id
    h.ExplicarRechazoSalida.model_validate(sesion.ejecutar("explicar_rechazo", {"grupo": "A.C2", "alternativa": alt}))
    h.ProponerSalida.model_validate(sesion.ejecutar("proponer", {"accion": "crear_grupo", "resumen": "r", "justificacion": "j",
                                                                 "tipologia": "combinada", "miembros": ["C2", "C3"]}))


# --------------------------------------------------------------------- rutas


def test_rutas_sin_clave(monkeypatch):
    for v in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_PROFILE"):
        monkeypatch.delenv(v, raising=False)
    c = TestClient(app)
    e = c.get("/api/planta/agente/estado").json()
    assert e["disponible"] is False and "salen de esta máquina" in e["privacidad"] and e["modelo"] == "claude-opus-5-5"
    sid = c.post("/api/planta/agente/sesion", json={"proyecto": _datos(PLANTA)}).json()["sesion"]
    r = c.post(f"/api/planta/agente/{sid}/mensaje", json={"texto": "Hola"})
    assert r.status_code == 409 and "modo manual" in r.text
    assert c.get(f"/api/planta/agente/{sid}/en-curso").json() == {"herramienta": None}
    assert c.post("/api/planta/agente/nada/mensaje", json={"texto": "x"}).status_code == 404
