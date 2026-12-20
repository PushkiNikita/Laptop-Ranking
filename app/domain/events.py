"""Доменные события (событийная архитектура)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


def _now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class DomainEvent:
    """Базовый доменный событие."""

    occurred_at: datetime = field(default_factory=_now)


@dataclass(frozen=True)
class ProfileCreated(DomainEvent):
    profile_id: str = ""
    scenario: str = ""


@dataclass(frozen=True)
class EvaluationRequested(DomainEvent):
    scenario: str = ""
    candidate_count: int = 0
    criteria_weights: dict[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class RankingProduced(DomainEvent):
    evaluated_count: int = 0
    best_alternative_id: str = ""
    best_net_flow: float = 0.0


@dataclass(frozen=True)
class LaptopRegistered(DomainEvent):
    laptop_id: str = ""
    name: str = ""
