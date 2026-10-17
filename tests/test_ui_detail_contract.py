"""El consumidor UI C3/C4 conserva el contrato del motor, sin fórmulas paralelas."""
import json
from pathlib import Path
import pytest
from engine.domain.column_transfer import ColumnTransferRequest
from engine.reinforcement.beam_layout import BeamLayoutRequest
ROOT=Path(__file__).resolve().parents[1]
@pytest.mark.parametrize('name,model,example', [
    ('transfer',ColumnTransferRequest,'gancho_bilateral_entrada.json'),
    ('beam',BeamLayoutRequest,'viga_compresion_entrada.json'),
])
def test_contrato_y_ejemplo_ui_coinciden_con_fuente_del_motor(name,model,example):
    data=json.loads((ROOT/'ui/src/detail'/f'{name}.json').read_text(encoding='utf-8-sig'))
    assert data['schema']==model.model_json_schema()
    assert data['example']==json.loads((ROOT/'docs/contratos/c3_c4_ciclo2'/example).read_text(encoding='utf-8-sig'))
    model.model_validate(data['example'])
