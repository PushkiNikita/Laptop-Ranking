"""Критерий оценивания и типы функций предпочтения PROMETHEE."""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum

from ..exceptions import ValidationError


class OptimizationDirection(str, Enum):
    """Направление оптимизации критерия."""

    MAXIMIZE = "max"
    MINIMIZE = "min"


class PreferenceFunctionType(str, Enum):
    """Шесть типов функций предпочтения PROMETHEE (Fig. 3.1, с. 60)."""

    USUAL = "usual"  # тип 1 — обычная
    U_SHAPE = "u_shape"  # тип 2 — U-образная
    V_SHAPE = "v_shape"  # тип 3 — V-образная
    LEVEL = "level"  # тип 4 — уровневая
    LINEAR = "linear"  # тип 5 — линейная (V-shape with indifference)
    GAUSSIAN = "gaussian"  # тип 6 — гауссова


@dataclass(frozen=True)
class PreferenceFunction:
    """Обобщённый критерий: тип функции предпочтения и её пороги.

    Пороги:
        q — порог индифферентности (below no preference),
        p — порог абсолютного предпочтения (above full preference),
        s — параметр гауссовой функции (inflection point), q <= s <= p.
    """

    type: PreferenceFunctionType
    q: float | None = None
    p: float | None = None
    s: float | None = None

    def __post_init__(self) -> None:
        self._validate()

    def _validate(self) -> None:
        t = self.type
        if t is PreferenceFunctionType.U_SHAPE:
            if self.q is None or self.q < 0:
                raise ValidationError("U-образная функция требует q >= 0")
        elif t is PreferenceFunctionType.V_SHAPE:
            if self.p is None or self.p <= 0:
                raise ValidationError("V-образная функция требует p > 0")
        elif t in (PreferenceFunctionType.LEVEL, PreferenceFunctionType.LINEAR):
            if self.q is None or self.p is None:
                raise ValidationError("Уровневая/линейная функция требует q и p")
            if not (0 <= self.q <= self.p) or self.p <= 0:
                raise ValidationError("Требуется 0 <= q <= p и p > 0")
            if t is PreferenceFunctionType.LINEAR and self.p == self.q:
                raise ValidationError("Линейная функция требует p != q")
        elif t is PreferenceFunctionType.GAUSSIAN:
            if self.s is None or self.s <= 0:
                raise ValidationError("Гауссова функция требует s > 0")

    def preference_degree(self, deviation: float) -> float:
        """Считает степень предпочтения P(d) для отклонения d.

        Отклонение уже приведено к виду «чем больше — тем лучше»:
        для критерия на минимизацию знак меняется на уровне движка.
        """
        d = deviation
        t = self.type

        if t is PreferenceFunctionType.USUAL:
            return 1.0 if d > 0 else 0.0

        if t is PreferenceFunctionType.U_SHAPE:
            return 1.0 if d > self.q else 0.0

        if t is PreferenceFunctionType.V_SHAPE:
            if d <= 0:
                return 0.0
            if d > self.p:
                return 1.0
            return d / self.p

        if t is PreferenceFunctionType.LEVEL:
            if d <= self.q:
                return 0.0
            if d > self.p:
                return 1.0
            return 0.5

        if t is PreferenceFunctionType.LINEAR:
            if d <= self.q:
                return 0.0
            if d > self.p:
                return 1.0
            return (d - self.q) / (self.p - self.q)

        if t is PreferenceFunctionType.GAUSSIAN:
            if d <= 0:
                return 0.0
            return 1.0 - math.exp(-(d * d) / (2.0 * self.s * self.s))

        raise ValidationError(f"Неизвестный тип функции предпочтения: {t}")


@dataclass(frozen=True)
class Criterion:
    """Критерий оценки ноутбука."""

    key: str
    title: str
    unit: str
    direction: OptimizationDirection
    preference: PreferenceFunction
    description: str = ""

    def __post_init__(self) -> None:
        if not self.key:
            raise ValidationError("Ключ критерия не может быть пустым")
        if not self.title:
            raise ValidationError("Название критерия не может быть пустым")


@dataclass
class WeightedCriterion:
    """Критерий вместе с весом, заданным пользователем."""

    criterion: Criterion
    weight: float

    def __post_init__(self) -> None:
        if self.weight < 0:
            raise ValidationError("Вес критерия не может быть отрицательным")

    @property
    def key(self) -> str:
        return self.criterion.key


def default_criteria() -> list[Criterion]:
    """Набор из 7 критериев выбора ноутбука (см. docs/postanovka.md).

    Реализует 4 разных типа функций предпочтения: обычную, V-образную,
    линейную и гауссову.
    """
    return [
        Criterion(
            key="price",
            title="Цена",
            unit="руб.",
            direction=OptimizationDirection.MINIMIZE,
            preference=PreferenceFunction(
                type=PreferenceFunctionType.LINEAR, q=5_000, p=30_000
            ),
            description="Розничная цена ноутбука; чем ниже, тем лучше.",
        ),
        Criterion(
            key="cpu",
            title="Производительность CPU",
            unit="балл",
            direction=OptimizationDirection.MAXIMIZE,
            preference=PreferenceFunction(type=PreferenceFunctionType.V_SHAPE, p=2_000),
            description="Интегральный балл производительности процессора (бенчмарк).",
        ),
        Criterion(
            key="ram",
            title="Объём ОЗУ",
            unit="ГБ",
            direction=OptimizationDirection.MAXIMIZE,
            preference=PreferenceFunction(type=PreferenceFunctionType.USUAL),
            description="Каждая ступень объёма памяти значима; пороги задать сложно.",
        ),
        Criterion(
            key="battery",
            title="Автономность",
            unit="ч",
            direction=OptimizationDirection.MAXIMIZE,
            preference=PreferenceFunction(
                type=PreferenceFunctionType.LINEAR, q=1, p=6
            ),
            description="Время автономной работы без розетки.",
        ),
        Criterion(
            key="weight",
            title="Вес",
            unit="кг",
            direction=OptimizationDirection.MINIMIZE,
            preference=PreferenceFunction(type=PreferenceFunctionType.V_SHAPE, p=1.5),
            description="Масса устройства; чем легче, тем мобильнее.",
        ),
        Criterion(
            key="display",
            title="Качество экрана",
            unit="балл (1–10)",
            direction=OptimizationDirection.MAXIMIZE,
            preference=PreferenceFunction(type=PreferenceFunctionType.GAUSSIAN, s=2),
            description="Экспертная оценка качества дисплея (разрешение, цвет, яркость).",
        ),
        Criterion(
            key="reliability",
            title="Надёжность / отзывы",
            unit="балл (1–10)",
            direction=OptimizationDirection.MAXIMIZE,
            preference=PreferenceFunction(
                type=PreferenceFunctionType.LINEAR, q=1, p=4
            ),
            description="Агрегированная оценка надёжности по отзывам пользователей.",
        ),
    ]
