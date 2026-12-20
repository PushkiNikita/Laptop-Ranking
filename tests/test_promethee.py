"""Тесты движка PROMETHEE II на численном примере из первоисточника."""

from __future__ import annotations

import pytest

from app.domain.model.criterion import (
    Criterion,
    OptimizationDirection,
    PreferenceFunction,
    PreferenceFunctionType,
    WeightedCriterion,
)
from app.domain.promethee import Alternative, PrometheeEngine


def _linear_criterion(key: str, q: float = 1, p: float = 2, weight: float = 1.0):
    return WeightedCriterion(
        criterion=Criterion(
            key=key,
            title=key,
            unit="",
            direction=OptimizationDirection.MAXIMIZE,
            preference=PreferenceFunction(type=PreferenceFunctionType.LINEAR, q=q, p=p),
        ),
        weight=weight,
    )


def test_preference_degree_types():
    """Проверка формул всех шести типов функций предпочтения (Fig. 3.1)."""
    usual = PreferenceFunction(PreferenceFunctionType.USUAL)
    assert usual.preference_degree(0) == 0
    assert usual.preference_degree(0.001) == 1

    u_shape = PreferenceFunction(PreferenceFunctionType.U_SHAPE, q=2)
    assert u_shape.preference_degree(2) == 0
    assert u_shape.preference_degree(2.1) == 1

    v_shape = PreferenceFunction(PreferenceFunctionType.V_SHAPE, p=4)
    assert v_shape.preference_degree(2) == 0.5
    assert v_shape.preference_degree(4) == 1.0
    assert v_shape.preference_degree(-1) == 0.0

    level = PreferenceFunction(PreferenceFunctionType.LEVEL, q=1, p=3)
    assert level.preference_degree(1) == 0.0
    assert level.preference_degree(2) == 0.5
    assert level.preference_degree(4) == 1.0

    linear = PreferenceFunction(PreferenceFunctionType.LINEAR, q=1, p=3)
    assert linear.preference_degree(1) == 0.0
    assert linear.preference_degree(2) == 0.5
    assert linear.preference_degree(4) == 1.0

    gaussian = PreferenceFunction(PreferenceFunctionType.GAUSSIAN, s=3)
    assert gaussian.preference_degree(0) == 0.0
    assert gaussian.preference_degree(-5) == 0.0
    assert gaussian.preference_degree(3) == pytest.approx(0.3935, abs=1e-3)


def test_book_single_criterion_flows():
    """Site 1 по критерию investment costs: φ⁺=0.4, φ⁻=0.2, φ=0.2 (с. 67)."""
    values = [8, 5, 7, 9, 11, 6]
    alternatives = [
        Alternative(id=f"Site{i + 1}", performances={"c": v}) for i, v in enumerate(values)
    ]
    result = PrometheeEngine().evaluate(alternatives, [_linear_criterion("c")])
    by_id = {f.id: f for f in result.flows}
    assert by_id["Site1"].positive == pytest.approx(0.4)
    assert by_id["Site1"].negative == pytest.approx(0.2)
    assert by_id["Site1"].net == pytest.approx(0.2)


def test_book_full_ranking():
    """Полный пример Table 3.3: проверяем согласованность потоков."""
    matrix = [
        [8, 7, 2, 1],
        [5, 3, 7, 5],
        [7, 5, 6, 4],
        [9, 9, 7, 3],
        [11, 10, 3, 7],
        [6, 9, 5, 4],
    ]
    keys = ["c0", "c1", "c2", "c3"]
    weights = {"c0": 0.4, "c1": 0.3, "c2": 0.1, "c3": 0.2}
    alternatives = [
        Alternative(id=f"Site{i + 1}", performances=dict(zip(keys, row)))
        for i, row in enumerate(matrix)
    ]
    criteria = [_linear_criterion(k, weight=weights[k]) for k in keys]
    result = PrometheeEngine().evaluate(alternatives, criteria)

    # Инвариант: сумма всех чистых потоков равна нулю.
    assert sum(f.net for f in result.flows) == pytest.approx(0.0, abs=1e-9)
    # Ранжирование корректно упорядочено по убыванию φ.
    ranking = result.ranking()
    assert [f.rank for f in ranking] == [1, 2, 3, 4, 5, 6]
    nets = [f.net for f in ranking]
    assert nets == sorted(nets, reverse=True)


def test_minimize_direction():
    """Критерий на минимизацию: меньшее значение даёт больший поток."""
    alternatives = [
        Alternative(id="cheap", performances={"price": 40_000}),
        Alternative(id="expensive", performances={"price": 150_000}),
    ]
    criterion = WeightedCriterion(
        criterion=Criterion(
            key="price",
            title="Цена",
            unit="руб.",
            direction=OptimizationDirection.MINIMIZE,
            preference=PreferenceFunction(PreferenceFunctionType.USUAL),
        ),
        weight=1.0,
    )
    result = PrometheeEngine().evaluate(alternatives, [criterion])
    assert result.best().id == "cheap"


def test_sum_of_contributions_equals_net_flow():
    """φ(a) = Σ_j φ_j(a)·w_j (формула 3.14)."""
    matrix = [
        [8, 7, 2],
        [5, 3, 7],
        [7, 5, 6],
    ]
    keys = ["c0", "c1", "c2"]
    alternatives = [
        Alternative(id=f"S{i}", performances=dict(zip(keys, row)))
        for i, row in enumerate(matrix)
    ]
    criteria = [_linear_criterion(k, weight=0.33) for k in keys]
    result = PrometheeEngine().evaluate(alternatives, criteria)

    for flow in result.flows:
        total = sum(values[flow.id] for values in result.contributions.values())
        assert total == pytest.approx(flow.net, abs=1e-9)


def test_requires_at_least_two_alternatives():
    from app.domain.exceptions import EmptyAlternativeSetError

    alternatives = [Alternative(id="only", performances={"c": 1})]
    with pytest.raises(EmptyAlternativeSetError):
        PrometheeEngine().evaluate(alternatives, [_linear_criterion("c")])
