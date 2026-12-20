"""Движок PROMETHEE II.

Собственная реализация метода (без внешних MCDM-библиотек) в соответствии
с формулами 3.1–3.14 первоисточника:

    J. Papathanasiou, N. Ploskas. Multiple Criteria Decision Aid, Springer, 2018,
    глава 3 «PROMETHEE», раздел 3.2.

Основные формулы:
    (3.4)  d_j(a, b) = g_j(a) − g_j(b)            — отклонение
    (3.3)  P_j(a, b) = F_j[d_j(a, b)]             — степень предпочтения
    (3.6)  π(a, b)   = Σ_j P_j(a, b) · w_j        — агрегированный индекс
    (3.8)  φ⁺(a)     = 1/(m−1) · Σ_x π(a, x)      — положительный поток
    (3.9)  φ⁻(a)     = 1/(m−1) · Σ_x π(x, a)      — отрицательный поток
    (3.11) φ(a)      = φ⁺(a) − φ⁻(a)              — чистый поток (net flow)
    (3.12) ранжирование по убыванию φ (PROMETHEE II)
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .model.criterion import OptimizationDirection, WeightedCriterion
from .exceptions import EmptyAlternativeSetError, ValidationError


@dataclass(frozen=True)
class Alternative:
    """Альтернатива, поданная в движок: идентификатор + оценки по критериям."""

    id: str
    performances: dict[str, float]


@dataclass
class PreferenceMatrix:
    """Матрица степеней предпочтения для одного критерия."""

    criterion_key: str
    # rows[i][j] = P_j(a_i, a_j)
    rows: list[list[float]]

    def as_dict(self, ids: list[str]) -> dict[str, dict[str, float]]:
        return {
            ids[i]: {ids[j]: self.rows[i][j] for j in range(len(ids))}
            for i in range(len(ids))
        }


@dataclass
class FlowResult:
    """Потоки для одной альтернативы."""

    id: str
    positive: float  # φ⁺
    negative: float  # φ⁻
    net: float  # φ = φ⁺ − φ⁻
    rank: int = 0


@dataclass
class EvaluationResult:
    """Полный результат работы PROMETHEE II."""

    alternatives: list[str]
    weights: dict[str, float]
    flows: list[FlowResult] = field(default_factory=list)
    preference_matrices: dict[str, PreferenceMatrix] = field(default_factory=dict)
    aggregated: dict[str, dict[str, float]] = field(default_factory=dict)
    # Вклад каждого критерия: (id критерия, id альтернативы) -> φ_j(a)·w_j  (3.14)
    contributions: dict[str, dict[str, float]] = field(default_factory=dict)

    def ranking(self) -> list[FlowResult]:
        """Альтернативы, отсортированные по убыванию чистого потока φ."""
        return sorted(self.flows, key=lambda f: (-f.net, f.id))

    def best(self) -> FlowResult | None:
        ranking = self.ranking()
        return ranking[0] if ranking else None


def _deviation(a_value: float, b_value: float, direction: OptimizationDirection) -> float:
    """Отклонение d_j(a, b) с учётом направления оптимизации (3.4).

    Для критерия на максимизацию: d = g(a) − g(b).
    Для критерия на минимизацию: d = g(b) − g(a) (максимизируем −g).
    """
    if direction is OptimizationDirection.MAXIMIZE:
        return a_value - b_value
    return b_value - a_value


def build_preference_matrix(
    criterion: WeightedCriterion,
    alternatives: list[Alternative],
) -> PreferenceMatrix:
    """Строит матрицу парных сравнений P_j(a, b) для одного критерия (3.3)."""
    key = criterion.key
    direction = criterion.criterion.direction
    function = criterion.criterion.preference

    n = len(alternatives)
    rows: list[list[float]] = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            if i == j:
                rows[i][j] = 0.0
                continue
            d = _deviation(
                alternatives[i].performances[key],
                alternatives[j].performances[key],
                direction,
            )
            rows[i][j] = function.preference_degree(d)
    return PreferenceMatrix(criterion_key=key, rows=rows)


def compute_aggregated_preference(
    preference_matrices: list[PreferenceMatrix],
    weights: dict[str, float],
) -> list[list[float]]:
    """Агрегированные индексы π(a, b) = Σ_j P_j(a, b)·w_j (3.6)."""
    n = len(preference_matrices[0].rows) if preference_matrices else 0
    aggregated = [[0.0] * n for _ in range(n)]
    for matrix in preference_matrices:
        w = weights[matrix.criterion_key]
        for i in range(n):
            row = matrix.rows[i]
            agg_i = aggregated[i]
            for j in range(n):
                agg_i[j] += row[j] * w
    return aggregated


def compute_flows(
    alternatives: list[Alternative],
    aggregated: list[list[float]],
) -> list[FlowResult]:
    """Считает φ⁺ (3.8), φ⁻ (3.9) и φ (3.11) и присваивает ранги (3.12)."""
    m = len(alternatives)
    if m < 2:
        raise EmptyAlternativeSetError(
            "Для расчёта потоков необходимо минимум 2 альтернативы"
        )
    denom = m - 1

    results: list[FlowResult] = []
    for i, alt in enumerate(alternatives):
        positive = sum(aggregated[i]) / denom
        negative = sum(aggregated[k][i] for k in range(m)) / denom
        results.append(
            FlowResult(id=alt.id, positive=positive, negative=negative, net=positive - negative)
        )

    ranking = sorted(results, key=lambda f: (-f.net, f.id))
    for position, flow in enumerate(ranking, start=1):
        flow.rank = position
    return results


def compute_contributions(
    alternatives: list[Alternative],
    matrices: list[PreferenceMatrix],
    weights: dict[str, float],
) -> dict[str, dict[str, float]]:
    """Считает вклад каждого критерия в чистый поток (формула 3.14).

    φ(a) = Σ_j φ_j(a)·w_j, где φ_j(a) — уни-критериальный чистый поток.
    Возвращает: {criterion_key: {alternative_id: contribution}}.
    """
    m = len(alternatives)
    denom = m - 1
    ids = [alt.id for alt in alternatives]
    result: dict[str, dict[str, float]] = {}

    for matrix in matrices:
        per_alt: dict[str, float] = {}
        for i, alt in enumerate(alternatives):
            pos = sum(matrix.rows[i]) / denom
            neg = sum(matrix.rows[k][i] for k in range(m)) / denom
            per_alt[alt.id] = (pos - neg) * weights[matrix.criterion_key]
        result[matrix.criterion_key] = per_alt
    return result


class PrometheeEngine:
    """Движок PROMETHEE II."""

    def evaluate(
        self,
        alternatives: list[Alternative],
        criteria: list[WeightedCriterion],
    ) -> EvaluationResult:
        """Выполняет полный цикл PROMETHEE II.

        Шаги (соответствуют перечню из раздела 3.2):
          1. матрица оценок и веса заданы вызывающей стороной;
          2. отклонения → 3. матрицы предпочтений по критериям;
          4. агрегированные индексы π;
          5. потоки φ⁺ / φ⁻ / φ; 6. ранжирование по φ.
        """
        if len(alternatives) < 2:
            raise EmptyAlternativeSetError(
                "Для применения PROMETHEE II нужно минимум 2 альтернативы"
            )
        if not criteria:
            raise ValidationError("Не задано ни одного критерия")

        ids = [alt.id for alt in alternatives]
        if len(set(ids)) != len(ids):
            raise ValidationError("Идентификаторы альтернатив должны быть уникальны")

        weights = {c.key: c.weight for c in criteria}
        matrices = [build_preference_matrix(c, alternatives) for c in criteria]
        aggregated = compute_aggregated_preference(matrices, weights)
        flows = compute_flows(alternatives, aggregated)
        contributions = compute_contributions(alternatives, matrices, weights)

        aggregated_dict = {
            ids[i]: {ids[j]: aggregated[i][j] for j in range(len(ids))}
            for i in range(len(ids))
        }

        return EvaluationResult(
            alternatives=ids,
            weights=weights,
            flows=flows,
            preference_matrices={m.criterion_key: m for m in matrices},
            aggregated=aggregated_dict,
            contributions=contributions,
        )
