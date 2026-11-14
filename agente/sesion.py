"""Sesión del agente: el proyecto, lo que leyó y comparó, sus tarjetas, y las ocho herramientas.

Cada herramienta valida su entrada con el modelo de `planta/herramientas.py` (el mismo esquema
que ve el modelo de lenguaje) y llama a una función determinista de `planta/` o `etabs/`.
Ninguna escribe en el proyecto: solo `responder_tarjeta`, que es la acción del proyectista
(Aceptar / Rechazar), lo cambia y deja el registro (DI-12).
"""

from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from pydantic import ValidationError

from engine.results.status import CheckStatus
from planta import candidatas, comparador, derivacion, herramientas, modelo, motor
from planta.evaluacion import Evaluacion, base_de, evaluar, ordenar_miembros

def _ahora() -> datetime:
    return datetime.now(timezone.utc)


class ErrorHerramienta(Exception):
    """Error que vuelve al modelo como `tool_result` con `is_error`."""


class ProyectoDesactualizado(ValueError):
    """La petición o la propuesta corresponde a otra versión de los datos."""


@dataclass
class Tarjeta:
    id: str
    propuesta: herramientas.ProponerEntrada
    creada_en: datetime
    estado: str = "pendiente"       # pendiente | aceptada | rechazada
    respondida_en: datetime | None = None
    error: str | None = None
    revision_proyecto: str | None = None
    detalle_lindero: dict | None = None
    detalle_importacion: dict | None = None

    def a_json(self) -> dict:
        return {"id": self.id, "estado": self.estado, "creada_en": self.creada_en.isoformat(),
                "respondida_en": self.respondida_en.isoformat() if self.respondida_en else None,
                "error": self.error, "revision_proyecto": self.revision_proyecto,
                **self.propuesta.model_dump(mode="json"), 'detalle_lindero': self.detalle_lindero,
                'detalle_importacion':self.detalle_importacion}


@dataclass
class Sesion:
    proyecto: dict
    lecturas: dict[str, Any] = field(default_factory=dict)            # id → LecturaEtabs
    correspondencias: dict[str, Any] = field(default_factory=dict)    # id de lectura → Correspondencia confirmada
    evaluaciones: dict[str, Evaluacion] = field(default_factory=dict)
    tarjetas: dict[str, Tarjeta] = field(default_factory=dict)
    mensajes: list = field(default_factory=list)                      # historial con el modelo
    en_curso: str | None = None                                       # herramienta que corre ahora (indicador)
    revisiones_lindero: dict[str, dict] = field(default_factory=dict)   # id → documento previsualizado, nunca aplicado por el modelo
    lecturas_archivos: dict[str, dict] = field(default_factory=dict)
    importaciones_archivos: dict[str, dict] = field(default_factory=dict)

    def __post_init__(self):
        self.proyecto = modelo.guardar(modelo.abrir(self.proyecto))

    @property
    def revision_proyecto(self) -> str:
        """Identidad de los datos; no es un estado ni un parámetro de ingeniería."""
        contenido = json.dumps(self.proyecto, sort_keys=True, ensure_ascii=False,
                               separators=(",", ":"), allow_nan=False)
        return hashlib.sha256(contenido.encode("utf-8")).hexdigest()

    def _p(self) -> modelo.Proyecto:
        return modelo.abrir(self.proyecto)

    # ------------------------------------------------------------ herramientas

    def ejecutar(self, nombre: str, entrada: dict) -> dict:
        h = {x.nombre: x for x in herramientas.HERRAMIENTAS}.get(nombre)
        if h is None:
            raise ErrorHerramienta(f"La herramienta «{nombre}» no existe.")
        try:
            datos = h.entrada.model_validate(entrada)
        except ValidationError as exc:
            raise ErrorHerramienta(f"Entrada no válida para {nombre}: {exc.errors(include_url=False, include_context=False)}")
        try:
            return getattr(self, "_" + nombre)(datos)
        except (ErrorHerramienta, ProyectoDesactualizado):
            raise
        except Exception as exc:
            raise ErrorHerramienta(
                f"Fallo interno de {nombre}. No se pudo completar la herramienta; revise los datos "
                "o informe el fallo. No suponga un resultado de ingeniería."
            ) from exc

    def _leer_proyecto(self, d: herramientas.LeerProyectoEntrada) -> dict:
        from agente.conocimiento import consultar

        p = self._p()
        salida = {k: v for k, v in self.proyecto.items()
                  if d.secciones is None or k in d.secciones or k in ("nombre", "unidades")}
        if 'registro' in salida:
            # El archivo conserva toda la evidencia; no reenviar cientos de kB de lectura
            # documental al modelo en cada consulta del proyecto.
            salida['registro']=[{**r,'justificacion':'Lectura fuente, configuración SI y trazas completas archivadas en el proyecto; consultar leer_etabs para revisar los datos originales.',
                                'detalle_archivado':True} if r.get('accion') in ('importar_f2k_excel','preparar_edb_planta') else r
                               for r in salida['registro']]
        salida["aviso_e030_65_1"] = comparador.aviso_e030_65_1(p)
        salida["fuera_de_alcance"] = [e.id for e in p.elementos if e.fuera_de_alcance]
        salida["sin_cargas"] = [e.id for e in p.elementos if not e.cargas]
        from planta.lindero_modelo import vigente
        salida['revision_lindero_vigente'] = vigente(p.revision_lindero, p.terreno.lote.vertices if p.terreno.lote else [])
        salida["tarjetas_pendientes"] = [t.a_json() for t in self.tarjetas.values() if t.estado == "pendiente"]
        salida["conocimiento_contextual"] = consultar()
        from agente.memoria import contexto
        salida['memoria_revisada']=contexto(p)
        from planta.barras import efectivos
        salida['barras_verticales_efectivas'] = [efectivos(e) for e in p.elementos if not e.fuera_de_alcance]
        from planta.preliminares import catalogo, HABILITADOS
        salida['criterios_preliminares_vigas'] = {
            **catalogo(), 'habilitados':bool(p.plantillas.get('doble_lindero',{}).get(HABILITADOS)),
            'activacion':'proponer/cambiar_dato con plantillas.doble_lindero.preliminares_habilitados = true'}
        if d.revisar_lindero is not None or d.estimar_alineacion:
            from planta.alineacion import estimar
            from planta.linderos import vista_previa
            doc = d.revisar_lindero or (p.revision_lindero.documento if p.revision_lindero else None)
            if doc is None:
                raise ErrorHerramienta('Falta un documento de lindero con referencias CAD/modelo.')
            try:
                if d.estimar_alineacion:
                    a = estimar(doc.alineacion.referencias if doc.alineacion else [])
                    doc = doc.model_copy(update={'alineacion': a})
                vista = vista_previa(doc, p.terreno.lote.vertices if p.terreno.lote else [],
                                     self.proyecto['elementos'], p.unidades.length)
            except (ValueError, OverflowError) as exc:
                raise ErrorHerramienta(str(exc)) from exc
            rid = f'R{len(self.revisiones_lindero) + 1}'
            self.revisiones_lindero[rid] = {'documento': doc.model_dump(mode='json'),
                                          'revision_proyecto': self.revision_proyecto}
            salida['revision_lindero_propuesta'] = {'id': rid, **vista}
        return salida

    def _leer_etabs(self, d: herramientas.LeerEtabsEntrada) -> dict:
        if d.archivo.lower().endswith('.f2k'):
            from etabs.intercambio import leer as leer_archivos
            if not d.ruta_excel or d.correspondencia_archivos is None:
                raise ErrorHerramienta('F2K requiere el Excel y la correspondencia de casos/hojas declarada.')
            try:
                lectura=leer_archivos(d.archivo,d.ruta_excel,d.correspondencia_archivos)
            except (ValueError,OSError,OverflowError) as exc:
                raise ErrorHerramienta(str(exc)) from exc
            ids=set(d.apoyos_archivos or lectura['agrupacion_geometrica']['apoyos_sin_seccion_ni_linea'])
            if ids-lectura['apoyos'].keys(): raise ErrorHerramienta('Apoyos solicitados no presentes en el archivo.')
            aid=f'A{len(self.lecturas_archivos)+1}'; self.lecturas_archivos[aid]=lectura
            vista=None
            if d.archivo_geometria:
                from pathlib import Path
                from planta.importacion import ConfiguracionImportacion, vista_previa
                try:
                    cfg=ConfiguracionImportacion.model_validate_json(Path(d.archivo_geometria).read_text(encoding='utf8'))
                    vista=vista_previa(self.proyecto,lectura,cfg)
                    self.importaciones_archivos[aid]=dict(geometria=d.archivo_geometria,vista=vista)
                except (ValueError,OSError) as exc: raise ErrorHerramienta(str(exc)) from exc
            return {'lectura':aid,'resumen':{
                'apoyos':len(lectura['apoyos']),'vectores':len(lectura['reacciones_por_apoyo_y_caso']),
                'fuentes':lectura['fuentes'],'avisos':lectura['avisos'],
                'agrupacion_geometrica':lectura['agrupacion_geometrica'],
                'apoyos_solicitados':{k:v for k,v in lectura['apoyos'].items() if k in ids},
                'reacciones_solicitadas':[r for r in lectura['reacciones_por_apoyo_y_caso'] if r['apoyo'] in ids]},
                'propuesta':{'solo_revision':True,'importacion':vista,
                            'motivo':'Para aplicar esta vista, proponer importar_archivos; requiere tarjeta Aceptar/Rechazar. Sin geometría declarada, solo se revisan fuentes.'}}
        from etabs import correspondencia
        from etabs.lector_api22 import leer

        try:
            lectura = leer(d.archivo, d.casos)
        except (PermissionError, ValueError, FileNotFoundError, RuntimeError) as exc:
            raise ErrorHerramienta(str(exc))
        lid = f"L{len(self.lecturas) + 1}"
        self.lecturas[lid] = lectura
        return {"lectura": lid, "resumen": lectura.resumen(), "propuesta": correspondencia.proponer(lectura)}

    def _listar_candidatas(self, d: herramientas.ListarCandidatasEntrada) -> dict:
        p = self._p()
        ids = d.elementos or [e.id for e in p.elementos]
        aisladas = {}
        for i in ids:
            try:
                e = p.elemento(i)
            except KeyError:
                raise ErrorHerramienta(f"El elemento «{i}» no existe.")
            if e.fuera_de_alcance:
                continue
            ev = evaluar(p, f"A.{i}", "aislada", [i])
            aisladas[i] = self.evaluaciones[ev.clave] = ev
        return candidatas.listar(p, aisladas)

    def _comparar_alternativas(self, d: herramientas.CompararAlternativasEntrada) -> dict:
        opciones = [[a.model_dump() for a in o] for o in d.opciones]
        return comparador.comparar(self._p(), opciones, registro=self.evaluaciones)

    def _disenar_planta(self, d: herramientas.DisenarPlantaEntrada) -> dict:
        return comparador.disenar_planta(self._p(), d.grupos, registro=self.evaluaciones)

    def _leer_pendientes(self, d: herramientas.LeerPendientesEntrada) -> dict:
        from api.pendientes import ContextoPendientes, pendientes_no_verificado

        evs = ([self._evaluacion(d.grupo)] if d.grupo else list(self.evaluaciones.values()))
        pendientes = []
        for ev in evs:
            for t in ev.traza:
                if t.status is CheckStatus.NOT_VERIFIED:
                    pendientes.append({"grupo": ev.clave, "scope": t.scope, "id": t.id, "descripcion": t.description,
                                       "open_tbd": t.open_tbd, "accion_que_lo_resuelve": t.hypotheses[-1]})
            traza_motor = _traza_motor(ev)
            peticion = ev.peticion or {}
            columnas = peticion.get('columns') or [peticion.get('exterior') or {}, peticion.get('interior') or {}]
            por_casos = bool(peticion.get('load_cases')) or any(c.get('load_cases') for c in columnas)
            contexto = ContextoPendientes(
                modoDirecto=not por_casos,
                muDeclarado=(peticion.get('soil') or {}).get('mu_friction_soil_concrete') is not None,
                factorPesoVigaDeclarado=(peticion.get('beam') or {}).get('self_weight_dead_load_factor') is not None,
            )
            acciones = {(p.ambito, p.clave.removeprefix(f'{p.ambito or ""}:')): p
                        for p in pendientes_no_verificado(traza_motor, contexto)}
            for t in traza_motor:
                if t.get("status") == "NO VERIFICADO":
                    accion = acciones[(t.get('scope'), t['id'])]
                    # Ambos modelos del connected_solver levantan TBD-C1 con la misma
                    # declaración. Conservar la clave real incluso con la tabla antigua.
                    if accion.tipo == 'limitacion' and t['id']=='rigid_body_premise' and t.get('open_tbd')=='TBD-C1':
                        alias = dict(t, id='uniform_pressure_premise')
                        accion, = pendientes_no_verificado([alias], contexto)
                    pendientes.append({"grupo": ev.clave, "scope": t.get("scope") or "", "id": t["id"],
                                       "descripcion": t["description"], "open_tbd": t.get("open_tbd"),
                                       "accion_que_lo_resuelve": accion.comoResolver})
        return {"pendientes": pendientes}

    def _explicar_rechazo(self, d: herramientas.ExplicarRechazoEntrada) -> dict:
        ev = self._evaluacion(d.grupo)
        if ev.resultado is None:
            raise ErrorHerramienta(f"El grupo {d.grupo} no llegó al motor: {ev.fuera_de_alcance or ev.datos_faltantes or ev.error_motor}.")
        alt = next((a for a in ev.resultado.aceptadas if a.id == d.alternativa), None)
        if alt is None:
            raise ErrorHerramienta(
                f"«{d.alternativa}» no está entre las {len(ev.resultado.aceptadas)} aceptadas por el motor en {d.grupo}. "
                "Las geometrías que el motor descartó se agrupan por motivo en su respuesta; no se sustituye por otra.")
        planta = ev.traza if ev.elegida and ev.elegida.id == alt.id else ev.traza_descartadas.get(alt.id, [])
        motor_traza = [t for t in _traza_motor(ev, alt.id)]
        entradas = [t.model_dump(mode="json") for t in planta] + motor_traza
        malas = [t for t in entradas if t.get("status") in ("FAIL", "NO VERIFICADO", "WARNING")]
        motivos = [f"{t['description']}: {t['equation_substituted']}" for t in malas if t.get("status") == "FAIL"]
        if not motor_traza:
            motivos.append("La traza completa del motor solo viaja para las mejores alternativas (top_n); "
                           "de esta se tienen su estado y la verificación de planta.")
        return {"grupo": d.grupo, "alternativa": alt.id,
                "estado": {"status": alt.status.value, "status_label": alt.status_label},
                "entradas_de_traza": malas or entradas, "motivos": motivos}

    def _proponer(self, d: herramientas.ProponerEntrada) -> dict:
        p = self._p()
        ids = {e.id for e in p.elementos}
        grupos = {g.id for g in p.grupos}
        if d.accion == 'declarar_barras' and d.elementos and set(d.elementos)-ids:
            raise ErrorHerramienta('La declaración de barras nombra elementos que no existen.')
        if d.accion == 'aplicar_lindero':
            self._documento_lindero(d.revision_lindero)
        if d.accion == 'importar_archivos':
            ctx=self.importaciones_archivos.get(d.lectura_etabs)
            if ctx is None or not ctx['vista']['puede_aplicar']:
                raise ErrorHerramienta('Falta una vista válida: usa leer_etabs con el archivo de geometría declarado.')
            if ctx['vista']['revision_proyecto'] != self.revision_proyecto:
                raise ErrorHerramienta('La vista de importación quedó obsoleta; vuelve a revisarla.')
        if d.miembros and set(d.miembros) - ids:
            raise ErrorHerramienta(f"Elementos que no existen: {sorted(set(d.miembros) - ids)}.")
        if d.accion in ("deshacer_grupo", "elegir_alternativa") and d.grupo not in grupos:
            raise ErrorHerramienta(f"El grupo «{d.grupo}» no existe en el proyecto.")
        if d.accion in ("aplicar_cargas_etabs", "confirmar_correspondencia") and d.lectura_etabs not in self.lecturas:
            raise ErrorHerramienta(f"La lectura «{d.lectura_etabs}» no existe: usa leer_etabs primero.")
        if d.accion == "aplicar_cargas_etabs" and d.lectura_etabs not in self.correspondencias:
            raise ErrorHerramienta("La correspondencia de casos de esa lectura no está confirmada por el proyectista: "
                                   "propón primero confirmar_correspondencia.")
        if d.accion == "confirmar_correspondencia":
            from etabs import correspondencia as co

            errores = co.validar(self.lecturas[d.lectura_etabs], co.Correspondencia(**d.correspondencia.model_dump()))
            if errores:
                raise ErrorHerramienta(" ".join(errores))
        if d.accion == "crear_grupo":
            try:
                self._preparar_grupo(p, d.tipologia, d.miembros)
            except ValueError as exc:
                raise ErrorHerramienta(str(exc)) from exc
        tid = f"T{len(self.tarjetas) + 1}"
        self.tarjetas[tid] = Tarjeta(tid, d, _ahora(), revision_proyecto=self.revision_proyecto)
        if d.accion == 'importar_archivos':
            v=self.importaciones_archivos[d.lectura_etabs]['vista']
            self.tarjetas[tid].detalle_importacion={k:v[k] for k in ('resumen','filas','avisos','traza')}
        if d.accion == 'aplicar_lindero':
            from planta.lindero_modelo import DocumentoLindero
            from planta.linderos import vista_previa
            doc = DocumentoLindero.model_validate(self._documento_lindero(d.revision_lindero))
            v = vista_previa(doc, p.terreno.lote.vertices if p.terreno.lote else [], [], p.unidades.length)
            self.tarjetas[tid].detalle_lindero = {
                'documento': v['documento'], 'lote': v['lote'], 'unidad': v['unidad'],
                'area_m2': v['area_m2'], 'ajuste': v['ajuste'], 'avisos': v['avisos'],
            }
        return {"tarjeta": tid}

    def _documento_lindero(self, rid: str) -> dict:
        revision = self.revisiones_lindero.get(rid)
        if revision is None:
            raise ErrorHerramienta('La revisión de lindero no existe: usa leer_proyecto para previsualizarla primero.')
        if revision['revision_proyecto'] != self.revision_proyecto:
            raise ProyectoDesactualizado('El proyecto cambió después de revisar el lindero. Actualiza la vista previa.')
        return revision['documento']

    def _evaluacion(self, clave: str) -> Evaluacion:
        if clave not in self.evaluaciones:
            raise ErrorHerramienta(f"No hay evaluación «{clave}» en esta sesión. Claves: {sorted(self.evaluaciones)}.")
        return self.evaluaciones[clave]

    # --------------------------------------------------------------- tarjetas

    @staticmethod
    def _preparar_grupo(proyecto, tipologia: str, miembros: list[str]) -> tuple[list[str], dict]:
        base = base_de(proyecto, tipologia, miembros)
        miembros = ordenar_miembros(proyecto, tipologia, miembros, base)
        peticion = derivacion.peticion_efectiva(proyecto, tipologia, miembros, base)
        if tipologia=='doble_lindero':
            from planta.doble_lindero import precontencion
            if any(t.status is CheckStatus.FAIL for t in precontencion(proyecto,peticion)):
                raise ValueError('El doble lindero propuesto invade el lote con las zapatas concéntricas mínimas. No se presenta como solución: revisar el lindero frontal con el proyectista y el motor.')
        _, faltan = motor.validar_peticion(tipologia, peticion)
        if faltan:
            raise ValueError(f"Faltan datos del grupo {tipologia}. Declárelos en 03 Cimentaciones › Datos de grupo: "
                             + "; ".join(faltan))
        return miembros, peticion

    def responder_tarjeta(self, tid: str, aceptar: bool) -> dict:
        """La respuesta del PROYECTISTA. Aceptar aplica la propuesta; las dos quedan en el registro."""
        t = self.tarjetas.get(tid)
        if t is None or t.estado != "pendiente":
            raise ValueError(f"La tarjeta «{tid}» no existe o ya fue respondida.")
        if aceptar and t.revision_proyecto != self.revision_proyecto:
            raise ProyectoDesactualizado("La propuesta corresponde a otros datos del proyecto. "
                                         "Vuelva a comparar y solicite una propuesta actualizada.")
        nuevo = copy.deepcopy(self.proyecto)
        if aceptar:
            nuevo = self._aplicar(t.propuesta, nuevo)
        estado, respondida_en = ("aceptada" if aceptar else "rechazada"), _ahora()
        nuevo.setdefault("registro", []).append({
            "id": f"agente.{tid}.{t.creada_en.strftime('%Y%m%dT%H%M%S')}",
            "fecha": t.creada_en.isoformat(), "autor": "agente", "accion": t.propuesta.accion,
            "resumen": t.propuesta.resumen,
            "justificacion": t.propuesta.justificacion, "respuesta": estado,
            "respondida_en": respondida_en.isoformat(),
        })
        self.proyecto = modelo.guardar(modelo.abrir(nuevo))
        t.estado, t.respondida_en = estado, respondida_en
        return self.proyecto

    def _aplicar(self, d: herramientas.ProponerEntrada, datos: dict) -> dict:
        if d.accion == 'importar_archivos':
            from pathlib import Path
            from planta.importacion import ConfiguracionImportacion, aplicar
            from etabs.intercambio import CorrespondenciaArchivos, leer
            ctx=self.importaciones_archivos[d.lectura_etabs]
            anterior=self.lecturas_archivos[d.lectura_etabs]
            cfg=ConfiguracionImportacion.model_validate_json(Path(ctx['geometria']).read_text(encoding='utf8'))
            lectura=leer(anterior['fuentes'][0]['archivo'],anterior['fuentes'][1]['archivo'],
                         CorrespondenciaArchivos.model_validate(anterior['correspondencia']))
            datos=aplicar(datos,lectura,cfg,ctx['vista']['revision_proyecto'],ctx['vista']['revision_entrada'])
        elif d.accion == 'declarar_barras':
            from planta.unidades import regenerar_peticiones
            from planta.barras import declarar
            datos['elementos']=declarar(datos['elementos'],d.elementos,d.todos_elementos,d.barra_vertical,d.gancho_vertical)
            datos=regenerar_peticiones(datos)
        elif d.accion == 'aplicar_lindero':
            from planta.lindero_modelo import DocumentoLindero
            from planta.linderos import aplicar, vista_previa
            from planta.unidades import regenerar_peticiones
            doc = DocumentoLindero.model_validate(self._documento_lindero(d.revision_lindero))
            p = self._p()
            parche = aplicar(vista_previa(doc, p.terreno.lote.vertices if p.terreno.lote else [],
                                          datos['elementos'], p.unidades.length))
            datos['terreno']['lote'] = parche['lote']
            datos['revision_lindero'] = parche['revision_lindero']
            datos.setdefault('registro', []).append(parche['entrada_registro'])
            datos = regenerar_peticiones(datos)
        elif d.accion == "crear_grupo":
            p = modelo.abrir(datos)
            miembros, peticion = self._preparar_grupo(p, d.tipologia, d.miembros)
            usados = {g["id"] for g in datos.get("grupos", [])}
            gid = next(f"G{n}" for n in range(1, 10_000) if f"G{n}" not in usados)
            datos.setdefault("grupos", []).append({
                "id": gid, "tipologia": d.tipologia, "miembros": miembros,
                "propuesta": {"origen": "agente", "justificacion": d.justificacion, "propuesto_en": _ahora().isoformat()},
                "aprobacion": {"estado": "aprobado", "decidido_en": _ahora().isoformat(),
                               "nota": "Propuesto por el agente, aprobado por el proyectista."},
                "peticion": peticion,
            })
        elif d.accion == "deshacer_grupo":
            datos["grupos"] = [g for g in datos.get("grupos", []) if g["id"] != d.grupo]
        elif d.accion == "elegir_alternativa":
            for g in datos.get("grupos", []):
                if g["id"] == d.grupo:
                    g["alternativa_elegida"] = d.alternativa
        elif d.accion == "confirmar_correspondencia":
            from etabs import correspondencia as co

            self.correspondencias[d.lectura_etabs] = co.Correspondencia(
                **d.correspondencia.model_dump(), confirmada_en=_ahora())
        elif d.accion == "aplicar_cargas_etabs":
            from etabs import asignacion

            lectura, corr = self.lecturas[d.lectura_etabs], self.correspondencias[d.lectura_etabs]
            vista = asignacion.vista_previa(modelo.abrir(datos), lectura, corr)
            datos = asignacion.aplicar(datos, vista, d.elementos)
        elif d.accion == "cambiar_dato":
            for cambio in d.cambios:
                from planta.preliminares import RUTA_AGENTE, activar
                if cambio.ruta == RUTA_AGENTE:
                    datos = activar(datos)
                    continue
                if herramientas.ruta_prohibida_al_agente(cambio.ruta):
                    raise ValueError(f"Ruta prohibida al agente: {cambio.ruta}")
                _asignar_ruta(datos, cambio.ruta, cambio.valor)
                partes=cambio.ruta.split('.')
                if len(partes)==3 and partes[0]=='elementos' and partes[-1] in ('vertical_bar','vertical_bar_hooked'):
                    for e in datos['elementos']:
                        if e['id']==partes[1]: e[partes[-1]+'_origin']='proyectista' if cambio.valor is not None else None
            if any(c.ruta.startswith("grupos.") for c in d.cambios) or any(c.ruta.startswith("elementos.") for c in d.cambios):
                from planta.unidades import regenerar_peticiones

                datos = regenerar_peticiones(datos)
        return datos


def _asignar_ruta(datos: dict, ruta: str, valor) -> None:
    """`grupos.G1.peticion.search.h_max_m`: los grupos y elementos se nombran por su id."""
    partes = ruta.split(".")
    nodo: Any = datos
    for i, k in enumerate(partes[:-1]):
        if isinstance(nodo, list):
            encontrados = [x for x in nodo if isinstance(x, dict) and x.get("id") == k]
            if not encontrados:
                raise ValueError(f"«{k}» no existe en {'.'.join(partes[:i])}.")
            nodo = encontrados[0]
        else:
            if k not in nodo or nodo[k] is None:
                nodo[k] = {}
            nodo = nodo[k]
    nodo[partes[-1]] = valor


def _traza_motor(ev: Evaluacion, alternativa: str | None = None) -> list[dict]:
    """La traza del MOTOR de la alternativa elegida (o de la pedida), si viaja en la respuesta."""
    if ev.resultado is None or ev.resultado.respuesta is None:
        return []
    objetivo = alternativa or (ev.elegida.id if ev.elegida else None)
    r = ev.resultado.respuesta
    if ev.tipologia in ("aislada", "combinada", "corrida", "doble_lindero"):
        for a in r.get("top", []):
            if a.get("id") == objetivo:
                return a.get("trace", [])
        return []
    mejor = (r.get("accepted") or [{}])[0].get("id")
    return r.get("trace", []) if objetivo == mejor else []
