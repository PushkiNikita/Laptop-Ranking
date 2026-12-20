"""Сценарии использования по работе с базой ноутбуков."""

from __future__ import annotations

import uuid

from ...domain.model.laptop import Laptop


class LaptopService:
    """CRUD-сценарии над базой ноутбуков."""

    def __init__(self, repository) -> None:
        self._repo = repository

    def list(self) -> list[Laptop]:
        return self._repo.list()

    def get(self, laptop_id: str) -> Laptop | None:
        return self._repo.get(laptop_id)

    def create(self, laptop: Laptop) -> Laptop:
        if not laptop.id:
            laptop = Laptop(**{**laptop.__dict__, "id": uuid.uuid4().hex})
        return self._repo.add(laptop)

    def update(self, laptop: Laptop) -> Laptop:
        return self._repo.update(laptop)

    def delete(self, laptop_id: str) -> bool:
        return self._repo.delete(laptop_id)

    def brands(self) -> list[str]:
        return sorted({l.brand for l in self._repo.list()})
