"""Propuesta determinista de toda la planta. No escribe ni aprueba el proyecto."""
from __future__ import annotations

import copy
import json
from collections import Counter, defaultdict
from types import SimpleNamespace

from engine.optimization.ordering import order_key, ORDER_CRITERION_NOTE
from engine.results.status import CheckStatus
from engine.results.calculation_trace import CalculationTraceEntry
from engine.results.vocabulary import status_label
from planta import candidatas, comparador, corrida, doble_lindero, grupo_zapatas, modelo, motor, unidades, verificaciones
from planta.evaluacion import evaluar, fila
from planta.ejes_total import detectar, bordes
from planta.importacion import firma


FRACCION_BALANCE_SISMICO = 0.01   # diagnóstico del programa, no criterio normativo


def balance_sismico(p) -> list[str]:
    """Aviso de diagnóstico: en un caso sísmico (lateral) las reacciones VERTICALES de todos los apoyos suman casi cero.
    Si la suma de los elementos del proyecto no se anula, lo habitual es que falte un apoyo de ETABS (la escalera, un
    nudo sin columna ni muro). Con espectro sin signos (CQC) la suma no se anula y el aviso no aplica. No cambia
    ningún estado."""
    cm = sum(abs(c.P_kN) for e in p.elementos for c in e.cargas if c.tipo == 'CM')
    avisos = []
    for t in ('SX', 'SY'):
        cargas = [c.P_kN for e in p.elementos for c in e.cargas if c.tipo == t]
        if cargas and cm > 0 and abs(sum(cargas)) > FRACCION_BALANCE_SISMICO * cm:
            avisos.append(f'Las cargas verticales del sismo {t} suman {sum(cargas):.2f} {p.unidades.force} entre todos los '
                          'elementos y en un caso lateral deberían sumar casi cero: probablemente falta un apoyo de ETABS '
                          'sin columna ni muro (por ejemplo, la escalera), y con él su carga. Revíselo en «Preparar muros y '
                          'apoyos de una importación EDB». Si su sismo es un espectro sin signos, ignore este aviso.')
    return avisos


POSICIONES_FILA_EXTERIOR = (('centradas', False), ('al ras del lote', True))


def resuelto(ev) -> bool:
    return bool(ev.elegida and ev.estado is not CheckStatus.FAIL)


def motivo_de(ev) -> str:
    return '; '.join(ev.datos_faltantes + ev.motivos + [v for v in (ev.fuera_de_alcance, ev.error_motor) if v])


def elegir_posicion(miembros, opciones):
    """Fila exterior que no toca el lote (2026-11-19): de las posiciones evaluadas [(nombre, ev, notas)], la de menor
    volumen entre las que tienen solución (criterio único de orden). Sin ninguna, la primera, con su motivo.
    Devuelve (nombre, ev, notas, comparación, aviso)."""
    buenas = sorted((o for o in opciones if resuelto(o[1])), key=lambda o: order_key(SimpleNamespace(
        concrete_volume_m3=o[1].elegida.volumen_m3, steel_mass_kg=o[1].elegida.acero_kg), o[0]))
    nombre, ev, notas = buenas[0] if buenas else opciones[0]
    comparacion = dict(regla='T5 fila exterior', miembros=list(miembros), orden_del_motor=[o[0] for o in buenas],
                       opciones=[dict(tipo=o[0], volumen_concreto_m3=o[1].elegida.volumen_m3,
                                      masa_acero_kg=o[1].elegida.acero_kg) for o in buenas],
                       sin_solucion=[dict(tipo=o[0], motivo=motivo_de(o[1])[:300]) for o in opciones if not resuelto(o[1])])
    aviso = ('Fila exterior del edificio sin tocar el lote: sus columnas llevan la viga hacia la fila siguiente y sus '
             'zapatas se evaluaron centradas y al ras del lote. '
             + '; '.join(f"{o[0]}: " + (f"{o[1].elegida.volumen_m3:.2f} m³" if resuelto(o[1]) else 'sin solución')
                         for o in opciones) + (f'. Se propone {nombre}.' if buenas else '.'))
    return nombre, ev, notas, comparacion, aviso


def preparar(datos):
    from api.proyecto_planta import con_defectos_en_unidades
    return modelo.abrir(unidades.regenerar_peticiones(con_defectos_en_unidades(copy.deepcopy(datos))))


def fuentes(proyecto):
    """Un apoyo físico, una sola propiedad documental, aunque tenga varios tipos de carga."""
    propietarios = defaultdict(set)
    for e in proyecto.elementos:
        claves=set()
        for c in e.cargas:
            if c.etabs:
                claves.update(('EDB',c.etabs.archivo.replace('\\','/'),n) for n in c.etabs.apoyos)
            if c.archivo:
                claves.update(('F2K',str(c.archivo.fuentes),n) for n in c.archivo.apoyos)
        for clave in claves:
            propietarios[clave].add(e.id)
    return [dict(via=k[0],archivo=k[1],apoyo=k[2],elementos=sorted(v))
            for k,v in sorted(propietarios.items())]


def _doble(proyecto, lineas):
    """Reutiliza una plantilla declarada. Sin ella, detecta pares sin declarar sus vigas."""
    base=copy.deepcopy(proyecto.plantillas.get('doble_lindero',{}))
    try:
        ms=doble_lindero.miembros(proyecto,base)
        if set(ms)<= {e.id for e in proyecto.elementos}:
            return [(ms,base)]
    except (ValueError,KeyError):
        pass
    pares=[];usadas=set()
    for i,a in enumerate(lineas):
        if a['linea'] in usadas:
            continue
        ea={b for m in a['miembros'] for b in bordes(proyecto,proyecto.elemento(m))}
        for b in lineas[i+1:]:
            if b['linea'] in usadas or a['eje']!=b['eje']:
                continue
            eb={x for m in b['miembros'] for x in bordes(proyecto,proyecto.elemento(m))}
            opuestos=next(((x,y) for x,y in [('X_MIN','X_MAX'),('Y_MIN','Y_MAX')]
                           if x in ea and y in eb and x[0]!=a['eje']),None)
            if opuestos is None:
                opuestos=next(((y,x) for x,y in [('X_MIN','X_MAX'),('Y_MIN','Y_MAX')]
                               if y in ea and x in eb and x[0]!=a['eje']),None)
            if opuestos is None:
                continue
            ca=[proyecto.elemento(m) for m in a['miembros'] if proyecto.elemento(m).tipo=='columna']
            cb=[proyecto.elemento(m) for m in b['miembros'] if proyecto.elemento(m).tipo=='columna']
            import math
            otro='y_m' if opuestos[0][0]=='X' else 'x_m'
            beams=[]
            for c in sorted(ca,key=lambda e:(getattr(e,otro),e.id)):
                destinos=[d for d in cb if math.isclose(getattr(c,otro),getattr(d,otro),abs_tol=1e-9)]
                if len(destinos)==1:
                    beams.append(dict(label=f'Total-E{len(beams)+1}',column_a=c.id,column_b=destinos[0].id,
                                      beam=copy.deepcopy(proyecto.plantillas.get('conectada',{}).get('beam',{}))))
            nueva={k:copy.deepcopy(base[k]) for k in ('top_cover','search','preliminares_habilitados') if k in base}
            nueva.update(line_a=dict(label=a['linea'],edge=opuestos[0],strip={}),
                         line_b=dict(label=b['linea'],edge=opuestos[1],strip={}),beams=beams)
            pares.append((a['miembros']+b['miembros'],nueva))
            usadas.update((a['linea'],b['linea']))
            break
    return pares


def proponer(datos, progreso=None):
    p=preparar(datos)
    progreso=progreso or (lambda **_:None)
    salida=[];evs={};cubiertos=set();sin={};evaluaciones={};comparaciones=[]
    origen=fuentes(p)
    duplicados=[f for f in origen if len(f['elementos'])>1]
    bloqueados={e for f in duplicados for e in f['elementos']}
    def sin_propuesta(ids,motivo,regla):
        for id_ in ids:
            if id_ not in cubiertos:
                sin[id_]=dict(elemento=id_,motivo=motivo,regla=regla,estado=CheckStatus.NOT_VERIFIED.value,
                              status_label=status_label(CheckStatus.NOT_VERIFIED))
    def evaluar_una(t,ms,base=None,clave=None,alternativa=None):
        clave=clave or f'T{len(evaluaciones)+1:04d}'
        progreso(etapa=f'Evaluando {t}: {", ".join(ms)}. El doble lindero puede tardar varios minutos.',
                 evaluaciones=len(evaluaciones),elementos_cubiertos=len(cubiertos),elementos_total=len(p.elementos))
        ev=evaluar(p,clave,t,list(ms),base=base,alternativa_elegida=alternativa)
        evaluaciones[clave]=ev
        return ev
    def guardar(ev,regla,motivo,existente=None):
        if set(ev.miembros)&cubiertos:
            raise ValueError('La propuesta intenta asignar un elemento a dos grupos.')
        if not existente:
            _,faltan=motor.validar_peticion(ev.tipologia,ev.peticion or {})
            if ev.fuera_de_alcance or faltan:
                sin_propuesta(ev.miembros,ev.fuera_de_alcance or '; '.join(faltan),regla)
                return
        f=fila(ev)
        # Un fallo de entrada no recibe un estado de ingeniería favorable.
        f['estado']=f['estado'] or CheckStatus.NOT_VERIFIED.value
        f['status_label']=f['status_label'] or status_label(CheckStatus.NOT_VERIFIED)
        from planta.pendientes_total import extraer
        from planta.barras import efectivos
        traza_motor,pendientes_motor=extraer(ev)
        supuestos=[]
        for miembro in ev.miembros:
            barra=efectivos(p.elemento(miembro))
            campos=[('barra vertical '+str(barra[campo]) if campo=='vertical_bar' else 'con gancho' if barra[campo] else 'sin gancho')
                    for campo in ('vertical_bar','vertical_bar_hooked')
                    if barra[campo+'_origin']=='supuesto_agente']
            if campos:
                supuestos.append(f'SUPUESTO · {miembro}: '+', '.join(campos))
        supuestos += [t.description+': '+t.equation_substituted for t in ev.traza if t.description.startswith('SUPUESTO')]
        if ev.tipologia=='grupo_zapatas' and ev.elegida:
            fila_motor=ev.elegida.fila
            # La geometría hallada queda en el grupo: después se verifica, no se busca otra vez.
            ev.peticion=grupo_zapatas.fijar_geometria(ev.peticion,fila_motor)
            f['detalle']=dict(
                zapatas=[{k:z.get(k) for k in ('label','B_m','L_m','h_m','rebar_x_label','rebar_y_label','top_rebar_x_label',
                                                'top_rebar_y_label','status_label')} for z in fila_motor['footings']],
                vigas=[{k:v.get(k) for k in ('label','axis','b_m','h_m','rigid','free_span_m','Mu_negative_kNm','Mu_positive_kNm',
                                             'Vu_kN','As_negative_m2','As_positive_m2','top_bars_label','bottom_bars_label',
                                             'stirrups_label','Vu_design_kN','anchorage','status_label')}
                       for v in fila_motor['beams']],
                planilla=fila_motor.get('steel_schedule') or [],
                planilla_total_kg=fila_motor.get('steel_schedule_total_kg'),
                planilla_notas=fila_motor.get('steel_schedule_notes') or [],
                declaraciones=dict(ev.peticion.get('plantilla') or {}),
                despegue_en_resistencia=bool(ev.peticion.get('despegue_en_resistencia')))
        f.update(id=ev.clave,regla=regla,motivo=motivo,peticion=ev.peticion,
                 traza_motor=traza_motor,pendientes_motor=pendientes_motor,supuestos=supuestos,
                 existente=existente,pendientes=[*ev.datos_faltantes,*ev.motivos,
                   *([ev.fuera_de_alcance] if ev.fuera_de_alcance else []),
                   *([ev.error_motor] if ev.error_motor else []),
                   *[t.description+' '+t.hypotheses[-1] for t in ev.traza if t.status is CheckStatus.NOT_VERIFIED],
                   *[v['que']+' '+v['comoResolver'] for v in pendientes_motor]])
        salida.append(f);evs[ev.clave]=ev;cubiertos.update(ev.miembros)
        for m in ev.miembros:
            sin.pop(m,None)
    for e in sorted(p.elementos,key=lambda e:e.id):
        if e.id in bloqueados:
            sin_propuesta([e.id],'El archivo asigna el mismo apoyo a varios elementos. Revise su pertenencia.','DATOS')
        elif e.fuera_de_alcance:
            sin_propuesta([e.id],'Placa irregular fuera de alcance.','ALCANCE')
        elif not e.cargas:
            sin_propuesta([e.id],'El elemento no tiene cargas importadas o declaradas.','DATOS')
    # Los grupos previamente decididos se conservan; este botón no los reemplaza.
    for g in sorted(p.grupos,key=lambda g:g.id):
        if g.aprobacion.estado=='rechazado':
            continue
        if set(g.miembros)&(bloqueados|set(sin)):
            sin_propuesta(g.miembros,'El grupo activo contiene miembros con datos pendientes.','EXISTENTE')
            continue
        guardar(evaluar_una(g.tipologia,g.miembros,g.peticion,g.id,g.alternativa_elegida),'EXISTENTE',
                'Se conserva la agrupación existente del proyectista.',g.id)
    # T5 (E7 a E9): sistemas de zapatas unidas por vigas, con los muros y apoyos que descansan en ellas. Lo que el
    # motor no resuelve como sistema queda libre para las reglas anteriores (T1, R1, T3, T4).
    sistemas_t5, fuera_t5 = grupo_zapatas.sistemas(p, ocupados=cubiertos | set(sin))
    notas_t5 = []
    t5_sin_solucion = {}

    def con_fusion(s, base_t5):
        """AC-7: si quedan vigas rígidas con ℓn < 4h en una dirección de §21.4/§21.5, se funden sus zapatas y se
        vuelve a calcular, hasta MAX_FUSIONES rondas."""
        ev = evaluar_una('grupo_zapatas', s.miembros, base_t5)
        notas = []
        for _ in range(grupo_zapatas.MAX_FUSIONES):
            cortas = grupo_zapatas.vigas_cortas(p, ev.resultado.respuesta if ev.resultado else None)
            if not cortas:
                break
            fundida = grupo_zapatas.fundir(p, base_t5, cortas)
            if grupo_zapatas.colapsa(fundida):
                # Solución A (2026-11-24): fundir dejaría una sola zapata (una platea). No se funde: se entrega el sistema
                # con las vigas cortas NO VERIFICADAS. Con ℓn < 4h no son elementos de §21.4 ni de §21.5, así que el
                # sistema se evalúa sin esa exigencia (queda NO VERIFICADA, como sin declarar).
                base_t5 = dict(base_t5, **{grupo_zapatas.SIN_EXIGENCIA_SISMICA: True})
                ev = evaluar_una('grupo_zapatas', s.miembros, base_t5)
                ev.traza.append(grupo_zapatas.traza_platea(
                    p, ev.elegida.fila if ev.elegida else None, cortas, ev.clave))
                notas.append(f'AC-7 no se aplicó: fundir las {len(cortas)} vigas cortas uniría todas las zapatas en una '
                             'sola (platea, fuera del alcance). Se entrega el sistema con esas vigas NO VERIFICADAS y sin '
                             'la exigencia sísmica de §21.12.3.3, que no les corresponde; conviene evaluar una losa de '
                             'cimentación.')
                break
            base_t5 = fundida
            notas.append('Zapatas fundidas en combinadas por vigas cortas (AC-7): ' + '; '.join(m for _, _, m in cortas)[:400])
            ev = evaluar_una('grupo_zapatas', s.miembros, base_t5)
        return ev, notas

    def resolver_t5(s, base_t5):
        ev, fusiones = con_fusion(s, base_t5)
        if not resuelto(ev) and not base_t5['plantilla'].get('factored_uplift_declared'):
            # Sin solución con el criterio estricto del despegue: se propone la de contacto total en servicio, que queda
            # NO VERIFICADA hasta que el proyectista declare esa lectura (CLAUDE.md §3: la decisión es suya).
            estricto = motivo_de(ev)
            base_t5 = dict(base_t5, despegue_en_resistencia=True)
            ev2, fusiones2 = con_fusion(s, base_t5)
            if resuelto(ev2):
                return ev2, fusiones2 + ['Con el criterio estricto del despegue no hubo solución (' + estricto[:300] + '). '
                                         'La propuesta exige contacto total en servicio y admite despegue parcial en '
                                         'resistencia: requiere su declaración.']
        return ev, fusiones

    for s in sistemas_t5:
        base_t5 = grupo_zapatas.base_de_sistema(p, s)
        if grupo_zapatas.con_fila_exterior(base_t5):
            # Fila exterior que no toca el lote (2026-11-19): su zapata centrada o al ras del lote, la de menor volumen.
            opciones = [(nombre, *resolver_t5(s, grupo_zapatas.posicion_al_lote(base_t5, al_lote)))
                        for nombre, al_lote in POSICIONES_FILA_EXTERIOR]
            _, ev, notas, comparacion, aviso = elegir_posicion(s.miembros, opciones)
            comparaciones.append(comparacion)
            notas_t5 += [*notas, aviso]
        else:
            ev, notas = resolver_t5(s, base_t5)
            notas_t5 += notas
        if ev.elegida and ev.estado is not CheckStatus.FAIL:
            guardar(ev, 'T5', 'Zapatas unidas por vigas en X y en Y (' + ', '.join(s.reglas) + '): cada columna con su zapata, '
                    'los muros y apoyos descansan en las vigas o en la zapata bajo muro.')
        else:
            motivo = motivo_de(ev)
            notas_t5.append(f"Sistema de zapatas y vigas {', '.join(s.miembros)} sin solución: {motivo[:600]}")
            for m in s.miembros:
                t5_sin_solucion[m] = motivo
    lineas=corrida.lineas(p)
    dobles=_doble(p,[l for l in lineas if not l['error']])
    reservados={m for ms,_ in dobles for m in ms} | {m for l in lineas for m in l['miembros']}
    validos=[e for e in sorted(p.elementos,key=lambda e:e.id) if e.id not in cubiertos|set(sin)|reservados]
    aisladas={e.id:evaluar_una('aislada',[e.id]) for e in validos
              if e.tipo in ('columna','placa') and not bordes(p,e)}
    # R1 se evalúa antes de aceptar aisladas que interfieren. Se usa el mismo comparador geométrico.
    cs=candidatas.listar(p,aisladas)
    r1=[c for c in cs['candidatas'] if c['regla']=='R1']
    combinadas=[]
    for c in r1:
        if set(c['miembros'])&cubiertos:
            continue
        ev=evaluar_una('combinada',c['miembros'])
        if ev.elegida and ev.estado is not CheckStatus.FAIL:
            aa=[aisladas[m] for m in c['miembros']]
            inter_local=comparador._interferencias(aa,comparador._holgura_m(p))
            estado_aisladas,_=comparador._estado_conjunto(aa,inter_local)
            alternativas=[('combinada',ev.elegida.volumen_m3,ev.elegida.acero_kg)]
            if all(a.elegida for a in aa) and estado_aisladas is not CheckStatus.FAIL:
                alternativas.append(('aisladas',sum(a.elegida.volumen_m3 for a in aa),sum(a.elegida.acero_kg for a in aa)))
            alternativas.sort(key=lambda v:order_key(SimpleNamespace(
                concrete_volume_m3=v[1],steel_mass_kg=v[2]),v[0]))
            comparaciones.append(dict(regla='R1',miembros=c['miembros'],orden_del_motor=[v[0] for v in alternativas],
                                       opciones=[dict(tipo=v[0],volumen_concreto_m3=v[1],masa_acero_kg=v[2]) for v in alternativas]))
            if alternativas[0][0]=='combinada':
                combinadas.append((ev,c))
    combinadas.sort(key=lambda v:order_key(SimpleNamespace(concrete_volume_m3=v[0].elegida.volumen_m3,
                                  steel_mass_kg=v[0].elegida.acero_kg),','.join(v[0].miembros)))
    for ev,c in combinadas:
        if not set(ev.miembros)&cubiertos:
            guardar(ev,'R1',c['motivo'])
    for id_,ev in sorted(aisladas.items()):
        if id_ not in cubiertos:
            if ev.elegida:
                guardar(ev,'T1','Columna interior: primera aislada del motor que cabe. Las interferencias se comprueban en el conjunto.')
            else:
                sin_propuesta([id_],'; '.join(ev.datos_faltantes+ev.motivos+[v for v in [ev.fuera_de_alcance,ev.error_motor] if v]) or
                              'No se obtuvo una aislada admisible en la búsqueda declarada.','T1')
    for ms,base in dobles:
        if set(ms)&(cubiertos|set(sin)):
            sin_propuesta(ms,'El sistema de doble lindero contiene miembros ocupados o pendientes.','T3')
            continue
        guardar(evaluar_una('doble_lindero',ms,base),'T3',
                'Alternativa disponible: doble lindero con corridas armadas. El eje E1 y la corrida ciclópea esperan al motor.')
    for l in lineas:
        ms=l['miembros']
        if set(ms)&cubiertos:
            continue
        if set(ms)&set(sin):
            continue
        if any(bordes(p,p.elemento(m)) for m in ms):
            sin_propuesta(ms,'Línea de lindero sin sistema de doble lindero representable con los contratos y declaraciones actuales.','T3')
        elif l['error']:
            sin_propuesta(ms,l['error'],'T4')
        else:
            guardar(evaluar_una('corrida',ms),'T4','Muro interior: corrida armada con sus nudos originales, una sola vez.')
    for e in sorted(p.elementos,key=lambda e:e.id):
        if e.id not in cubiertos|set(sin):
            if e.id in t5_sin_solucion:
                # La causa real, no un «no representable» que la esconde.
                sin_propuesta([e.id],'El sistema de zapatas y vigas que lo incluye no tuvo solución: '
                              +t5_sin_solucion[e.id][:400],'T5')
                continue
            motivo=('Apoyo sin sección: requiere una agrupación combinada declarada; no se inventa una columna.' if e.tipo=='apoyo_sin_seccion'
                    else 'No existe una agrupación representable con los datos y las tipologías disponibles.')
            sin_propuesta([e.id],motivo,'ALCANCE')
    inter=[]
    for i,a in enumerate(salida):
        for b in salida[i+1:]:
            if not evs[a['id']].huellas or not evs[b['id']].huellas:
                continue
            holgura,declarada=comparador._holgura_m(p)
            t=verificaciones.interferencia(a['id'],evs[a['id']].huellas,b['id'],evs[b['id']].huellas,holgura,declarada)
            inter.append(dict(grupos=[a['id'],b['id']],**t.model_dump(mode='json')))
            for f in (a,b):
                f['estado']=CheckStatus.worst([CheckStatus(f['estado']),t.status]).value
                f['status_label']=status_label(CheckStatus(f['estado']),f['open_tbds'])
                f['traza'].append(t.model_dump(mode='json'))
                if t.status not in (CheckStatus.PASS,CheckStatus.INFO):
                    f['pendientes'].append(t.description+' '+t.hypotheses[-1])
    from planta.edb_planta import archivo
    doc=archivo(p)
    edb_sin_archivo=any(f['via']=='EDB' for f in origen) and doc is None
    apoyos_sin_elemento=[]
    if doc:
        usados={n for ns in doc['asignacion'].values() for n in ns}
        apoyos_sin_elemento=sorted(a['nombre'] for a in doc['lectura']['apoyos'] if a['nombre'] not in usados)
    estados=[CheckStatus(g['estado']) for g in salida]
    tbds=sorted({t for g in salida for t in g['open_tbds']})
    if tbds:
        estados.append(CheckStatus.NOT_VERIFIED)
    if sin or apoyos_sin_elemento or edb_sin_archivo or not p.elementos:
        estados.append(CheckStatus.NOT_VERIFIED)
    if duplicados:
        estados.append(CheckStatus.FAIL)
    estado=CheckStatus.worst(estados)
    completa=bool(p.elementos) and not sin and not apoyos_sin_elemento and not edb_sin_archivo and all(g['alternativa'] for g in salida)
    resumen=dict(completo=completa,numero_grupos=len(salida),
        volumen_concreto_m3=sum(g['volumen_concreto_m3'] or 0 for g in salida) if completa else None,
        masa_acero_kg=sum(g['masa_acero_kg'] or 0 for g in salida) if completa else None,
        volumen_parcial_m3=sum(g['volumen_concreto_m3'] or 0 for g in salida),
        acero_parcial_kg=sum(g['masa_acero_kg'] or 0 for g in salida),
        piezas_por_tipologia=dict(sorted(Counter(g['tipologia'] for g in salida for h in g['huellas'] if not h['pieza'].startswith('viga_')).items())),
        numero_vigas=sum(h['pieza'].startswith('viga_') for g in salida for h in g['huellas']))
    resultado=dict(revision_proyecto=firma(datos),grupos=salida,sin_propuesta=[sin[k] for k in sorted(sin)],
        estado=estado.value,status_label=status_label(estado,tbds),interferencias=inter,resumen=resumen,
        cobertura=dict(elementos=sorted(cubiertos),sin_propuesta=sorted(sin),fuentes=origen,duplicados=duplicados,
                       apoyos_sin_elemento=apoyos_sin_elemento,edb_sin_archivo_nodal=edb_sin_archivo),
        geometria=dict(lote_m=verificaciones.lote_si(p),elementos=[dict(id=e.id,poligonos_m=verificaciones.secciones_si(p,e)) for e in p.elementos]),
        preparacion_futura=detectar(p),criterio_orden=ORDER_CRITERION_NOTE,
        comparaciones=comparaciones,
        avisos=['Reglas del programa, sin API de Anthropic. La propuesta requiere revisión y aprobación.',
                'T5: el lindero y los muros con columnas se resuelven con zapatas unidas por vigas (E7 a E9). La '
                'sección de las vigas la propone la búsqueda; la rigidez (E.060 §15.2.6) y el punzonamiento con la columna '
                'en tracción (L9) los declara el proyectista.',
                *notas_t5,
                'R1 compara opciones locales por parejas y elige secuencialmente en el orden del motor; la búsqueda no es exhaustiva.',
                *(['Las cargas vienen de un modelo EDB que no se preparó: abra «Preparar muros y apoyos de una importación '
                   'EDB» para incorporar los apoyos de ETABS que no tienen columna ni muro (por ejemplo, la escalera) y '
                   'confirmar los muros de albañilería. Sin eso no se puede comprobar que no falte ningún apoyo.']
                  if edb_sin_archivo else []),
                *balance_sismico(p),
                *cs['umbrales_faltantes']],
        aviso_e030_65_1=comparador.aviso_e030_65_1(p))
    lista=[m for g in salida for m in g['miembros']]+list(sin)
    if sorted(lista)!=sorted(e.id for e in p.elementos):
        raise ValueError('La propuesta no conserva una cobertura única de los elementos.')
    resultado['traza_cobertura']=[CalculationTraceEntry(
        id='planta_total.cobertura',scope='proyecto',description='Cada elemento aparece una sola vez en grupos o sin propuesta',
        equation_symbolic='∀e: N_grupos(e) + N_sin_propuesta(e) = 1',
        equation_substituted=f'Elementos={len(p.elementos)}; en grupos={len(cubiertos)}; sin propuesta={len(sin)}; identificadores={sorted(lista)}',
        result_value=len(lista),result_unit='elementos',status=CheckStatus.PASS,
        hypotheses=['Se auditan los elementos presentes en esta revisión del proyecto.',
                    'Estar cubierto por un grupo propuesto no acredita su conformidad ni lo aprueba.'],
        code_name='N/A (contrato de datos)',code_reference='Fase 14, encargo 1.1').model_dump(mode='json'),
        CalculationTraceEntry(id='planta_total.nudos',scope='proyecto',description='Fuentes de carga con propietario único',
        equation_symbolic='N_duplicados = 0; N_sin_elemento = 0',
        equation_substituted=f'Fuentes registradas={len(origen)}; duplicadas={len(duplicados)}; apoyos EDB sin elemento={apoyos_sin_elemento}',
        result_value=len(duplicados)+len(apoyos_sin_elemento),result_unit='fuentes pendientes',
        status=CheckStatus.FAIL if duplicados else CheckStatus.NOT_VERIFIED if apoyos_sin_elemento or edb_sin_archivo else CheckStatus.INFO,
        hypotheses=['Se identifican los apoyos a partir de su archivo y su origen, sin sumar otra vez los tipos CM/CV/SX/SY.',
                    'Las cargas manuales no acreditan correspondencia con un archivo externo ausente.',
                    'Las corridas usan nudos originales y no suman también los paños agregados.'],
        code_name='N/A (contrato de datos)',code_reference='Fase 14, encargo 1.1 y parte 2').model_dump(mode='json')]
    resultado['id']='total-'+firma(resultado)
    return resultado


def aplicar(datos, propuesta):
    if firma(datos)!=propuesta['revision_proyecto']:
        raise ValueError('La propuesta está obsoleta. El proyecto cambió; calcule de nuevo.')
    p=preparar(datos)
    salida=modelo.guardar(p)
    for g in propuesta['grupos']:
        if g['existente']:
            continue
        ids={v['id'] for v in salida['grupos']}
        gid=next(f'G{i}' for i in range(1,100000) if f'G{i}' not in ids)
        salida['grupos'].append(dict(id=gid,tipologia=g['tipologia'],miembros=g['miembros'],peticion=g['peticion'],
            alternativa_elegida=g['alternativa'],aprobacion=dict(estado='pendiente'),
            propuesta=dict(origen='regla',regla=g['regla'],justificacion=g['motivo'])))
    from planta.manual import registrar
    return registrar(unidades.regenerar_peticiones(salida),'aplicar_cimentacion_total',
        'Propuesta del programa aplicada como grupos pendientes.',
        json.dumps(dict(propuesta=propuesta['id'],status_label=propuesta['status_label'],
            aprobacion='Todos los grupos nuevos permanecen pendientes del proyectista.',
            grupos=[{k:g[k] for k in ('id','miembros','tipologia','regla','motivo','status_label','estado_motor','alternativa','pendientes','supuestos')}
                    for g in propuesta['grupos']],sin_propuesta=propuesta['sin_propuesta']),ensure_ascii=False,sort_keys=True))
