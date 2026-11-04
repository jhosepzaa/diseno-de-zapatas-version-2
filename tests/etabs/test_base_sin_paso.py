import pytest

from etabs import lector_api22


def test_solo_la_columna_de_paso_es_opcional(monkeypatch):
    fila = dict.fromkeys(('FX', 'FY', 'FZ', 'MX', 'MY', 'MZ', 'X', 'Y', 'Z'), '0')
    fila.update(OutputCase='CM', FZ='100.25')
    monkeypatch.setattr(lector_api22, '_tabla', lambda *_: [fila])
    (r,) = lector_api22._base_reacciones(None, ['CM'])
    assert r['StepType'] is None and r['FZ'] == '100.25'
    fila['StepType'] = 'Max'
    assert lector_api22._base_reacciones(None, ['CM'])[0]['StepType'] == 'Max'
    del fila['FZ']
    with pytest.raises(KeyError, match='FZ'):
        lector_api22._base_reacciones(None, ['CM'])
