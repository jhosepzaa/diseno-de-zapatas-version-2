"""Orden de alternativas y selección de las N primeras (secciones 10 y 11).

Este es el ÚNICO módulo del motor que decide el orden de la zapata aislada. El generador de
alternativas (Fase 3) y el solver de peralte (Fase 2) deliberadamente no lo hacen -- la
separación dimensionamiento / optimización que exigió el usuario.

Desde el 2026-10-27 el orden es el criterio único de `engine.optimization.ordering` (menor
volumen de concreto, luego menor masa de acero): los pesos de optimización se retiraron.
"""

from __future__ import annotations

from pydantic import BaseModel

from engine.optimization.alternative_generator import Alternative, AlternativeSet
from engine.optimization.ordering import order_alternatives
from engine.optimization.pareto import DEFAULT_OBJECTIVES, ParetoResult, pareto_front
from engine.results.status import CheckStatus


class RankedAlternative(BaseModel):
    alternative: Alternative
    rank: int = 0


class RankingResult(BaseModel):
    top: list[RankedAlternative]
    all_ranked: list[RankedAlternative]
    pareto: ParetoResult
    n_with_warnings: int

    def best(self) -> RankedAlternative | None:
        return self.top[0] if self.top else None


def rank_alternatives(
    alternative_set: AlternativeSet,
    top_n: int = 5,
    pareto_objectives: tuple[str, ...] = DEFAULT_OBJECTIVES,
) -> RankingResult:
    ordenadas = order_alternatives(alternative_set.valid, lambda a: a.metrics, lambda a: a.id)
    ranked = [RankedAlternative(alternative=a, rank=i) for i, a in enumerate(ordenadas, start=1)]

    return RankingResult(
        top=ranked[:top_n],
        all_ranked=ranked,
        pareto=pareto_front(alternative_set.valid, pareto_objectives),
        n_with_warnings=sum(
            1 for a in alternative_set.valid if a.candidate.overall_status is CheckStatus.WARNING
        ),
    )


def render_ranking_text(result: RankingResult, limit: int | None = None) -> str:
    rows = result.top if limit is None else result.top[:limit]
    header = (
        f"{'#':<3} {'ID':<9} {'B[m]':>5} {'L[m]':>5} {'h[m]':>5} "
        f"{'V.conc':>7} {'Acero':>8} {'Dmax':>6} {'Compl':>6} {'Estado':<8}"
    )
    lines = [header, "-" * len(header)]
    for item in rows:
        c = item.alternative.candidate
        m = item.alternative.metrics
        lines.append(
            f"{item.rank:<3} {item.alternative.id:<9} {c.B_m:>5.2f} {c.L_m:>5.2f} {c.h_m:>5.2f} "
            f"{m.concrete_volume_m3:>7.3f} {m.steel_mass_kg:>8.1f} {m.max_plan_dimension_m:>6.2f} "
            f"{m.constructive_complexity_index:>6.2f} {c.overall_status.value:<8}"
        )
    if result.n_with_warnings:
        lines.append("")
        lines.append(
            f"NOTA: {result.n_with_warnings} de {len(result.all_ranked)} alternativas válidas "
            f"tienen al menos un WARNING (revisar antes de adoptar)."
        )
    return "\n".join(lines)
