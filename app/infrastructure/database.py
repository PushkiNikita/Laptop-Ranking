"""Инициализация SQLAlchemy (SQLite)."""

from __future__ import annotations

import os
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DEFAULT_DB_PATH = Path(__file__).resolve().parents[2] / "data" / "app.db"


def _database_url() -> str:
    url = os.getenv("LAPTOP_SERVICE_DB_URL")
    if url:
        return url
    DEFAULT_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    return f"sqlite:///{DEFAULT_DB_PATH.as_posix()}"


class Base(DeclarativeBase):
    """Базовый класс ORM-моделей."""


engine = create_engine(
    _database_url(),
    connect_args={"check_same_thread": False},
    future=True,
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def init_db() -> None:
    """Создаёт таблицы, если они ещё не созданы."""
    from . import models  # noqa: F401  (регистрация метаданных)

    Base.metadata.create_all(bind=engine)
