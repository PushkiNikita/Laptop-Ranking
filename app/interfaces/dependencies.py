"""Внедрение зависимостей (composition root)."""

from __future__ import annotations

from ..application.services.evaluation_service import EvaluationService
from ..application.services.laptop_service import LaptopService
from ..infrastructure.event_bus import event_bus, register_default_subscribers
from ..infrastructure.repositories import LaptopRepository, ProfileRepository

_laptop_repository = LaptopRepository()
_profile_repository = ProfileRepository()

_initialized = False


def bootstrap() -> None:
    """Инициализирует БД, подписчиков и демо-данные (однократно)."""
    global _initialized
    if _initialized:
        return

    from ..infrastructure.database import init_db
    from ..infrastructure.seed import seed_if_empty

    init_db()
    register_default_subscribers(event_bus)
    seed_if_empty(_laptop_repository)
    _initialized = True


def get_laptop_service() -> LaptopService:
    return LaptopService(_laptop_repository)


def get_evaluation_service() -> EvaluationService:
    return EvaluationService(_laptop_repository, bus=event_bus)


def get_profile_repository() -> ProfileRepository:
    return _profile_repository
