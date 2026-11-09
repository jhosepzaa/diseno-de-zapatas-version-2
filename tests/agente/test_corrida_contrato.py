import pytest
from pydantic import ValidationError

from agente.conocimiento import consultar
from planta.herramientas import AlternativaDePrueba, ProponerEntrada, ruta_prohibida_al_agente


def test_corrida_expuesta_y_declaraciones_protegidas():
    assert AlternativaDePrueba(tipologia='corrida',miembros=['C1','M1','C2']).tipologia=='corrida'
    for ruta in ('plantillas.corrida.strip.rigid_body_declaration','grupos.G1.peticion.strip.wall_vertical_bar',
                 'grupos.G1.peticion.strip.wall_vertical_bar_hooked','plantillas.corrida.top_cover.case'):
        assert ruta_prohibida_al_agente(ruta)
        with pytest.raises(ValidationError):
            ProponerEntrada(accion='cambiar_dato',resumen='Cambiar declaración',justificacion='Prueba',
                            cambios=[{'ruta':ruta,'valor':'CUERPO_RIGIDO'}])
    ficha=next(f for f in consultar() if f['id']=='D13-1')
    assert '/api/design-strip' in ficha['contenido'] and 'una sola vez' in ficha['contenido']
