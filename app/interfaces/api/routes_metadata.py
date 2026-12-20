"""API метаданных: критерии и пресеты весов."""

from __future__ import annotations

from fastapi import APIRouter

from ...domain.model.criterion import PreferenceFunctionType, default_criteria
from ...infrastructure.repositories import scenario_presets

router = APIRouter(prefix="/api", tags=["metadata"])


@router.get("/criteria")
def list_criteria():
    """Список критериев с настройками функций предпочтения."""
    items = []
    for c in default_criteria():
        pf = c.preference
        items.append(
            {
                "key": c.key,
                "title": c.title,
                "unit": c.unit,
                "direction": c.direction.value,
                "preference_type": pf.type.value,
                "q": pf.q,
                "p": pf.p,
                "s": pf.s,
                "description": c.description,
            }
        )
    return items


@router.get("/scenarios")
def list_scenarios():
    """Пресеты весов под типовые сценарии использования."""
    return {
        "scenarios": scenario_presets(),
        "preference_functions": [t.value for t in PreferenceFunctionType],
    }
