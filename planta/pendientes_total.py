"""Pendientes de la alternativa efectiva: usa la tabla común de navegación de la API."""
from api.pendientes import ContextoPendientes, pendientes_no_verificado


def extraer(ev):
    respuesta=ev.resultado.respuesta if ev.resultado else None
    traza=[]
    if respuesta and ev.elegida:
        if ev.tipologia in ('aislada','combinada','corrida','doble_lindero'):
            traza=next((a.get('trace',[]) for a in respuesta.get('top',[]) if a.get('id')==ev.elegida.id),[])
        elif ev.tipologia == 'grupo_zapatas':
            traza=respuesta.get('trace',[])
        elif (respuesta.get('accepted') or [{}])[0].get('id')==ev.elegida.id:
            traza=respuesta.get('trace',[])
    p=ev.peticion or {}
    columnas=p.get('columns') or [p.get('exterior') or {},p.get('interior') or {}]
    por_casos=bool(p.get('load_cases')) or any(c.get('load_cases') for c in columnas)
    ctx=ContextoPendientes(modoDirecto=not por_casos,
        muDeclarado=(p.get('soil') or {}).get('mu_friction_soil_concrete') is not None,
        factorPesoVigaDeclarado=(p.get('beam') or {}).get('self_weight_dead_load_factor') is not None)
    pendientes=[v.model_dump(mode='json') for v in pendientes_no_verificado(traza,ctx)]
    if ev.elegida and not traza:
        pendientes.append(dict(que='La traza completa de esta alternativa no viaja en la respuesta del motor.',
            comoResolver='Consulte el grupo en Cimentaciones y solicite su detalle; el estado del motor se conserva.'))
    return traza,pendientes
