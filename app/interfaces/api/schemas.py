"""Pydantic-схемы запросов и ответов API."""

from __future__ import annotations

from pydantic import BaseModel, Field


class LaptopIn(BaseModel):
    id: str | None = None
    name: str
    brand: str
    price: float = Field(ge=0)
    cpu: float = Field(ge=0)
    ram: float = Field(ge=0)
    battery: float = Field(ge=0)
    weight: float = Field(gt=0)
    display: float = Field(ge=0, le=10)
    reliability: float = Field(ge=0, le=10)
    url: str = ""
    description: str = ""


class LaptopOut(LaptopIn):
    id: str


class ConstraintsIn(BaseModel):
    max_price: float | None = None
    min_ram: float | None = None
    min_battery: float | None = None
    max_weight: float | None = None
    preferred_brands: list[str] = Field(default_factory=list)


class ProfileIn(BaseModel):
    scenario: str = "office"
    budget: float | None = None
    weights: dict[str, float] = Field(default_factory=dict)
    constraints: ConstraintsIn = Field(default_factory=ConstraintsIn)


class CriterionOut(BaseModel):
    key: str
    title: str
    unit: str
    direction: str
    preference_type: str
    q: float | None = None
    p: float | None = None
    s: float | None = None
    description: str = ""


class FlowOut(BaseModel):
    id: str
    rank: int
    positive: float
    negative: float
    net: float


class ContributionOut(BaseModel):
    criterion: str
    value: float


class RankedLaptopOut(BaseModel):
    flow: FlowOut
    laptop: LaptopOut
    contributions: list[ContributionOut] = Field(default_factory=list)


class EvaluationOut(BaseModel):
    weights: dict[str, float]
    evaluated_count: int
    filtered_out: list[str] = Field(default_factory=list)
    ranking: list[RankedLaptopOut] = Field(default_factory=list)
    best_id: str | None = None
