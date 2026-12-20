"""Профиль пользователя: сценарий использования, ограничения и веса критериев."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from .criterion import PreferenceFunctionType, WeightedCriterion, default_criteria
from ..exceptions import ValidationError


class Scenario(str, Enum):
    """Типовой сценарий использования ноутбука."""

    GAMING = "gaming"
    OFFICE = "office"
    DEVELOPMENT = "development"
    STUDENT = "student"
    TRAVEL = "travel"


# Пресеты весов под сценарии (ключ критерия -> вес).
SCENARIO_PRESETS: dict[Scenario, dict[str, float]] = {
    Scenario.GAMING: {
        "price": 0.15,
        "cpu": 0.25,
        "ram": 0.15,
        "battery": 0.05,
        "weight": 0.05,
        "display": 0.25,
        "reliability": 0.10,
    },
    Scenario.OFFICE: {
        "price": 0.25,
        "cpu": 0.10,
        "ram": 0.15,
        "battery": 0.15,
        "weight": 0.15,
        "display": 0.10,
        "reliability": 0.10,
    },
    Scenario.DEVELOPMENT: {
        "price": 0.15,
        "cpu": 0.25,
        "ram": 0.25,
        "battery": 0.10,
        "weight": 0.05,
        "display": 0.10,
        "reliability": 0.10,
    },
    Scenario.STUDENT: {
        "price": 0.30,
        "cpu": 0.10,
        "ram": 0.15,
        "battery": 0.15,
        "weight": 0.15,
        "display": 0.05,
        "reliability": 0.10,
    },
    Scenario.TRAVEL: {
        "price": 0.20,
        "cpu": 0.10,
        "ram": 0.10,
        "battery": 0.25,
        "weight": 0.25,
        "display": 0.05,
        "reliability": 0.05,
    },
}


@dataclass
class UserConstraints:
    """Жёсткие ограничения, отсекающие альтернативы до ранжирования."""

    max_price: float | None = None
    min_ram: float | None = None
    min_battery: float | None = None
    max_weight: float | None = None
    preferred_brands: list[str] = field(default_factory=list)


@dataclass
class UserProfile:
    """Профиль пользователя, определяющий предпочтения по критериям."""

    scenario: Scenario = Scenario.OFFICE
    budget: float | None = None
    constraints: UserConstraints = field(default_factory=UserConstraints)
    # Веса по ключам критериев. Если не заданы — берутся из пресета сценария.
    weights: dict[str, float] = field(default_factory=dict)

    def resolved_weights(self) -> dict[str, float]:
        """Возвращает нормализованные (Σ=1) веса критериев."""
        base = dict(self.weights) if self.weights else dict(SCENARIO_PRESETS[self.scenario])
        criteria = default_criteria()
        keys = [c.key for c in criteria]

        unknown = set(base) - set(keys)
        if unknown:
            raise ValidationError(f"Неизвестные критерии в весах: {sorted(unknown)}")

        for key in keys:
            base.setdefault(key, 0.0)

        total = sum(base.values())
        if total <= 0:
            # Равномерное распределение, если пользователь всё обнулил.
            return {key: 1.0 / len(keys) for key in keys}
        return {key: base[key] / total for key in keys}

    def to_weighted_criteria(self) -> list[WeightedCriterion]:
        weights = self.resolved_weights()
        return [
            WeightedCriterion(criterion=c, weight=weights[c.key])
            for c in default_criteria()
        ]

    def effective_constraints(self) -> UserConstraints:
        """Ограничения с учётом бюджета профиля."""
        c = self.constraints
        max_price = c.max_price
        if self.budget is not None:
            max_price = self.budget if max_price is None else min(max_price, self.budget)
        return UserConstraints(
            max_price=max_price,
            min_ram=c.min_ram,
            min_battery=c.min_battery,
            max_weight=c.max_weight,
            preferred_brands=list(c.preferred_brands),
        )
