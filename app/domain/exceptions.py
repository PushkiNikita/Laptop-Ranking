"""Доменные исключения сервиса подбора ноутбуков."""

from __future__ import annotations


class DomainError(Exception):
    """Базовый класс всех доменных ошибок."""


class ValidationError(DomainError):
    """Нарушение инвариантов предметной области."""


class CriterionNotFoundError(DomainError):
    """Критерий с указанным ключом не найден."""


class NoAlternativesError(DomainError):
    """Не осталось альтернатив для оценки."""


class EmptyAlternativeSetError(DomainError):
    """Набор альтернатив пуст."""


class WeightNormalizationError(DomainError):
    """Некорректные weights критериев."""
