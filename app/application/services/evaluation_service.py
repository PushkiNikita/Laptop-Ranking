"""Сценарии использования: оценка ноутбуков методом PROMETHEE II."""

from __future__ import annotations

from dataclasses import dataclass, field

from ...domain.events import EvaluationRequested, RankingProduced
from ...domain.exceptions import NoAlternativesError
from ...domain.model.laptop import Laptop
from ...domain.model.profile import UserConstraints, UserProfile
from ...domain.promethee import Alternative, EvaluationResult, PrometheeEngine


@dataclass
class EvaluationOutcome:
    """Результат сценария оценки для передачи в интерфейс."""

    result: EvaluationResult
    laptops: dict[str, Laptop]
    filtered_out: list[str] = field(default_factory=list)


def apply_constraints(laptops: list[Laptop], constraints: UserConstraints) -> list[Laptop]:
    """Отсекает альтернативы, не проходящие жёсткие ограничения."""
    result = []
    brands = {b.lower() for b in constraints.preferred_brands}
    for laptop in laptops:
        if constraints.max_price is not None and laptop.price > constraints.max_price:
            continue
        if constraints.min_ram is not None and laptop.ram < constraints.min_ram:
            continue
        if constraints.min_battery is not None and laptop.battery < constraints.min_battery:
            continue
        if constraints.max_weight is not None and laptop.weight > constraints.max_weight:
            continue
        if brands and laptop.brand.lower() not in brands:
            continue
        result.append(laptop)
    return result


class EvaluationService:
    """Оркестрация оценки: отбор → PROMETHEE → события → результат."""

    def __init__(self, laptop_repository, engine: PrometheeEngine | None = None, bus=None) -> None:
        self._laptops = laptop_repository
        self._engine = engine or PrometheeEngine()
        self._bus = bus

    def _publish(self, event) -> None:
        if self._bus is not None:
            self._bus.publish(event)

    def evaluate(
        self,
        profile: UserProfile,
        criteria=None,
    ) -> EvaluationOutcome:
        all_laptops = self._laptops.list()
        candidates = apply_constraints(all_laptops, profile.effective_constraints())
        filtered_out = [l.id for l in all_laptops if l not in candidates]

        if not candidates:
            raise NoAlternativesError(
                "После применения ограничений не осталось ни одного ноутбука. "
                "Ослабьте бюджет или ограничения."
            )

        weighted_criteria = profile.to_weighted_criteria()
        alternatives = [
            Alternative(id=l.id, performances=l.performances) for l in candidates
        ]

        self._publish(
            EvaluationRequested(
                scenario=profile.scenario.value,
                candidate_count=len(candidates),
                criteria_weights={c.key: c.weight for c in weighted_criteria},
            )
        )

        result = self._engine.evaluate(alternatives, weighted_criteria)

        best = result.best()
        self._publish(
            RankingProduced(
                evaluated_count=len(candidates),
                best_alternative_id=best.id if best else "",
                best_net_flow=best.net if best else 0.0,
            )
        )

        return EvaluationOutcome(
            result=result,
            laptops={l.id: l for l in candidates},
            filtered_out=filtered_out,
        )
