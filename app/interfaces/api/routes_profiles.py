"""API сохранения профилей."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ...domain.model.profile import Scenario, UserConstraints, UserProfile
from ..dependencies import get_profile_repository
from .schemas import ProfileIn

router = APIRouter(prefix="/api/profiles", tags=["profiles"])


@router.post("")
def save_profile(payload: ProfileIn):
    profile = UserProfile(
        scenario=Scenario(payload.scenario),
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
    pid = get_profile_repository().save(profile)
    return {"profile_id": pid}


@router.get("/{profile_id}", response_model=ProfileIn)
def get_profile(profile_id: str):
    profile = get_profile_repository().get(profile_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Профиль не найден")
    return ProfileIn(
        scenario=profile.scenario.value,
        budget=profile.budget,
        weights=profile.weights,
        constraints={
            "max_price": profile.constraints.max_price,
            "min_ram": profile.constraints.min_ram,
            "min_battery": profile.constraints.min_battery,
            "max_weight": profile.constraints.max_weight,
            "preferred_brands": profile.constraints.preferred_brands,
        },
    )
