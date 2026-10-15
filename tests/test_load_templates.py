"""Propuestas normativas: unidades adimensionales, niveles, signos y no aplicación."""
import copy

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from api.server import app
from engine.domain.load_cases import ActionLevel, LoadCase, LoadCaseKind, derive_combination
from engine.domain.load_templates import CaseIdentity, TemplateBindingError, preview, templates


def cases(level="RESISTENCIA", kind="CS"):
    return [CaseIdentity(name="D", kind="CM"), CaseIdentity(name="L", kind="CV"),
            CaseIdentity(name="X", kind=kind, level=level)]


def bindings(with_live=True, kind=LoadCaseKind.CS):
    value = {LoadCaseKind.CM: ["D"], kind: ["X"]}
    if with_live:
        value[LoadCaseKind.CV] = ["L"]
    return value


@pytest.mark.parametrize("id,level,kind,expected", [
    ("e060-9-2", "SERVICIO", "CVi", (1.25, 1.25, 1.25)),
    ("e060-9-2a", "RESISTENCIA", "CVi", (1.25, 1.25, 1.)),
    ("e060-9-4", "RESISTENCIA", "CS", (1.25, 1.25, 1.)),
    ("e060-9-4a", "SERVICIO", "CS", (1.25, 1.25, 1.25)),
])
def test_reconstruccion_independiente_separa_nivel_y_sentidos(id, level, kind, expected):
    proposal = preview(id, cases(level, kind), bindings(kind=LoadCaseKind(kind)), "U-X")
    actions = [LoadCase(name="D", kind="CM", P_kN=100, Mx_kNm=12, Hx_kN=3),
               LoadCase(name="L", kind="CV", P_kN=40, Mx_kNm=-2, Hx_kN=1),
               LoadCase(name="X", kind=kind, level=level, P_kN=-15, Mx_kNm=20, Hx_kN=8)]
    fd, fl, fx = expected
    assert len(proposal.definitions) == 2
    for sign, definition in zip((1, -1), proposal.definitions):
        load = derive_combination(actions, definition)
        assert load.P_kN == fd * 100 + fl * 40 - sign * fx * 15
        assert load.Mx_kNm == fd * 12 - fl * 2 + sign * fx * 20
        assert load.Hx_kN == fd * 3 + fl + sign * fx * 8
        assert load.composition.dead_load_factor == fd
        assert load.composition.components[-1].level == level
        assert load.type.value == "FACTORIZADA"
    assert proposal.requires_confirmation and not proposal.complete_design_set


@pytest.mark.parametrize("id,level,kind,factor", [
    ("e060-9-3", "SERVICIO", "CVi", 1.25),
    ("e060-9-3b", "RESISTENCIA", "CVi", 1.),
    ("e060-9-5", "RESISTENCIA", "CS", 1.),
    ("e060-9-4b", "SERVICIO", "CS", 1.25),
])
def test_ramas_con_cm_reducida_no_introducen_cv(id, level, kind, factor):
    result = preview(id, cases(level, kind), bindings(False, LoadCaseKind(kind)), "U")
    assert [d.factors for d in result.definitions] == [{"D": .9, "X": factor}, {"D": .9, "X": -factor}]
    assert result.unused_case_names == ["L"]


@pytest.mark.parametrize("id,kinds,coefficients", [
    ("e060-9-1", ["CM", "CV"], [1.4, 1.7]),
    ("e060-9-6", ["CM", "CV", "CE"], [1.4, 1.7, 1.7]),
    ("e060-9-7", ["CM", "CE"], [.9, 1.7]),
    ("e060-9-8", ["CM", "CV", "CL"], [1.4, 1.7, 1.4]),
    ("e060-9-9", ["CM", "CV", "CT"], [1., 1.25, 1.]),
    ("e060-9-10", ["CM", "CT"], [1.4, 1.4]),
])
def test_familias_adicionales_conservan_los_factores_de_la_fuente(id, kinds, coefficients):
    ids = [CaseIdentity(name=k, kind=k) for k in kinds]
    bound = {LoadCaseKind(k): [k] for k in kinds}
    result = preview(id, ids, bound, "U")
    assert len(result.definitions) == 1
    assert result.definitions[0].factors == dict(zip(kinds, coefficients))
    assert result.template.article
    assert result.template.source_pages


def test_varios_casos_cm_y_cv_se_vinculan_sin_mutarlos():
    identities = [CaseIdentity(name=n, kind=k) for n, k in [("D1", "CM"), ("D2", "CM"), ("L", "CV")]]
    bound = {LoadCaseKind.CM: ["D1", "D2"], LoadCaseKind.CV: ["L"]}
    before = copy.deepcopy((identities, bound))
    definition = preview("e060-9-1", identities, bound, "U").definitions[0]
    assert definition.factors == {"D1": 1.4, "D2": 1.4, "L": 1.7}
    assert (identities, bound) == before


def test_cv_ausente_debe_declararse_expresamente_y_catalogo_no_es_mutable_compartido():
    ids = [CaseIdentity(name="D", kind="CM")]
    with pytest.raises(TemplateBindingError):
        preview("e060-9-1", ids, {LoadCaseKind.CM: ["D"]}, "U")
    result = preview("e060-9-1", ids, {LoadCaseKind.CM: ["D"], LoadCaseKind.CV: []}, "U")
    assert result.explicitly_absent_kinds == [LoadCaseKind.CV]
    assert result.definitions[0].factors == {"D": 1.4}
    with pytest.raises(TemplateBindingError, match="Hay casos CV declarados"):
        preview("e060-9-1", cases()[:2], {LoadCaseKind.CM: ["D"], LoadCaseKind.CV: []}, "U")
    templates()[0].factors_by_kind[LoadCaseKind.CM] = 99
    assert templates()[0].factors_by_kind[LoadCaseKind.CM] == 1.4


@pytest.mark.parametrize("id,ids,bound,field", [
    ("desconocida", cases(), bindings(), "template_id"),
    ("e060-9-4", cases("SERVICIO"), bindings(), "bindings.CS"),
    ("e060-9-4", cases(), {**bindings(), LoadCaseKind.CVi: ["X"]}, "bindings"),
    ("e060-9-4", cases(), {**bindings(), LoadCaseKind.CS: ["Y"]}, "bindings.CS"),
    ("e060-9-4", cases(), {**bindings(), LoadCaseKind.CS: ["D"]}, "bindings.CS"),
    ("e060-9-4", cases(), {**bindings(), LoadCaseKind.CS: ["X", "X"]}, "bindings.CS"),
    ("e060-9-4", cases() + [CaseIdentity(name="D", kind="CM")], bindings(), "cases"),
    ("e060-9-4", cases(), {**bindings(), LoadCaseKind.CM: []}, "bindings.CM"),
])
def test_errores_de_vinculacion_no_adivinan_casos_ni_niveles(id, ids, bound, field):
    with pytest.raises(TemplateBindingError) as error:
        preview(id, ids, bound, "U")
    assert error.value.field == field


@pytest.mark.parametrize("kind,level", [("CS", None), ("CVi", None), ("CM", "SERVICIO")])
def test_nivel_se_valida_con_el_contrato_existente(kind, level):
    with pytest.raises(ValidationError):
        CaseIdentity(name="X", kind=kind, level=level)


def test_catalogo_y_preview_api_son_propuestas_con_contrato_tipado():
    client = TestClient(app)
    catalog = client.get("/api/load-templates")
    assert catalog.status_code == 200
    assert len(catalog.json()["templates"]) == 14
    assert catalog.json()["factors_unit"] == "dimensionless"
    payload = {"template_id": "e060-9-4", "cases": [c.model_dump(mode="json") for c in cases()],
               "bindings": {k.value: v for k, v in bindings().items()}, "name_prefix": "U-X"}
    response = client.post("/api/load-templates/preview", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["definitions"][1]["factors"] == {"D": 1.25, "L": 1.25, "X": -1.0}
    assert body["requires_confirmation"] and not body["complete_design_set"]
    assert "P_kN" not in response.text
    # Aplicación explícita de prueba: la propuesta entra al contrato que ya existe
    # solo después de añadir la combinación de servicio y los datos completos.
    complete = {
        "column": {"bx_m": .4, "by_m": .4},
        "materials": {"fc_MPa": 21, "fy_MPa": 420},
        "soil": {"qadm_kPa": 150, "gamma_kNm3": 18, "Df_m": 1.2},
        "search": {"B_min_m": 2, "B_max_m": 2, "L_min_m": 2.6, "L_max_m": 2.6,
                   "h_min_m": .4, "h_max_m": .4},
        "load_cases": [{"name": "D", "kind": "CM", "P_kN": 100},
                       {"name": "L", "kind": "CV", "P_kN": 40},
                       {"name": "X", "kind": "CS", "level": "RESISTENCIA", "Mx_kNm": 10}],
        "combination_definitions": [
            {"name": "S", "type": "SERVICIO", "factors": {"D": 1, "L": 1}},
            *body["definitions"],
        ],
    }
    design = client.post("/api/design", json=complete)
    assert design.status_code == 200, design.text
    assert design.json()["summary"]["n_evaluated"] == 1
    assert design.json()["summary"]["n_valid"] >= 1
    payload["cases"][-1]["level"] = "SERVICIO"
    error = client.post("/api/load-templates/preview", json=payload)
    assert error.status_code == 422
    assert error.json()["detail"][0]["loc"] == ["body", "bindings", "CS"]


def test_api_no_acepta_cargas_o_campos_extra_en_una_identidad():
    payload = {"template_id": "e060-9-1", "cases": [{"name": "D", "kind": "CM", "P_kN": 100}],
               "bindings": {"CM": ["D"], "CV": []}, "name_prefix": "U"}
    response = TestClient(app).post("/api/load-templates/preview", json=payload)
    assert response.status_code == 422
    assert any(e["loc"][-1] == "P_kN" for e in response.json()["detail"])
