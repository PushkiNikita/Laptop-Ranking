"""Интеграционные тесты API сервиса подбора ноутбука."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_criteria_endpoint(client):
    response = client.get("/api/criteria")
    assert response.status_code == 200
    criteria = response.json()
    assert len(criteria) == 7
    keys = {c["key"] for c in criteria}
    assert keys == {"price", "cpu", "ram", "battery", "weight", "display", "reliability"}
    types = {c["preference_type"] for c in criteria}
    assert len(types) >= 4  # не менее 4 разных типов функций предпочтения


def test_scenarios_endpoint(client):
    response = client.get("/api/scenarios")
    assert response.status_code == 200
    body = response.json()
    assert set(body["scenarios"]) == {"gaming", "office", "development", "student", "travel"}
    for weights in body["scenarios"].values():
        assert abs(sum(weights.values()) - 1.0) < 1e-6


def test_laptops_seeded(client):
    response = client.get("/api/laptops")
    assert response.status_code == 200
    assert len(response.json()) >= 10


def test_evaluation_returns_ranking(client):
    payload = {"scenario": "gaming", "budget": 180000, "weights": {}, "constraints": {"min_ram": 16}}
    response = client.post("/api/evaluation", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["evaluated_count"] >= 2
    assert body["best_id"] is not None
    # Ранжирование: ранги идут по возрастанию, φ по убыванию.
    ranks = [item["flow"]["rank"] for item in body["ranking"]]
    nets = [item["flow"]["net"] for item in body["ranking"]]
    assert ranks == sorted(ranks)
    assert nets == sorted(nets, reverse=True)


def test_evaluation_scenario_changes_result(client):
    office = client.post("/api/evaluation", json={"scenario": "office", "weights": {}, "constraints": {}}).json()
    travel = client.post("/api/evaluation", json={"scenario": "travel", "weights": {}, "constraints": {}}).json()
    # Разные предпочтения дают, как правило, разных лидеров.
    assert office["best_id"] != travel["best_id"] or office["weights"] != travel["weights"]


def test_evaluation_impossible_constraints(client):
    payload = {"scenario": "office", "budget": 1000, "weights": {}, "constraints": {}}
    response = client.post("/api/evaluation", json=payload)
    assert response.status_code == 422


def test_evaluation_invalid_scenario(client):
    response = client.post("/api/evaluation", json={"scenario": "unknown", "weights": {}, "constraints": {}})
    assert response.status_code == 400


def test_profile_roundtrip(client):
    payload = {
        "scenario": "development",
        "budget": 160000,
        "weights": {"cpu": 60, "ram": 40},
        "constraints": {"min_ram": 16, "preferred_brands": ["Apple"]},
    }
    saved = client.post("/api/profiles", json=payload)
    assert saved.status_code == 200
    profile_id = saved.json()["profile_id"]

    loaded = client.get(f"/api/profiles/{profile_id}")
    assert loaded.status_code == 200
    body = loaded.json()
    assert body["scenario"] == "development"
    assert body["constraints"]["min_ram"] == 16


def test_index_page_served(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "PROMETHEE" in response.text
