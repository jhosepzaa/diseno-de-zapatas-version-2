"""«¿Por qué dice NO VERIFICADO y cómo se resuelve?» — tabla ÚNICA (2026-10-31).

Antes vivía en la interfaz (`ui/src/lib/pendientes.ts`, grupo A de
`docs/analisis_no_verificado_2026_10_24.md`). Pasó aquí para que la usen la interfaz y la
herramienta `leer_pendientes` del agente sin duplicar el mapa (CLAUDE.md §5).

QUÉ HACE. Toma las entradas NO VERIFICADO de una traza del motor y, para cada una, dice si se
resuelve con un DATO que el proyectista puede dar —y dónde se declara— o si es una verificación
que el programa no tiene implementada. La explicación técnica es la del motor (su primera
hipótesis); aquí solo se añade la navegación.

QUÉ NO HACE. No calcula nada, no cambia ningún estado y no supone ningún dato: el NO
VERIFICADO solo desaparece cuando el motor, con el dato declarado, vuelve a calcular.
"""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

NO_VERIFICADO = "NO VERIFICADO"

TipoPendiente = Literal["dato", "limitacion"]


class ContextoPendientes(BaseModel):
    """Lo que se sabe de la petición; ninguna otra cosa entra en la decisión."""

    model_config = ConfigDict(extra="forbid")

    modoDirecto: bool = Field(description="Modo de cargas «directo»: combinaciones ya formadas, sin composición CM/CV/CS.")
    muDeclarado: bool
    factorPesoVigaDeclarado: bool | None = Field(
        default=None, description="Conectada: factor de CM del peso propio de la viga declarado (TBD-C13).")
    sistemaLateralDeclarado: bool | None = Field(
        default=None, description="Viga: sistema resistente a fuerzas laterales declarado (§21.2).")


class Pendiente(BaseModel):
    clave: str
    ambito: str | None
    que: str
    porque: str
    comoResolver: str
    tipo: TipoPendiente


USE_MODO_POR_TIPOS = (
    "Use el modo de cargas «CM, CV y sismo» (Datos › Cargas): en el modo directo el programa no "
    "sabe qué parte de la carga es muerta, y E.020 art. 20.1 solo admite la carga muerta como "
    "fuerza estabilizante. Con las combinaciones del programa la separa él."
)

LIMITACION = (
    "No depende de un dato que usted pueda dar: es una verificación que el programa todavía no "
    "tiene implementada. Queda registrada como pendiente; la explicación del motor dice qué falta."
)


def _como_resolver(id_: str, ctx: ContextoPendientes) -> tuple[TipoPendiente, str]:
    if id_ == "sliding":
        if not ctx.muDeclarado:
            return "dato", (
                "Declare el coeficiente de fricción μ suelo-concreto —y la cohesión, si su estudio de "
                "suelos la da— en Datos › Suelo, o junto a la casilla «Verificar deslizamiento y volteo». "
                "El programa no supone μ (E.020 art. 22.2)."
            )
        if ctx.modoDirecto:
            return "dato", USE_MODO_POR_TIPOS
    if id_ in ("overturning_x", "overturning_y") and ctx.modoDirecto:
        return "dato", USE_MODO_POR_TIPOS
    if id_ == "contact_pressure":
        return "dato", (
            "Con el área efectiva de E.050 art. 28 la presión se evalúa sobre B′×L′, y el qadm "
            "declarado corresponde a B×L. Si su estudio de suelos da el qadm válido para el área "
            "efectiva, marque «qadm declarado para el área efectiva» en Datos › Suelo."
        )
    # La premisa de §15.2.6 se llama `uniform_pressure_premise` en el modelo ARTICULADO y
    # `rigid_body_premise` en CUERPO_RIGIDO y en el eje de tres huellas del doble lindero. Las dos las
    # levanta la misma declaración, `beam.stiffness_declaration` (connected_solver, via_axis).
    if id_ in ("uniform_pressure_premise", "rigid_body_premise"):
        return "dato", (
            "Declare la rigidez de la viga en Datos › Viga de conexión › «Rigidez de la viga "
            "(§15.2.6)» si su modelo satisface E.060 §15.2.6. Es una declaración suya: el programa "
            "no la evalúa, y declararla levanta solo este pendiente (TBD-C1)."
        )
    if id_ == "couple_transfer_mode":
        return "dato", (
            "Elija «Equilibrio en la cimentación» en Datos › Declaraciones obligatorias › Reparto del "
            "par. Con el par puro, la parte que va al pórtico no se puede verificar en este programa "
            "(TBD-C11)."
        )
    if id_ == "beam_self_weight_mode":
        if ctx.modoDirecto and not ctx.factorPesoVigaDeclarado:
            return "dato", (
                "Declare el factor de carga muerta del peso propio de la viga en Datos › Viga de "
                "conexión, o use el modo de cargas «CM, CV y sismo», que lo toma de cada combinación "
                "(TBD-C13)."
            )
        return "dato", (
            "Revise z_b en Datos › Viga de conexión: el fondo de la viga queda por encima de la cara "
            "superior de una de las zapatas, y ese tramo no descansa sobre ella."
        )
    if id_ == "anchorage" or id_.startswith("anchorage_"):
        return "dato", (
            "Declare la barra vertical de mayor diámetro de la columna o placa y su terminación en "
            "la zapata (Datos › Columna: «Barra vertical» y «Terminación en la zapata»). Con ellas el "
            "programa compara la longitud de anclaje con el peralte (E.060 §15.7). Con barra recta "
            "en tracción —sismo o momento— la ec. 12-1 pide cb, que el programa no supone: si la "
            "barra lleva gancho de 90°, declárelo."
        )
    if id_ == "beam_lateral_system" and ctx.sistemaLateralDeclarado is False:
        return "dato", (
            "Declare el sistema resistente a fuerzas laterales (muros o pórticos/dual) en Datos › "
            "Sistema resistente: E.060 §21.2 remite a §21.4 o a §21.5 según cuál sea."
        )
    return "limitacion", LIMITACION


def _campo(e: Any, nombre: str, defecto=None):
    if isinstance(e, dict):
        return e.get(nombre, defecto)
    return getattr(e, nombre, defecto)


def _estado(e: Any) -> str:
    s = _campo(e, "status")
    return getattr(s, "value", s)


def pendientes_no_verificado(traza: list[Any] | None, ctx: ContextoPendientes) -> list[Pendiente]:
    """Pendientes NO VERIFICADO de una traza, uno por (ámbito, id), en el orden de la traza.

    Acepta entradas de traza del motor (`CalculationTraceEntry`) o su forma JSON."""
    vistos: set[str] = set()
    salida: list[Pendiente] = []
    for e in traza or []:
        if _estado(e) != NO_VERIFICADO:
            continue
        ambito = _campo(e, "scope")
        clave = f"{ambito or ''}:{_campo(e, 'id')}"
        if clave in vistos:
            continue
        vistos.add(clave)
        tipo, texto = _como_resolver(_campo(e, "id"), ctx)
        hipotesis = _campo(e, "hypotheses") or []
        salida.append(Pendiente(
            clave=clave, ambito=ambito, que=_campo(e, "description") or "",
            porque=hipotesis[0] if hipotesis else "", comoResolver=texto, tipo=tipo,
        ))
    return salida


router = APIRouter(prefix="/api", tags=["Pendientes NO VERIFICADO"])


class PendientesEntrada(BaseModel):
    model_config = ConfigDict(extra="forbid")
    traza: list[dict[str, Any]] = Field(description="Entradas de traza tal como las entrega el motor.")
    contexto: ContextoPendientes


@router.post("/pendientes")
def pendientes(req: PendientesEntrada) -> dict:
    """Qué NO VERIFICADO tiene una traza y cómo se resuelve cada uno. No cambia ningún estado."""
    return {"pendientes": [p.model_dump() for p in pendientes_no_verificado(req.traza, req.contexto)]}
