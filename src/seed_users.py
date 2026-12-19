"""Seed the admin and demo accounts used by the ordering apps.

Run from the project root after the schema and generated customers exist::

    python -m src.seed_users
"""

from __future__ import annotations

import logging
from datetime import datetime

from backend.auth import hash_password, normalize_username
from src.config import (
    ADMIN_PASSWORD,
    ADMIN_USERNAME,
    APP_USER_ROLE_ADMIN,
    APP_USER_ROLE_CUSTOMER,
    APP_USER_UPSERT,
    SEED_DEMO_USERS,
)
from src.database import get_cursor

LOGGER = logging.getLogger(__name__)
DEMO_PASSWORD = "123456"
DEMO_USERS = (
    ("alice", "Alice Sharma", 1),
    ("bob", "Bob Rao", 2),
    ("charlie", "Charlie Khan", 3),
)


def seed_admin_user() -> None:
    """Seed the admin account into the same table used by customer login."""
    username = normalize_username(ADMIN_USERNAME)
    with get_cursor() as cur:
        cur.execute(
            APP_USER_UPSERT,
            (
                username,
                "System Admin",
                hash_password(ADMIN_PASSWORD),
                None,
                APP_USER_ROLE_ADMIN,
                True,
                datetime.now(),
            ),
        )
    LOGGER.info("Seeded admin user %s", username)


def seed_demo_users() -> None:
    """Insert or refresh the demo customer accounts when enabled."""
    if not SEED_DEMO_USERS:
        LOGGER.info("Demo user seeding is disabled")
        return

    created_at = datetime.now()
    rows = [
        (
            username,
            full_name,
            hash_password(DEMO_PASSWORD),
            customer_id,
            APP_USER_ROLE_CUSTOMER,
            True,
            created_at,
        )
        for username, full_name, customer_id in DEMO_USERS
    ]

    with get_cursor() as cur:
        customer_ids = [row[3] for row in rows]
        cur.execute(
            "SELECT customer_id FROM customers WHERE customer_id = ANY(%s)",
            (customer_ids,),
        )
        existing = {row[0] for row in cur.fetchall()}
        missing = set(customer_ids) - existing
        if missing:
            raise RuntimeError(
                f"Missing customer IDs {sorted(missing)}. "
                "Run src.generate_data and src.pipeline first."
            )
        cur.executemany(APP_USER_UPSERT, rows)

    LOGGER.info("Seeded %s ordering users", len(rows))


def seed_users() -> None:
    """Seed the shared admin account plus optional demo customers."""
    seed_admin_user()
    seed_demo_users()


def main() -> None:
    """Configure logging and seed the accounts."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    seed_users()


if __name__ == "__main__":
    main()
