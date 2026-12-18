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

from src.config import DEFAULT_ORDER_SOURCE, FILES, RAW_DIR, TABLE_COLUMNS

LOGGER = logging.getLogger(__name__)

SEED = 42

PRODUCT_COUNT = 36
CUSTOMER_COUNT = 300
ORDER_COUNT = 2500
DELIVERY_AGENT_COUNT = 20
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
MIN_CUSTOMER_PRICE_FACTOR = 0.95
MAX_CUSTOMER_PRICE_FACTOR = 1.05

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
VARIANTS = (
    ("500 g", 500, 0.55),
    ("1 kg", 1000, 1.00),
    ("2 kg", 2000, 1.90),
)
ORDER_STATUSES = ("delivered", "cancelled", "returned")
ORDER_STATUS_PROBABILITIES = (0.90, 0.07, 0.03)


def _data_end_date() -> pd.Timestamp:
    """Return the configured end date, defaulting to today."""
    override = os.getenv("DATA_END_DATE")
    return pd.Timestamp(override) if override else DEFAULT_DATA_END_DATE


def build_products(rng: np.random.Generator) -> list[dict[str, object]]:
    """Create base products with normal margins and loss leaders."""
    products: list[dict[str, object]] = []
    for index in range(1, PRODUCT_COUNT + 1):
        category = CATEGORIES[(index - 1) % len(CATEGORIES)]
        brand = BRANDS[(index - 1) % len(BRANDS)]
        cost = int(rng.integers(MIN_PRODUCT_COST, MAX_PRODUCT_COST))
        price = int(cost * rng.uniform(MIN_MARKUP, MAX_MARKUP))
        if index % LOSS_LEADER_EVERY == 0:
            price = max(1, int(cost * LOSS_LEADER_MARKUP))
        name = category[:-1] if category.endswith("s") else category
        products.append(
            {
                "product_id": index,
                "product_name": f"{brand} {name} {index:02d}",
                "brand": brand,
                "product_type": category,
                "unit_product_cost": cost,
                "unit_selling_price": price,
            }
        )
    return products


def build_product_variants(
    products: list[dict[str, object]],
) -> list[dict[str, object]]:
    """Normalize each product into sellable pack sizes."""
    variants: list[dict[str, object]] = []
    variant_id = 1
    for product in products:
        base_price = int(product["unit_selling_price"])
        base_cost = int(product["unit_product_cost"])
        for name, grams, factor in VARIANTS:
            variants.append(
                {
                    "variant_id": variant_id,
                    "product_id": product["product_id"],
                    "variant_name": name,
                    "quantity_grams": grams,
                    "unit_selling_price": round(base_price * factor, 2),
                    "unit_product_cost": round(base_cost * factor, 2),
                }
            )
            variant_id += 1
    return variants


def build_customers() -> pd.DataFrame:
    """Create customers with addresses."""
    rows = []
    for index in range(1, CUSTOMER_COUNT + 1):
        area = DELIVERY_AREAS[index % len(DELIVERY_AREAS)]
        rows.append(
            {
                "customer_id": index,
                "customer_name": f"Customer {index:03d}",
                "customer_address": f"{index} {area} Road, Bengaluru",
            }
        )
    return pd.DataFrame(rows)


def build_delivery_agents() -> pd.DataFrame:
    """Create the delivery-agent dimension."""
    return pd.DataFrame(
        {
            "delivery_id": range(1, DELIVERY_AGENT_COUNT + 1),
            "delivery_name": [
                f"Agent {index:02d}"
                for index in range(1, DELIVERY_AGENT_COUNT + 1)
            ],
        }
    )


def build_orders(
    variants: list[dict[str, object]],
    rng: np.random.Generator,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Create orders and their normalized order-item rows."""
    orders: list[dict[str, object]] = []
    items: list[dict[str, object]] = []
    item_id = 1
    days = max((_data_end_date() - DATA_START_DATE).days + 1, 1)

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
                "delivery_id": int(rng.integers(1, DELIVERY_AGENT_COUNT + 1)),
                "order_status": status,
                "order_source": DEFAULT_ORDER_SOURCE,
            }
        )

        count = int(rng.integers(MIN_ITEMS_PER_ORDER, MAX_ITEMS_PER_ORDER + 1))
        for _ in range(count):
            variant = variants[int(rng.integers(0, len(variants)))]
            quantity = int(rng.integers(MIN_QUANTITY, MAX_QUANTITY + 1))
            price = float(variant["unit_selling_price"])
            gross = round(quantity * price, 2)
            discount = round(
                gross * float(rng.uniform(0, MAX_DISCOUNT_RATE)),
                2,
            )
            refund = 0.0
            if status == "returned":
                refund = min(
                    round(
                        gross
                        * float(rng.uniform(MIN_REFUND_RATE, MAX_REFUND_RATE)),
                        2,
                    ),
                    max(round(gross - discount, 2), 0),
                )
            items.append(
                {
                    "order_item_id": item_id,
                    "order_id": order_id,
                    "product_id": variant["product_id"],
                    "variant_id": variant["variant_id"],
                    "quantity": quantity,
                    "unit_selling_price": price,
                    "discount_amount": discount,
                    "refund_amount": refund,
                    "unit_product_cost": variant["unit_product_cost"],
                }
            )
            item_id += 1

    orders_frame = pd.DataFrame(orders)
    orders_frame["order_datetime"] = orders_frame["order_datetime"].dt.strftime(
        "%Y-%m-%d %H:%M:%S"
    )
    return orders_frame, pd.DataFrame(items)


def build_price_history(
    variants: list[dict[str, object]],
    rng: np.random.Generator,
) -> pd.DataFrame:
    """Create customer-specific price snapshots for every variant."""
    rows = []
    price_id = 1
    effective_from = DATA_START_DATE.strftime("%Y-%m-%d %H:%M:%S")
    for customer_id in range(1, CUSTOMER_COUNT + 1):
        for variant in variants:
            factor = float(
                rng.uniform(
                    MIN_CUSTOMER_PRICE_FACTOR,
                    MAX_CUSTOMER_PRICE_FACTOR,
                )
            )
            price = round(float(variant["unit_selling_price"]) * factor, 2)
            rows.append(
                {
                    "price_id": price_id,
                    "customer_id": customer_id,
                    "variant_id": variant["variant_id"],
                    "unit_selling_price": price,
                    "effective_from": effective_from,
                    "effective_to": None,
                }
            )
            price_id += 1
    return pd.DataFrame(rows)


def build_order_status_history(orders: pd.DataFrame) -> pd.DataFrame:
    """Record an initial 'placed' status and the final status per order."""
    rows = []
    status_id = 1
    for row in orders.itertuples(index=False):
        placed = pd.Timestamp(row.order_datetime)
        rows.append(
            {
                "status_id": status_id,
                "order_id": row.order_id,
                "order_status": "placed",
                "changed_at": placed,
            }
        )
        status_id += 1
        rows.append(
            {
                "status_id": status_id,
                "order_id": row.order_id,
                "order_status": row.order_status,
                "changed_at": placed + pd.Timedelta(hours=1),
            }
        )
        status_id += 1
    return pd.DataFrame(rows)


def build_refund_history(
    orders: pd.DataFrame,
    items: pd.DataFrame,
) -> pd.DataFrame:
    """Create one refund-history row per returned order item."""
    status_by_order = orders.set_index("order_id")["order_status"]
    datetime_by_order = orders.set_index("order_id")["order_datetime"]
    rows = []
    refund_id = 1
    for row in items.itertuples(index=False):
        if (
            status_by_order[row.order_id] != "returned"
            or row.refund_amount <= 0
        ):
            continue
        changed = pd.Timestamp(datetime_by_order[row.order_id])
        rows.append(
            {
                "refund_id": refund_id,
                "order_item_id": row.order_item_id,
                "refund_amount": row.refund_amount,
                "refund_date": changed + pd.Timedelta(hours=2),
                "reason": "customer return",
            }
        )
        refund_id += 1
    return pd.DataFrame(rows)


def write_csv(name: str, frame: pd.DataFrame) -> None:
    """Write one table using the columns declared in :mod:`src.config`."""
    path = RAW_DIR / FILES[name]
    frame.loc[:, list(TABLE_COLUMNS[name])].to_csv(path, index=False)
    LOGGER.info("Wrote %s (%s rows)", path.name, f"{len(frame):,}")


def main() -> None:
    """Generate every source CSV declared in the schema contract."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    rng = np.random.default_rng(SEED)
    products = build_products(rng)
    variants = build_product_variants(products)
    orders, items = build_orders(variants, rng)

    frames = {
        "customers": build_customers(),
        "products": pd.DataFrame(products),
        "product_variants": pd.DataFrame(variants),
        "delivery_agents": build_delivery_agents(),
        "price_history": build_price_history(variants, rng),
        "orders": orders,
        "order_items": items,
        "order_status_history": build_order_status_history(orders),
        "refund_history": build_refund_history(orders, items),
    }

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    for name, frame in frames.items():
        write_csv(name, frame)

    LOGGER.info("Dataset generated through %s", _data_end_date().date())


if __name__ == "__main__":
    main()
