"""Extract, transform, validate and load the food-delivery dataset.

Run from the project root with::

    python -m src.pipeline
"""

from __future__ import annotations

import logging
import time

import pandas as pd

from src.config import (
    DATETIME_COLUMNS,
    DEFAULT_ORDER_SOURCE,
    EXPECTED_DATABASE,
    FILES,
    INTEGER_COLUMNS,
    NUMERIC_COLUMNS,
    PROCESSED_DIR,
    RAW_DIR,
    TABLE_COLUMNS,
    TABLE_ORDER,
    UPSERT_QUERIES,
    WEB_ORDER_SOURCE,
)
from src.database import get_cursor
from src.validate import validate_data

LOGGER = logging.getLogger(__name__)


def extract_data() -> dict[str, pd.DataFrame]:
    """Read every source CSV into a dictionary of dataframes."""
    LOGGER.info("1. Extracting data from %s", RAW_DIR)
    data: dict[str, pd.DataFrame] = {}

    for name in TABLE_ORDER:
        path = RAW_DIR / FILES[name]

        if not path.exists():
            raise FileNotFoundError(f"Missing source file: {path}")

        data[name] = pd.read_csv(path)
        LOGGER.info("%s: %s rows extracted", name, f"{len(data[name]):,}")

    return data


def transform_data(
    data: dict[str, pd.DataFrame],
) -> dict[str, pd.DataFrame]:
    """Clean strings and coerce columns to their expected types.

    This function has no I/O side effects. Writing processed CSV files is a
    separate, explicit step in :func:`write_processed_data`.
    """
    LOGGER.info("2. Transforming data")

    for name, frame in data.items():
        frame = frame.copy()
        frame.columns = frame.columns.str.strip()

        missing = set(TABLE_COLUMNS[name]) - set(frame.columns)
        if missing:
            raise ValueError(f"{name} is missing columns: {sorted(missing)}")

        # Pandas 3 deprecates selecting only "object"; including "str" keeps
        # the text-cleaning step valid for both old and new string dtypes.
        text_columns = frame.select_dtypes(include=["object", "str"]).columns
        for column in text_columns:
            frame[column] = frame[column].map(
                lambda value: value.strip() if isinstance(value, str) else value
            )

        data[name] = frame

    for name, columns in NUMERIC_COLUMNS.items():
        for column in columns:
            data[name][column] = pd.to_numeric(
                data[name][column],
                errors="raise",
            )

    for name, columns in INTEGER_COLUMNS.items():
        for column in columns:
            if data[name][column].isna().any():
                # Validation produces a more specific message than astype().
                continue
            data[name][column] = data[name][column].astype("int64")

    for name, columns in DATETIME_COLUMNS.items():
        for column in columns:
            data[name][column] = pd.to_datetime(
                data[name][column],
                errors="raise",
            )

    return data


def write_processed_data(data: dict[str, pd.DataFrame]) -> None:
    """Persist the cleaned dataframes as CSV files."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    for name in TABLE_ORDER:
        path = PROCESSED_DIR / FILES[name]
        data[name].to_csv(path, index=False)
        LOGGER.info("Wrote %s", path.relative_to(PROCESSED_DIR.parent.parent))


def _order_rows(cur: object, source: str) -> list[int]:
    """Return order IDs for one source."""
    cur.execute(
        "SELECT order_id FROM orders WHERE order_source = %s",
        (source,),
    )
    return [row[0] for row in cur.fetchall()]


def _delete_generated_orders(cur: object) -> int:
    """Delete ETL orders while leaving web orders and their items intact."""
    order_ids = _order_rows(cur, DEFAULT_ORDER_SOURCE)
    if not order_ids:
        return 0

    cur.execute(
        "DELETE FROM refund_history WHERE order_item_id IN ("
        "SELECT order_item_id FROM order_items WHERE order_id = ANY(%s)"
        ")",
        (order_ids,),
    )
    cur.execute(
        "DELETE FROM order_status_history WHERE order_id = ANY(%s)",
        (order_ids,),
    )
    cur.execute(
        "DELETE FROM order_items WHERE order_id = ANY(%s)", (order_ids,)
    )
    cur.execute("DELETE FROM orders WHERE order_id = ANY(%s)", (order_ids,))
    return len(order_ids)


def load_data(data: dict[str, pd.DataFrame]) -> None:
    """Refresh generated rows while preserving web-created orders.

    The database name is checked before any change. Generated orders are
    deleted first so row-level triggers archive them; parent dimensions are
    then upserted because web orders still reference them. All writes happen
    in one transaction.
    """
    with get_cursor() as cur:
        cur.execute("SELECT current_database()")
        actual_db = cur.fetchone()[0]

        if actual_db != EXPECTED_DATABASE:
            raise RuntimeError(
                f"Wrong database: {actual_db}. "
                f"Expected {EXPECTED_DATABASE}. No data loaded."
            )

        cur.execute(
            "SELECT COUNT(*) FROM orders WHERE order_source = %s",
            (WEB_ORDER_SOURCE,),
        )
        web_count = cur.fetchone()[0]
        deleted = _delete_generated_orders(cur)

        for name in TABLE_ORDER:
            frame = data[name]
            columns = TABLE_COLUMNS[name]

            rows = [
                tuple(None if pd.isna(value) else value for value in row)
                for row in frame[list(columns)].itertuples(
                    index=False, name=None
                )
            ]

            if rows:
                cur.executemany(UPSERT_QUERIES[name], rows)

            LOGGER.info("%s: %s rows refreshed", name, f"{len(rows):,}")

        LOGGER.info(
            "Archived %s generated orders; preserved %s web orders",
            deleted,
            web_count,
        )

    LOGGER.info("Database transaction committed successfully")


def run_pipeline() -> None:
    """Run the complete ETL pipeline."""
    started = time.perf_counter()

    try:
        data = extract_data()
        data = transform_data(data)
        LOGGER.info("3. Validating data")
        validate_data(data)
        LOGGER.info("4. Writing processed CSV files")
        write_processed_data(data)
        LOGGER.info("5. Loading data into PostgreSQL")
        load_data(data)
    except Exception:
        LOGGER.exception("ETL pipeline failed")
        raise

    elapsed = time.perf_counter() - started
    LOGGER.info("ETL pipeline succeeded in %.2f seconds", elapsed)


def main() -> None:
    """Configure logging and start the pipeline."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    run_pipeline()


if __name__ == "__main__":
    main()
