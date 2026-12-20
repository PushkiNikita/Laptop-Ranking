"""API для работы с базой ноутбуков."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ...application.services.laptop_service import LaptopService
from ...domain.model.laptop import Laptop
from ..dependencies import get_laptop_service
from .schemas import LaptopIn, LaptopOut

router = APIRouter(prefix="/api/laptops", tags=["laptops"])


def _to_out(laptop: Laptop) -> LaptopOut:
    return LaptopOut(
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


def _to_domain(payload: LaptopIn) -> Laptop:
    return Laptop(
        id=payload.id or "",
        name=payload.name,
        brand=payload.brand,
        price=payload.price,
        cpu=payload.cpu,
        ram=payload.ram,
        battery=payload.battery,
        weight=payload.weight,
        display=payload.display,
        reliability=payload.reliability,
        url=payload.url,
        description=payload.description,
    )


@router.get("", response_model=list[LaptopOut])
def list_laptops():
    service: LaptopService = get_laptop_service()
    return [_to_out(l) for l in service.list()]


@router.get("/brands", response_model=list[str])
def list_brands():
    return get_laptop_service().brands()


@router.get("/{laptop_id}", response_model=LaptopOut)
def get_laptop(laptop_id: str):
    laptop = get_laptop_service().get(laptop_id)
    if laptop is None:
        raise HTTPException(status_code=404, detail="Ноутбук не найден")
    return _to_out(laptop)


@router.post("", response_model=LaptopOut, status_code=201)
def create_laptop(payload: LaptopIn):
    created = get_laptop_service().create(_to_domain(payload))
    return _to_out(created)


@router.put("/{laptop_id}", response_model=LaptopOut)
def update_laptop(laptop_id: str, payload: LaptopIn):
    laptop = _to_domain(payload)
    laptop.id = laptop_id
    return _to_out(get_laptop_service().update(laptop))


@router.delete("/{laptop_id}", status_code=204)
def delete_laptop(laptop_id: str):
    if not get_laptop_service().delete(laptop_id):
        raise HTTPException(status_code=404, detail="Ноутбук не найден")
