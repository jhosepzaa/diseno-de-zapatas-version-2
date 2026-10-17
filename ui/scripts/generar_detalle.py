"""Exporta contratos y ejemplos C3/C4; sin ecuaciones ni valores calculados en UI."""
import json
from pathlib import Path
from engine.domain.column_transfer import ColumnTransferRequest
from engine.reinforcement.beam_layout import BeamLayoutRequest

root = Path(__file__).resolve().parents[2]
out = root / 'ui/src/detail'
for name, model, example in [
    ('transfer', ColumnTransferRequest, 'gancho_bilateral_entrada.json'),
    ('beam', BeamLayoutRequest, 'viga_compresion_entrada.json'),
]:
    data = {'schema': model.model_json_schema(), 'example': json.loads(
        (root / 'docs/contratos/c3_c4_ciclo2' / example).read_text(encoding='utf-8-sig'))}
    (out / (name + '.json')).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
