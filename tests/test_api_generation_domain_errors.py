"""R1: errores de dominio existentes llegan a la UI; no se alteran criterios físicos."""
import copy
import json
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from api import server

ROOT=Path(__file__).resolve().parents[1]

def zero_request(typology, mode):
    data=json.loads((ROOT/f'docs/contratos/c3_c4_ciclo2/{typology}_contexto_entrada.json').read_text(encoding='utf-8-sig'))['design']
    data=copy.deepcopy(data)
    columns=[data] if typology=='aislada' else data['columns'] if typology=='combinada' else [data['exterior'],data['interior']]
    for column in columns:
        for combo in column['combinations']:
            for key in ['P_kN','Mx_kNm','My_kNm','Hx_kN','Hy_kN']:combo[key]=0
        if mode=='casos':
            column['combinations']=[]
            column['load_cases']=[{'name':name,'kind':name,'P_kN':0} for name in ['CM','CV']]
    if mode=='casos':
        data['combination_definitions']=[{'name':'S1','type':'SERVICIO','factors':{'CM':1,'CV':1}},
                                         {'name':'U1','type':'FACTORIZADA','factors':{'CM':1.4,'CV':1.7}}]
    return data

# Conectada: 200 con todas las ternas rechazadas hasta la decisión D-4 de la ronda del
# 2026-10-22 (docs/decisiones_ronda_2026_10_22.md): sin ninguna carga vertical, las tres
# tipologías responden 422 explicado antes de buscar.
@pytest.mark.parametrize('typology,suffix,status',[('aislada','',422),('combinada','-combined',422),('conectada','-connected',422)])
@pytest.mark.parametrize('mode',['directo','casos'])
@pytest.mark.parametrize('kind',['design','report'])
def test_zero_loads_transport_existing_domain_result(typology,suffix,status,mode,kind):
    response=TestClient(server.app,raise_server_exceptions=False).post('/api/'+kind+suffix,json=zero_request(typology,mode))
    assert response.status_code==status
    assert 'positiva' in response.json()['detail']['detail']
    assert 'Internal Server Error' not in response.text


def test_unexpected_internal_errors_are_not_disguised_as_invalid_inputs(monkeypatch):
    def fail(**kwargs):raise RuntimeError('programming error diagnostic')
    monkeypatch.setattr(server,'generate_alternatives',fail)
    response=TestClient(server.app,raise_server_exceptions=False).post('/api/design',json=zero_request('aislada','directo'))
    assert response.status_code==500
