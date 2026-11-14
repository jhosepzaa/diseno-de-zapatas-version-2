"""Detección geométrica para la fase 14, independiente del futuro DTO del motor."""
from __future__ import annotations

import math

from engine.units.unit_registry import to_si
from planta.verificaciones import lote_si, secciones_si


def bordes(proyecto, elemento):
    lote = lote_si(proyecto)
    if not lote:
        return []
    puntos = [v for h in secciones_si(proyecto, elemento) for v in h]
    xs, ys = [p[0] for p in lote], [p[1] for p in lote]
    limites = dict(X_MIN=min(xs), X_MAX=max(xs), Y_MIN=min(ys), Y_MAX=max(ys))
    salida=[]
    for nombre,limite in limites.items():
        eje=0 if nombre[0]=='X' else 1
        if any(math.isclose(p[eje],limite,rel_tol=1e-9,abs_tol=1e-9) for p in puntos):
            # Solo lados rectos del lote, no la caja envolvente de un terreno irregular.
            if any(math.isclose(a[eje],limite,abs_tol=1e-9) and math.isclose(b[eje],limite,abs_tol=1e-9)
                   for a,b in zip(lote,lote[1:]+lote[:1])):
                salida.append(nombre)
    return salida


def detectar(proyecto):
    cols=sorted((e for e in proyecto.elementos if e.tipo=='columna'),key=lambda e:e.id)
    ejes=[]
    u=proyecto.unidades.length
    for direccion in ('X','Y'):
        otro='y_m' if direccion=='X' else 'x_m'
        coord='x_m' if direccion=='X' else 'y_m'
        filas=[]
        for c in cols:
            t=to_si(getattr(c,otro),'length',u)
            fila=next((f for f in filas if math.isclose(f[0],t,rel_tol=1e-9,abs_tol=1e-9)),None)
            if fila is None:
                fila=[t,[]]; filas.append(fila)
            fila[1].append(c)
        for t,fila in sorted(filas,key=lambda f:f[0]):
            fila=sorted(fila,key=lambda e:(getattr(e,coord),e.id))
            if len(fila)<2:
                continue
            extremos=[bordes(proyecto,fila[0]),bordes(proyecto,fila[-1])]
            if not any(b.startswith(direccion) for bs in extremos for b in bs):
                continue
            ejes.append(dict(direccion=direccion,coordenada_transversal_m=t,
                columnas=[e.id for e in fila],extremos=extremos,
                disponible_en_motor=False,
                pendiente='El eje de zapatas conectadas E1/E2 está pendiente de entrega del motor.'))
    tramos=[]
    for m in sorted((e for e in proyecto.elementos if e.tipo=='muro'),key=lambda e:e.id):
        tramos.append(dict(elemento=m.id,linea=m.linea_fuente,
            seccion_m=[to_si(m.seccion.bx_m,'length',u),to_si(m.seccion.by_m,'length',u)],
            huellas_m=secciones_si(proyecto,m),
            disponible_ciclopeo=False,
            pendiente='Corrida ciclópea/simple pendiente del contrato del motor.'))
    return dict(ejes=ejes,tramos_muro=tramos)
