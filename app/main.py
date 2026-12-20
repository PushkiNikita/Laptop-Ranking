"""Точка входа FastAPI-приложения."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .interfaces.api import (
    routes_evaluation,
    routes_laptops,
    routes_metadata,
    routes_profiles,
)
from .interfaces.dependencies import bootstrap

logging.basicConfig(level=logging.INFO)

WEB_DIR = Path(__file__).resolve().parent / "web"


@asynccontextmanager
async def lifespan(app: FastAPI):
    bootstrap()
    yield


app = FastAPI(
    title="Сервис подбора ноутбука (PROMETHEE)",
    description=(
        "Курсовая работа: выбор ноутбука методом многокритериального "
        "принятия решений PROMETHEE II."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(routes_metadata.router)
app.include_router(routes_laptops.router)
app.include_router(routes_evaluation.router)
app.include_router(routes_profiles.router)

app.mount("/static", StaticFiles(directory=str(WEB_DIR / "static")), name="static")


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(WEB_DIR / "index.html")


@app.get("/health", include_in_schema=False)
def health() -> dict[str, str]:
    return {"status": "ok"}
