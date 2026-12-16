# db.py
import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine


load_dotenv(Path(__file__).resolve().parents[1] / ".env")


def _positive_int(name: str, default: int) -> int:
    value = int(os.getenv(name, str(default)))
    if value < 1:
        raise ValueError(f"{name} doit être supérieur à zéro")
    return value


def _non_negative_int(name: str, default: int) -> int:
    value = int(os.getenv(name, str(default)))
    if value < 0:
        raise ValueError(f"{name} ne peut pas être négatif")
    return value


@lru_cache(maxsize=4)
def _get_engine(database_url: str):
    return create_engine(
        database_url,
        pool_size=_positive_int("DB_POOL_SIZE", 8),
        max_overflow=_non_negative_int("DB_MAX_OVERFLOW", 4),
        pool_timeout=_positive_int("DB_POOL_TIMEOUT", 30),
        pool_recycle=_positive_int("DB_POOL_RECYCLE", 1800),
        pool_pre_ping=True,
    )


class DB:
    def __init__(self):
        database_url = os.getenv("DATABASE_URL")
        if not database_url:
            raise RuntimeError("DATABASE_URL doit être défini dans back_end/.env")

        self.engine = _get_engine(database_url)

    def connect(self):
        return self.engine.connect()
