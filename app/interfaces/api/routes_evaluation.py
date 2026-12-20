"""API оценки ноутбуков методом PROMETHEE II."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ...application.services.evaluation_service import EvaluationService
from ...domain.exceptions import DomainError
from ...domain.model.profile import Scenario, UserConstraints, UserProfile
from ..dependencies import get_evaluation_service
from .schemas import (
    ContributionOut,
    EvaluationOut,
    FlowOut,
    LaptopOut,
    ProfileIn,
    RankedLaptopOut,
)

router = APIRouter(prefix="/api/evaluation", tags=["evaluation"])


def _to_profile(payload: ProfileIn) -> UserProfile:
    try:
        scenario = Scenario(payload.scenario)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Неизвестный сценарий: {payload.scenario}") from exc
    return UserProfile(
        scenario=scenario,
        budget=payload.budget,
        weights=dict(payload.weights),
        constraints=UserConstraints(
            max_price=payload.constraints.max_price,
            min_ram=payload.constraints.min_ram,
            min_battery=payload.constraints.min_battery,
            max_weight=payload.constraints.max_weight,
            preferred_brands=list(payload.constraints.preferred_brands),
        ),
    )


@router.post("", response_model=EvaluationOut)
def evaluate(payload: ProfileIn):
    service: EvaluationService = get_evaluation_service()
    profile = _to_profile(payload)
    try:
        outcome = service.evaluate(profile)
    except DomainError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    ranking: list[RankedLaptopOut] = []
    for flow in outcome.result.ranking():
        laptop = outcome.laptops[flow.id]
        contributions = [
            ContributionOut(criterion=key, value=round(values.get(flow.id, 0.0), 6))
            for key, values in outcome.result.contributions.items()
        ]
        contributions.sort(key=lambda c: abs(c.value), reverse=True)
        ranking.append(
            RankedLaptopOut(
                flow=FlowOut(
                    id=flow.id,
                    rank=flow.rank,
                    positive=round(flow.positive, 6),
                    negative=round(flow.negative, 6),
                    net=round(flow.net, 6),
                ),
                laptop=LaptopOut(
                    id=laptop.id,
                    name=laptop.name,
                    brand=laptop.brand,
                    price=laptop.price,
                    cpu=laptop.cpu,
                    ram=laptop.ram,
                    battery=laptop.battery,
                    weight=laptop.weight,
                    display=laptop.display,
                    reliability=laptop.reliability,
                    url=laptop.url,
                    description=laptop.description,
                ),
                contributions=contributions,
            )
        )

    best = outcome.result.best()
    return EvaluationOut(
        weights={k: round(v, 6) for k, v in outcome.result.weights.items()},
        evaluated_count=len(outcome.result.alternatives),
        filtered_out=outcome.filtered_out,
        ranking=ranking,
        best_id=best.id if best else None,
    )
