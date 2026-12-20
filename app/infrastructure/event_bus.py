"""Внутрипроцессная шина доменных событий с подписчиками."""

from __future__ import annotations

import json
import logging
from collections import defaultdict
from typing import Callable, Type

from ..domain.events import DomainEvent

logger = logging.getLogger("laptop_service.event_bus")

EventHandler = Callable[[DomainEvent], None]


class EventBus:
    """Простая синхронная шина событий: publish → вызов подписчиков."""

    def __init__(self) -> None:
        self._subscribers: dict[Type[DomainEvent], list[EventHandler]] = defaultdict(list)

    def subscribe(self, event_type: Type[DomainEvent], handler: EventHandler) -> None:
        self._subscribers[event_type].append(handler)

    def publish(self, event: DomainEvent) -> None:
        # Событие обрабатывается для своего типа и всех базовых типов.
        for cls in type(event).__mro__:
            for handler in self._subscribers.get(cls, ()):
                try:
                    handler(event)
                except Exception:  # noqa: BLE001 - подписчик не должен ломать сценарий
                    logger.exception("Ошибка обработки события %s", type(event).__name__)


# Глобальная шина приложения.
event_bus = EventBus()


def _log_handler(event: DomainEvent) -> None:
    logger.info("Событие: %s -> %s", type(event).__name__, event)


def register_default_subscribers(bus: EventBus = event_bus) -> None:
    """Подписчики по умолчанию: логирование и аудит в БД."""
    from ..domain.events import (
        EvaluationRequested,
        LaptopRegistered,
        ProfileCreated,
        RankingProduced,
    )

    bus.subscribe(DomainEvent, _log_handler)

    def _audit(event: DomainEvent) -> None:
        from .database import SessionLocal
        from .models import AuditRow

        try:
            payload = {
                k: v
                for k, v in vars(event).items()
                if k != "occurred_at"
            }
            with SessionLocal() as session:
                session.add(
                    AuditRow(
                        event_type=type(event).__name__,
                        payload=json.dumps(payload, ensure_ascii=False, default=str),
                    )
                )
                session.commit()
        except Exception:  # noqa: BLE001
            logger.exception("Не удалось записать аудит для %s", type(event).__name__)

    for event_type in (EvaluationRequested, RankingProduced, ProfileCreated, LaptopRegistered):
        bus.subscribe(event_type, _audit)
