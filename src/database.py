"""Database connections used by the ETL pipeline and the dashboard."""

from __future__ import annotations

import logging
import os
from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path

import psycopg2
from dotenv import load_dotenv
from sqlalchemy import URL, create_engine
from sqlalchemy.engine import Engine

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

_REQUIRED_SETTINGS = (
    "DB_HOST",
    "DB_PORT",
    "DB_NAME",
    "DB_USER",
    "DB_PASSWORD",
)


def _settings() -> dict[str, str]:
    """Read database settings and fail with a useful message if incomplete."""
    values = {key: os.getenv(key) for key in _REQUIRED_SETTINGS}
    missing = [key for key, value in values.items() if not value]

    if missing:
        raise RuntimeError(
            f"Missing database settings: {', '.join(missing)}. "
            f"Add them to {BASE_DIR / '.env'}."
        )

    return {key: str(value) for key, value in values.items()}


def get_connection() -> psycopg2.extensions.connection:
    """Open a new psycopg2 connection for the ETL loader."""
    settings = _settings()
    return psycopg2.connect(
        host=settings["DB_HOST"],
        port=settings["DB_PORT"],
        dbname=settings["DB_NAME"],
        user=settings["DB_USER"],
        password=settings["DB_PASSWORD"],
    )


@contextmanager
def get_cursor() -> Iterator[psycopg2.extensions.cursor]:
    """Yield a cursor, commit/rollback on exit, and always close the connection."""
    connection = get_connection()

    try:
        with connection, connection.cursor() as cursor:
            yield cursor
    finally:
        connection.close()


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    """Return a cached SQLAlchemy engine for dashboard queries."""
    settings = _settings()
    url = URL.create(
        "postgresql+psycopg2",
        username=settings["DB_USER"],
        password=settings["DB_PASSWORD"],
        host=settings["DB_HOST"],
        port=int(settings["DB_PORT"]),
        database=settings["DB_NAME"],
    )
    return create_engine(url, pool_pre_ping=True)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    with get_cursor() as cur:
        cur.execute("SELECT current_database(), version()")
        database, version = cur.fetchone()
        logging.info("Connected to: %s", database)
        logging.info("%s", version.split(",")[0])
