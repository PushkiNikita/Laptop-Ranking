"""Репозитории: маппинг ORM ↔ доменные сущности."""

from __future__ import annotations

import json
import uuid

from sqlalchemy import select

from ..domain.events import LaptopRegistered, ProfileCreated
from ..domain.model.laptop import Laptop
from ..domain.model.profile import SCENARIO_PRESETS, Scenario, UserConstraints, UserProfile
from .database import SessionLocal
from .models import LaptopRow, ProfileRow


class LaptopRepository:
    """CRUD-репозиторий ноутбуков поверх SQLite."""

    def add(self, laptop: Laptop, publish: bool = True) -> Laptop:
        with SessionLocal() as session:
            session.merge(self._to_row(laptop))
            session.commit()
        if publish:
            from .event_bus import event_bus

            event_bus.publish(LaptopRegistered(laptop_id=laptop.id, name=laptop.name))
        return laptop

    def update(self, laptop: Laptop) -> Laptop:
        return self.add(laptop, publish=False)

    def delete(self, laptop_id: str) -> bool:
        with SessionLocal() as session:
            row = session.get(LaptopRow, laptop_id)
            if row is None:
                return False
            session.delete(row)
            session.commit()
        return True

    def get(self, laptop_id: str) -> Laptop | None:
        with SessionLocal() as session:
            row = session.get(LaptopRow, laptop_id)
            return self._to_domain(row) if row else None

    def list(self) -> list[Laptop]:
        with SessionLocal() as session:
            rows = session.execute(select(LaptopRow).order_by(LaptopRow.price)).scalars().all()
            return [self._to_domain(r) for r in rows]

    @staticmethod
    def _to_row(laptop: Laptop) -> LaptopRow:
        return LaptopRow(
            id=laptop.id,
            name=laptop.name,
            brand=laptop.brand,
            price=laptop.price,
            cpu=laptop.cpu,
            ram=laptop.ram,
            battery=laptop.battery,
            weight=laptop.weight,
            display=laptop.display,
            reliability=laptop.reliability,
            url=laptop.url,
            description=laptop.description,
        )

    @staticmethod
    def _to_domain(row: LaptopRow) -> Laptop:
        return Laptop(
            id=row.id,
            name=row.name,
            brand=row.brand,
            price=row.price,
            cpu=row.cpu,
            ram=row.ram,
            battery=row.battery,
            weight=row.weight,
            display=row.display,
            reliability=row.reliability,
            url=row.url or "",
            description=row.description or "",
        )


class ProfileRepository:
    """Сохранение профилей пользователей."""

    def save(self, profile: UserProfile, profile_id: str | None = None) -> str:
        pid = profile_id or uuid.uuid4().hex
        with SessionLocal() as session:
            session.merge(
                ProfileRow(
                    id=pid,
                    scenario=profile.scenario.value,
                    budget=profile.budget,
                    weights_json=json.dumps(profile.weights, ensure_ascii=False),
                    constraints_json=json.dumps(
                        {
                            "max_price": profile.constraints.max_price,
                            "min_ram": profile.constraints.min_ram,
                            "min_battery": profile.constraints.min_battery,
                            "max_weight": profile.constraints.max_weight,
                            "preferred_brands": profile.constraints.preferred_brands,
                        },
                        ensure_ascii=False,
                    ),
                )
            )
            session.commit()
        from .event_bus import event_bus

        event_bus.publish(ProfileCreated(profile_id=pid, scenario=profile.scenario.value))
        return pid

    def get(self, profile_id: str) -> UserProfile | None:
        with SessionLocal() as session:
            row = session.get(ProfileRow, profile_id)
            if row is None:
                return None
            constraints_data = json.loads(row.constraints_json or "{}")
            return UserProfile(
                scenario=Scenario(row.scenario),
                budget=row.budget,
                weights=json.loads(row.weights_json or "{}"),
                constraints=UserConstraints(
                    max_price=constraints_data.get("max_price"),
                    min_ram=constraints_data.get("min_ram"),
                    min_battery=constraints_data.get("min_battery"),
                    max_weight=constraints_data.get("max_weight"),
                    preferred_brands=constraints_data.get("preferred_brands", []),
                ),
            )


def scenario_presets() -> dict[str, dict[str, float]]:
    """Пресеты весов для UI."""
    return {scenario.value: dict(weights) for scenario, weights in SCENARIO_PRESETS.items()}
