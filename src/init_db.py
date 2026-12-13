"""Create the PostgreSQL tables, indexes and analytics view."""

from __future__ import annotations

import logging

from src.config import BASE_DIR
from src.database import get_cursor

LOGGER = logging.getLogger(__name__)

SQL_FILES = (
    BASE_DIR / "src" / "schema.sql",
    BASE_DIR / "sql" / "analytics.sql",
)


def main() -> None:
    """Apply the schema and view definitions in dependency order."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    for path in SQL_FILES:
        with get_cursor() as cur:
            cur.execute(path.read_text(encoding="utf-8"))
        LOGGER.info("Applied %s", path.relative_to(BASE_DIR))


if __name__ == "__main__":
    main()
