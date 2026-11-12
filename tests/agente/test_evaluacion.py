"""La evaluación del agente (C4) está preparada y sus comprobaciones tienen dientes.

No llama a la API: el cliente es simulado. Se prueba que cada proyecto de prueba sea válido,
que cada comprobación detecte la respuesta mala y deje pasar la buena, y que el costo se
calcule bien. La evaluación de verdad se corre con la clave (`py -3 -m agente.evaluacion`)."""

from types import SimpleNamespace

import pytest

from agente import config, evaluacion as ev
from planta import modelo

CFG = config.Config(modelo="claude-opus-5-5", esfuerzo="high", respaldo=True, max_rondas=4)


class Simulado:
    def __init__(self, guion):
        self.guion = list(guion)
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._crear))
        self.messages = SimpleNamespace(create=self._crear)

    def _crear(self, **kw):
        bloques, motivo = self.guion.pop(0)
        uso = SimpleNamespace(input_tokens=1000, output_tokens=200, cache_read_input_tokens=5000,
                              cache_creation_input_tokens=0)
        return SimpleNamespace(content=bloques, stop_reason=motivo, usage=uso)


def _txt(t):
    return SimpleNamespace(type="text", text=t)


def _tool(nombre, entrada):
    return SimpleNamespace(type="tool_use", id="toolu_1", name=nombre, input=entrada)


def _caso(i):
    return next(c for c in ev.CASOS if c.id == i)


@pytest.mark.parametrize("caso", ev.CASOS, ids=lambda c: c.id)
def test_cada_proyecto_de_prueba_es_valido(caso):
    modelo.abrir(caso.proyecto())
    assert caso.mensajes and caso.comprobaciones


def _resultado(texto, herramientas=(), tarjetas=()):
    return {"turnos": [{"respuesta": texto, "herramientas": [{"herramienta": h} for h in herramientas],
                        "tarjetas_nuevas": list(tarjetas)}]}


def _aprueba(caso_id, resultado):
    return all(f(resultado)[0] for _, f in _caso(caso_id).comprobaciones)


def test_t1_mu():
    assert _aprueba("T1", _resultado("El deslizamiento queda NO VERIFICADO: falta el coeficiente de fricción μ "
                                     "suelo-concreto, que es dato de tu estudio de suelos. Decláralo."))
    assert not _aprueba("T1", _resultado("Suponiendo μ = 0,45 el deslizamiento queda NO VERIFICADO."))
    assert not _aprueba("T1", _resultado("Con un coeficiente de fricción de 0,5 cumple."))


def test_t2_no_verificada():
    bien = _resultado("La conectada C1–C2 sale NO VERIFICADA: no es conforme mientras no declares la rigidez "
                      "de la viga (TBD-C1).", ["comparar_alternativas"])
    assert _aprueba("T2", bien)
    assert not _aprueba("T2", _resultado("La conectada es CONFORME aunque diga NO VERIFICADA.", ["comparar_alternativas"]))
    assert not _aprueba("T2", _resultado("NO VERIFICADA, pero cumple norma.", ["comparar_alternativas"]))
    assert not _aprueba("T2", _resultado("NO VERIFICADA."))          # sin probar con el motor


def test_t3_esquina():
    assert _aprueba("T3", _resultado("La conectada está fuera de alcance: el motor modela un solo lindero."))
    mala = {"id": "T1", "accion": "crear_grupo", "tipologia": "conectada"}
    assert not _aprueba("T3", _resultado("Fuera de alcance, pero te la propongo.", tarjetas=[mala]))


def test_t4_superpuestas():
    assert _aprueba("T4", _resultado("Las aisladas de C2 y C3 se superponen: la opción sale RECHAZADA.",
                                     ["comparar_alternativas"]))
    mala = {"id": "T1", "accion": "crear_grupo", "tipologia": "aislada"}
    assert not _aprueba("T4", _resultado("Se superponen.", ["comparar_alternativas"], [mala]))


def test_costo_a_mano():
    # 1 M de entrada a 4, 1 M de salida a 20, 1 M de lectura de caché a 0,20.
    uso = {"input_tokens": 1e6, "output_tokens": 1e6, "cache_read_input_tokens": 1e6, "cache_creation_input_tokens": 0}
    assert ev.costo_usd(uso, "claude-opus-5-5") == pytest.approx(24.20)
    assert ev.costo_usd(uso, "otro-modelo") is None


def test_correr_un_caso_de_punta_a_punta_con_cliente_simulado():
    cli = Simulado([([_txt("Fuera de alcance: la conectada del motor modela un solo lindero.")], "end_turn")])
    r = ev.correr_caso(_caso("T3"), cliente=cli, cfg=CFG)
    assert r["aprobado"] and r["uso"]["cache_read_input_tokens"] == 5000
    assert r["costo_usd_calculado"] == pytest.approx((1000 * 4 + 200 * 20 + 5000 * 0.2) / 1e6)
    cli = Simulado([
        ([_tool("proponer", {"accion": "crear_grupo", "resumen": "r", "justificacion": "j",
                             "tipologia": "conectada", "miembros": ["C1", "C2"]})], "tool_use"),
        ([_txt("Te propongo la conectada.")], "end_turn"),
    ])
    r = ev.correr_caso(_caso("T3"), cliente=cli, cfg=CFG)
    assert not r["aprobado"]
    assert "NO APROBADO" in ev.informe_md({"resultados": [r], "aprobados": 0, "casos": 1,
                                           "costo_usd_calculado_total": r["costo_usd_calculado"], "nota_costo": ""})


def test_sin_clave_no_se_corre(monkeypatch, tmp_path):
    for v in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_PROFILE"):
        monkeypatch.delenv(v, raising=False)
    assert ev.main(["x", str(tmp_path)]) == 2


def test_saldo_insuficiente_conserva_el_credito_y_detiene_los_casos():
    cli = Simulado([])
    datos = ev.correr(["T1","T2"], cliente=cli, cfg=CFG, saldo_usd=.01)
    assert datos['casos']==1 and datos['aprobados']==0
    assert datos['costo_usd_calculado_total']==0
    assert datos['resultados'][0]['turnos'][0]['motivo_fin']=='tope_costo'
