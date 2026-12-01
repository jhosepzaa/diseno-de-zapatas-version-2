"""DTOs de la API — contrato entre el motor y la interfaz.

PRINCIPIO ARQUITECTÓNICO (sección 18 del encargo original):
    "La interfaz NO debe contener directamente las ecuaciones de ingeniería.
     El motor de cálculo debe poder ejecutarse independientemente de la interfaz."

Por eso la UI nunca calcula nada: recibe de aquí las ecuaciones YA sustituidas,
sus referencias normativas y sus estados. Estos DTOs son deliberadamente planos y
serializables, para que el frontend solo tenga que renderizarlos.

Peso de la respuesta: devolver las ~475 alternativas válidas con su trace completo
serían megabytes. Se devuelve el trace completo SOLO para el Top-N; el resto viaja
como filas compactas para la tabla comparativa.
"""

from __future__ import annotations

from typing import Literal

from typing import Literal

from pydantic import BaseModel, Field, model_serializer, model_validator

from api.unit_fields import request_with_unit_defaults
from engine.domain.column import ColumnShape
from engine.domain.soil import PressureBasis
from engine.optimization.connected_generator import DEFAULT_MAX_CONNECTED_SYSTEMS


# ============================ ENTRADA ============================


class LoadCombinationInput(BaseModel):
    name: str = Field(..., min_length=1)
    type: str = Field(..., description='"SERVICIO" o "FACTORIZADA"')
    P_kN: float
    # Convención E.050 art. 28.1: Mx desplaza la resultante a lo largo de X
    # (ex = Mx/Q); My a lo largo de Y. NO es "momento alrededor del eje X".
    Mx_kNm: float = 0.0
    My_kNm: float = 0.0
    Hx_kN: float = 0.0
    Hy_kN: float = 0.0
    includes_seismic_loads: bool = False
    includes_wind_loads: bool = False
    description: str = ""


class LoadCaseInput(BaseModel):
    """Fase 10B — un caso de carga sin factorizar (modo por casos).

    Tipos de E.060 §9.2: CM, CV, CVi, CS, CE, CL, CT. `level` (SERVICIO | RESISTENCIA) es
    obligatorio para CVi y CS y no se admite en los demás."""

    name: str = Field(..., min_length=1)
    kind: str = Field(..., description="CM | CV | CVi | CS | CE | CL | CT")
    level: str | None = Field(default=None, description="SERVICIO | RESISTENCIA (solo CVi y CS)")
    P_kN: float = 0.0
    Mx_kNm: float = 0.0
    My_kNm: float = 0.0
    Hx_kN: float = 0.0
    Hy_kN: float = 0.0
    description: str = ""


COMBINATION_SET_DESCRIPTION = (
    "2026-10-23: «E060_E030» = el programa forma TODAS las combinaciones a partir de los casos "
    "CM, CV y sismo (CS a nivel de resistencia, uno por dirección) de cada columna: servicio "
    "CM + CV, CM + CV ± S y CM ± S; factorizadas E.060 §9.2 ec. 9-1, 9-4 y 9-5. Activa la "
    "reducción del sismo al 80 % para el suelo (E.030 arts. 29 y 62.2). Ver "
    "engine/domain/load_templates.py::standard_combination_set."
)


def _expandir_conjunto_estandar(req, casos_por_elemento, soil) -> None:
    """Expande `combination_set` en `combination_definitions`, generadas por el MOTOR.

    Una sola implementación para las tres peticiones. Idempotente: si ya trae definiciones,
    solo se aceptan si son exactamente las generadas (así una petición reenviada —memoria,
    propuesta de acero— no cambia); cualquier otra es mezclar dos modos y se rechaza."""
    if req.combination_set is None:
        return
    from engine.domain.load_templates import CaseIdentity, standard_combination_set

    if any(not casos for casos in casos_por_elemento):
        raise ValueError(
            "El conjunto de combinaciones del programa necesita los casos de carga (CM, CV y "
            "sismo) de cada columna en `load_cases`."
        )
    firmas = [sorted((c.name, c.kind, c.level or "") for c in casos) for casos in casos_por_elemento]
    if any(f != firmas[0] for f in firmas[1:]):
        raise ValueError(
            "Todas las columnas deben declarar los mismos casos de carga —nombre, tipo y nivel—, "
            "aunque alguno valga cero."
        )
    generadas = [
        CombinationDefinitionInput(name=d.name, type=d.type.value, factors=dict(d.factors),
                                   description=d.description)
        for d in standard_combination_set(
            [CaseIdentity(name=c.name, kind=c.kind, level=c.level) for c in casos_por_elemento[0]]
        )
    ]
    if req.combination_definitions is None:
        req.combination_definitions = generadas
    elif [d.model_dump() for d in req.combination_definitions] != [g.model_dump() for g in generadas]:
        raise ValueError(
            "Con `combination_set` el programa forma las combinaciones: no declare "
            "`combination_definitions` propias. Use uno de los dos modos."
        )
    if any(c.kind == "CS" for c in casos_por_elemento[0]):
        # E.030 art. 29: «las fuerzas sísmicas … se multiplican por 0,8» en esfuerzos admisibles.
        soil.allow_seismic_reduction_80pct = True


class CombinationDefinitionInput(BaseModel):
    """Fase 10B — una combinación como factores declarados sobre casos, por nombre."""

    name: str = Field(..., min_length=1)
    type: str = Field(..., description='"SERVICIO" o "FACTORIZADA"')
    factors: dict[str, float] = Field(..., description="nombre de caso -> factor con signo")
    description: str = ""


class SupportedElementInput(BaseModel):
    """Fase 12 (2026-11-04), aditivo. Qué es el elemento y con qué barra ancla en la zapata.

    `element_type` solo rotula (P12-1 A: la placa rectangular es una columna alargada). La
    barra vertical y su gancho alimentan la verificación de anclaje de E.060 §15.7 (P12-5 A);
    sin ellos queda NO VERIFICADA. Diámetros por designación del catálogo: unidad de obra."""

    # Fase 13 (D13-2 A), aditivo: MURO_ALBANILERIA cambia la sección crítica (E.060 §15.4.2).
    # Fase 13 (D13-6 A): APOYO_SIN_SECCION solo en la combinada, con bx = by = 0.
    element_type: Literal["COLUMNA", "PLACA", "MURO_ALBANILERIA", "APOYO_SIN_SECCION"] = "COLUMNA"
    # M2 A (2026-11-07): «SIN_REFUERZO» solo en el muro de albañilería confinada.
    vertical_bar: str | None = Field(default=None, description='Designación, p. ej. 3/4", o SIN_REFUERZO')
    vertical_bar_hooked: bool | None = None
    # L9 (2026-11-08): sin declarar, el punzonamiento con la columna en tracción queda NO VERIFICADO.
    tension_punching_declared: bool = False

    @model_validator(mode="after")
    def _barra_del_catalogo(self) -> "SupportedElementInput":
        from engine.domain.column import VERTICAL_BAR_NONE

        if self.vertical_bar == VERTICAL_BAR_NONE:
            if self.element_type != "MURO_ALBANILERIA":
                raise ValueError(
                    "vertical_bar = SIN_REFUERZO solo se admite en un muro de albañilería (M2 A)."
                )
            return self
        if self.vertical_bar is not None:
            from engine.codes.peru.rebar_catalog_peru import rebar_by_designation

            rebar_by_designation(self.vertical_bar)  # ValueError → 422
        return self


class ColumnInput(SupportedElementInput):
    shape: ColumnShape = "cuadrada"
    bx_m: float = 0.40
    by_m: float = 0.40
    # Posición de la columna sobre la zapata (Fase 1B). Desplazamiento del centroide
    # de la columna respecto del centroide de la zapata, en las unidades de longitud
    # declaradas. Cero = concéntrica, que es el comportamiento por defecto.
    # Se expresa como desplazamiento y no como coordenada porque B y L varían durante
    # el barrido de geometrías: una coordenada absoluta describiría una posición
    # relativa distinta en cada candidato.
    offset_x_m: float = 0.0
    offset_y_m: float = 0.0


class MaterialsInput(BaseModel):
    fc_MPa: float = Field(..., description="Resistencia del concreto declarada en las unidades de entrada.")
    fy_MPa: float = Field(..., description="Fluencia del acero declarada en las unidades de entrada.")
    bar_type: str = "corrugada"
    concrete_unit_weight_kNm3: float = 24.0
    # M1 (2026-11-23): grado del acero declarado. Solo fija el lado del umbral de E.060 §9.7.2.
    steel_grade: Literal["GRADO_60"] | None = None


class SoilInput(BaseModel):
    qadm_kPa: float = Field(..., description="Presión admisible declarada por el proyectista.")
    pressure_basis: PressureBasis = PressureBasis.BRUTA
    gamma_kNm3: float = Field(..., description="Peso unitario del suelo declarado por el proyectista.")
    Df_m: float = Field(..., description="Profundidad de cimentación declarada por el proyectista.")
    mu_friction_soil_concrete: float | None = None
    cohesion_kPa: float | None = None
    FS_sliding_required: float | None = None
    FS_overturning_required: float | None = None
    # P12-4 B: FS al volteo exigido solo con sismo. Sin valor, el comportamiento de antes.
    FS_overturning_seismic_required: float | None = Field(default=None, gt=0)
    allow_temporary_increase_30pct: bool = False
    allow_seismic_reduction_80pct: bool = False
    # OV-2: sobrecarga sobre el terreno encima de la zapata (s/c de piso), en la unidad de
    # presión de la petición. 0 = sin sobrecarga declarada, el comportamiento de siempre.
    surcharge_kPa: float = Field(
        default=0.0, ge=0,
        description=(
            "Sobrecarga uniforme sobre el terreno encima de la zapata (s/c). Entra solo en la "
            "presión de contacto de servicio, en las combinaciones sin sismo ni viento; no en la estabilidad "
            "ni en el diseño factorizado."
        ),
    )
    # E.050 art. 26.2: única excepción al mínimo de 0,80 m. Por defecto FALSE, que es
    # la rama estricta: el motor no supone roca, porque suponerla relajaría un
    # requisito numérico explicito de la norma.
    founded_on_rock: bool = Field(
        default=False,
        description=(
            "Declara cimentación sobre roca. Única excepción de E.050 art. 26.2 al "
            "mínimo de Df = 0,80 m. Lo declara el profesional responsable a partir del "
            "EMS; el motor nunca lo deduce."
        ),
    )
    # E.050 art. 28: método del área efectiva. Las DOS son declaraciones del
    # proyectista y las dos están apagadas por defecto, que es la lectura
    # conservadora: sin ellas rige el núcleo central, que descarta más.
    use_effective_area_e050_art28: bool = Field(
        default=False,
        description=(
            "Habilita el método del área efectiva de E.050 art. 28.2-28.3 para las "
            "combinaciones cuya resultante caiga FUERA del núcleo central. Dentro del "
            "núcleo no cambia nada: sigue rigiendo el pico de la distribución lineal, que "
            "es el criterio más estricto."
        ),
    )
    qadm_declared_for_effective_area: bool = Field(
        default=False,
        description=(
            "Declara que el qadm aportado vale para las dimensiones EFECTIVAS B'×L' y no "
            "solo para la zapata real B×L. Sin esta declaración, un cumplimiento calculado "
            "con el área efectiva queda NO VERIFICADO: la capacidad portante de una zapata "
            "más estrecha no es la misma y el motor no puede deducirla. Solo tiene efecto "
            "con `use_effective_area_e050_art28`."
        ),
    )
    source_notes: str = ""


class UnitsInput(BaseModel):
    """Unidades en que el usuario declara sus datos.

    El motor calcula siempre en SI; la conversion ocurre en una sola capa
    (engine/units/unit_registry.py), nunca en la interfaz.
    """

    force: str = "kN"
    moment: str = "kN·m"
    pressure: str = "kPa"
    strength: str = "MPa"
    length: str = "m"
    unit_weight: str = "kN/m³"


class UnitsRewriteRequest(BaseModel):
    """Petición de cambio de unidades (2026-09-23).

    La interfaz manda la petición tal como la tiene, junto con las unidades a las que
    el usuario quiere pasar, y recibe la misma petición con los números convertidos.
    El valor FÍSICO no cambia: 21 MPa se convierten en 214,14 kgf/cm², no en 210.
    """

    typology: str = Field(description="aislada | combinada | conectada | viga")
    units: UnitsInput
    request: dict = Field(description="La petición completa de esa tipología, tal cual.")


class TopCoverInput(BaseModel):
    """Recubrimiento de la cara superior — E.060 §7.7.1.

    Sin valor por defecto a propósito: la tabla de §7.7.1 no da uno único para esa
    cara, porque depende de la exposición, que es un dato de proyecto."""

    case: str | None = None
    explicit_mm: float | None = None


class DeclaredBarInput(BaseModel):
    """M7: barra del catálogo y separación entre ejes, declaradas por el proyectista."""

    designation: str = Field(..., min_length=1, description='Designación del catálogo, p. ej. 5/8"')
    spacing_m: float = Field(..., gt=0, description="Separación entre ejes, en las unidades de longitud de la petición")


class WinklerInput(BaseModel):
    """M4: coeficiente de balasto declarado por el proyectista (E.050 art. 14.3); nunca tiene valor por defecto."""

    k_s_kNm3: float = Field(..., gt=0, description="Coeficiente de balasto, en las unidades de peso unitario de la petición")


class TeeSearchInput(BaseModel):
    """M3: rangos de la sección T invertida (alma bw, ala hf) y estribo del alma (supuesto editable)."""

    web_width_min_m: float = Field(..., gt=0)
    web_width_max_m: float = Field(..., gt=0)
    web_width_step_m: float = Field(default=0.05, gt=0)
    flange_min_m: float = Field(..., gt=0)
    flange_max_m: float = Field(..., gt=0)
    flange_step_m: float = Field(default=0.05, gt=0)
    stirrup_designation: str = '3/8"'
    stirrup_legs: int = Field(default=2, ge=2)


class SearchInput(BaseModel):
    # Los limites son OPCIONALES. Si se omiten, el motor estima el rango a partir
    # de la carga de servicio y la presion admisible (heuristica de busqueda).
    B_min_m: float | None = None
    B_max_m: float | None = None
    B_step_m: float = 0.1
    L_min_m: float | None = None
    L_max_m: float | None = None
    L_step_m: float = 0.1
    max_LB_ratio: float = 2.0
    h_min_m: float | None = None
    h_max_m: float | None = None
    h_step_m: float = 0.05
    cover_override_mm: float | None = None
    hook_type_x: str = "ninguno"
    hook_type_y: str = "ninguno"
    # Fase 12, P12-21 B (2026-11-07), aditivo: gancho de la barra SUPERIOR, aparte. Nunca se asume.
    top_hook_type_x: Literal["ninguno", "90", "180"] = "ninguno"
    top_hook_type_y: Literal["ninguno", "90", "180"] = "ninguno"
    # Fase 12, P12-15 y P12-18 (2026-11-05), aditivos. El factor de CM del peso propio solo se
    # usa en modo DIRECTO; el recubrimiento superior, None = E.060 §7.7.1 b) según la barra.
    self_weight_dead_load_factor: float | None = Field(default=None, gt=0)
    top_cover: TopCoverInput | None = None
    # M7 (2026-11-23), aditivo: parrilla inferior DECLARADA (las dos direcciones o ninguna). Se verifica; el motor
    # no elige otra. La separación va en las unidades de longitud de la petición.
    declared_rebar_x: DeclaredBarInput | None = None
    declared_rebar_y: DeclaredBarInput | None = None


class DesignRequest(BaseModel):
    project_name: str = "Proyecto sin nombre"
    column: ColumnInput = Field(default_factory=ColumnInput)
    materials: MaterialsInput
    soil: SoilInput
    search: SearchInput = Field(default_factory=SearchInput)
    units: UnitsInput = Field(default_factory=UnitsInput)
    combinations: list[LoadCombinationInput] = Field(
        default_factory=list, description="Modo directo. Vacío si se usa el modo por casos."
    )
    # --- Fase 10B: modo de cargas por casos (aditivo) ---
    load_cases: list[LoadCaseInput] | None = None
    combination_definitions: list[CombinationDefinitionInput] | None = None
    combination_set: Literal["E060_E030"] | None = Field(default=None, description=COMBINATION_SET_DESCRIPTION)
    top_n: int = 5
    # E.060 §15.7 se aplica siempre al peralte efectivo d (decisión del proyectista,
    # 2026-10-27). Se conserva el campo para que los proyectos anteriores que lo declaran
    # sigan abriéndose; uno que pida el peralte total recibe un 422 en vez de un recálculo
    # silencioso con otra interpretación. Los pesos de optimización (`weights`) se
    # retiraron: un proyecto anterior que los traiga los ve ignorados, como cualquier campo
    # desconocido.
    min_depth_interpretation: Literal["EFFECTIVE_DEPTH"] = Field(
        default="EFFECTIVE_DEPTH",
        description="Siempre el peralte efectivo: E.060 §15.7, altura medida sobre el refuerzo inferior.",
    )

    @model_validator(mode="before")
    @classmethod
    def _defectos_en_unidades(cls, data):
        """Los valores por defecto con unidad, en las unidades de la petición (2026-11-03)."""
        return request_with_unit_defaults(cls, data)

    @model_validator(mode="after")
    def _conjunto_estandar(self) -> "DesignRequest":
        _expandir_conjunto_estandar(self, [self.load_cases], self.soil)
        return self

    @model_validator(mode="after")
    def _sin_apoyo_sin_seccion(self) -> "DesignRequest":
        # D13-6: el apoyo sin sección solo existe en la combinada.
        if self.column.element_type == "APOYO_SIN_SECCION":
            raise ValueError("Un apoyo sin sección solo se admite en la zapata combinada (D13-6).")
        return self


# ============================ SALIDA ============================


class TraceEntryOut(BaseModel):
    """Una ecuación del cálculo, lista para mostrar. La UI no interpreta nada."""

    id: str
    scope: str | None = Field(
        default=None,
        description=(
            'Componente al que pertenece la entrada cuando el resultado tiene varios: '
            '"sistema", "zap_ext", "zap_int", "viga". None en la zapata aislada. La '
            'unicidad es del par (scope, id), no del id: sin el ámbito, la UI mostraría '
            'el punzonamiento de una zapata bajo el rótulo de la otra.'
        ),
    )
    description: str
    equation_symbolic: str
    equation_substituted: str
    result_value: float | None  # None when the engine result is not finite (e.g. Pu outside the diagram)
    result_unit: str
    hypotheses: list[str]
    governing_combo: str | None
    code_name: str
    code_reference: str
    status: str
    open_tbd: str | None = Field(
        default=None,
        description=(
            'Pendiente abierto que impide verificar esta entrada, p.ej. "TBD-C1". '
            'Presente solo cuando el estado es NO VERIFICADO PORQUE no existe criterio '
            'normativo que aplicar. Su ausencia en una entrada NO VERIFICADO significa '
            'lo contrario: el criterio existe y falta un dato que el proyectista puede '
            'declarar. La UI necesita distinguirlas para no decirle al usuario que no '
            'puede hacer nada cuando sí puede.'
        ),
    )


class RebarOptionOut(BaseModel):
    label: str
    bar_designation: str
    diameter_mm: float
    spacing_cm: float
    n_bars: int
    As_provided_cm2: float
    As_required_cm2: float
    As_min_cm2: float
    utilization: float
    governed_by: str
    ld_required_mm: float | None
    ld_available_mm: float | None
    development_ok: bool | None


class BandOut(BaseModel):
    name: str
    width_m: float
    As_required_cm2: float
    As_min_cm2: float
    topped_up: bool


class ShortDirectionOut(BaseModel):
    is_square: bool
    beta: float
    gamma_s: float
    bands: list[BandOut]
    note: str
    code_reference: str


class StabilityOut(BaseModel):
    """Estabilidad de la zapata aislada.

    Los campos de volcamiento se ampliaron en FORMULACION_VOLTEO para que la aislada
    publique lo mismo que la combinada: el FS requerido y su procedencia, la combinación
    que gobierna y cuál de las dos lecturas de la envolvente mandó. Es un cambio ADITIVO:
    ningún campo anterior cambió de nombre ni de significado."""

    sliding_status: str
    sliding_FS: float | None
    sliding_FS_required: float | None
    sliding_message: str
    sliding_governing_combo: str | None
    overturning_x_status: str
    overturning_x_FS: float | None
    overturning_y_status: str
    overturning_y_FS: float | None
    overturning_message_x: str
    overturning_message_y: str
    pivot_description: str
    missing_parameters: list[str]
    overturning_x_FS_required: float | None = None
    overturning_y_FS_required: float | None = None
    overturning_x_governing_combo: str | None = None
    overturning_y_governing_combo: str | None = None
    overturning_x_envelope_reading: str | None = Field(
        default=None,
        description='"TOTAL" o "ESTABILIZANTE": cuál de las dos lecturas de la envolvente '
                    "gobernó el momento volcador en X.",
    )
    overturning_y_envelope_reading: str | None = None
    criterion_note: str = Field(
        default="",
        description=(
            "Criterio adoptado (D10-2b), término de excentricidad de la columna y envolvente "
            "del momento volcador. Lo escribe el motor; la UI no lo reconstruye."
        ),
    )


class Vec3Out(BaseModel):
    x: float
    y: float
    z: float


class BoxOut(BaseModel):
    center: Vec3Out
    size: Vec3Out


class BarOut(BaseModel):
    index: int
    direction: str
    layer: str
    diameter_m: float
    length_m: float
    start: Vec3Out
    end: Vec3Out
    has_hook: bool
    hook_type: str


class DimensionOut(BaseModel):
    id: str
    label: str
    start: Vec3Out
    end: Vec3Out
    plane: str


class LayerSummaryOut(BaseModel):
    direction: str
    layer: str
    bar_designation: str
    diameter_mm: float
    spacing_cm: float
    n_bars: int
    bar_length_m: float
    d_m: float
    label: str


class FootingSceneOut(BaseModel):
    """Contrato único con la visualización 3D. Todo viene resuelto del motor."""

    alternative_id: str
    status: str
    B_m: float
    L_m: float
    h_m: float
    d_m: float
    cover_m: float
    footing: BoxOut
    column: BoxOut
    column_bx_m: float
    column_by_m: float
    cover_box: BoxOut
    bars: list[BarOut]
    layers: list[LayerSummaryOut]
    dimensions: list[DimensionOut]
    scope_note: str


class AlternativeDetailOut(BaseModel):
    """Alternativa del Top-N, con todo lo necesario para la vista académica."""

    id: str
    rank: int
    status: str
    status_label: str = Field(default="", description="Rótulo del vocabulario único del motor.")

    B_m: float
    L_m: float
    h_m: float
    d_m: float
    cover_mm: float

    # Métricas
    concrete_volume_m3: float
    steel_mass_kg: float
    # MA B (2026-11-07), aditivo: acero superior no incluido en steel_mass_kg; None = no hay.
    top_steel_mass_kg: float | None = None
    footing_area_m2: float
    excavation_volume_m3: float
    constructive_complexity: float

    # Resultados de ingeniería (valores, no ecuaciones: esas van en el trace)
    self_weight_kN: float
    qmax_kPa: float
    qmin_kPa: float
    qavg_kPa: float
    within_kern: bool
    ex_m: float
    ey_m: float

    Mu_x_kNm: float
    Mu_y_kNm: float
    As_req_x_cm2: float
    As_req_y_cm2: float
    As_min_x_cm2: float
    As_min_y_cm2: float
    # M8 (2026-11-23), aditivo: lo mismo por metro de ancho, como lo presentan las memorias. La flexión en X se
    # reparte en el ancho L y la de Y en el ancho B; el voladizo es el de la sección crítica.
    flexure_width_x_m: float | None = None
    flexure_width_y_m: float | None = None
    cantilever_x_m: float | None = None
    cantilever_y_m: float | None = None
    Mu_x_kNm_per_m: float | None = None
    Mu_y_kNm_per_m: float | None = None
    As_req_x_cm2_per_m: float | None = None
    As_req_y_cm2_per_m: float | None = None
    As_min_x_cm2_per_m: float | None = None
    As_min_y_cm2_per_m: float | None = None

    shear_x_ratio: float
    shear_y_ratio: float
    punching_ratio: float
    punching_governing_ratio: float | None = Field(
        default=None, description="Aprovechamiento gobernante; punching_ratio conserva el cortante directo.",
    )
    punching_governing_equation: str
    punching_bo_m: float
    punching_has_moment_transfer: bool
    punching_amplification: float | None

    rebar_x_label: str
    rebar_y_label: str
    # Fase 12, P12-6 A (2026-11-05), aditivo: acero de la cara superior por dirección. None
    # cuando esa dirección no lo requiere. El detalle (momento, desarrollo, cortante) va en la
    # traza: top_reinforcement_x y top_reinforcement_y.
    top_rebar_x_label: str | None = None
    top_rebar_y_label: str | None = None
    rebar_options_x: list[RebarOptionOut]
    rebar_options_y: list[RebarOptionOut]
    short_direction: ShortDirectionOut | None
    stability: StabilityOut | None

    scene: FootingSceneOut

    governing_combos: dict[str, str]
    trace: list[TraceEntryOut]
    discard_reasons: list[str]


class ComparisonRowOut(BaseModel):
    id: str
    rank: int | None
    B_m: float
    L_m: float
    h_m: float
    d_m: float
    steel_x: str
    steel_y: str
    # Fase 12 (P12-6 A), aditivo: acero de la cara superior; None = no se requiere.
    steel_top: str | None = None
    qmax_kPa: float
    concrete_volume_m3: float
    steel_mass_kg: float
    # MA B (2026-11-07), aditivo: acero superior no incluido en steel_mass_kg; None = no hay.
    top_steel_mass_kg: float | None = None
    max_dimension_m: float
    complexity: float
    status: str
    status_label: str = Field(default="", description="Rótulo del vocabulario único del motor.")
    in_pareto: bool


class DiscardGroupOut(BaseModel):
    reason: str
    count: int
    example_id: str
    example_B_m: float
    example_L_m: float
    example_explanation: str


class LimitationOut(BaseModel):
    id: str
    title: str
    kind: str
    code_reference: str
    description: str
    impact: str
    can_cause_false_pass: bool
    enforced_by: str | None


class InputWarningOut(BaseModel):
    field: str
    value: float
    message: str


class DesignSummaryOut(BaseModel):
    project_name: str
    n_evaluated: int
    n_valid: int
    n_discarded: int
    pareto_size: int
    elapsed_seconds: float
    code_name: str
    min_depth_interpretation: str
    status_histogram: dict[str, int]
    search_range_note: str = ""
    pruned_by_LB_ratio: int = Field(
        default=0,
        description=(
            "Geometrías que la relación máxima L/B dejó fuera de la malla sin evaluarlas."
        ),
    )
    pruned_note: str = Field(
        default="",
        description="Explicación de la poda por relación L/B. Vacía si no podó nada.",
    )
    search_boundary_note: str = Field(
        default="",
        description=(
            "Aviso cuando la alternativa recomendada queda pegada al límite del rango "
            "explorado: el barrido no miró más allá y puede haber algo mejor fuera. "
            "Vacío si no toca ningún límite."
        ),
    )
    effective_search_range: dict[str, float] = Field(default_factory=dict)


class DesignResponse(BaseModel):
    summary: DesignSummaryOut
    top: list[AlternativeDetailOut]
    table: list[ComparisonRowOut]
    discarded: list[DiscardGroupOut]
    limitations: list[LimitationOut]
    input_warnings: list[InputWarningOut]
    pass_conditions: list[str]


class ErrorResponse(BaseModel):
    error: str
    detail: str
    field: str | None = None


# =========================================================================
# Zapata combinada — Fase 2
# =========================================================================


class CombinedColumnInput(SupportedElementInput):
    """Una columna del conjunto, situada por su distancia a la PRIMERA.

    Se parametriza así y no por desplazamiento respecto del centro porque durante
    el barrido la longitud varía: lo que está fijo en el problema real es la
    separación entre ejes, no la distancia al centroide."""

    label: str = "C1"
    shape: ColumnShape = "cuadrada"
    bx_m: float = 0.50
    by_m: float = 0.50
    distance_from_first_m: float = 0.0
    transverse_offset_m: float = 0.0
    combinations: list[LoadCombinationInput] = Field(default_factory=list)
    load_cases: list[LoadCaseInput] | None = Field(default=None, description="Fase 10B, modo por casos")


class SiteLimitsInput(BaseModel):
    """Linderos del terreno (2026-09-28): distancia libre de la CARA de la columna al
    lindero, en la unidad de longitud de la petición. `None` = sin límite por ese lado;
    0 = columna al ras. Ver `engine/domain/site_limits.py`."""

    start_clearance_m: float | None = Field(default=None, ge=0.0)
    end_clearance_m: float | None = Field(default=None, ge=0.0)
    side_neg_clearance_m: float | None = Field(default=None, ge=0.0)
    side_pos_clearance_m: float | None = Field(default=None, ge=0.0)


class CombinedSearchInput(BaseModel):
    # 2026-09-28: los rangos son OPCIONALES. Con `auto_ranges` —o si falta alguno— los
    # estima el programa (heurística de búsqueda declarada en la respuesta).
    length_min_m: float | None = None
    length_max_m: float | None = None
    length_step_m: float = 0.20
    width_min_m: float | None = None
    width_max_m: float | None = None
    width_step_m: float = 0.20
    h_min_m: float = 0.50
    h_max_m: float = 1.20
    h_step_m: float = 0.05
    # None = la posición de la zapata la decide el programa (centra la resultante de la
    # combinación permanente y respeta los linderos).
    first_column_edge_distance_m: float | None = 0.25
    longitudinal_direction: str = "X"
    auto_ranges: bool = False
    # Fase 12, P12-15 (2026-11-05), aditivo: factor de CM del peso propio en modo DIRECTO para
    # el acero superior de la combinada con despegue.
    self_weight_dead_load_factor: float | None = Field(default=None, gt=0)
    # M5 (2026-11-23), aditivo: ganchos DECLARADOS de la parrilla inferior (longitudinal y transversal), la
    # regla de `hook_type_x/_y` de la aislada y la conectada. Nunca se suponen: sin declarar, barra recta.
    hook_type_longitudinal: Literal["ninguno", "90", "180"] = "ninguno"
    hook_type_transverse: Literal["ninguno", "90", "180"] = "ninguno"
    # M7 (2026-11-23), aditivo: armado DECLARADO, cada uno por separado. Se verifica; lo no declarado lo elige el motor.
    declared_bottom_longitudinal: DeclaredBarInput | None = None
    declared_top_longitudinal: DeclaredBarInput | None = None
    declared_transverse: DeclaredBarInput | None = None
    # M3 (2026-11-23), aditivo: sección T invertida. Rangos del alma y del ala, en las unidades de longitud.
    tee: TeeSearchInput | None = None
    # M4 (2026-11-23), aditivo: análisis de Winkler con el coeficiente de balasto del EMS (en unidades de peso
    # unitario: fuerza por volumen). Sin él, cuerpo rígido.
    winkler: WinklerInput | None = None


class CombinedDesignRequest(BaseModel):
    project_name: str = "Zapata combinada sin nombre"
    columns: list[CombinedColumnInput]
    # Fase 10B: definiciones comunes a todas las columnas (coherencia por construcción).
    combination_definitions: list[CombinationDefinitionInput] | None = None
    combination_set: Literal["E060_E030"] | None = Field(default=None, description=COMBINATION_SET_DESCRIPTION)
    materials: MaterialsInput
    soil: SoilInput
    search: CombinedSearchInput
    top_cover: TopCoverInput = Field(default_factory=TopCoverInput)
    units: UnitsInput = Field(default_factory=UnitsInput)
    top_n: int = 5
    site_limits: SiteLimitsInput | None = None

    @model_validator(mode="before")
    @classmethod
    def _defectos_en_unidades(cls, data):
        """Los valores por defecto con unidad, en las unidades de la petición (2026-11-03)."""
        return request_with_unit_defaults(cls, data)

    @model_validator(mode="after")
    def _conjunto_estandar(self) -> "CombinedDesignRequest":
        _expandir_conjunto_estandar(self, [c.load_cases for c in self.columns], self.soil)
        return self


class StripInput(BaseModel):
    """Fase 13 (D13-1 A, D13-3 A): lo que la zapata corrida añade a la combinada.

    Los nudos del muro van en `columns` como APOYO_SIN_SECCION, y sus columnas como COLUMNA."""

    wall_label: str = Field(default="M1", min_length=1)
    wall_thickness_m: float = Field(default=0.15, gt=0)
    # E.060 §15.2.6: sin declarar, la corrida queda NO VERIFICADA.
    rigid_body_declaration: Literal["NO_EVALUADA", "CUERPO_RIGIDO"] = "NO_EVALUADA"
    # M2 A: «SIN_REFUERZO» en albañilería confinada; una designación si es armada.
    wall_vertical_bar: str | None = None
    wall_vertical_bar_hooked: bool | None = None
    # L5 A: un detalle de obra resuelve el desarrollo del acero transversal hacia el lado del muro.
    wall_side_anchorage_declared: bool = False
    # P12-21 B en la corrida: se declara; nunca se supone.
    top_hook_type_transverse: Literal["ninguno", "90", "180"] = "ninguno"

    @model_validator(mode="after")
    def _barra_del_catalogo(self) -> "StripInput":
        from engine.domain.column import VERTICAL_BAR_NONE

        if self.wall_vertical_bar not in (None, VERTICAL_BAR_NONE):
            from engine.codes.peru.rebar_catalog_peru import rebar_by_designation

            rebar_by_designation(self.wall_vertical_bar)  # ValueError → 422
        return self


class StripDesignRequest(CombinedDesignRequest):
    """Zapata corrida: mismas cargas, materiales y suelo que la combinada, y el muro."""

    project_name: str = "Zapata corrida sin nombre"
    strip: StripInput = Field(default_factory=StripInput)


class CombinedOutsideStripsOut(BaseModel):
    """D-1c (2026-10-22): acero transversal mínimo fuera de las franjas, E.060 §15.10.4."""

    length_m: float
    rho_min: float
    As_min_cm2: float
    As_provided_cm2: float | None
    bar_designation: str | None
    spacing_m: float | None
    n_bars: int | None
    ld_required_m: float | None
    ld_available_m: float | None
    development_ok: bool | None
    status: str


class CombinedFaceOut(BaseModel):
    face: str
    Mu_kNm: float
    x_m: float
    d_m: float
    cover_m: float
    As_design_cm2: float
    min_governed_by: str
    bar_designation: str | None = None
    spacing_m: float | None = None
    ld_required_m: float | None = None
    ld_available_m: float | None = None
    development_ok: bool | None = None
    status: str


class CombinedPunchingOut(BaseModel):
    column_label: str
    column_position: str
    critical_section_sides: int
    alpha_s: float
    ratio: float
    governing_ratio: float | None = Field(default=None, description="Incluye transferencia de momento cuando aplica.")
    status: str


class CombinedStabilityCheckOut(BaseModel):
    """Una de las tres verificaciones de estabilidad de la combinada (pendiente 7)."""

    check: str = Field(..., description='"sliding", "overturning_x" u "overturning_y"')
    status: str
    FS_obtained: float | None = None
    FS_required: float | None = None
    governing_combo: str | None = None
    message: str = ""
    code_reference: str = ""
    missing_parameters: list[str] = Field(default_factory=list)
    envelope_reading: str | None = Field(
        default=None,
        description=(
            'Solo en volcamiento: "TOTAL" o "ESTABILIZANTE", cuál de las dos lecturas de la '
            "envolvente gobernó el momento volcador."
        ),
    )


class CombinedStabilityOut(BaseModel):
    """Deslizamiento y volcamiento de la zapata combinada (pendiente 7). Sustituye la
    declaración D4 de «no implementada»."""

    applicable: bool
    status: str
    checks: list[CombinedStabilityCheckOut] = Field(default_factory=list)
    criterion_note: str = Field(
        default="",
        description="Criterio adoptado (D10-2b) y envolvente del momento volcador (opción B).",
    )


class CombinedAlternativeOut(BaseModel):
    id: str
    length_m: float
    width_m: float
    h_m: float

    # M3: bw y hf solo existen con la sección T; sin ella no se escriben (la respuesta rectangular no cambia).
    web_width_m: float | None = None
    flange_thickness_m: float | None = None

    @model_serializer(mode="wrap")
    def _sin_t_vacia(self, handler):
        datos = handler(self)
        if self.web_width_m is None and self.flange_thickness_m is None:
            datos.pop("web_width_m", None)
            datos.pop("flange_thickness_m", None)
        return datos
    # 2026-09-28: dónde quedó la zapata (SI). Con posición automática cambia por planta.
    first_column_edge_distance_m: float | None = None
    transverse_shift_m: float = 0.0
    concrete_volume_m3: float
    longitudinal_direction: str
    M_positive_kNm: float
    M_negative_kNm: float
    has_top_steel: bool
    bottom_face: CombinedFaceOut
    top_face: CombinedFaceOut | None
    # Fase 12 (TBD-C16 en la combinada), aditivo: acero superior TRANSVERSAL; None = no se requiere.
    top_transverse_rebar_label: str | None = None
    # D-1c (2026-10-22), aditivo: None si las franjas cubren toda la longitud.
    transverse_outside_strips: CombinedOutsideStripsOut | None = None
    punching: list[CombinedPunchingOut]
    trace: list[TraceEntryOut] = Field(
        default_factory=list,
        description="Traza SI de esta alternativa del Top-N, identificada por id; claves (scope, id).",
    )
    stability: CombinedStabilityOut | None = Field(
        default=None,
        description=(
            "None cuando ninguna combinación de servicio declara fuerza horizontal: entonces el "
            "momento de las columnas queda acotado por la exigencia de núcleo central."
        ),
    )
    status: str = Field(..., description="CheckStatus crudo: el que usan los criterios")
    status_label: str = Field(
        default="",
        description=(
            "Rótulo del vocabulario único (pendiente 8): CONFORME | ACEPTADA CON OBSERVACIONES "
            "| NO VERIFICADA | RECHAZADA. Es presentación; el criterio va en `status`."
        ),
    )
    scene: "CombinedSceneOut | None" = Field(
        default=None,
        description=(
            "2026-10-22: escena 3D de ESTA alternativa del Top-N, para elegirla en el visor "
            "principal. La de top[0] es la misma que `CombinedDesignResponse.scene`."
        ),
    )


class CombinedComparisonRowOut(BaseModel):
    """Fila de la tabla comparativa de la combinada (integración global)."""

    id: str
    length_m: float
    width_m: float
    h_m: float

    # M3: bw y hf solo existen con la sección T; sin ella no se escriben (la respuesta rectangular no cambia).
    web_width_m: float | None = None
    flange_thickness_m: float | None = None

    @model_serializer(mode="wrap")
    def _sin_t_vacia(self, handler):
        datos = handler(self)
        if self.web_width_m is None and self.flange_thickness_m is None:
            datos.pop("web_width_m", None)
            datos.pop("flange_thickness_m", None)
        return datos
    first_column_edge_distance_m: float | None = None
    transverse_shift_m: float = 0.0
    concrete_volume_m3: float
    steel_mass_kg: float
    # MA B (2026-11-07), aditivo: acero superior no incluido en steel_mass_kg; None = no hay.
    top_steel_mass_kg: float | None = None
    footing_area_m2: float
    max_plan_dimension_m: float
    status: str = Field(..., description="CheckStatus crudo: el que usan los criterios")
    status_label: str = Field(
        default="",
        description=(
            "Rótulo del vocabulario único (pendiente 8): CONFORME | ACEPTADA CON OBSERVACIONES "
            "| NO VERIFICADA | RECHAZADA. Es presentación; el criterio va en `status`."
        ),
    )
    in_pareto: bool = Field(
        default=False,
        description="Frente no dominado por costo. No cambia el estado de la alternativa.",
    )


class CombinedDiscardExampleOut(BaseModel):
    length_m: float
    width_m: float
    h_m: float
    texts: list[str] = Field(default_factory=list)


class CombinedDiscardGroupOut(BaseModel):
    """Fase 2. Un motivo de descarte normalizado de la combinada (no cambia ningún criterio)."""

    category: str
    label: str
    aspect: str
    status: str
    count: int = Field(..., description="Geometrías descartadas con esta causa (una puede tener varias)")
    primary_count: int = Field(..., description="Geometrías cuya causa principal es esta")
    check_ids: list[str] = Field(default_factory=list, description="Entradas de traza que la producen")
    elements: list[str] = Field(default_factory=list)
    code_references: list[str] = Field(default_factory=list)
    has_written_reason: bool = Field(
        ..., description="False si el solver degradó el estado sin escribir un motivo de descarte"
    )
    example: CombinedDiscardExampleOut | None = None


class CombinedUnresolvedGroupOut(BaseModel):
    reason: str
    count: int
    example: CombinedDiscardExampleOut | None = None


class CombinedColumnMarkOut(BaseModel):
    label: str
    x_m: float
    y_m: float
    box: BoxOut


class CombinedVisualBarOut(BaseModel):
    """Barra del armado orientativo de la combinada (posición por convención de dibujo)."""

    group: str
    index: int
    direction: str
    layer: str
    designation: str
    diameter_m: float
    length_m: float
    start: Vec3Out
    end: Vec3Out


class CombinedSceneOut(BaseModel):
    """Esquema 2D de la zapata combinada (pendiente 1). Posiciones resueltas por el motor."""

    alternative_id: str
    status: str
    status_label: str = ""
    status_note: str = ""
    longitudinal_direction: str
    B_m: float
    L_m: float
    h_m: float
    footing: BoxOut
    # M3: alma de la sección T (y `footing` es el ala); sin T no se escribe.
    web: BoxOut | None = None
    columns: list[CombinedColumnMarkOut]
    dimensions: list[DimensionOut]
    scope_note: str
    # 2026-10-22: armado orientativo para el visor (aditivo).
    bars: list[CombinedVisualBarOut] = Field(default_factory=list)
    bars_note: str = ""

    @model_serializer(mode="wrap")
    def _sin_alma_vacia(self, handler):
        datos = handler(self)
        if self.web is None:
            datos.pop("web", None)
        return datos


CombinedAlternativeOut.model_rebuild()


class CombinedDesignResponse(BaseModel):
    top: list[CombinedAlternativeOut]
    evaluated_count: int
    discarded_count: int
    truncated: bool
    search_note: str
    search_boundary_note: str = Field(
        default="",
        description=(
            "Aviso cuando la alternativa recomendada queda pegada al límite del rango "
            "explorado: el barrido no miró más allá y puede haber algo mejor fuera."
        ),
    )
    centering_length_m: float | None = None
    centering_note: str = ""
    axis_convention_note: str

    # --- Integración global: paridad con aislada y conectada (campos aditivos) ---
    comparison: list[CombinedComparisonRowOut] = Field(
        default_factory=list,
        description="Todas las alternativas aceptadas, en orden de costo, con marca de Pareto.",
    )
    pareto_objectives: list[str] = Field(default_factory=list)
    pareto_size: int = 0

    # --- Fase 2: motivos de descarte agrupados (aditivo) ---
    discard_groups: list[CombinedDiscardGroupOut] = Field(default_factory=list)
    discarded_by_status: dict[str, int] = Field(default_factory=dict)
    unresolved_count: int = 0
    unresolved_groups: list[CombinedUnresolvedGroupOut] = Field(default_factory=list)

    # --- Decisión 6: la combinada acepta NO_FAIL; aceptada NO es conforme (aditivo) ---
    # Mismo desglose que la conectada, para que una vista común no tenga que inferirlo.
    # Todos los recuentos son sobre las alternativas ACEPTADAS del barrido, no sobre `top`.
    accepted_count: int = Field(
        default=0, description="Alternativas que ninguna verificación implementada descarta."
    )
    status_summary: dict[str, int] = Field(
        default_factory=dict, description="Cuántas aceptadas hay en cada estado."
    )
    not_verified: list[str] = Field(
        default_factory=list,
        description=(
            "Ids de las aceptadas NO VERIFICADAS. La estabilidad está implementada; "
            "puede quedar NO VERIFICADA cuando faltan datos necesarios para demostrarla."
        ),
    )
    accepted_with_findings: list[str] = Field(
        default_factory=list, description="Ids de las aceptadas con alguna observación (WARNING)."
    )
    accepted_and_compliant: list[str] = Field(
        default_factory=list,
        description=(
            "Ids de las aceptadas en estado PASS o INFO: las únicas presentables como "
            "conformes. Una lista vacía es información, no un fallo del barrido."
        ),
    )
    not_verified_count: int = 0
    accepted_with_findings_count: int = 0
    accepted_and_compliant_count: int = 0
    can_claim_compliance: bool = Field(
        default=False,
        description=(
            "False cuando ninguna alternativa aceptada está en PASS o INFO. La UI no debe "
            "presentar ningún resultado como conforme cuando esto es false."
        ),
    )

    # --- Pendiente 1: esquema 2D (aditivo). Paridad con aislada y conectada ---
    scene: CombinedSceneOut | None = Field(
        default=None,
        description=(
            "Esquema de la PRIMERA alternativa del ordenamiento, la misma que encabeza "
            "`top`. None cuando el barrido no acepta ninguna."
        ),
    )


# =========================================================================
# Viga de conexión — Fase 3
# =========================================================================


class BeamSeismicInput(BaseModel):
    """Datos que deciden si aplica E.030 art. 65.1 y si aplica §21.12.3.3.

    Ninguno tiene valor por defecto que dispare requisitos: si el usuario no los
    declara, el motor lo dice en vez de suponerlos."""

    soil_profile: str | None = Field(
        default=None, description="Perfil de suelo de E.030 art. 14: S0, S1, S2, S3 o S4"
    )
    seismic_zone: int | None = Field(default=None, ge=1, le=4)
    part_of_lateral_force_system: bool = Field(
        default=False,
        description=(
            "True solo si la viga recibe FLEXIÓN de columnas del sistema resistente a "
            "fuerzas laterales. Activa §21.12.3.3, que NO aplica siempre."
        ),
    )
    lateral_system: str | None = Field(
        default=None,
        description="muros_estructurales | dual_tipo_I | porticos | dual_tipo_II",
    )


class BeamDesignRequest(BaseModel):
    """Diseño de una viga de conexión. Los momentos y el cortante son de ENTRADA:
    provienen del análisis de la estructura, no los inventa este motor."""

    project_name: str = "Viga de conexión sin nombre"

    b_m: float = Field(..., gt=0, description="Ancho de la viga")
    h_m: float = Field(..., gt=0, description="Peralte total")
    d_m: float = Field(..., gt=0, description="Peralte efectivo")
    clear_span_m: float = Field(..., gt=0, description="Luz LIBRE entre caras de columna")

    Mu_negative_kNm: float = Field(..., ge=0, description="Momento último negativo, magnitud")
    Mu_positive_kNm: float = Field(..., ge=0, description="Momento último positivo, magnitud")
    Vu_kN: float = Field(..., ge=0)

    sum_Pu_kN: float = Field(
        ..., ge=0,
        description="Carga vertical amplificada de la zapata conectada; E.030 art. 65.1 "
                    "mide sobre ella la fuerza axial mínima",
    )
    longitudinal_db_mm: float = Field(
        default=25.4, gt=0, description="Diámetro de la barra longitudinal; §21.12.3.2 lo usa"
    )
    stirrup_diameter_mm: float = 9.525
    n_legs: int = Field(default=2, ge=2)
    fyt_MPa: float | None = Field(
        default=None, description="Si se omite, se toma min(fy, 420) por §11.5.2"
    )

    materials: MaterialsInput
    soil: SoilInput
    seismic: BeamSeismicInput = Field(default_factory=BeamSeismicInput)
    units: UnitsInput = Field(default_factory=UnitsInput)

    @model_validator(mode="before")
    @classmethod
    def _defectos_en_unidades(cls, data):
        """Los valores por defecto con unidad, en las unidades de la petición (2026-11-03)."""
        return request_with_unit_defaults(cls, data)


class BeamMinSteelOut(BaseModel):
    As_min_10_5_1_cm2: float
    As_min_10_5_2_cm2: float
    As_min_governing_cm2: float
    governed_by: str
    Mcr_kNm: float
    fr_MPa: float
    exempt_by_10_5_3: bool
    equation_substituted: str


class BeamShearOut(BaseModel):
    Vu_kN: float
    phi: float
    Vc_kN: float
    phi_Vc_kN: float
    Vs_required_kN: float
    Vs_max_kN: float
    Vs_exceeds_limit: bool
    stirrups_required: bool
    av_min_required: bool
    av_min_exemption: str
    Av_over_s_governing_cm2_m: float
    stirrup_label: str | None = None
    spacing_cm: float | None = None
    spacing_limit_cm: float | None = None
    spacing_limit_reference: str | None = None
    status_ok: bool
    message: str
    code_reference: str


class BeamInteractionPointOut(BaseModel):
    Pn_kN: float
    Mn_kNm: float
    phi: float
    phi_Pn_kN: float
    phi_Mn_kNm: float


class BeamAxialFlexureOut(BaseModel):
    Pu_kN: float
    Mu_kNm: float
    Pn_max_kN: float
    phi_Pn_max_kN: float
    P0_tension_kN: float
    phi_Mn_at_Pu_kNm: float | None
    phi_at_Pu: float | None
    demand_ratio: float
    inside_diagram: bool
    axial_cap_ok: bool
    status_ok: bool
    message: str
    equation_substituted: str
    code_reference: str
    diagram: list[BeamInteractionPointOut] = Field(default_factory=list)


class BeamLateralRequirementsOut(BaseModel):
    applies: bool
    section: str
    system_label: str
    reason: str
    disallows_10_5_3: bool
    positive_moment_ratio_at_joint: float | None
    max_tension_ratio: float | None
    min_clear_span_over_depth: float | None
    min_width_over_depth: float | None
    not_implemented: list[str]


class BeamDesignResponse(BaseModel):
    project_name: str
    b_m: float
    h_m: float
    d_m: float
    clear_span_m: float

    status: str
    messages: list[str]

    dimension_required_mm: float
    dimension_provided_mm: float
    dimension_ok: bool
    dimension_equation: str

    Mu_negative_kNm: float
    Mu_positive_kNm: float
    As_negative_cm2: float
    As_positive_cm2: float
    min_steel_negative: BeamMinSteelOut
    min_steel_positive: BeamMinSteelOut

    shear: BeamShearOut
    confinement_limit_cm: float
    confinement_provided_cm: float | None
    confinement_governed_by: str
    confinement_ok: bool | None

    axial_required: bool
    axial_N_kN: float
    axial_trigger_note: str
    axial_flexure_negative: BeamAxialFlexureOut | None = None
    axial_flexure_positive: BeamAxialFlexureOut | None = None

    lateral_requirements: BeamLateralRequirementsOut | None = None

    trace: list[TraceEntryOut]


# =========================================================================
# Cimentación conectada — Fase 4E
# =========================================================================
#
# VOCABULARIO CERRADO. Cuatro palabras con cuatro significados que no se solapan, y
# que esta capa NO puede difuminar:
#
#   RECHAZADA     el sistema no se pudo plantear, o una verificación resultó FAIL
#   ACEPTADA      ninguna verificación IMPLEMENTADA la descarta. Nada más.
#   NO VERIFICADA aceptada, pero con un pendiente abierto que impide pronunciarse
#   CONFORME      aceptada, sin pendientes abiertos y sin observaciones
#
# La palabra «válida» no aparece en estos DTOs, y hay un test de contrato que lo
# comprueba sobre el esquema. Todo lo que la UI necesita para no mentir viaja como
# CAMPO EXPLÍCITO: las `@property` del motor no se serializan, y confiar en ellas era
# la vía directa a que un NO VERIFICADO llegara al navegador como «una alternativa más».


class ConnectedColumnInput(SupportedElementInput):
    label: str
    shape: ColumnShape = "cuadrada"
    bx_m: float = 0.50
    by_m: float = 0.50
    # 2026-09-28 (aditivo): gancho del acero de ESTA zapata. Nunca se asume.
    hook_type_x: Literal["ninguno", "90", "180"] = "ninguno"
    hook_type_y: Literal["ninguno", "90", "180"] = "ninguno"
    # Fase 12, P12-21 B (2026-11-07), aditivo: gancho de la barra SUPERIOR de esta zapata.
    top_hook_type_x: Literal["ninguno", "90", "180"] = "ninguno"
    top_hook_type_y: Literal["ninguno", "90", "180"] = "ninguno"
    combinations: list[LoadCombinationInput] = Field(default_factory=list)
    load_cases: list[LoadCaseInput] | None = Field(default=None, description="Fase 10B, modo por casos")


class EdgeAnchorInput(BaseModel):
    """Condición de lindero de la zapata exterior.

    Se declara como borde + holgura y no como desplazamiento respecto del centro
    porque lo que permanece fijo durante el barrido es la condición de borde, no la
    distancia al centroide."""

    edge: str = Field(default="X_MIN", description="X_MIN | X_MAX | Y_MIN | Y_MAX")
    face_clearance_m: float = Field(
        default=0.0, ge=0.0,
        description="Cara de la columna al borde. Cero = al ras del lindero.",
    )


class ConnectingBeamInput(BaseModel):
    b_m: float
    h_m: float
    d_m: float
    support_mode: str = Field(
        ...,
        description=(
            "TBD-C4, OBLIGATORIO y sin valor por defecto. En esta versión el único valor "
            "admitido es SIN_APOYO: APOYA_EN_SUELO se RECHAZA por validación (decisión 5, "
            "2026-09-20), porque el motor no modela la reacción del terreno bajo la viga e "
            "ignorarla deja la zapata interior del lado inseguro."
        ),
    )
    # --- TBD-C1, decisión 4 (campo aditivo) ---
    stiffness_declaration: str | None = Field(
        default=None,
        description=(
            "TBD-C1. Declaración del proyectista sobre E.060 §15.2.6: NO_EVALUADA | "
            "DECLARADA_POR_PROYECTISTA. El artículo EXIGE evaluar la rigidez de la viga de "
            "conexión y del conjunto suelo-cimentación, pero no prescribe método ni umbral, "
            "de modo que el motor no puede responderla y solo registra quién lo hace. "
            "Declararla levanta ÚNICAMENTE ese bloqueo: no convierte el resultado en "
            "conforme. Sin declarar equivale a NO_EVALUADA."
        ),
    )
    self_weight_mode: str = Field(
        ...,
        description="TBD-C5, OBLIGATORIO: EXPLICITO | EN_CARGAS_DE_COLUMNA | DESPRECIADO.",
    )
    concrete_unit_weight_kNm3: float = 24.0
    # --- Fase 9a (campo aditivo) ---
    soffit_above_base_m: float | None = Field(
        default=None,
        description=(
            "z_b: altura del FONDO de la viga sobre la base de cimentación, en la unidad de "
            "longitud de la petición. OBLIGATORIA con EXPLICITO y sin valor por defecto; no "
            "se admite con los otros dos modos."
        ),
    )
    # --- TBD-C13 A′ (campo aditivo) ---
    self_weight_dead_load_factor: float | None = Field(
        default=None,
        ge=0.0,
        description=(
            "TBD-C13. Factor de CARGA MUERTA del peso propio de la viga en las combinaciones "
            "FACTORIZADAS del MODO DIRECTO. Dato del proyectista, sin valor por defecto: el "
            "motor no puede inferirlo de una combinación ya formada. Sin él, la verificación "
            "`beam_self_weight_mode` queda NO VERIFICADA. No se usa en el modo por casos."
        ),
    )


class ConnectedSearchInput(BaseModel):
    """Rangos del barrido. Las dos zapatas se barren por separado."""

    # 2026-09-28: OPCIONALES. Con `auto_ranges` —o si falta alguno— los estima el
    # programa, comparte peralte entre las dos zapatas y ajusta el tope al tamaño de la
    # malla, para no truncar (se declara en la respuesta).
    ext_long_min_m: float | None = None
    ext_long_max_m: float | None = None
    ext_long_step_m: float = 0.20
    ext_transv_min_m: float | None = None
    ext_transv_max_m: float | None = None
    ext_transv_step_m: float = 0.20

    int_long_min_m: float | None = None
    int_long_max_m: float | None = None
    int_long_step_m: float = 0.20
    int_transv_min_m: float | None = None
    int_transv_max_m: float | None = None
    int_transv_step_m: float = 0.20
    auto_ranges: bool = False

    h_min_m: float = 0.50
    h_max_m: float = 1.20
    h_step_m: float = 0.10

    max_systems: int = Field(
        default=DEFAULT_MAX_CONNECTED_SYSTEMS, gt=0,
        description=(
            "Tope de ternas a evaluar. EDITABLE: el valor por defecto es un punto de "
            "partida, no un límite del producto. Al alcanzarlo la respuesta trae "
            "`truncated=true` y `search_note` con la advertencia — nunca en silencio."
        ),
    )
    same_depth_both_footings: bool = Field(
        default=False,
        description=(
            "Si es true, las dos zapatas comparten peralte. Es una RESTRICCIÓN del "
            "usuario y puede dejar fuera el óptimo: por eso el valor por defecto es "
            "false y el programa no lo impone."
        ),
    )


class ConnectedDesignRequest(BaseModel):
    project_name: str = "Cimentación conectada sin nombre"
    # Fase 10B: definiciones comunes a las dos columnas en el modo por casos.
    combination_definitions: list[CombinationDefinitionInput] | None = None
    combination_set: Literal["E060_E030"] | None = Field(default=None, description=COMBINATION_SET_DESCRIPTION)

    analysis_model: str = Field(
        ...,
        description=(
            "OBLIGATORIO, sin valor por defecto: ARTICULADO | CUERPO_RIGIDO. Ninguna "
            "norma dice cuál corresponde; lo elige el proyectista y queda registrado."
        ),
    )
    couple_transfer_mode: str = Field(
        ...,
        description="TBD-C11, OBLIGATORIO: EQUILIBRIO_EN_CIMENTACION | PAR_PURO_EN_ZAPATA.",
    )

    exterior: ConnectedColumnInput
    interior: ConnectedColumnInput
    anchor: EdgeAnchorInput = Field(default_factory=EdgeAnchorInput)
    # Fase 13, L1 A: la segunda zapata también junto a un lindero, en el borde opuesto. Solo con
    # CUERPO_RIGIDO. None = concéntrica, como siempre.
    interior_anchor: EdgeAnchorInput | None = None
    beam: ConnectingBeamInput
    axis_distance_m: float = Field(..., gt=0)
    longitudinal_axis: str = "X"

    materials: MaterialsInput
    soil: SoilInput
    search: ConnectedSearchInput
    units: UnitsInput = Field(default_factory=UnitsInput)
    top_n: int = 5
    # 2026-09-28: linderos del fondo y laterales (el del inicio lo da `anchor`).
    site_limits: SiteLimitsInput | None = None

    @model_validator(mode="before")
    @classmethod
    def _defectos_en_unidades(cls, data):
        """Los valores por defecto con unidad, en las unidades de la petición (2026-11-03)."""
        return request_with_unit_defaults(cls, data)

    @model_validator(mode="after")
    def _conjunto_estandar(self) -> "ConnectedDesignRequest":
        _expandir_conjunto_estandar(self, [self.exterior.load_cases, self.interior.load_cases], self.soil)
        return self

    @model_validator(mode="after")
    def _sin_apoyo_sin_seccion(self) -> "ConnectedDesignRequest":
        # D13-6: el apoyo sin sección solo existe en la combinada.
        if "APOYO_SIN_SECCION" in (self.exterior.element_type, self.interior.element_type):
            raise ValueError("Un apoyo sin sección solo se admite en la zapata combinada (D13-6).")
        return self


class DoubleEdgeLineInput(BaseModel):
    """Una corrida en su lindero: sus elementos y su muro. `edge` es el borde junto al lindero."""

    label: str = Field(..., min_length=1)
    edge: Literal["X_MIN", "X_MAX", "Y_MIN", "Y_MAX"]
    edge_clearance_m: float = Field(default=0.0, ge=0.0, description="Del elemento más cercano al lindero")
    columns: list[CombinedColumnInput] = Field(..., min_length=2)
    strip: StripInput


class FarFootingInput(ConnectedColumnInput):
    """La zapata concéntrica de una viga que no llega a la otra corrida (ejes 1 y 2, D13-4 A).

    Sin dimensiones, el programa busca la menor viable en `search`. Las tres, o ninguna."""

    B_m: float | None = Field(default=None, gt=0)
    L_m: float | None = Field(default=None, gt=0)
    h_m: float | None = Field(default=None, gt=0)


class BeamCrossingInput(BaseModel):
    """Un elemento interior que revisar contra la viga (L8), en coordenadas de la viga."""

    label: str = Field(..., min_length=1)
    s_m: float
    t_m: float = 0.0
    size_along_m: float = Field(..., gt=0)
    size_across_m: float = Field(..., gt=0)


class BeamDepthSearchInput(BaseModel):
    """V2 (2026-11-09): buscar h desde L/7, con d = h − recubrimiento − estribo − db/2.

    El recubrimiento es un caso de E.060 §7.7.1 o un valor en mm, declarado: nunca se supone."""

    cover: TopCoverInput
    stirrup_designation: str = Field(..., description='Estribo, p. ej. 3/8"')
    step_m: float = Field(default=0.05, gt=0, description="SUPUESTO de búsqueda, editable")
    max_factor: float = Field(default=1.5, ge=1.0, description="h ≤ factor·h₀; SUPUESTO, editable")

    @model_validator(mode="after")
    def _barra_del_catalogo(self) -> "BeamDepthSearchInput":
        from engine.codes.peru.rebar_catalog_peru import rebar_by_designation

        rebar_by_designation(self.stirrup_designation)  # ValueError → 422
        return self


class FarLineInput(BaseModel):
    """V3: combinada interior, al final de una viga o en medio de un eje (V3-e), con su lindero al inicio."""

    label: str = Field(..., min_length=1)
    columns: list[CombinedColumnInput] = Field(..., min_length=2)
    longitudinal_direction: Literal["X", "Y"]
    start_clearance_m: float = Field(default=0.0, ge=0.0)
    width_min_m: float = Field(default=0.4, gt=0)
    width_max_m: float = Field(default=1.6, gt=0)
    width_step_m: float = Field(default=0.1, gt=0)
    h_min_m: float = Field(default=0.5, gt=0)
    h_max_m: float = Field(default=0.9, gt=0)
    h_step_m: float = Field(default=0.1, gt=0)
    # Gancho declarado de la parrilla inferior; nunca se supone. Contra la calle suele hacer falta.
    hook_type_longitudinal: Literal["ninguno", "90", "180"] = "ninguno"
    hook_type_transverse: Literal["ninguno", "90", "180"] = "ninguno"


class BeamTieInput(BaseModel):
    """Una viga: entre una columna de cada corrida, o de una corrida a una zapata concéntrica."""

    label: str = Field(..., min_length=1)
    column_a: str | None = None
    column_b: str | None = None
    far_footing: FarFootingInput | None = None
    far_line: str | None = None
    far_column: str | None = None
    axis_distance_m: float = Field(..., gt=0)
    beam: ConnectingBeamInput
    crossings: list[BeamCrossingInput] = Field(default_factory=list)
    # V2: con búsqueda, `beam.h_m` y `beam.d_m` se sustituyen por los del peralte elegido.
    depth_search: BeamDepthSearchInput | None = None
    # V3-e y V3-f (2026-11-10): el eje pasa por la combinada `via_line`; `via_columns`, su columna del lado de
    # la corrida a y la del lado de la b; `via_distance_m`, de column_a a la primera por el eje.
    via_line: str | None = None
    via_columns: tuple[str, str] | None = None
    via_distance_m: float | None = Field(default=None, gt=0)


class DoubleEdgeSearchInput(BaseModel):
    width_step_m: float = Field(default=0.10, gt=0)
    h_min_m: float = Field(default=0.50, gt=0)
    h_max_m: float = Field(default=1.00, gt=0)
    h_step_m: float = Field(default=0.10, gt=0)
    max_systems: int = Field(
        default=1500, gt=0, description="Tope de sistemas: si se alcanza, la respuesta lo dice (`truncated`).",
    )
    self_weight_dead_load_factor: float | None = None
    far_side_min_m: float = Field(default=1.0, gt=0)
    far_side_max_m: float = Field(default=3.0, gt=0)
    far_side_step_m: float = Field(default=0.2, gt=0)
    far_h_min_m: float = Field(default=0.5, gt=0)
    far_h_max_m: float = Field(default=0.8, gt=0)
    far_h_step_m: float = Field(default=0.1, gt=0)


class DoubleEdgeDesignRequest(BaseModel):
    """Doble lindero (Fase 13, D13-4 A; L1 a L5). `line_a` y `line_b`, en linderos opuestos."""

    project_name: str = "Doble lindero sin nombre"
    combination_definitions: list[CombinationDefinitionInput] | None = None
    combination_set: Literal["E060_E030"] | None = Field(default=None, description=COMBINATION_SET_DESCRIPTION)
    line_a: DoubleEdgeLineInput
    line_b: DoubleEdgeLineInput
    beams: list[BeamTieInput] = Field(..., min_length=1)
    # V3: combinadas interiores del sistema.
    far_lines: list[FarLineInput] = Field(default_factory=list)
    materials: MaterialsInput
    soil: SoilInput
    top_cover: TopCoverInput = Field(default_factory=TopCoverInput)
    search: DoubleEdgeSearchInput = Field(default_factory=DoubleEdgeSearchInput)
    units: UnitsInput = Field(default_factory=UnitsInput)
    top_n: int = 5

    @model_validator(mode="before")
    @classmethod
    def _defectos_en_unidades(cls, data):
        return request_with_unit_defaults(cls, data)

    @model_validator(mode="after")
    def _conjunto_estandar(self) -> "DoubleEdgeDesignRequest":
        _expandir_conjunto_estandar(
            self,
            [c.load_cases for c in self.line_a.columns + self.line_b.columns]
            + [v.far_footing.load_cases for v in self.beams if v.far_footing is not None]
            + [c.load_cases for f in self.far_lines for c in f.columns],
            self.soil,
        )
        return self

    @model_validator(mode="after")
    def _lineas_coherentes(self) -> "DoubleEdgeDesignRequest":
        if self.line_a.label == self.line_b.label:
            raise ValueError("Las dos líneas deben tener etiquetas distintas.")
        if self.line_a.edge[0] != self.line_b.edge[0] or self.line_a.edge == self.line_b.edge:
            raise ValueError(
                f"Las dos líneas deben estar en linderos opuestos: {self.line_a.edge} y {self.line_b.edge}."
            )
        return self


class AxisFootingInput(ConnectedColumnInput):
    """Una zapata del eje de zapatas conectadas (Fase 14, E1): su columna, en su posición de la planta.

    `edge`: contra el lindero del INICIO (menor coordenada del eje) o del FIN, con la cara de la columna al ras.
    `transverse_edge` (E4): contra un lindero perpendicular al eje, del lado MIN o MAX. Dimensiones: las tres o
    ninguna; sin ellas, el programa las busca."""

    along_m: float = Field(..., description="Coordenada del eje de la columna A LO LARGO del eje de la viga")
    across_m: float = Field(..., description="Coordenada perpendicular; la misma en todas las columnas del eje")
    edge: Literal["INICIO", "FIN"] | None = None
    transverse_edge: Literal["MIN", "MAX"] | None = None
    edge_clearance_m: float = Field(default=0.0, ge=0.0, description="Cara de la columna al borde de lindero; cero = al ras")
    transverse_clearance_m: float = Field(default=0.0, ge=0.0)
    B_m: float | None = Field(default=None, gt=0)
    L_m: float | None = Field(default=None, gt=0)
    h_m: float | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def _tres_o_ninguna(self) -> "AxisFootingInput":
        dadas = [v is not None for v in (self.B_m, self.L_m, self.h_m)]
        if any(dadas) and not all(dadas):
            raise ValueError(f"{self.label}: declare B, L y h, o ninguna para que las busque el programa.")
        return self


class FootingAxisSearchInput(BaseModel):
    side_min_m: float = Field(default=0.80, gt=0)
    side_max_m: float = Field(default=4.00, gt=0)
    side_step_m: float = Field(default=0.10, gt=0)
    h_min_m: float = Field(default=0.50, gt=0)
    h_max_m: float = Field(default=1.20, gt=0)
    h_step_m: float = Field(default=0.10, gt=0)
    max_iterations: int = Field(default=60, gt=0, description="Tope de la búsqueda iterativa")
    cover_override_mm: float | None = None
    self_weight_dead_load_factor: float | None = None


class FootingAxisDesignRequest(BaseModel):
    """Eje de zapatas conectadas (Fase 14, decisiones E1, E2 y E4, `docs/fase14_cimentacion_como_sesion17.md`)."""

    project_name: str = "Eje de zapatas sin nombre"
    combination_definitions: list[CombinationDefinitionInput] | None = None
    combination_set: Literal["E060_E030"] | None = Field(default=None, description=COMBINATION_SET_DESCRIPTION)
    label: str = Field(default="Eje", min_length=1)
    axis: Literal["X", "Y"]
    footings: list[AxisFootingInput] = Field(..., min_length=2)
    beam: ConnectingBeamInput
    materials: MaterialsInput
    soil: SoilInput
    top_cover: TopCoverInput | None = None
    search: FootingAxisSearchInput = Field(default_factory=FootingAxisSearchInput)
    units: UnitsInput = Field(default_factory=UnitsInput)

    @model_validator(mode="before")
    @classmethod
    def _defectos_en_unidades(cls, data):
        return request_with_unit_defaults(cls, data)

    @model_validator(mode="after")
    def _conjunto_estandar(self) -> "FootingAxisDesignRequest":
        _expandir_conjunto_estandar(self, [f.load_cases for f in self.footings], self.soil)
        return self

    @model_validator(mode="after")
    def _todas_o_ninguna(self) -> "FootingAxisDesignRequest":
        dadas = {f.B_m is not None for f in self.footings}
        if len(dadas) > 1:
            raise ValueError("Declare las dimensiones de TODAS las zapatas del eje, o de ninguna.")
        if any(f.element_type == "APOYO_SIN_SECCION" for f in self.footings):
            raise ValueError("Un apoyo sin sección solo se admite en la zapata combinada (D13-6).")
        return self


class FootingAxisFootingOut(BaseModel):
    label: str
    B_m: float
    L_m: float
    h_m: float
    center_x_m: float
    center_y_m: float
    column_offset_x_m: float
    column_offset_y_m: float
    rebar_x_label: str | None = None
    rebar_y_label: str | None = None
    # Fase 15: acero superior de la zapata (P12-6 A), ya diseñado por el motor. Aditivo.
    top_rebar_x_label: str | None = None
    top_rebar_y_label: str | None = None
    status: str
    status_label: str
    discard_reasons: list[str] = []


class FootingAxisBeamOut(BaseModel):
    label: str
    clear_span_m: float
    free_span_m: float
    Mu_negative_kNm: float
    Mu_positive_kNm: float
    Vu_kN: float
    As_negative_m2: float
    As_positive_m2: float
    status: str
    status_label: str


class FootingAxisDesignResponse(BaseModel):
    label: str
    axis: str
    status: str | None
    status_label: str
    footings: list[FootingAxisFootingOut]
    beams: list[FootingAxisBeamOut]
    concrete_volume_m3: float | None
    checks: list[DoubleEdgeCheckOut]
    discard_reasons: list[str]
    searched: bool
    search_iterations: int
    search_note: str | None
    stopped_because: str | None
    hypotheses: list[str]


class GroupFootingInput(ConnectedColumnInput):
    """Una zapata del grupo (Fase 14, E7): su columna en (x, y) de la planta.

    `edge_x` / `edge_y`: contra un lindero del lado de menor (MIN) o mayor (MAX) coordenada, con la cara de la columna a
    `clearance` de ese borde (cero = al ras). Dimensiones: las tres o ninguna; sin ellas, el programa las busca."""

    x_m: float
    y_m: float
    edge_x: Literal["MIN", "MAX"] | None = None
    edge_y: Literal["MIN", "MAX"] | None = None
    clearance_x_m: float = Field(default=0.0, ge=0.0)
    clearance_y_m: float = Field(default=0.0, ge=0.0)
    B_m: float | None = Field(default=None, gt=0, description="A lo largo de X")
    L_m: float | None = Field(default=None, gt=0, description="A lo largo de Y")
    h_m: float | None = Field(default=None, gt=0)
    beam_takes_flexure: bool = Field(
        default=True, description="E8. False en la zapata bajo un muro con sus columnas: su flexión es de la zapata.")
    inner_elements: list["GroupInnerElementInput"] = Field(
        default_factory=list, description="TBD-C18: elementos dentro de la zapata (núcleo); se verifican los planos "
        "entre ellos (E.060 §15.4.1) y el punzonamiento de cada uno.")

    @model_validator(mode="after")
    def _tres_o_ninguna(self) -> "GroupFootingInput":
        dadas = [v is not None for v in (self.B_m, self.L_m, self.h_m)]
        if any(dadas) and not all(dadas):
            raise ValueError(f"{self.label}: declare B, L y h, o ninguna para que las busque el programa.")
        return self


class GroupInnerElementInput(BaseModel):
    """Un elemento dentro de una zapata del grupo, en (x, y) de la planta."""

    label: str = Field(..., min_length=1)
    x_m: float
    y_m: float
    bx_m: float = Field(..., gt=0)
    by_m: float = Field(..., gt=0)
    element_type: Literal["COLUMNA", "PLACA", "MURO_ALBANILERIA"] = "COLUMNA"


GroupFootingInput.model_rebuild()


class GroupBeamInput(BaseModel):
    """Una viga del grupo: une las columnas de dos zapatas alineadas en X o en Y. Sin `beam`, la sección común."""

    label: str = Field(..., min_length=1)
    a: str
    b: str
    beam: ConnectingBeamInput | None = None
    rigid: bool = Field(default=True, description="False: viga que solo carga (muro, apoyo), simplemente apoyada; no ata las zapatas")
    # Punto de unión con cada zapata; sin él, el eje de su columna. Los dos números o ninguno.
    a_x_m: float | None = None
    a_y_m: float | None = None
    b_x_m: float | None = None
    b_y_m: float | None = None

    @model_validator(mode="after")
    def _uniones(self) -> "GroupBeamInput":
        for x, y in ((self.a_x_m, self.a_y_m), (self.b_x_m, self.b_y_m)):
            if (x is None) != (y is None):
                raise ValueError(f"Viga {self.label}: el punto de unión lleva sus dos coordenadas, o ninguna.")
        return self


class GroupExtraLoadInput(BaseModel):
    """Carga que no llega por la columna de una zapata: otra columna o un muro sobre la misma zapata (`footing`), o un
    muro (UNIFORME) o un apoyo (PUNTUAL) que descansa en una viga (`beam`)."""

    label: str = Field(..., min_length=1)
    x_m: float
    y_m: float
    footing: str | None = None
    beam: str | None = None
    kind: Literal["PUNTUAL", "UNIFORME"] = "PUNTUAL"
    combinations: list[LoadCombinationInput] = Field(default_factory=list)
    load_cases: list[LoadCaseInput] | None = None


class FootingGroupSearchInput(FootingAxisSearchInput):
    max_iterations: int = Field(default=120, gt=0, description="Tope de la búsqueda iterativa")
    grow_beams: bool = Field(default=False, description="Una viga que falla crece hasta los topes; si no, su sección es dato")
    beam_h_step_m: float = Field(default=0.10, gt=0)
    beam_h_max_m: float = Field(default=1.20, gt=0)
    beam_b_step_m: float = Field(default=0.05, gt=0)
    beam_b_max_m: float = Field(default=0.60, gt=0)
    beam_h_min_m: float = Field(default=0.40, gt=0)
    prune: bool = Field(default=False, description="Reducir la geometría hallada mientras siga cumpliendo")
    prune_max_solves: int = Field(default=400, gt=0)


class FootingGroupDesignRequest(BaseModel):
    """Grupo de zapatas con vigas en X y en Y (Fase 14, E7, `docs/fase14_cimentacion_como_sesion17.md`)."""

    project_name: str = "Grupo de zapatas sin nombre"
    combination_definitions: list[CombinationDefinitionInput] | None = None
    combination_set: Literal["E060_E030"] | None = Field(default=None, description=COMBINATION_SET_DESCRIPTION)
    label: str = Field(default="Grupo", min_length=1)
    footings: list[GroupFootingInput] = Field(..., min_length=2)
    beams: list[GroupBeamInput] = Field(..., min_length=1)
    extra_loads: list[GroupExtraLoadInput] = Field(default_factory=list)
    uplift_rejection: Literal["TODAS", "SERVICIO"] = Field(
        default="TODAS", description="Combinaciones en que el despegue de una zapata rechaza el grupo. SERVICIO es declaración del proyectista.")
    lateral_system_x: Literal["porticos", "dual", "muros_estructurales", "albanileria"] | None = Field(
        default=None, description="Fase 15 (AC-3): sistema sismorresistente en X para §21.12.3.3. Sin él, NO VERIFICADO.")
    lateral_system_y: Literal["porticos", "dual", "muros_estructurales", "albanileria"] | None = Field(
        default=None, description="Fase 15 (AC-3): sistema sismorresistente en Y para §21.12.3.3. Sin él, NO VERIFICADO.")
    # Caja del lote: la búsqueda no hace crecer una zapata fuera de ella. Sin declarar, no se limita.
    lot_x_min_m: float | None = None
    lot_x_max_m: float | None = None
    lot_y_min_m: float | None = None
    lot_y_max_m: float | None = None
    beam: ConnectingBeamInput
    materials: MaterialsInput
    soil: SoilInput
    top_cover: TopCoverInput | None = None
    search: FootingGroupSearchInput = Field(default_factory=FootingGroupSearchInput)
    units: UnitsInput = Field(default_factory=UnitsInput)

    @model_validator(mode="before")
    @classmethod
    def _defectos_en_unidades(cls, data):
        return request_with_unit_defaults(cls, data)

    @model_validator(mode="after")
    def _conjunto_estandar(self) -> "FootingGroupDesignRequest":
        _expandir_conjunto_estandar(self, [x.load_cases for x in [*self.footings, *self.extra_loads]], self.soil)
        return self

    @model_validator(mode="after")
    def _todas_o_ninguna(self) -> "FootingGroupDesignRequest":
        if len({f.B_m is not None for f in self.footings}) > 1:
            raise ValueError("Declare las dimensiones de TODAS las zapatas del grupo, o de ninguna.")
        if any(f.element_type == "APOYO_SIN_SECCION" for f in self.footings):
            raise ValueError("Un apoyo sin sección solo se admite en la zapata combinada (D13-6).")
        return self


class FootingGroupBeamOut(FootingAxisBeamOut):
    axis: str
    a: str
    b: str
    b_m: float
    h_m: float
    rigid: bool = True
    # Fase 15: detallado de la viga (barras, estribos, anclaje). Aditivo.
    top_bars_label: str | None = None
    bottom_bars_label: str | None = None
    stirrups_label: str | None = None
    Vu_design_kN: float | None = None
    phi_Mn_negative_kNm: float | None = None
    phi_Mn_positive_kNm: float | None = None
    anchorage: dict[str, str] = Field(default_factory=dict)
    detail_status: str | None = None
    # Extremos del vano libre en la planta (m), para dibujarla.
    start_x_m: float
    start_y_m: float
    end_x_m: float
    end_y_m: float


class SteelScheduleRowOut(BaseModel):
    """Una fila de la planilla de acero (Fase 15): barras iguales de una pieza."""

    element: str
    piece: str
    designation: str
    count: int
    length_m: float
    total_length_m: float
    kg_per_m: float
    mass_kg: float
    note: str = ""


class FootingGroupDesignResponse(BaseModel):
    label: str
    status: str | None
    status_label: str
    open_tbds: list[str] = []
    footings: list[FootingAxisFootingOut]
    beams: list[FootingGroupBeamOut]
    concrete_volume_m3: float | None
    steel_mass_kg: float | None = Field(default=None, description="Parrillas inferiores de las zapatas; sin las vigas")
    # Fase 15: planilla de acero de todo el sistema (zapatas, acero superior e interior, vigas y estribos). Aditivo.
    steel_schedule: list[SteelScheduleRowOut] = Field(default_factory=list)
    steel_schedule_total_kg: float | None = Field(default=None, description="Todo el acero de la planilla")
    steel_schedule_notes: list[str] = Field(default_factory=list)
    # Trayectorias del acero para dibujarlo (propuesta geométrica A del 17-10-2026; no es plano de construcción).
    steel_paths: list[dict] = Field(default_factory=list, description="SteelPath: x, y de planta y z desde la base (SI)")
    trace: list[TraceEntryOut] = Field(default_factory=list, description="La traza completa, en SI, por (scope, id)")
    checks: list[DoubleEdgeCheckOut]
    discard_reasons: list[str]
    searched: bool
    search_iterations: int
    search_note: str | None
    stopped_because: str | None
    hypotheses: list[str]


class WallNodeInput(BaseModel):
    """Un nudo del muro en el tramo (una reacción), en su posición a lo largo del tramo."""

    label: str = Field(..., min_length=1)
    along_m: float
    combinations: list[LoadCombinationInput] = Field(default_factory=list)
    load_cases: list[LoadCaseInput] | None = None


class PlainConcreteInput(BaseModel):
    kind: Literal["SIMPLE", "CICLOPEO"]
    fc_design_MPa: float = Field(..., gt=0, description="El f'c de DISEÑO; en ciclópeo, ≤ 10 MPa (E.060 §22.10.2.3)")
    fc_matrix_MPa: float | None = Field(default=None, gt=0, description="Ciclópeo: la matriz, ≥ 14 MPa (§22.10.1 a)")
    unit_weight_kNm3: float = Field(default=23.0, gt=0)


class PlainStripSearchInput(BaseModel):
    B_min_m: float = Field(default=0.40, gt=0)
    B_max_m: float = Field(default=1.50, gt=0)
    B_step_m: float = Field(default=0.05, gt=0)
    h_min_m: float = Field(default=0.30, gt=0)
    h_max_m: float = Field(default=1.00, gt=0)
    h_step_m: float = Field(default=0.10, gt=0)


class PlainStripDesignRequest(BaseModel):
    """Cimiento corrido de concreto simple o ciclópeo bajo un tramo de muro (Fase 14, E5; C1 a C3)."""

    project_name: str = "Cimiento corrido sin nombre"
    combination_definitions: list[CombinationDefinitionInput] | None = None
    combination_set: Literal["E060_E030"] | None = Field(default=None, description=COMBINATION_SET_DESCRIPTION)
    label: str = Field(default="Tramo", min_length=1)
    axis: Literal["X", "Y"]
    start_m: float
    end_m: float
    across_m: float = 0.0
    wall_thickness_m: float = Field(..., gt=0)
    wall_type: Literal["MURO_ALBANILERIA", "MURO_CONCRETO"] = "MURO_ALBANILERIA"
    rigid_body_declaration: Literal["CUERPO_RIGIDO"] | None = None
    nodes: list[WallNodeInput] = Field(..., min_length=1)
    plain_concrete: PlainConcreteInput
    soil: SoilInput
    B_m: float | None = Field(default=None, gt=0)
    h_m: float | None = Field(default=None, gt=0)
    search: PlainStripSearchInput = Field(default_factory=PlainStripSearchInput)
    units: UnitsInput = Field(default_factory=UnitsInput)

    @model_validator(mode="before")
    @classmethod
    def _defectos_en_unidades(cls, data):
        return request_with_unit_defaults(cls, data)

    @model_validator(mode="after")
    def _conjunto_estandar(self) -> "PlainStripDesignRequest":
        _expandir_conjunto_estandar(self, [n.load_cases for n in self.nodes], self.soil)
        return self

    @model_validator(mode="after")
    def _dos_o_ninguna(self) -> "PlainStripDesignRequest":
        if (self.B_m is None) != (self.h_m is None):
            raise ValueError("Declare el ancho B y el espesor h, o ninguno para que los busque el programa.")
        return self


class PlainStripDesignResponse(BaseModel):
    label: str
    status: str | None
    status_label: str
    B_m: float | None
    h_m: float | None
    length_m: float
    concrete_volume_m3: float | None
    Mu_kNm_per_m: float | None
    phiMn_kNm_per_m: float | None
    Vu_kN_per_m: float | None
    phiVn_kN_per_m: float | None
    checks: list[DoubleEdgeCheckOut]
    discard_reasons: list[str]
    searched: bool
    evaluated_count: int
    search_note: str | None
    stopped_because: str | None
    hypotheses: list[str]


class DoubleEdgeReportRequest(DoubleEdgeDesignRequest):
    alternative_id: str | None = None


class DoubleEdgeCheckOut(BaseModel):
    scope: str | None = None
    id: str
    description: str
    status: str
    open_tbd: str | None = None


class DoubleEdgeBeamOut(BaseModel):
    label: str
    clear_span_m: float
    Mu_negative_kNm: float
    Vu_kN: float
    As_negative_m2: float
    As_positive_m2: float
    status: str
    status_label: str


class DoubleEdgeFarFootingOut(BaseModel):
    label: str
    B_m: float
    L_m: float
    h_m: float
    status: str
    status_label: str
    searched: bool = Field(default=False, description="True si el programa buscó sus dimensiones")


class DoubleEdgeFarLineOut(BaseModel):
    label: str
    length_m: float
    width_m: float
    h_m: float
    # Desde el extremo del lindero hasta el eje de la primera columna (V3): la posición de la combinada. El
    # largo puede superar al del centrado, alargado por el extremo lejano para desarrollar (2026-11-10).
    start_to_first_column_m: float | None = None
    status: str
    status_label: str


class DoubleEdgeAlternativeOut(BaseModel):
    id: str
    width_a_m: float
    width_b_m: float
    h_a_m: float
    h_b_m: float
    concrete_volume_m3: float
    steel_mass_kg: float
    status: str
    status_label: str
    beams: list[DoubleEdgeBeamOut]
    far_footings: list[DoubleEdgeFarFootingOut] = Field(default_factory=list)
    far_lines: list[DoubleEdgeFarLineOut] = Field(default_factory=list)
    not_conforming: list[DoubleEdgeCheckOut]
    discard_reasons: list[str]


class DoubleEdgeDesignResponse(BaseModel):
    """En SI. `alternatives` sobrevivieron al barrido: el estado de cada una es el que manda."""

    evaluated_count: int
    discarded_count: int
    unresolved_count: int
    accepted_count: int
    truncated: bool
    search_note: str
    discard_summary: dict[str, int]
    alternatives: list[DoubleEdgeAlternativeOut]


class OpenTbdOut(BaseModel):
    """Un pendiente abierto. NO es una verificación que haya salido mal."""

    id: str
    description: str
    affected_alternatives: int


class ConnectedAlternativeOut(BaseModel):
    id: str
    exterior_B_m: float
    exterior_L_m: float
    exterior_h_m: float
    interior_B_m: float
    interior_L_m: float
    interior_h_m: float
    concrete_volume_m3: float
    steel_mass_kg: float
    # MA B (2026-11-07), aditivo: acero superior no incluido en steel_mass_kg; None = no hay.
    top_steel_mass_kg: float | None = None
    system_length_m: float
    beam_span_m: float
    delta_P_kN: float

    overall_status: str = Field(
        ..., description="Estado que llega al informe. Hoy, siempre NO VERIFICADO."
    )
    implemented_checks_status: str = Field(
        ...,
        description=(
            "Peor estado de las verificaciones IMPLEMENTADAS, ignorando los pendientes. "
            "NO significa «cumple»: puede ser PASS y la alternativa seguir sin poder "
            "informarse como conforme."
        ),
    )
    open_tbds: list[str] = Field(
        default_factory=list,
        description="Pendientes que impiden pronunciarse sobre esta alternativa.",
    )
    status_label: str = Field(
        ...,
        description=(
            "Rótulo del vocabulario cerrado: RECHAZADA | ACEPTADA | NO VERIFICADA | "
            "CONFORME. Lo calcula el motor, no la UI: dejar que cada cliente lo derive "
            "es como acaban divergiendo."
        ),
    )

    # --- Fase 4G: comparación entre alternativas (campos aditivos) -----------
    footing_area_m2: float = Field(default=0.0, description="Área de apoyo de las dos zapatas")
    max_plan_dimension_m: float = Field(
        default=0.0, description="Dimensión máxima en planta del sistema"
    )
    in_pareto: bool = Field(
        default=False,
        description=(
            "¿Pertenece al frente no dominado según `pareto_objectives`? Es un criterio de "
            "COSTO, no de conformidad: una alternativa del frente sigue NO VERIFICADA."
        ),
    )
    # 2026-10-23 (fase 5): escena 3D de ESTA terna del Top-N; None en la tabla comparativa.
    scene: "ConnectedSceneOut | None" = None


class ConnectedBarOut(BarOut):
    """Barra del sistema conectado (2026-10-23): de una zapata, o de la viga (orientativa)."""

    element: str
    orientative: bool = False


class ConnectedSceneOut(BaseModel):
    """Esquema del sistema conectado (Fase 4G). Posiciones resueltas por el motor."""

    alternative_id: str
    status: str
    status_label: str
    open_tbds: list[str] = Field(default_factory=list)
    longitudinal_axis: str
    exterior_footing: BoxOut
    interior_footing: BoxOut
    beam: BoxOut
    exterior_column: BoxOut
    interior_column: BoxOut
    property_line_x_m: float
    exterior_column_axis_x_m: float
    interior_column_axis_x_m: float
    free_span_start_x_m: float
    free_span_end_x_m: float
    system_length_m: float
    dimensions: list[DimensionOut]
    scope_note: str
    # 2026-10-23 (fase 5): parrillas de las zapatas (del cálculo) y viga orientativa.
    bars: list["ConnectedBarOut"] = Field(default_factory=list)
    bars_note: str = ""



ConnectedAlternativeOut.model_rebuild()

class ConnectedRejectionOut(BaseModel):
    exterior_B_m: float
    exterior_L_m: float
    exterior_h_m: float
    interior_B_m: float
    interior_L_m: float
    interior_h_m: float
    reason: str = Field(
        ..., description="GEOMETRIA_IMPOSIBLE | DESPEGUE | CARGA_NETA_ASCENDENTE | ENTRADA_INVALIDA | NO_CUMPLE"
    )
    detail: str = ""


class ConnectedDesignResponse(BaseModel):
    """Las cuatro categorías, cada una con su recuento propio y explícito."""

    overall_status: str = Field(
        ...,
        description=(
            "Estado del conjunto: el mejor que alcanza alguna alternativa aceptada, o "
            "FAIL si no hay ninguna."
        ),
    )
    headline: str = Field(
        ...,
        description=(
            "Titular ya redactado por el motor. Nunca afirma que algo cumpla si "
            "`accepted_and_compliant_count` es cero."
        ),
    )
    can_claim_compliance: bool = Field(
        ...,
        description=(
            "False mientras quede un pendiente abierto. La UI NO debe presentar ningún "
            "resultado como conforme cuando esto es false."
        ),
    )
    open_tbds: list[OpenTbdOut] = Field(default_factory=list)

    accepted: list[ConnectedAlternativeOut] = Field(
        default_factory=list,
        description="Las `top_n` mejores por costo. Aceptada no es conforme.",
    )
    not_verified: list[str] = Field(
        default_factory=list,
        description="Ids de las aceptadas que están NO VERIFICADAS. Hoy, todas.",
    )
    accepted_and_compliant: list[str] = Field(
        default_factory=list,
        description=(
            "Ids de las aceptadas sin pendientes ni observaciones: las únicas "
            "presentables como conformes. Vacío mientras TBD-C1 siga abierto, y que lo "
            "esté es el resultado correcto, no un fallo."
        ),
    )
    rejected: list[ConnectedRejectionOut] = Field(default_factory=list)

    evaluated_count: int = 0
    accepted_count: int = 0
    not_verified_count: int = 0
    accepted_and_compliant_count: int = 0
    accepted_with_findings_count: int = 0
    rejected_count: int = 0
    rejections_by_reason: dict[str, int] = Field(default_factory=dict)

    truncated: bool = False
    search_note: str = ""
    search_boundary_note: str = Field(
        default="",
        description=(
            "Aviso cuando la alternativa recomendada queda pegada al límite del rango "
            "explorado: el barrido no miró más allá y puede haber algo mejor fuera."
        ),
    )

    trace: list[TraceEntryOut] = Field(
        default_factory=list,
        description=(
            "Traza de la mejor alternativa por costo, con `scope` y `open_tbd`. Es lo "
            "que permite a la UI señalar qué entradas son huecos normativos y cuáles "
            "datos que el proyectista aún puede declarar."
        ),
    )

    # --- Fase 4G: paridad de presentación (campos aditivos) ------------------
    comparison: list[ConnectedAlternativeOut] = Field(
        default_factory=list,
        description=(
            "TODAS las alternativas aceptadas, en orden de costo, con la marca de Pareto. "
            "`accepted` sigue siendo el top_n."
        ),
    )
    pareto_objectives: list[str] = Field(default_factory=list)
    pareto_size: int = 0
    scene: ConnectedSceneOut | None = Field(
        default=None, description="Esquema de la mejor alternativa por costo"
    )


class StripDesignResponse(CombinedDesignResponse):
    """Respuesta de /api/design-strip: la de la combinada y, M2 (2026-11-23), cómo se resolvió."""

    designed_as: Literal["corrida", "combinada"] = Field(
        default="corrida",
        description=("\"combinada\" si ninguna corrida sobrevivió, alguna se descartó por L ≤ 10B y se verificó el "
                     "mismo modelo bajo el muro como zapata combinada."),
    )
    strip_fallback_note: str = ""
