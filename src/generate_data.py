"""Generate the reproducible synthetic food-delivery dataset.

Run from the project root with::

    python -m src.generate_data

The random seed fixes the values. The end date defaults to today so the
dashboard's current-week/month/year views have data; set the ``DATA_END_DATE``
environment variable (YYYY-MM-DD) to create a fixed snapshot instead.
"""

from __future__ import annotations

import logging
import os

import numpy as np
import pandas as pd

from src.config import FILES, RAW_DIR, TABLE_COLUMNS

LOGGER = logging.getLogger(__name__)

SEED = 42

# Dataset size. These are named instead of being scattered through the loops.
PRODUCT_COUNT = 36
CUSTOMER_COUNT = 300
ORDER_COUNT = 2500
MIN_PRODUCT_COST = 20
MAX_PRODUCT_COST = 350
MIN_MARKUP = 1.05
MAX_MARKUP = 1.65
LOSS_LEADER_EVERY = 9
LOSS_LEADER_MARKUP = 0.75
MIN_ITEMS_PER_ORDER = 1
MAX_ITEMS_PER_ORDER = 4
MIN_QUANTITY = 1
MAX_QUANTITY = 5
MAX_DISCOUNT_RATE = 0.12
MIN_REFUND_RATE = 0.25
MAX_REFUND_RATE = 1.0

DATA_START_DATE = pd.Timestamp("2025-01-01")
DEFAULT_DATA_END_DATE = pd.Timestamp.today().normalize()

BRANDS = (
    "FreshFarm",
    "DailyBasket",
    "UrbanBite",
    "NatureChoice",
    "QuickMart",
    "GoldenHarvest",
)
CATEGORIES = (
    "Fruits",
    "Vegetables",
    "Pulses",
    "Beverages",
    "Snacks",
    "Dairy",
    "Bakery",
    "Staples",
    "Personal Care",
)
DELIVERY_AREAS = (
    "Indiranagar",
    "Whitefield",
    "Koramangala",
    "Jayanagar",
    "HSR Layout",
    "Malleshwaram",
)
ORDER_STATUSES = ("delivered", "cancelled", "returned")
# Most orders are delivered; the smaller buckets make status filters useful.
ORDER_STATUS_PROBABILITIES = (0.90, 0.07, 0.03)


def _data_end_date() -> pd.Timestamp:
    """Return the configured end date, defaulting to today."""
    override = os.getenv("DATA_END_DATE")
    return pd.Timestamp(override) if override else DEFAULT_DATA_END_DATE


def build_products(rng: np.random.Generator) -> list[dict[str, object]]:
    """Create products with a mix of normal margins and loss leaders."""
    products: list[dict[str, object]] = []

    for index in range(1, PRODUCT_COUNT + 1):
        category = CATEGORIES[(index - 1) % len(CATEGORIES)]
        brand = BRANDS[(index - 1) % len(BRANDS)]
        cost = int(rng.integers(MIN_PRODUCT_COST, MAX_PRODUCT_COST))
        price = int(cost * rng.uniform(MIN_MARKUP, MAX_MARKUP))

        # Every ninth product is a deliberate loss leader so the profitability
        # views have negative-margin examples to display.
        if index % LOSS_LEADER_EVERY == 0:
            price = max(1, int(cost * LOSS_LEADER_MARKUP))

        product_name = category[:-1] if category.endswith("s") else category
        products.append(
            {
                "product_id": index,
                "product_name": f"{brand} {product_name} {index:02d}",
                "brand": brand,
                "product_type": category,
                "unit_product_cost": cost,
                "unit_selling_price": price,
            }
        )

    return products


def build_customers() -> pd.DataFrame:
    """Create a simple, stable customer dimension."""
    return pd.DataFrame(
        {
            "customer_id": range(1, CUSTOMER_COUNT + 1),
            "customer_name": [
                f"Customer {index:03d}" for index in range(1, CUSTOMER_COUNT + 1)
            ],
        }
    )


def build_orders(
    products: list[dict[str, object]],
    rng: np.random.Generator,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Create orders and their order-item rows."""
    orders: list[dict[str, object]] = []
    order_items: list[dict[str, object]] = []
    item_id = 1

    end_date = _data_end_date()
    # The +1 makes end_date itself a possible order date.
    days = max((end_date - DATA_START_DATE).days + 1, 1)

    for order_id in range(1, ORDER_COUNT + 1):
        order_date = DATA_START_DATE + pd.Timedelta(
            days=int(rng.integers(0, days)),
            hours=int(rng.integers(8, 23)),
            minutes=int(rng.integers(0, 60)),
        )
        status = str(rng.choice(ORDER_STATUSES, p=ORDER_STATUS_PROBABILITIES))

        orders.append(
            {
                "order_id": order_id,
                "order_datetime": order_date,
                "customer_id": int(rng.integers(1, CUSTOMER_COUNT + 1)),
                "delivery_area": str(rng.choice(DELIVERY_AREAS)),
                "order_status": status,
            }
        )

        item_count = int(rng.integers(MIN_ITEMS_PER_ORDER, MAX_ITEMS_PER_ORDER + 1))
        for _ in range(item_count):
            product = products[int(rng.integers(0, len(products)))]
            quantity = int(rng.integers(MIN_QUANTITY, MAX_QUANTITY + 1))
            unit_price = int(product["unit_selling_price"])
            unit_cost = int(product["unit_product_cost"])
            gross = quantity * unit_price
            discount = round(
                gross * float(rng.uniform(0, MAX_DISCOUNT_RATE)),
                2,
            )
            if status == "returned":
                refund = round(
                    gross * float(rng.uniform(MIN_REFUND_RATE, MAX_REFUND_RATE)),
                    2,
                )
            else:
                refund = 0.0

            order_items.append(
                {
                    "order_item_id": item_id,
                    "order_id": order_id,
                    "product_id": product["product_id"],
                    "quantity": quantity,
                    "unit_selling_price": unit_price,
                    "discount_amount": discount,
                    "refund_amount": refund,
                    "unit_product_cost": unit_cost,
                }
            )
            item_id += 1

    orders_frame = pd.DataFrame(orders)
    orders_frame["order_datetime"] = orders_frame["order_datetime"].dt.strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    return orders_frame, pd.DataFrame(order_items)


def write_csv(name: str, frame: pd.DataFrame) -> None:
    """Write one table using the columns declared in :mod:`src.config`."""
    path = RAW_DIR / FILES[name]
    frame.loc[:, list(TABLE_COLUMNS[name])].to_csv(path, index=False)
    LOGGER.info("Wrote %s (%s rows)", path.name, f"{len(frame):,}")


def main() -> None:
    """Generate all four raw CSV files."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    rng = np.random.default_rng(SEED)
    products = build_products(rng)
    customers = build_customers()
    orders, order_items = build_orders(products, rng)

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    write_csv("customers", customers)
    write_csv("products", pd.DataFrame(products))
    write_csv("orders", orders)
    write_csv("order_items", order_items)

    LOGGER.info("Dataset generated through %s", _data_end_date().date())


if __name__ == "__main__":
    main()
