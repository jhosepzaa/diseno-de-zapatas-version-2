"""Todo campo numérico del proyecto v2 está clasificado en `api/unit_fields.py` (§9 bis)."""

from api.unit_fields import PROJECT_EXEMPT_FIELDS, PROJECT_UNIT_FIELDS
from engine.units.unit_registry import KIND_TABLES
from planta.modelo import Proyecto
from tests.test_api_unit_fields import _campos_numericos


def test_todo_campo_numerico_del_proyecto_esta_clasificado():
    reales = _campos_numericos(Proyecto)
    declarados = set(PROJECT_UNIT_FIELDS) | set(PROJECT_EXEMPT_FIELDS)
    assert reales - declarados == set(), sorted(reales - declarados)
    assert declarados - reales == set(), sorted(declarados - reales)
    assert not set(PROJECT_UNIT_FIELDS) & set(PROJECT_EXEMPT_FIELDS)
    assert all(m in KIND_TABLES for m in PROJECT_UNIT_FIELDS.values())
