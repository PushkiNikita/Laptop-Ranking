"""Сущность «Ноутбук» — альтернатива в терминах PROMETHEE."""

from __future__ import annotations

from dataclasses import dataclass

from ..exceptions import ValidationError


@dataclass
class Laptop:
    """Ноутбук как альтернатива с оценками по критериям.

    ``performances`` — словарь: ключ критерия -> числовая оценка.
    """

    id: str
    name: str
    brand: str
    price: float
    cpu: float
    ram: float
    battery: float
    weight: float
    display: float
    reliability: float
    url: str = ""
    description: str = ""

    def __post_init__(self) -> None:
        if not self.id:
            raise ValidationError("Идентификатор ноутбука не может быть пустым")
        if not self.name:
            raise ValidationError("Название ноутбука не может быть пустым")
        for key, value in self.performances.items():
            if not isinstance(value, (int, float)):
                raise ValidationError(f"Оценка критерия {key} должна быть числом")

    @property
    def performances(self) -> dict[str, float]:
        """Оценки по всем критериям (совпадает с набором из 7 критериев)."""
        return {
            "price": float(self.price),
            "cpu": float(self.cpu),
            "ram": float(self.ram),
            "battery": float(self.battery),
            "weight": float(self.weight),
            "display": float(self.display),
            "reliability": float(self.reliability),
        }

    def performance(self, criterion_key: str) -> float:
        try:
            return self.performances[criterion_key]
        except KeyError as exc:  # pragma: no cover - защита от опечаток
            raise ValidationError(
                f"У ноутбука {self.name} нет оценки по критерию {criterion_key}"
            ) from exc
